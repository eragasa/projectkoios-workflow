"""Software verification for durable workflow-backed Task intent."""

from __future__ import annotations

import contextlib
import json
import sqlite3
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from projectkoios.workflow.core import (
    WorkflowDefinitionIdentity,
    WorkflowExternalReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowStateIdentity,
    WorkflowSubjectIdentity,
)
from projectkoios.workflow.persistence import (
    ExperimentalAtomicRevisionChildRunIntentRepository,
    SQLiteAtomicRevisionStore,
    store,
)
from projectkoios.workflow.persistence.store import (
    Revision,
    RevisionCommit,
    RevisionCommitResult,
    RevisionCommitStatus,
    RevisionReadRequest,
    RevisionReadResult,
    RevisionReadStatus,
)
from projectkoios.workflow.runtime import (
    ExperimentalWorkflowBackedTaskBinding,
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildExportDeclaration,
    ExperimentalWorkflowChildExportKind,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentJsonCodec,
    ExperimentalWorkflowChildRunIntentLoadStatus,
    ExperimentalWorkflowChildRunIntentRepository,
    ExperimentalWorkflowChildRunIntentRetentionStatus,
    ExperimentalWorkflowChildRunIntentService,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskAttemptIdentity,
    ExperimentalWorkflowTaskDefinitionIdentity,
    ExperimentalWorkflowTaskInstanceIdentity,
    ExperimentalWorkflowTaskInvocationIdentity,
    ExperimentalWorkflowTaskOccurrenceIdentity,
)


def _binding() -> ExperimentalWorkflowBackedTaskBinding:
    return ExperimentalWorkflowBackedTaskBinding(
        parent_workflow_definition_identity=WorkflowDefinitionIdentity(
            "parent-workflow-definition"
        ),
        task_definition_identity=ExperimentalWorkflowTaskDefinitionIdentity(
            "example-workflow-task"
        ),
        task_instance_identity=ExperimentalWorkflowTaskInstanceIdentity(
            "example-workflow-task-instance"
        ),
        child_workflow_definition_identity=(
            ExperimentalWorkflowChildDefinitionIdentity(
                "child-workflow-definition"
            )
        ),
        child_execution_plan_identity=ExperimentalWorkflowExecutionPlanIdentity(
            "child-workflow-plan"
        ),
        export_declarations=(
            ExperimentalWorkflowChildExportDeclaration(
                name="owner_result_identity",
                kind=ExperimentalWorkflowChildExportKind.OWNER_VALUE,
                owner_contract_identity=WorkflowExternalReferenceIdentity(
                    "example.owner.result-identity:1"
                ),
                maximum_bytes=4_096,
            ),
            ExperimentalWorkflowChildExportDeclaration(
                name="owner_result_evidence",
                kind=ExperimentalWorkflowChildExportKind.EVIDENCE,
                owner_contract_identity=WorkflowExternalReferenceIdentity(
                    "example.owner.result-evidence:1"
                ),
                maximum_bytes=65_536,
            ),
        ),
    )


def _intent(
    *,
    occurrence: str = "task-occurrence-1",
    invocation: str = "task-invocation-1",
    state: str = "parent-state-7",
    correlation: str = "owner-task-correlation-1",
) -> ExperimentalWorkflowChildRunIntent:
    return ExperimentalWorkflowChildRunIntent(
        binding=_binding(),
        parent_run_identity=WorkflowRunIdentity("parent-run-1"),
        parent_state_identity=WorkflowStateIdentity(state),
        parent_state_revision=7,
        task_invocation_identity=ExperimentalWorkflowTaskInvocationIdentity(
            invocation
        ),
        task_occurrence_identity=ExperimentalWorkflowTaskOccurrenceIdentity(
            occurrence
        ),
        child_subject_identity=WorkflowSubjectIdentity("child-subject-1"),
        owner_correlation_identities=(
            WorkflowExternalReferenceIdentity(correlation),
        ),
    )


