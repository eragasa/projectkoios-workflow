"""Verify state-bearing events in the shared Workflow runtime history.

These class-owned tests cover canonical snapshot serialization, mixed history
compatibility, and compare-and-append conflict closure. They establish no
production database, distributed scheduling, release, or deployment claim.
"""

from __future__ import annotations

import json
import pickle
from hashlib import sha256
from pathlib import Path

import pytest
from projectkoios.workflow.core.identities import (
    WorkflowRunIdentity,
    WorkflowStateIdentity,
)
from projectkoios.workflow.persistence import store
from projectkoios.workflow.persistence.sqlite import SQLiteAtomicRevisionStore
from projectkoios.workflow.persistence.store import (
    Revision,
    RevisionCommit,
    RevisionCommitResult,
    RevisionCommitStatus,
    RevisionReadRequest,
    RevisionReadResult,
    RevisionReadStatus,
)
from projectkoios.workflow.runtime.records import (
    WorkflowRuntimeEvent,
    WorkflowRuntimeEventKind,
    WorkflowRuntimeStateSnapshot,
)
from projectkoios.workflow.runtime.repository import (
    WorkflowEventAppendStatus,
    WorkflowHistoryLoadStatus,
    WorkflowRuntimeRepository,
)
from projectkoios.workflow.runtime.serialization import (
    WorkflowRuntimeEventSerializer,
)


