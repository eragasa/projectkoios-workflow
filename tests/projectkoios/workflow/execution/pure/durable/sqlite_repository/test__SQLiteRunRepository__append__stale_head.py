"""Verify that a rewound SQLite pointer cannot authorize an append."""

from __future__ import annotations

import contextlib
import dataclasses
import sqlite3

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    failures,
    firing,
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteRunRepository:
    """Reject both retained receipts and new branches on a non-tip head."""

    def _competing_settlement(
        self, *, prefix: tuple[events.RunEvent, ...]
    ) -> events.RunEvent:
        """Construct a valid alternative to the original Task commit.

        Parameters
        ----------
        prefix
            Complete synthetic run including the request and settlement.

        Returns
        -------
        RunEvent
            A correlated invocation failure directly after the request. No
            owner is called. Validate the alternative prefix independently
            of the SQLite head check before attempting the write.
        """
        _, route, request, _, terminal = prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(request.payload) is firing.TaskRequested
        assert type(terminal.payload) is events.RunSettled
        details: failures.ExecutionFailureDetails
        details = failures.ExecutionFailureDetails(
            phase=failures.FailurePhase.INVOCATION,
            code="owner_invocation_error",
            request_event_digest=request.digest,
            implementation_binding_id=request.payload.implementation_binding_id,
            occurrence_id=request.payload.context.occurrence_identity,
            attempt_id=request.payload.context.attempt_identity,
        )
        alternative: events.RunEvent = dataclasses.replace(
            request,
            event_ordinal=3,
            predecessor_event_digest=request.digest,
            kind=events.EventKind.RUN_SETTLED,
            payload=dataclasses.replace(
                terminal.payload,
                result_kind=records.WorkflowPureResultKind.FAILED,
                final_marking_identifier=route.payload.successor_marking_identifier,
                failure_code=details.code,
                failure_details=details,
            ),
        )
        checked: repository.RunLoadResult = repository.RunLoadResult(
            outcome=repository.LoadOutcome.LOADED,
            events=(*prefix[:3], alternative),
        )
        return checked.events[-1]

    @pytest.mark.parametrize(
        argnames="retry",
        argvalues=[
            pytest.param(True, id="retained-settlement-retry"),
            pytest.param(False, id="competing-failure-settlement"),
        ],
    )
    def test__append__rewound_head__rejects_without_changing_history(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        retry: bool,
    ) -> None:
        """Inspect all rows after reopening and attempting an append.

        Parameters
        ----------
        database, golden_commits
            A settled run with its pointer rewound to the pending request.
        retry
            Reuse the retained terminal event or offer a different valid
            successor whose expected predecessor matches the damaged pointer.
        """
        for proposal in golden_commits:
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        prefix: tuple[events.RunEvent, ...] = tuple(
            events.RunEvent.from_json(wire=item.candidate.payload)
            for item in golden_commits
        )
        proposed: events.RunEvent = (
            prefix[-1] if retry else self._competing_settlement(prefix=prefix)
        )
        request: store.Revision = golden_commits[2].candidate
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            changed: sqlite3.Cursor = connection.execute(
                "UPDATE heads SET revision_identity = ? "
                "WHERE stream_identity = ?",
                (request.revision_identity, request.stream_identity),
            )
            assert changed.rowcount == 1
            connection.commit()
            before: tuple[str, ...] = tuple(connection.iterdump())
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(
                store=sqlite.SQLiteAtomicRevisionStore(
                    database_path=database.database_path,
                    max_payload_bytes=67_108_864,
                )
            )
        )
        result: repository.RunAppendResult = adapter.append(
            event=proposed,
            expected_predecessor_digest=proposed.predecessor_event_digest,
        )
        assert result.outcome is repository.AppendOutcome.ERROR
        assert result.event is None
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            assert tuple(connection.iterdump()) == before
            assert connection.execute(
                "SELECT revision_identity FROM heads WHERE stream_identity = ?",
                (request.stream_identity,),
            ).fetchall() == [(request.revision_identity,)]
            assert connection.execute(
                "SELECT revision_identity FROM revisions "
                "WHERE stream_identity = ? "
                "AND predecessor_revision_identity = ?",
                (request.stream_identity, request.revision_identity),
            ).fetchall() == [(golden_commits[3].candidate.revision_identity,)]