class _StructuralRepositoryOnly:
    def retain(self, intent: object) -> object:
        return intent

    def load(self, identity: object) -> object:
        return identity


class _RaisingRevisionStore(store.AtomicRevisionStore):
    """Raise on both operations to exercise intent uncertainty handling."""

    def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
        """Simulate losing the outcome of the intent append."""
        del commit
        raise OSError("unknown commit outcome")

    def read(self, request: RevisionReadRequest) -> RevisionReadResult:
        """Simulate an unavailable intent read."""
        del request
        raise OSError("read failed")


class _ClosedUncertaintyRevisionStore(store.AtomicRevisionStore):
    """Return closed uncertainty instead of raising an exception."""

    def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
        return RevisionCommitResult(
            status=RevisionCommitStatus.INDETERMINATE,
            stream_identity=commit.candidate.stream_identity,
            idempotency_identity=commit.idempotency_identity,
            diagnostics=("outcome_unknown",),
        )

    def read(self, request: RevisionReadRequest) -> RevisionReadResult:
        return RevisionReadResult(
            status=RevisionReadStatus.INDETERMINATE,
            request_identity=request.request_identity,
            stream_identity=request.stream_identity,
            diagnostics=("observation_unknown",),
        )


class _ForeignSchemaRevisionStore(store.AtomicRevisionStore):
    """Return a revision belonging to an unsupported schema."""

    def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
        raise AssertionError(commit)

    def read(self, request: RevisionReadRequest) -> RevisionReadResult:
        assert request.revision_identity is not None
        return RevisionReadResult(
            status=RevisionReadStatus.FOUND,
            request_identity=request.request_identity,
            stream_identity=request.stream_identity,
            diagnostics=(),
            revision=Revision(
                stream_identity=request.stream_identity,
                revision_identity=request.revision_identity,
                predecessor_revision_identity=None,
                schema_identity="foreign.child-workflow-run-intent:99",
                content_identity="foreign-content",
                payload=b"{}",
            ),
        )