class TestWorkflowRuntimeStateSnapshot:
    """Own verification of state snapshots in the runtime event chain."""

    class _MismatchedSchemaStore(store.AtomicRevisionStore):
        """Return one valid payload under the wrong revision schema."""

        def __init__(self, revision: Revision) -> None:
            """Retain the exact mismatched revision for reads."""
            self.revision = revision

        def read(self, request: RevisionReadRequest) -> RevisionReadResult:
            """Return the mismatched revision for every read."""
            return RevisionReadResult(
                status=RevisionReadStatus.FOUND,
                request_identity=request.request_identity,
                stream_identity=request.stream_identity,
                diagnostics=(),
                revision=self.revision,
            )

        def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
            """Reject commits because this test owns only read behavior."""
            return RevisionCommitResult(
                status=RevisionCommitStatus.ERROR,
                stream_identity=commit.candidate.stream_identity,
                idempotency_identity=commit.idempotency_identity,
                diagnostics=("commit_not_supported",),
            )

    @staticmethod
    def _genesis(*, run_identity: WorkflowRunIdentity) -> WorkflowRuntimeEvent:
        """Return one payload-free genesis event for mixed-history setup.

        Parameters
        ----------
        run_identity
            Exact runtime stream identity used by the calling test.

        Returns
        -------
        WorkflowRuntimeEvent
            A legacy-schema-compatible genesis event.
        """
        return WorkflowRuntimeEvent.create(
            kind=WorkflowRuntimeEventKind.RUN_STARTED,
            run_identity=run_identity,
            ordinal=0,
            predecessor_event_identity=None,
            core_revision=0,
            core_state_identity=WorkflowStateIdentity("state-0"),
        )

    @staticmethod
    def _state_event(
        *,
        genesis: WorkflowRuntimeEvent,
        payload: bytes,
        state_identity: str,
    ) -> WorkflowRuntimeEvent:
        """Return one state-bearing successor event.

        Parameters
        ----------
        genesis
            Exact predecessor event.
        payload
            Canonical owner-defined state bytes.
        state_identity
            Nominal identity represented by the payload.

        Returns
        -------
        WorkflowRuntimeEvent
            A version-two event retaining the complete payload.
        """
        return WorkflowRuntimeEvent.create(
            kind=WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            run_identity=genesis.run_identity,
            ordinal=1,
            predecessor_event_identity=genesis.identity,
            core_revision=1,
            core_state_identity=WorkflowStateIdentity(state_identity),
            retained_state=WorkflowRuntimeStateSnapshot.create(
                schema_identity="projectkoios.workflow.test-state:1",
                payload=payload,
            ),
        )

    def test__serializer__round_trips_exact_state_snapshot(self) -> None:
        """Round-trip a state-bearing event through the version-two schema.

        The standard typed JSON fields are checked independently.
        Passing proves canonical local representation only; it does not endorse
        an application-owned state schema.
        """
        genesis = self._genesis(
            run_identity=WorkflowRunIdentity("runtime-state-serialization")
        )
        selected = self._state_event(
            genesis=genesis,
            payload=b'{\n  "phase": "waiting"\n}\n',
            state_identity="state-1",
        )
        serializer = WorkflowRuntimeEventSerializer()

        payload = serializer.encode(selected)
        value = json.loads(payload)

        assert value["schema"] == "projectkoios.workflow.runtime-event:2"
        assert value["retained_state"] == {
            "schema_identity": "projectkoios.workflow.test-state:1",
            "content_identity": (
                "864d238f222412e26c93b7b13db0733e"
                "c270c965069cd7473e43a50a5150d0a6"
            ),
            "canonical_json": '{\n  "phase": "waiting"\n}\n',
        }
        assert serializer.decode(payload) == selected
        assert serializer.encode(serializer.decode(payload)) == payload

    def test__pickle__is_rejected(self) -> None:
        """Reject pickle for a newly introduced retained-state snapshot."""
        selected = WorkflowRuntimeStateSnapshot.create(
            schema_identity="projectkoios.workflow.test-state:1",
            payload=b'{\n  "revision": 1\n}\n',
        )

        with pytest.raises(TypeError, match="does not support pickle"):
            pickle.dumps(selected)

    def test__repository__rejects_revision_and_payload_schema_mismatch(
        self,
    ) -> None:
        """Reject a version-two payload declared as a version-one revision."""
        run_identity = WorkflowRunIdentity("runtime-schema-mismatch")
        event = WorkflowRuntimeEvent.create(
            kind=WorkflowRuntimeEventKind.RUN_STARTED,
            run_identity=run_identity,
            ordinal=0,
            predecessor_event_identity=None,
            core_revision=0,
            core_state_identity=WorkflowStateIdentity("state-0"),
            retained_state=WorkflowRuntimeStateSnapshot.create(
                schema_identity="projectkoios.workflow.test-state:1",
                payload=b'{\n  "revision": 0\n}\n',
            ),
        )
        payload = WorkflowRuntimeEventSerializer().encode(event)
        revision = Revision(
            stream_identity=run_identity.value,
            revision_identity=event.identity.value,
            predecessor_revision_identity=None,
            schema_identity="projectkoios.workflow.runtime-event:1",
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        repository = WorkflowRuntimeRepository(
            self._MismatchedSchemaStore(revision)
        )

        loaded = repository.load(run_identity.value)

        assert loaded.status is WorkflowHistoryLoadStatus.CORRUPT
        assert loaded.diagnostics == ("runtime_event_schema_binding",)

    def test__repository__loads_mixed_payload_free_and_state_history(
        self,
        tmp_path: Path,
    ) -> None:
        """Load a state event appended after an unchanged legacy genesis.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite store.

        The payload-free event must retain its original schema while the next
        event uses the state-bearing schema. The shared repository must verify
        and reconstruct the complete mixed chain.
        """
        repository = WorkflowRuntimeRepository(
            SQLiteAtomicRevisionStore(tmp_path / "mixed.sqlite")
        )
        genesis = self._genesis(
            run_identity=WorkflowRunIdentity("runtime-state-mixed")
        )
        successor = self._state_event(
            genesis=genesis,
            payload=b'{\n  "revision": 1\n}\n',
            state_identity="state-1",
        )
        assert (
            repository.append(
                genesis,
                expected_event_identity=None,
                idempotency_identity="mixed-genesis",
            ).status
            is WorkflowEventAppendStatus.APPENDED
        )
        assert (
            repository.append(
                successor,
                expected_event_identity=genesis.identity,
                idempotency_identity="mixed-successor",
            ).status
            is WorkflowEventAppendStatus.APPENDED
        )

        loaded = repository.load(genesis.run_identity.value)

        assert loaded.status is WorkflowHistoryLoadStatus.LOADED
        assert loaded.history is not None
        assert loaded.history.events == (genesis, successor)

    def test__repository__rejects_divergent_stale_append(
        self,
        tmp_path: Path,
    ) -> None:
        """Reject a second successor based on an already advanced head.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite store.

        Two distinct state events name the same genesis predecessor. The first
        advances the stream; the second must return conflict and leave the first
        event authoritative.
        """
        repository = WorkflowRuntimeRepository(
            SQLiteAtomicRevisionStore(tmp_path / "conflict.sqlite")
        )
        genesis = self._genesis(
            run_identity=WorkflowRunIdentity("runtime-state-conflict")
        )
        first = self._state_event(
            genesis=genesis,
            payload=b'{\n  "candidate": "first"\n}\n',
            state_identity="state-first",
        )
        second = self._state_event(
            genesis=genesis,
            payload=b'{\n  "candidate": "second"\n}\n',
            state_identity="state-second",
        )
        assert (
            repository.append(
                genesis,
                expected_event_identity=None,
                idempotency_identity="conflict-genesis",
            ).status
            is WorkflowEventAppendStatus.APPENDED
        )
        assert (
            repository.append(
                first,
                expected_event_identity=genesis.identity,
                idempotency_identity="conflict-first",
            ).status
            is WorkflowEventAppendStatus.APPENDED
        )

        conflict = repository.append(
            second,
            expected_event_identity=genesis.identity,
            idempotency_identity="conflict-second",
        )
        loaded = repository.load(genesis.run_identity.value)

        assert conflict.status is WorkflowEventAppendStatus.CONFLICT
        assert loaded.history is not None
        assert loaded.history.head == first
