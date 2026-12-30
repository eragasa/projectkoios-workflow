"""Verify compare-and-append using real private SQLite revisions.

An acknowledgement is evidence of storage, not workflow execution.
"""

from __future__ import annotations

import dataclasses

import pytest
from projectkoios.workflow.execution.pure.durable import (
    events,
    header,
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteRunRepository:
    """Compare the stored revision and receipt to independent vectors."""

    @pytest.mark.parametrize(
        argnames="position",
        argvalues=[
            pytest.param(0, id="initial-admission"),
            pytest.param(1, id="routing-commit"),
            pytest.param(2, id="pending-request"),
            pytest.param(3, id="task-commit"),
            pytest.param(4, id="settlement"),
        ],
    )
    def test__append__canonical_event__stores_exact_envelope(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        position: int,
    ) -> None:
        """Read back the stored bytes and every coordinate without the adapter.

        Parameters
        ----------
        database
            Real store used to seed predecessors and inspect the head.
        golden_commits, position
            Independent expected revisions and index of the proposed event.
        """
        for prior in golden_commits[:position]:
            assert (
                database.commit(commit=prior).status
                is store.RevisionCommitStatus.COMMITTED
            )
        expected: store.RevisionCommit = golden_commits[position]
        event: events.RunEvent = events.RunEvent.from_json(
            wire=expected.candidate.payload
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunAppendResult = adapter.append(
            event=event,
            expected_predecessor_digest=event.predecessor_event_digest,
        )
        assert result.outcome is repository.AppendOutcome.APPENDED
        assert result.event == event
        observed, key = database.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="verify:head",
                stream_identity=expected.candidate.stream_identity,
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert observed.status is store.RevisionReadStatus.FOUND
        assert observed.revision == expected.candidate
        assert key == expected.idempotency_identity

    @pytest.mark.parametrize(
        argnames=("change_budget", "expected"),
        argvalues=[
            pytest.param(
                False,
                repository.AppendOutcome.IDEMPOTENT,
                id="exact-historical-admission",
            ),
            pytest.param(
                True,
                repository.AppendOutcome.CONFLICT,
                id="changed-transition-budget",
            ),
        ],
    )
    def test__append__existing_run__preserves_current_head(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        change_budget: bool,
        expected: repository.AppendOutcome,
    ) -> None:
        """An existing run key must not fork or rewind its stream.

        Parameters
        ----------
        database, golden_commits
            Seed an admission and one successor using the store directly.
        change_budget, expected
            An exact historical retry is acknowledged. A different valid
            admission under the same run identifier conflicts.
        """
        for prior in golden_commits[:2]:
            assert (
                database.commit(commit=prior).status
                is store.RevisionCommitStatus.COMMITTED
            )
        event: events.RunEvent = events.RunEvent.from_json(
            wire=golden_commits[0].candidate.payload
        )
        if change_budget:
            assert type(event.payload) is header.RunHeader
            changed: header.RunHeader = dataclasses.replace(
                event.payload, maximum_transition_count=3
            )
            event = dataclasses.replace(
                event, payload=changed, run_header_digest=changed.digest
            )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunAppendResult = adapter.append(
            event=event, expected_predecessor_digest=None
        )
        assert result.outcome is expected
        assert result.event == (None if change_budget else event)
        head: store.RevisionReadResult = database.read(
            request=store.RevisionReadRequest(
                request_identity="verify:unchanged",
                stream_identity=golden_commits[0].candidate.stream_identity,
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert head.revision == golden_commits[1].candidate

    @pytest.mark.parametrize(
        argnames=("spare_bytes", "expected"),
        argvalues=[
            pytest.param(
                0, repository.AppendOutcome.APPENDED, id="exact-store-capacity"
            ),
            pytest.param(
                -1,
                repository.AppendOutcome.ERROR,
                id="newline-exceeds-capacity",
            ),
        ],
    )
    def test__append__capacity__shares_inclusive_store_limit(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        spare_bytes: int,
        expected: repository.AppendOutcome,
    ) -> None:
        """Encode before any database operation, including schema creation.

        Parameters
        ----------
        database, golden_commits
            Unopened path and independently fixed initial event bytes.
        spare_bytes, expected
            Set the capacity exactly at the wire size or one byte below it.
        """
        wire: bytes = golden_commits[0].candidate.payload
        bounded: sqlite.SQLiteAtomicRevisionStore = dataclasses.replace(
            database, max_payload_bytes=len(wire) + spare_bytes
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=bounded)
        )
        event: events.RunEvent = events.RunEvent.from_json(wire=wire)
        result: repository.RunAppendResult = adapter.append(
            event=event, expected_predecessor_digest=None
        )
        assert result.outcome is expected
        assert result.event == (event if spare_bytes == 0 else None)
        assert database.database_path.exists() is (spare_bytes == 0)
