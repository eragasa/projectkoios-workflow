"""Verify SQLite run prefixes without invoking the scheduler or an owner.

Most negative cases use correctly checksummed store rows whose Workflow
coordinates are wrong. Store checksum rejection alone cannot pass those cases.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import sqlite3
from typing import Literal

import pytest
from projectkoios.workflow.execution.pure.durable import (
    events,
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store
from projectkoios.workflow.sdk.workflow import identities


class TestSQLiteRunRepository:
    """Load only a complete, ordered and correlated observed history."""

    @pytest.mark.parametrize(
        argnames="length",
        argvalues=[
            pytest.param(1, id="admitted-only"),
            pytest.param(2, id="after-routing"),
            pytest.param(3, id="pending-task"),
            pytest.param(4, id="task-completed"),
            pytest.param(5, id="settled"),
        ],
    )
    def test__load__observed_head__returns_ascending_prefix(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        length: int,
    ) -> None:
        """Compare every event to the independently seeded wire inventory.

        Parameters
        ----------
        database
            Real store, reopened by a different instance before loading.
        golden_commits, length
            Exact retained prefix including the selected head.
        """
        expected: tuple[store.RevisionCommit, ...] = golden_commits[:length]
        for proposal in expected:
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        reopened: sqlite.SQLiteAtomicRevisionStore = (
            sqlite.SQLiteAtomicRevisionStore(
                database_path=database.database_path,
                max_payload_bytes=67_108_864,
            )
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=reopened)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is repository.LoadOutcome.LOADED
        assert tuple(item.to_json() for item in result.events) == tuple(
            item.candidate.payload for item in expected
        )

    def test__load__other_run__reports_absence(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Do not find another run just because the database is populated.

        Parameters
        ----------
        database, golden_commits
            Store with a single valid admission belonging to run ``run``.
        """
        assert (
            database.commit(commit=golden_commits[0]).status
            is store.RevisionCommitStatus.COMMITTED
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="other")
        )
        assert result.outcome is repository.LoadOutcome.ABSENT
        assert result.events == ()

    @pytest.mark.parametrize(
        argnames=("change", "expected"),
        argvalues=[
            pytest.param(
                "revision",
                repository.LoadOutcome.CORRUPT,
                id="wrong-event-digest",
            ),
            pytest.param(
                "content",
                repository.LoadOutcome.CORRUPT,
                id="wrong-wire-digest",
            ),
            pytest.param(
                "key", repository.LoadOutcome.CORRUPT, id="wrong-global-key"
            ),
            pytest.param(
                "encoding",
                repository.LoadOutcome.CORRUPT,
                id="noncanonical-payload",
            ),
            pytest.param(
                "schema",
                repository.LoadOutcome.INCOMPATIBLE,
                id="unsupported-schema",
            ),
            pytest.param(
                "version",
                repository.LoadOutcome.INCOMPATIBLE,
                id="unsupported-event-version",
            ),
        ],
    )
    def test__load__invalid_revision__withholds_entire_prefix(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        change: Literal[
            "revision", "content", "key", "encoding", "schema", "version"
        ],
        expected: repository.LoadOutcome,
    ) -> None:
        """Detect a semantically invalid but checksum-valid SQLite row.

        Parameters
        ----------
        database
            Opaque store that accepts the altered row and computes its checksum.
        golden_commits
            First two independent proposals. A changed revision key is tested
            at the head so it cannot be masked by a missing predecessor.
        change, expected
            The coordinate under test and its required closed outcome.
        """
        first, second = golden_commits[:2]
        row: store.Revision = first.candidate
        key: str = first.idempotency_identity
        match change:
            case "revision":
                row = dataclasses.replace(row, revision_identity="f" * 64)
            case "content":
                row = dataclasses.replace(row, content_identity="f" * 64)
            case "key":
                key = "unrelated:receipt"
            case "schema":
                row = dataclasses.replace(
                    row,
                    schema_identity="projectkoios.workflow.durable-pure.event:2",
                )
            case "encoding" | "version":
                wire: bytes = (
                    row.payload + b" "
                    if change == "encoding"
                    else row.payload.replace(
                        b'"contract_version": 1', b'"contract_version": 2', 1
                    )
                )
                assert wire != row.payload
                row = dataclasses.replace(
                    row,
                    payload=wire,
                    content_identity=hashlib.sha256(data=wire).hexdigest(),
                )
        altered: store.RevisionCommit = dataclasses.replace(
            first, candidate=row, idempotency_identity=key
        )
        assert (
            database.commit(commit=altered).status
            is store.RevisionCommitStatus.COMMITTED
        )
        if change != "revision":
            assert (
                database.commit(commit=second).status
                is store.RevisionCommitStatus.COMMITTED
            )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is expected
        assert result.events == ()

    def test__load__foreign_run__rejects_valid_event_in_wrong_stream(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Require run correlation even for a complete valid admission.

        Parameters
        ----------
        database, golden_commits
            Store a valid admission under another run's independent stream key.
        """
        preimage: bytes = (
            b'{\n  "domain": "projectkoios.workflow.durable-pure.'
            b'run-stream:1",\n'
            b'  "state": {\n    "run_identity": "other"\n  }\n}\n'
        )
        stream: str = (
            "projectkoios.workflow.durable-pure.run:1:"
            + hashlib.sha256(data=preimage).hexdigest()
        )
        first: store.RevisionCommit = golden_commits[0]
        misplaced: store.RevisionCommit = dataclasses.replace(
            first,
            candidate=dataclasses.replace(
                first.candidate, stream_identity=stream
            ),
        )
        assert (
            database.commit(commit=misplaced).status
            is store.RevisionCommitStatus.COMMITTED
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="other")
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()

    def test__load__substituted_link__rejects_before_following_it(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Do not traverse an unverified storage predecessor.

        Parameters
        ----------
        database, golden_commits
            The routing event names the true admission, but the SQLite row
            names another revision. Its unsupported schema would yield
            INCOMPATIBLE if the reader followed the link before checking it.
        """
        first, second = golden_commits[:2]
        wrong_id: str = "a" * 64
        unrelated: store.RevisionCommit = dataclasses.replace(
            first,
            candidate=dataclasses.replace(
                first.candidate,
                revision_identity=wrong_id,
                schema_identity="unrelated:2",
            ),
        )
        mislinked: store.RevisionCommit = dataclasses.replace(
            second,
            expected_revision_identity=wrong_id,
            candidate=dataclasses.replace(
                second.candidate, predecessor_revision_identity=wrong_id
            ),
        )
        for proposal in (unrelated, mislinked):
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()

    def test__load__missing_predecessor__never_reports_absence(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Remove an interior row without damaging the head or its checksum.

        Parameters
        ----------
        database, golden_commits
            Private three-event history with its routing revision removed.
        """
        for proposal in golden_commits[:3]:
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        with contextlib.closing(
            thing=sqlite3.connect(database=database.database_path)
        ) as connection:
            connection.execute("PRAGMA foreign_keys = OFF")
            cursor: sqlite3.Cursor = connection.execute(
                "DELETE FROM revisions WHERE revision_identity = ?",
                (golden_commits[1].candidate.revision_identity,),
            )
            assert cursor.rowcount == 1
            connection.commit()
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()

    def test__load__unrelated_header__rejects_connected_chain(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """A valid predecessor link is not enough to bind the admission.

        Parameters
        ----------
        database, golden_commits
            Retain the original admission followed by an individually valid
            route that commits to a different header. All row coordinates agree.
        """
        first, second = golden_commits[:2]
        assert (
            database.commit(commit=first).status
            is store.RevisionCommitStatus.COMMITTED
        )
        original: events.RunEvent = events.RunEvent.from_json(
            wire=second.candidate.payload
        )
        foreign: events.RunEvent = dataclasses.replace(
            original,
            run_header_digest=dataclasses.replace(
                original.run_header_digest, value="c" * 64
            ),
        )
        wire: bytes = foreign.to_json()
        row: store.Revision = dataclasses.replace(
            second.candidate,
            revision_identity=foreign.digest.value,
            content_identity=hashlib.sha256(data=wire).hexdigest(),
            payload=wire,
        )
        changed: store.RevisionCommit = dataclasses.replace(
            second,
            candidate=row,
            idempotency_identity="projectkoios.workflow.durable-pure.append:1:"
            + foreign.digest.value,
        )
        assert (
            database.commit(commit=changed).status
            is store.RevisionCommitStatus.COMMITTED
        )
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()
