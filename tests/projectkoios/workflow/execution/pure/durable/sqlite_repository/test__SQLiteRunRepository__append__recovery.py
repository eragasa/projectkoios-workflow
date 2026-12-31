"""Verify SQLite append failures and explicit recovery observations.

Only the SQLite driver boundary is interrupted. The repository, store,
transaction and database are real. This is not a power-loss or replay test.
"""

from __future__ import annotations

import dataclasses
import functools
import sqlite3
from typing import Literal

import pytest
from projectkoios.workflow.execution.pure.durable import (
    events,
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteRunRepository:
    """Never infer persistence from an interrupted acknowledgement."""

    @pytest.mark.parametrize(
        argnames=("fault", "expected", "retained"),
        argvalues=[
            pytest.param(
                "head",
                repository.AppendOutcome.ERROR,
                1,
                id="rollback-after-row-insert",
            ),
            pytest.param(
                "before",
                repository.AppendOutcome.INDETERMINATE,
                1,
                id="commit-not-applied",
            ),
            pytest.param(
                "after",
                repository.AppendOutcome.INDETERMINATE,
                2,
                id="commit-applied-ack-lost",
            ),
        ],
    )
    def test__append__interrupted_transaction__requires_exact_readback(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        monkeypatch: pytest.MonkeyPatch,
        fault: Literal["head", "before", "after"],
        expected: repository.AppendOutcome,
        retained: int,
    ) -> None:
        """Compare the actual durable state on both sides of COMMIT.

        Parameters
        ----------
        database, golden_commits
            Seed a valid admission so schema creation is not the write under
            test. Append the route using the real store's transaction.
        monkeypatch, fault
            Interrupt the driver once before writing the head or immediately
            before or after executing the transaction's COMMIT.
        expected, retained
            Independent append outcome and number of events after reopening.
            Both ambiguous outcomes prohibit any acknowledgement payload.
        """
        initial, route = golden_commits[:2]
        assert (
            database.commit(commit=initial).status
            is store.RevisionCommitStatus.COMMITTED
        )
        proposal: events.RunEvent = events.RunEvent.from_json(
            wire=route.candidate.payload
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        interrupts: list[tuple[int, bool]] = []
        closes: list[bool] = []

        class InterruptedConnection(sqlite3.Connection):
            """Raise once at a verified SQLite transaction boundary."""

            def execute(
                self, sql: str, parameters: object = (), /
            ) -> sqlite3.Cursor:
                """Delegate real statements except for the selected fault.

                Parameters
                ----------
                sql, parameters
                    SQLite's positional call with the store's tuple bindings.

                Returns
                -------
                sqlite3.Cursor
                    Real SQLite cursor on every uninterrupted operation.

                Raises
                ------
                sqlite3.OperationalError
                    The selected boundary was reached during the new write.
                """
                assert isinstance(parameters, tuple)
                if not interrupts and self.in_transaction:
                    if fault == "head" and self.total_changes == 1:
                        interrupts.append(
                            (self.total_changes, self.in_transaction)
                        )
                        raise sqlite3.OperationalError(
                            "interrupted before head update"
                        )
                    if (
                        fault != "head"
                        and sql == "COMMIT"
                        and self.total_changes == 2
                    ):
                        if fault == "after":
                            super().execute(sql, parameters)
                        interrupts.append(
                            (self.total_changes, self.in_transaction)
                        )
                        raise sqlite3.OperationalError("unconfirmed commit")
                return super().execute(sql, parameters)

            def close(self) -> None:
                """Record any implicit second connection or open transaction."""
                closes.append(self.in_transaction)
                super().close()

        with monkeypatch.context() as patch:
            patch.setattr(
                target=sqlite3,
                name="connect",
                value=functools.partial(
                    sqlite3.connect, factory=InterruptedConnection
                ),
            )
            result: repository.RunAppendResult = adapter.append(
                event=proposal,
                expected_predecessor_digest=proposal.predecessor_event_digest,
            )
        assert interrupts == [(1 if fault == "head" else 2, fault != "after")]
        assert closes == [False]
        assert result.outcome is expected
        assert result.event is None

        reopened: sqlite.SQLiteAtomicRevisionStore = (
            sqlite.SQLiteAtomicRevisionStore(
                database_path=database.database_path,
                max_payload_bytes=67_108_864,
            )
        )
        observed: repository.RunLoadResult = (
            sqlite_repository.SQLiteRunRepository(store=reopened).load(
                run_id=proposal.run_id
            )
        )
        assert observed.outcome is repository.LoadOutcome.LOADED
        assert tuple(item.to_json() for item in observed.events) == tuple(
            item.candidate.payload for item in golden_commits[:retained]
        )
        # Checking the head alone would miss an orphaned proposal row.
        row, key = reopened.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="check:interrupted",
                stream_identity=route.candidate.stream_identity,
                selector=store.RevisionSelector.EXPLICIT,
                revision_identity=route.candidate.revision_identity,
            )
        )
        if retained == 2:
            assert row.status is store.RevisionReadStatus.FOUND
            assert row.revision == route.candidate
            assert key == route.idempotency_identity
        else:
            assert row.status is store.RevisionReadStatus.ABSENT
            assert row.revision is None
            assert key is None

    def test__append__global_key_collision__does_not_create_stream(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """A key bound to another stream cannot acknowledge this run.

        Parameters
        ----------
        database, golden_commits
            Use the opaque store to retain the exact bytes and global key
            under a different stream. Only the stream coordinate differs.
        """
        initial: store.RevisionCommit = golden_commits[0]
        foreign: store.RevisionCommit = dataclasses.replace(
            initial,
            candidate=dataclasses.replace(
                initial.candidate, stream_identity="other:stream"
            ),
        )
        assert (
            database.commit(commit=foreign).status
            is store.RevisionCommitStatus.COMMITTED
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        event: events.RunEvent = events.RunEvent.from_json(
            wire=initial.candidate.payload
        )
        result: repository.RunAppendResult = adapter.append(
            event=event, expected_predecessor_digest=None
        )
        assert result.outcome is repository.AppendOutcome.CONFLICT
        assert result.event is None
        assert (
            adapter.load(run_id=event.run_id).outcome
            is repository.LoadOutcome.ABSENT
        )
        prior, key = database.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="verify:foreign",
                stream_identity="other:stream",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert prior.revision == foreign.candidate
        assert key == initial.idempotency_identity

    def test__append__stale_predecessor__preserves_winning_route(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """A different successor cannot advance from an obsolete predecessor.

        Parameters
        ----------
        database, golden_commits
            Retain a route, then propose a second locally valid event at
            the same ordinal with a different selection digest and store key.
        """
        for item in golden_commits[:2]:
            assert (
                database.commit(commit=item).status
                is store.RevisionCommitStatus.COMMITTED
            )
        original: events.RunEvent = events.RunEvent.from_json(
            wire=golden_commits[1].candidate.payload
        )
        assert type(original.payload) is events.RoutingCommitted
        alternate: events.RunEvent = dataclasses.replace(
            original,
            payload=dataclasses.replace(
                original.payload,
                selection_digest=dataclasses.replace(
                    original.payload.selection_digest, value="9" * 64
                ),
            ),
        )
        assert alternate.digest != original.digest
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunAppendResult = adapter.append(
            event=alternate,
            expected_predecessor_digest=original.predecessor_event_digest,
        )
        assert result.outcome is repository.AppendOutcome.CONFLICT
        assert result.event is None
        observed: repository.RunLoadResult = adapter.load(
            run_id=original.run_id
        )
        assert observed.outcome is repository.LoadOutcome.LOADED
        assert tuple(event.to_json() for event in observed.events) == tuple(
            proposal.candidate.payload for proposal in golden_commits[:2]
        )