class TestExperimentalWorkflowChildRunIntent:
    """Keep parent and child Workflow run intent semantics fail-closed."""

    def test_identity_domains_remain_nominally_distinct(self) -> None:
        value = "same-visible-value"

        identities = (
            WorkflowDefinitionIdentity(value),
            ExperimentalWorkflowChildDefinitionIdentity(value),
            ExperimentalWorkflowTaskDefinitionIdentity(value),
            ExperimentalWorkflowTaskInstanceIdentity(value),
            ExperimentalWorkflowTaskInvocationIdentity(value),
            ExperimentalWorkflowTaskOccurrenceIdentity(value),
            ExperimentalWorkflowTaskAttemptIdentity(value),
            WorkflowRunIdentity(value),
        )

        assert len({type(identity) for identity in identities}) == len(
            identities
        )
        assert all(
            left != right
            for left, right in zip(identities, identities[1:], strict=False)
        )

    def test_binding_separates_owner_value_from_evidence(self) -> None:
        binding = _binding()

        assert tuple(
            declaration.kind for declaration in binding.export_declarations
        ) == (
            ExperimentalWorkflowChildExportKind.OWNER_VALUE,
            ExperimentalWorkflowChildExportKind.EVIDENCE,
        )
        assert tuple(
            declaration.name for declaration in binding.export_declarations
        ) == ("owner_result_identity", "owner_result_evidence")
        assert not hasattr(binding, "provider")
        assert not hasattr(binding, "executable")
        assert not hasattr(binding, "payload")

    def test_binding_rejects_direct_self_target_and_duplicate_exports(
        self,
    ) -> None:
        with pytest.raises(ValueError, match="cannot directly target itself"):
            ExperimentalWorkflowBackedTaskBinding(
                parent_workflow_definition_identity=WorkflowDefinitionIdentity(
                    "same-definition"
                ),
                task_definition_identity=(
                    ExperimentalWorkflowTaskDefinitionIdentity("task")
                ),
                task_instance_identity=ExperimentalWorkflowTaskInstanceIdentity(
                    "instance"
                ),
                child_workflow_definition_identity=(
                    ExperimentalWorkflowChildDefinitionIdentity(
                        "same-definition"
                    )
                ),
                child_execution_plan_identity=(
                    ExperimentalWorkflowExecutionPlanIdentity("plan")
                ),
                export_declarations=(),
            )

        declaration = _binding().export_declarations[0]
        with pytest.raises(ValueError, match="must be unique"):
            replace(
                _binding(),
                export_declarations=(declaration, declaration),
            )

    def test_retry_reuses_idempotency_but_recurrence_does_not(self) -> None:
        original = _intent()
        exact_retry = _intent()
        drifted_retry = _intent(state="parent-state-drift")
        changed_invocation = _intent(invocation="task-invocation-drift")
        recurrence = _intent(occurrence="task-occurrence-2")

        assert exact_retry == original
        assert drifted_retry.identity != original.identity
        assert changed_invocation.identity != original.identity
        assert (
            drifted_retry.idempotency_identity == original.idempotency_identity
        )
        assert (
            changed_invocation.idempotency_identity
            == original.idempotency_identity
        )
        assert recurrence.identity != original.identity
        assert recurrence.idempotency_identity != original.idempotency_identity
        assert not hasattr(original, "attempt_identity")

    def test_codec_requires_closed_canonical_exact_bytes(self) -> None:
        codec = ExperimentalWorkflowChildRunIntentJsonCodec()
        intent = _intent()
        payload = codec.encode(intent)

        assert codec.decode(payload) == intent
        document = json.loads(payload)
        document["unknown"] = "forbidden"
        with pytest.raises(ValueError, match="unknown or missing"):
            codec.decode(
                json.dumps(
                    document,
                    separators=(",", ":"),
                    sort_keys=True,
                ).encode()
            )
        with pytest.raises(ValueError, match="not canonical"):
            codec.decode(payload.replace(b'":', b'": ', 1))
        with pytest.raises(ValueError, match="duplicate JSON object member"):
            codec.decode(b'{"schema":"a","schema":"b"}')
        with pytest.raises(ValueError, match="valid UTF-8 JSON"):
            codec.decode(b"{")

    def test_intent_canonical_bytes_are_locked(self) -> None:
        payload = ExperimentalWorkflowChildRunIntentJsonCodec().encode(
            _intent()
        )

        assert len(payload) == 1_377
        assert sha256(payload).digest() == bytes.fromhex(
            "0eec5db186ec18dd41a6a548bc7b641e65a83dab5bde817a850414074923ba04"
        )

    def test_repository_interface_is_nominal(self) -> None:
        assert not isinstance(
            _StructuralRepositoryOnly(),
            ExperimentalWorkflowChildRunIntentRepository,
        )
        with pytest.raises(TypeError, match="must implement"):
            ExperimentalWorkflowChildRunIntentService(
                _StructuralRepositoryOnly()  # type: ignore[arg-type]
            )

    def test_sqlite_retains_before_returning_orchestration_permit(
        self, tmp_path: Path
    ) -> None:
        intent = _intent()
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            SQLiteAtomicRevisionStore(
                tmp_path / "child-workflow-run-intent.sqlite"
            )
        )
        service = ExperimentalWorkflowChildRunIntentService(repository)

        retained = service.retain(intent)
        repeated = service.retain(intent)
        loaded = service.load(intent.identity)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED
        )
        assert (
            repeated.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.IDEMPOTENT
        )
        assert retained.permit == repeated.permit
        assert retained.permit is not None
        assert retained.permit.intent_identity == intent.identity
        assert (
            loaded.status is ExperimentalWorkflowChildRunIntentLoadStatus.FOUND
        )
        assert loaded.intent == intent
        assert service.owns_repository(repository)

    def test_same_occurrence_drift_conflicts_without_a_permit(
        self, tmp_path: Path
    ) -> None:
        service = ExperimentalWorkflowChildRunIntentService(
            ExperimentalAtomicRevisionChildRunIntentRepository(
                SQLiteAtomicRevisionStore(
                    tmp_path / "child-workflow-run-intent.sqlite"
                )
            )
        )

        first = service.retain(_intent())
        conflict = service.retain(_intent(state="drifted-parent-state"))

        assert (
            first.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED
        )
        assert (
            conflict.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.CONFLICT
        )
        assert conflict.permit is None

    def test_absent_intent_is_closed_not_found(self, tmp_path: Path) -> None:
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            SQLiteAtomicRevisionStore(
                tmp_path / "child-workflow-run-intent.sqlite"
            )
        )

        loaded = repository.load(_intent().identity)

        assert (
            loaded.status is ExperimentalWorkflowChildRunIntentLoadStatus.ABSENT
        )
        assert loaded.intent is None

    def test_store_exceptions_fail_closed_without_a_permit(self) -> None:
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            store=_RaisingRevisionStore()
        )
        intent = _intent()

        retained = repository.retain(intent)
        loaded = repository.load(intent.identity)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.INDETERMINATE
        )
        assert retained.permit is None
        assert (
            loaded.status is ExperimentalWorkflowChildRunIntentLoadStatus.ERROR
        )
        assert loaded.intent is None

    def test_closed_store_uncertainty_produces_no_permit(self) -> None:
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            _ClosedUncertaintyRevisionStore()
        )
        intent = _intent()

        retained = repository.retain(intent)
        loaded = repository.load(intent.identity)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.INDETERMINATE
        )
        assert retained.permit is None
        assert (
            loaded.status
            is ExperimentalWorkflowChildRunIntentLoadStatus.INDETERMINATE
        )
        assert loaded.intent is None

    def test_foreign_schema_is_closed_incompatible(self) -> None:
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            _ForeignSchemaRevisionStore()
        )

        loaded = repository.load(_intent().identity)

        assert (
            loaded.status
            is ExperimentalWorkflowChildRunIntentLoadStatus.INCOMPATIBLE
        )
        assert loaded.intent is None

    def test_new_occurrence_retains_a_distinct_intent(
        self, tmp_path: Path
    ) -> None:
        service = ExperimentalWorkflowChildRunIntentService(
            ExperimentalAtomicRevisionChildRunIntentRepository(
                SQLiteAtomicRevisionStore(
                    tmp_path / "child-workflow-run-intent.sqlite"
                )
            )
        )

        first = service.retain(_intent())
        recurrence = service.retain(
            _intent(occurrence="task-occurrence-reenabled")
        )

        assert (
            first.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED
        )
        assert (
            recurrence.status
            is ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED
        )
        assert first.permit != recurrence.permit

    def test_corrupt_storage_fails_closed(self, tmp_path: Path) -> None:
        database = tmp_path / "child-workflow-run-intent.sqlite"
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            SQLiteAtomicRevisionStore(database)
        )
        intent = _intent()
        assert repository.retain(intent).permit is not None
        with (
            contextlib.closing(
                sqlite3.connect(database=database)
            ) as connection,
            connection,
        ):
            connection.execute(
                "UPDATE revisions SET payload = ?",
                (b"corrupt",),
            )

        loaded = repository.load(intent.identity)

        assert (
            loaded.status
            is ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT
        )
        assert loaded.intent is None

    def test_persistence_contains_no_owner_payload_or_provider_fields(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "child-workflow-run-intent.sqlite"
        repository = ExperimentalAtomicRevisionChildRunIntentRepository(
            SQLiteAtomicRevisionStore(database)
        )
        assert repository.retain(_intent()).permit is not None
        with contextlib.closing(
            sqlite3.connect(database=database)
        ) as connection:
            payload = connection.execute(
                "SELECT payload FROM revisions"
            ).fetchone()[0]

        assert type(payload) is bytes
        assert b"owner_result_identity" in payload
        assert b"owner_result_evidence" in payload
        assert b"provider" not in payload
        assert b"executable" not in payload
        assert b"credential" not in payload
        assert b"owner-payload-bytes" not in payload
