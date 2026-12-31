"""Check that a SQLite observation exposes only its own verified store key."""

from __future__ import annotations

import contextlib
import sqlite3

import pytest
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteAtomicRevisionStore:
    """Observe the key in the same envelope as the selected revision."""

    @pytest.mark.parametrize(
        argnames=("selector", "requested", "expected", "payload", "key"),
        argvalues=[
            pytest.param(
                store.RevisionSelector.LATEST,
                None,
                "rev:second",
                b"second",
                "receipt:amber",
                id="reopened-head",
            ),
            pytest.param(
                store.RevisionSelector.EXPLICIT,
                "rev:first",
                "rev:first",
                b"first",
                "receipt:indigo",
                id="historical-predecessor",
            ),
        ],
    )
    def test__read_with_idempotency_key__found__returns_retained_pair(
        self,
        *,
        populated_store: sqlite.SQLiteAtomicRevisionStore,
        selector: store.RevisionSelector,
        requested: str | None,
        expected: str,
        payload: bytes,
        key: str,
    ) -> None:
        """Verify exact opaque observations, not Workflow key derivation.

        Parameters
        ----------
        populated_store
            Reopened store with two different caller-issued keys.
        selector, requested
            Latest or historical coordinates in the same stream.
        expected, payload, key
            Independent revision, bytes and idempotency key for this row.
        """
        request: store.RevisionReadRequest = store.RevisionReadRequest(
            request_identity="read:pair",
            stream_identity="stream:a",
            selector=selector,
            revision_identity=requested,
        )
        result, retained_key = populated_store.read_with_idempotency_key(
            request=request
        )
        assert result.status is store.RevisionReadStatus.FOUND
        assert result.request_identity == "read:pair"
        assert result.stream_identity == "stream:a"
        assert result.diagnostics == ()
        assert result.revision is not None
        assert result.revision.revision_identity == expected
        assert result.revision.payload == payload
        assert retained_key == key
        assert populated_store.read(request=request) == result

    def test__read_with_idempotency_key__tampered_key__withholds_both(
        self, *, populated_store: sqlite.SQLiteAtomicRevisionStore
    ) -> None:
        """Changing just the stored key must invalidate the whole envelope.

        Parameters
        ----------
        populated_store
            Isolated database whose second key is changed outside the store.
        """
        with contextlib.closing(
            thing=sqlite3.connect(database=populated_store.database_path)
        ) as connection:
            cursor: sqlite3.Cursor = connection.execute(
                "UPDATE revisions SET idempotency_identity = 'receipt:other' "
                "WHERE revision_identity = 'rev:second'"
            )
            assert cursor.rowcount == 1
            connection.commit()
        result, key = populated_store.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="read:tampered",
                stream_identity="stream:a",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert result.status is store.RevisionReadStatus.CORRUPT
        assert result.diagnostics == ("envelope_digest_mismatch",)
        assert result.revision is None
        assert key is None

    def test__read_with_idempotency_key__broken_head__withholds_both(
        self, *, damaged_store: tuple[sqlite.SQLiteAtomicRevisionStore, str]
    ) -> None:
        """Withhold even valid historical keys on a damaged latest read.

        Parameters
        ----------
        damaged_store
            Missing, dangling or superseded pointer and expected diagnostic.
        """
        database, diagnostic = damaged_store
        result, key = database.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="read:damaged",
                stream_identity="stream:a",
                selector=store.RevisionSelector.LATEST,
            )
        )
        assert result.status is store.RevisionReadStatus.CORRUPT
        assert result.diagnostics == (diagnostic,)
        assert result.revision is None
        assert key is None

    def test__read_with_idempotency_key__explicit__ignores_broken_head(
        self, *, damaged_store: tuple[sqlite.SQLiteAtomicRevisionStore, str]
    ) -> None:
        """A historical lookup verifies one row, not the stream's health.

        Parameters
        ----------
        damaged_store
            The original revision is intact even though the head is not.
        """
        database, _ = damaged_store
        result, key = database.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="read:historical",
                stream_identity="stream:a",
                selector=store.RevisionSelector.EXPLICIT,
                revision_identity="rev:first",
            )
        )
        assert result.status is store.RevisionReadStatus.FOUND
        assert result.revision is not None
        assert result.revision.revision_identity == "rev:first"
        assert key == "receipt:indigo"

    def test__read_with_idempotency_key__absent__returns_no_key(
        self, *, populated_store: sqlite.SQLiteAtomicRevisionStore
    ) -> None:
        """A different stream's matching revision must not supply a key.

        Parameters
        ----------
        populated_store
            Only stream A contains the named revision.
        """
        result, key = populated_store.read_with_idempotency_key(
            request=store.RevisionReadRequest(
                request_identity="read:unknown",
                stream_identity="stream:b",
                selector=store.RevisionSelector.EXPLICIT,
                revision_identity="rev:first",
            )
        )
        assert result.status is store.RevisionReadStatus.ABSENT
        assert result.revision is None
        assert key is None
