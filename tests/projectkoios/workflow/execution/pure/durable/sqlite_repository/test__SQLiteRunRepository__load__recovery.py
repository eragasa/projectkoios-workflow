"""Verify failed SQLite observations and traversal boundaries.

These synthetic histories test local and structural integrity only. No
large-scale performance, workflow replay or owner behavior is inferred.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import sqlite3

import pytest
from projectkoios.workflow.execution.pure.durable import (
    events,
    repository,
    sqlite_repository,
)
from projectkoios.workflow.persistence import sqlite, store
from projectkoios.workflow.sdk.workflow import identities


class TestSQLiteRunRepository:
    """Withhold every event when an observed prefix cannot be verified."""

    def test__load__interrupted_predecessor__withholds_head_without_retry(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Interrupt the second database observation, not the head read.

        Parameters
        ----------
        database, golden_commits
            Real admission and routing commit, both valid before the fault.
        monkeypatch
            Interpose only at the SQLite driver while the adapter loads.
        """
        for proposal in golden_commits[:2]:
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
        observations: list[int] = []

        class InterruptedRead(sqlite3.Connection):
            """Fail the second read transaction after schema preparation."""

            def execute(
                self, sql: str, parameters: object = (), /
            ) -> sqlite3.Cursor:
                """Count SQLite observations separately from schema checks.

                Parameters
                ----------
                sql, parameters
                    Driver statement and positional tuple from the real store.

                Returns
                -------
                sqlite3.Cursor
                    Driver result for each uninterrupted statement.

                Raises
                ------
                sqlite3.OperationalError
                    The first predecessor observation was interrupted.
                """
                assert isinstance(parameters, tuple)
                if sql == "BEGIN":
                    observations.append(len(observations) + 1)
                    if len(observations) == 2:
                        raise sqlite3.OperationalError("interrupted read")
                return super().execute(sql, parameters)

        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        run_id: identities.WorkflowRunIdentity = identities.WorkflowRunIdentity(
            value="run"
        )
        with monkeypatch.context() as patch:
            patch.setattr(
                target=sqlite3,
                name="connect",
                value=functools.partial(
                    sqlite3.connect, factory=InterruptedRead
                ),
            )
            result: repository.RunLoadResult = adapter.load(run_id=run_id)
        assert observations == [1, 2]
        assert result.outcome is repository.LoadOutcome.INDETERMINATE
        assert result.events == ()
        recovered: repository.RunLoadResult = adapter.load(run_id=run_id)
        assert recovered.outcome is repository.LoadOutcome.LOADED
        assert tuple(event.to_json() for event in recovered.events) == tuple(
            item.candidate.payload for item in golden_commits[:2]
        )

    @pytest.mark.parametrize(
        argnames=("original", "unsupported"),
        argvalues=[
            pytest.param(
                b'"marking_profile_identity": "projectkoios.workflow.'
                b'experimental-cpn-marking-json:1"',
                b'"marking_profile_identity": "projectkoios.workflow.'
                b'experimental-cpn-marking-json:2"',
                id="unsupported-marking-profile",
            ),
            pytest.param(
                b"projectkoios.workflow.cpn-execution-profile:1:6f25",
                b"projectkoios.workflow.cpn-execution-profile:1:9999",
                id="uninstalled-cpn-profile",
            ),
        ],
    )
    def test__load__unsupported_profile__preserves_incompatibility(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        original: bytes,
        unsupported: bytes,
    ) -> None:
        """Profile rejection must precede a stale semantic commitment.

        Parameters
        ----------
        database, golden_commits
            Seed a checksum-valid store row under an otherwise supported schema.
        original, unsupported
            Replace only the declared profile, retaining the original inner
            digests. No upgrade or interpretation of the new profile is valid.
        """
        first: store.RevisionCommit = golden_commits[0]
        assert first.candidate.payload.count(original) == 1
        wire: bytes = first.candidate.payload.replace(original, unsupported)
        changed: store.RevisionCommit = dataclasses.replace(
            first,
            candidate=dataclasses.replace(
                first.candidate,
                payload=wire,
                content_identity=hashlib.sha256(data=wire).hexdigest(),
            ),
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
        assert result.outcome is repository.LoadOutcome.INCOMPATIBLE
        assert result.events == ()

    @pytest.mark.parametrize(
        argnames=("ordinal", "digest", "expected"),
        argvalues=[
            pytest.param(
                b"200001",
                "59b5a567b91bc134a215f32de89260b166877a589bb28950abad1fb2e18fac32",
                repository.LoadOutcome.INCOMPATIBLE,
                id="last-position-reaches-predecessor",
            ),
            pytest.param(
                b"200002",
                "4b9e0bf5262e33f20673b1b753269362f9decf49b59c5e7bd203e79662597379",
                repository.LoadOutcome.CORRUPT,
                id="excess-position-stops-at-head",
            ),
        ],
    )
    def test__load__absolute_position__bounds_predecessor_traversal(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
        ordinal: bytes,
        digest: str,
        expected: repository.LoadOutcome,
    ) -> None:
        """Verify the 200,002-event ceiling without a giant database.

        Parameters
        ----------
        database, golden_commits
            Start and settlement wires. An unsupported predecessor schema
            distinguishes following the link from local rejection of the head.
        ordinal, digest, expected
            Zero-based position, independently hashed literal event preimage
            and expected observation. This does not time a full-size load.
        """
        first: store.RevisionCommit = golden_commits[0]
        sentinel: store.RevisionCommit = dataclasses.replace(
            first,
            candidate=dataclasses.replace(
                first.candidate, schema_identity="unsupported:1"
            ),
        )
        assert (
            database.commit(commit=sentinel).status
            is store.RevisionCommitStatus.COMMITTED
        )
        terminal: store.Revision = golden_commits[-1].candidate
        assert terminal.predecessor_revision_identity is not None
        parent: str = first.candidate.revision_identity
        wire: bytes = (
            terminal.payload.replace(
                b'"event_ordinal": 4', b'"event_ordinal": ' + ordinal
            )
            .replace(b'"marking_revision": 2', b'"marking_revision": 100000')
            .replace(
                b'"committed_task_count": 1', b'"committed_task_count": 100000'
            )
            .replace(
                terminal.predecessor_revision_identity.encode(encoding="ascii"),
                parent.encode(encoding="ascii"),
            )
            .replace(
                terminal.revision_identity.encode(encoding="ascii"),
                digest.encode(encoding="ascii"),
            )
        )
        proposal: store.RevisionCommit = store.RevisionCommit(
            expected_revision_identity=parent,
            candidate=dataclasses.replace(
                terminal,
                revision_identity=digest,
                predecessor_revision_identity=parent,
                payload=wire,
                content_identity=hashlib.sha256(data=wire).hexdigest(),
            ),
            idempotency_identity="projectkoios.workflow.durable-pure.append:1:"
            + digest,
        )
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
        assert result.outcome is expected
        assert result.events == ()

    def test__load__admitted_bound__rejects_long_connected_history(
        self,
        *,
        database: sqlite.SQLiteAtomicRevisionStore,
        golden_commits: tuple[store.RevisionCommit, ...],
    ) -> None:
        """Retain seven connected events for a six-event admission limit.

        Parameters
        ----------
        database, golden_commits
            Original two-transition admission and a routing template. Every
            row is locally valid; only the chain exceeds the admitted budget.
        """
        first, second = golden_commits[:2]
        assert (
            database.commit(commit=first).status
            is store.RevisionCommitStatus.COMMITTED
        )
        previous: events.RunEvent = events.RunEvent.from_json(
            wire=first.candidate.payload
        )
        route: events.RunEvent = events.RunEvent.from_json(
            wire=second.candidate.payload
        )
        for ordinal in range(1, 7):
            current: events.RunEvent = dataclasses.replace(
                route,
                event_ordinal=ordinal,
                marking_revision=ordinal,
                predecessor_event_digest=previous.digest,
            )
            wire: bytes = current.to_json()
            proposal: store.RevisionCommit = store.RevisionCommit(
                expected_revision_identity=previous.digest.value,
                candidate=dataclasses.replace(
                    second.candidate,
                    revision_identity=current.digest.value,
                    predecessor_revision_identity=previous.digest.value,
                    payload=wire,
                    content_identity=hashlib.sha256(data=wire).hexdigest(),
                ),
                idempotency_identity="projectkoios.workflow.durable-pure.append:1:"
                + current.digest.value,
            )
            assert (
                database.commit(commit=proposal).status
                is store.RevisionCommitStatus.COMMITTED
            )
            previous = current
        adapter: repository.RunRepository = (
            sqlite_repository.SQLiteRunRepository(store=database)
        )
        result: repository.RunLoadResult = adapter.load(
            run_id=identities.WorkflowRunIdentity(value="run")
        )
        assert result.outcome is repository.LoadOutcome.CORRUPT
        assert result.events == ()
