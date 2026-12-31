"""Verify the nominal SQLite repository construction boundary."""

from __future__ import annotations

import dataclasses

import pytest
from projectkoios.workflow.execution.pure.durable import sqlite_repository
from projectkoios.workflow.persistence import sqlite


class TestSQLiteRunRepository:
    """Require the exact concrete store and a supported codec capacity."""

    def test__constructor__derived_store__rejects_before_io(
        self, *, database: sqlite.SQLiteAtomicRevisionStore
    ) -> None:
        """A store subclass does not satisfy the exact concrete boundary.

        Parameters
        ----------
        database
            Supplies an unused path so no store call is needed.
        """

        class DerivedStore(sqlite.SQLiteAtomicRevisionStore):
            """Inherit all behavior to isolate the nominal check."""

            __slots__ = ()

        with pytest.raises(
            expected_exception=TypeError, match="SQLiteAtomicRevisionStore"
        ):
            sqlite_repository.SQLiteRunRepository(
                store=DerivedStore(database_path=database.database_path)
            )
        assert not database.database_path.exists()

    def test__constructor__oversized_capacity__rejects_before_io(
        self, *, database: sqlite.SQLiteAtomicRevisionStore
    ) -> None:
        """The store cannot raise the 64 MiB protocol ceiling.

        Parameters
        ----------
        database
            Increase a valid store capacity by one byte before construction.
        """
        larger: sqlite.SQLiteAtomicRevisionStore = dataclasses.replace(
            database, max_payload_bytes=67_108_865
        )
        with pytest.raises(expected_exception=ValueError, match="64 MiB"):
            sqlite_repository.SQLiteRunRepository(store=larger)
        assert not database.database_path.exists()
