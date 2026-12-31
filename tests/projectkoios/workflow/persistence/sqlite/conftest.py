"""Isolated SQLite histories for verifying revision observations.

Only test-owned temporary databases are altered. No Workflow is executed.
"""

from __future__ import annotations

import contextlib
import pathlib
import sqlite3

import pytest
from projectkoios.workflow.persistence import sqlite, store


@pytest.fixture
def initial_commit() -> store.RevisionCommit:
    """Provide the original proposal for historical reads and exact retries.

    Returns
    -------
    RevisionCommit
        Opaque data with an independent, caller-supplied store key.
    """
    return store.RevisionCommit(
        expected_revision_identity=None,
        candidate=store.Revision(
            stream_identity="stream:a",
            revision_identity="rev:first",
            predecessor_revision_identity=None,
            schema_identity="fixture:1",
            content_identity="content:a",
            payload=b"first",
        ),
        idempotency_identity="receipt:indigo",
    )


@pytest.fixture
def populated_store(
    *, tmp_path: pathlib.Path, initial_commit: store.RevisionCommit
) -> sqlite.SQLiteAtomicRevisionStore:
    """Retain two real revisions and reopen the private database.

    Parameters
    ----------
    tmp_path
        Per-test location, never a live Workflow database.
    initial_commit
        Original candidate retained before advancing the head.

    Returns
    -------
    SQLiteAtomicRevisionStore
        Reopened store with distinguishable latest and historical keys.
    """
    path: pathlib.Path = tmp_path / "private" / "history.sqlite3"
    writer: sqlite.SQLiteAtomicRevisionStore = sqlite.SQLiteAtomicRevisionStore(
        database_path=path
    )
    second: store.RevisionCommit = store.RevisionCommit(
        expected_revision_identity="rev:first",
        candidate=store.Revision(
            stream_identity="stream:a",
            revision_identity="rev:second",
            predecessor_revision_identity="rev:first",
            schema_identity="fixture:1",
            content_identity="content:b",
            payload=b"second",
        ),
        idempotency_identity="receipt:amber",
    )
    assert (
        writer.commit(commit=initial_commit).status
        is store.RevisionCommitStatus.COMMITTED
    )
    assert (
        writer.commit(commit=second).status
        is store.RevisionCommitStatus.COMMITTED
    )
    return sqlite.SQLiteAtomicRevisionStore(database_path=path)


@pytest.fixture(
    params=[
        pytest.param("missing_head", id="revisions-without-head"),
        pytest.param("dangling_head", id="head-without-target"),
        pytest.param("non_tip_head", id="retained-successor"),
    ]
)
def damaged_store(
    *,
    populated_store: sqlite.SQLiteAtomicRevisionStore,
    request: pytest.FixtureRequest,
) -> tuple[sqlite.SQLiteAtomicRevisionStore, str]:
    """Damage only the head pointer, keeping both opaque revisions intact.

    Parameters
    ----------
    populated_store
        Private two-revision history for this test only.
    request
        Delete the head or redirect it to a missing or superseded revision.

    Returns
    -------
    tuple of SQLiteAtomicRevisionStore and str
        Damaged database and expected integrity diagnostic.
    """
    diagnostic: str = request.param
    with contextlib.closing(
        thing=sqlite3.connect(database=populated_store.database_path)
    ) as connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        if diagnostic == "missing_head":
            cursor: sqlite3.Cursor = connection.execute(
                "DELETE FROM heads WHERE stream_identity = 'stream:a'"
            )
        else:
            target: str = {
                "dangling_head": "rev:missing",
                "non_tip_head": "rev:first",
            }[diagnostic]
            cursor = connection.execute(
                "UPDATE heads SET revision_identity = ? "
                "WHERE stream_identity = 'stream:a'",
                (target,),
            )
        assert cursor.rowcount == 1
        connection.commit()
    return populated_store, diagnostic
