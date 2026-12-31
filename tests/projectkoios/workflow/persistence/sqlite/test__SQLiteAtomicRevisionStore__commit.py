"""Verify compare-and-append fails closed on damaged SQLite heads."""

from __future__ import annotations

import contextlib
import dataclasses
import sqlite3

import pytest
from projectkoios.workflow.persistence import sqlite, store


class TestSQLiteAtomicRevisionStore:
    """Do not acknowledge or replace history when the head is damaged."""

    @pytest.mark.parametrize(
        argnames="replay",
        argvalues=[
            pytest.param(True, id="exact-historical-retry"),
            pytest.param(False, id="fresh-revision-and-key"),
        ],
    )
    def test__commit__broken_head__rejects_without_repair(
        self,
        *,
        damaged_store: tuple[sqlite.SQLiteAtomicRevisionStore, str],
        initial_commit: store.RevisionCommit,
        replay: bool,
    ) -> None:
        """Check both the reported outcome and the retained database rows.

        Parameters
        ----------
        damaged_store
            Two intact revisions and an invalid head, not an empty stream.
        initial_commit
            Original candidate whose idempotency key is still present.
        replay
            Retry the exact proposal or attempt a fresh write. For a rewound
            head, explicitly name it as parent of a competing successor.
        """
        database, diagnostic = damaged_store
        proposal: store.RevisionCommit = initial_commit
        if not replay:
            parent: str | None = (
                "rev:first" if diagnostic == "non_tip_head" else None
            )
            proposal = store.RevisionCommit(
                expected_revision_identity=parent,
                candidate=dataclasses.replace(
                    initial_commit.candidate,
                    revision_identity="rev:new",
                    predecessor_revision_identity=parent,
                ),
                idempotency_identity="receipt:green",
            )
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            before: tuple[str, ...] = tuple(connection.iterdump())
        result: store.RevisionCommitResult = database.commit(commit=proposal)
        assert result.status is store.RevisionCommitStatus.ERROR
        assert result.diagnostics == (diagnostic,)
        assert result.revision is None
        assert result.observed_revision_identity is None
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            assert connection.execute(
                "SELECT revision_identity, idempotency_identity FROM revisions "
                "ORDER BY revision_identity"
            ).fetchall() == [
                ("rev:first", "receipt:indigo"),
                ("rev:second", "receipt:amber"),
            ]
            assert (
                connection.execute(
                    "SELECT revision_identity FROM heads"
                ).fetchall()
                == {
                    "missing_head": [],
                    "dangling_head": [("rev:missing",)],
                    "non_tip_head": [("rev:first",)],
                }[diagnostic]
            )
            assert tuple(connection.iterdump()) == before
