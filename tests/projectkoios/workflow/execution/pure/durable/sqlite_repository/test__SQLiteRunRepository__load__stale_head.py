"""Verify that a superseded SQLite head cannot revive a pending Task."""

from __future__ import annotations

import contextlib
import sqlite3

from projectkoios.workflow.execution.pure.durable import (
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store
from projectkoios.workflow.sdk.workflow import identities


class TestSQLiteRunRepository:
    """A valid historical request is not necessarily the live head."""

    def test__load__rewound_head__withholds_pending_request_after_reopen(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Detect a pointer-only change despite intact rows and foreign keys.

        Parameters
        ----------
        database, golden_commits
            Retain the complete five-event run. Rewind just the head to the
            Task request, leaving its commit and settlement in the database.
        """
        for proposal in golden_commits:
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        run_id: identities.WorkflowRunIdentity = identities.WorkflowRunIdentity(
            value="run"
        )
        healthy: repository.RunLoadResult = (
            sqlite_repository.SQLiteRunRepository(store=database).load(
                run_id=run_id
            )
        )
        assert healthy.outcome is repository.LoadOutcome.LOADED
        assert tuple(event.to_json() for event in healthy.events) == tuple(
            item.candidate.payload for item in golden_commits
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
            assert (
                connection.execute("PRAGMA foreign_key_check").fetchall() == []
            )
            assert connection.execute("PRAGMA integrity_check").fetchall() == [
                ("ok",)
            ]
            before: tuple[str, ...] = tuple(connection.iterdump())
        reopened: sqlite.SQLiteAtomicRevisionStore = (
            sqlite.SQLiteAtomicRevisionStore(
                database_path=database.database_path,
                max_payload_bytes=67_108_864,
            )
        )
        result: repository.RunLoadResult = (
            sqlite_repository.SQLiteRunRepository(store=reopened).load(
                run_id=run_id
            )
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()
        historical, key = reopened.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="verify:retained-settlement",
                stream_identity=request.stream_identity,
                selector=store.RevisionSelector.EXPLICIT,
                revision_identity=golden_commits[
                    -1
                ].candidate.revision_identity,
            )
        )
        assert historical.status is store.RevisionReadStatus.FOUND
        assert historical.revision == golden_commits[-1].candidate
        assert key == golden_commits[-1].idempotency_identity
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            assert tuple(connection.iterdump()) == before
