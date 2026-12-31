"""Verify the existing read contract for absent and damaged streams."""

from __future__ import annotations

import contextlib
import dataclasses
import sqlite3

import pytest
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteAtomicRevisionStore:
    """Distinguish a missing observation from broken retained history."""

    def test__read__broken_head__reports_corruption(
        self, *, damaged_store: tuple[sqlite.SQLiteAtomicRevisionStore, str]
    ) -> None:
        """Never treat an inconsistent stream as a new admission.

        Parameters
        ----------
        damaged_store
            Missing, dangling or superseded pointer and expected code.
        """
        database, diagnostic = damaged_store
        result: store.RevisionReadResult = database.read(
            request=store.RevisionReadRequest(
                request_identity="read:latest",
                stream_identity="stream:a",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert result.status is store.RevisionReadStatus.CORRUPT
        assert result.revision is None
        assert result.diagnostics == (diagnostic,)

    def test__read__other_stream_successor__preserves_local_tip(
        self,
        *,
        populated_store: sqlite.SQLiteAtomicRevisionStore,
        initial_commit: store.RevisionCommit,
    ) -> None:
        """A successor in a different stream cannot invalidate a local head.

        Parameters
        ----------
        populated_store
            Stream A contains rev:first followed by rev:second.
        initial_commit
            Use the same revision name as stream B's only row, under its own
            global key. Only stream A has a successor to this revision.
        """
        other: store.RevisionCommit = dataclasses.replace(
            initial_commit,
            candidate=dataclasses.replace(
                initial_commit.candidate, stream_identity="stream:b"
            ),
            idempotency_identity="receipt:violet",
        )
        assert (
            populated_store.commit(commit=other).status
            is store.RevisionCommitStatus.COMMITTED
        )
        result: store.RevisionReadResult = populated_store.read(
            request=store.RevisionReadRequest(
                request_identity="read:isolated",
                stream_identity="stream:b",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert result.status is store.RevisionReadStatus.FOUND
        assert result.revision == other.candidate

    def test__read__foreign_target__cannot_supply_a_dangling_head(
        self,
        *,
        populated_store: sqlite.SQLiteAtomicRevisionStore,
        initial_commit: store.RevisionCommit,
    ) -> None:
        """Require both stream and revision to match the head pointer.

        Parameters
        ----------
        populated_store
            Stream A has a valid head at its second revision.
        initial_commit
            Reuse the first revision label in a distinct stream with its own
            key. Deleting only that stream's revision must leave a bad head.
        """
        other: store.RevisionCommit = dataclasses.replace(
            initial_commit,
            candidate=dataclasses.replace(
                initial_commit.candidate, stream_identity="stream:b"
            ),
            idempotency_identity="receipt:violet",
        )
        assert (
            populated_store.commit(commit=other).status
            is store.RevisionCommitStatus.COMMITTED
        )
        with contextlib.closing(
            thing=sqlite3.connect(database=populated_store.database_path)
        ) as connection:
            connection.execute("PRAGMA foreign_keys = OFF")
            cursor: sqlite3.Cursor = connection.execute(
                "DELETE FROM revisions WHERE stream_identity = 'stream:b'"
            )
            assert cursor.rowcount == 1
            connection.commit()
        result: store.RevisionReadResult = populated_store.read(
            request=store.RevisionReadRequest(
                request_identity="read:foreign",
                stream_identity="stream:b",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert result.status is store.RevisionReadStatus.CORRUPT
        assert result.diagnostics == ("dangling_head",)
        assert result.revision is None

    @pytest.mark.parametrize(
        argnames=("stream", "selector", "revision"),
        argvalues=[
            pytest.param(
                "stream:b",
                store.RevisionSelector.LATEST,
                None,
                id="unseen-stream",
            ),
            pytest.param(
                "stream:a",
                store.RevisionSelector.EXPLICIT,
                "rev:other",
                id="unknown-revision",
            ),
        ],
    )
    def test__read__no_matching_record__preserves_absence(
        self,
        *,
        populated_store: sqlite.SQLiteAtomicRevisionStore,
        stream: str,
        selector: store.RevisionSelector,
        revision: str | None,
    ) -> None:
        """Keep genuine misses distinct from a damaged latest pointer.

        Parameters
        ----------
        populated_store
            Nonempty database to expose accidental cross-stream checks.
        stream, selector, revision
            Unknown stream or unknown explicit revision in a known stream.
        """
        result: store.RevisionReadResult = populated_store.read(
            request=store.RevisionReadRequest(
                request_identity="read:missing",
                stream_identity=stream,
                selector=selector,
                revision_identity=revision,
            )
        )
        assert type(result) is store.RevisionReadResult
        assert result.status is store.RevisionReadStatus.ABSENT
        assert result.diagnostics == ()
        assert result.revision is None
