"""Verify child Workflow run creation and reconciliation coordination."""

from __future__ import annotations

import contextlib
import json
import sqlite3
from dataclasses import dataclass, replace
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
from projectkoios.workflow.execution import (
    ExperimentalWorkflowChildRunCoordinator,
)
from projectkoios.workflow.persistence import (
    ExperimentalAtomicRevisionChildRunCoordinationRepository,
    ExperimentalAtomicRevisionChildRunCreationRepository,
    ExperimentalAtomicRevisionChildRunIntentRepository,
    RevisionCommit,
    RevisionCommitResult,
    RevisionReadRequest,
    RevisionReadResult,
    SQLiteAtomicRevisionStore,
)
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.runtime import (
    ExperimentalWorkflowBackedTaskBinding,
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildExportDeclaration,
    ExperimentalWorkflowChildExportKind,
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationService,
    ExperimentalWorkflowChildRunIdentity,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentRepository,
    ExperimentalWorkflowChildRunIntentService,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskAttemptIdentity,
    ExperimentalWorkflowTaskDefinitionIdentity,
    ExperimentalWorkflowTaskInstanceIdentity,
    ExperimentalWorkflowTaskInvocationIdentity,
    ExperimentalWorkflowTaskOccurrenceIdentity,
)
from projectkoios.workflow.runtime.child_workflow_run_coordination import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec,
    ExperimentalWorkflowChildRunCoordinationEvidenceStatus,
    ExperimentalWorkflowChildRunCoordinationLoadStatus,
    ExperimentalWorkflowChildRunCoordinationRetentionStatus,
    ExperimentalWorkflowChildRunCoordinationSourceKind,
    ExperimentalWorkflowChildRunCoordinatorStatus,
    ExperimentalWorkflowChildRunCreationDispatch,
    ExperimentalWorkflowChildRunCreationDispatchJsonCodec,
    ExperimentalWorkflowChildRunCreator,
    ExperimentalWorkflowChildRunRegistryObserver,
    ExperimentalWorkflowChildRunRuntimeRelation,
)
from projectkoios.workflow.runtime.child_workflow_run_creation import (
    ExperimentalWorkflowChildRunCreationAttempt,
)


def _intent() -> ExperimentalWorkflowChildRunIntent:
    return ExperimentalWorkflowChildRunIntent(
        binding=ExperimentalWorkflowBackedTaskBinding(
            parent_workflow_definition_identity=WorkflowDefinitionIdentity(
                "parent-workflow"
            ),
            task_definition_identity=(
                ExperimentalWorkflowTaskDefinitionIdentity(
                    "workflow-backed-task"
                )
            ),
            task_instance_identity=ExperimentalWorkflowTaskInstanceIdentity(
                "workflow-backed-task-instance"
            ),
            child_workflow_definition_identity=(
                ExperimentalWorkflowChildDefinitionIdentity("child-role")
            ),
            child_execution_plan_identity=(
                ExperimentalWorkflowExecutionPlanIdentity("child-workflow-plan")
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
            ),
        ),
        parent_run_identity=WorkflowRunIdentity("parent-run"),
        parent_state_identity=WorkflowStateIdentity("parent-state"),
        parent_state_revision=2,
        task_invocation_identity=ExperimentalWorkflowTaskInvocationIdentity(
            "task-invocation"
        ),
        task_occurrence_identity=ExperimentalWorkflowTaskOccurrenceIdentity(
            "task-occurrence"
        ),
        child_subject_identity=WorkflowSubjectIdentity("child-subject"),
        owner_correlation_identities=(
            WorkflowExternalReferenceIdentity("owner-correlation"),
        ),
    )


def _relation(
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
) -> ExperimentalWorkflowChildRunRuntimeRelation:
    return ExperimentalWorkflowChildRunRuntimeRelation(
        creation_request_identity=dispatch.creation_request_identity,
        preallocated_child_run_identity=dispatch.expected_child_run_identity,
        actual_child_run_identity=WorkflowRunIdentity(
            "actual-child-workflow-run"
        ),
        child_definition_identity=dispatch.expected_child_definition_identity,
        actual_definition_identity=WorkflowDefinitionIdentity(
            "actual-child-definition"
        ),
        child_execution_plan_identity=(
            dispatch.expected_child_execution_plan_identity
        ),
        parent_run_identity=dispatch.parent_run_identity,
        child_subject_identity=dispatch.child_subject_identity,
    )


class _Creator(ExperimentalWorkflowChildRunCreator):
    def __init__(
        self,
        *,
        status: ExperimentalWorkflowChildRunCoordinationEvidenceStatus = (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED
        ),
        raises: bool = False,
    ) -> None:
        self.calls = 0
        self.status = status
        self.raises = raises

    @property
    def authority_identity(self) -> WorkflowExternalReferenceIdentity:
        return WorkflowExternalReferenceIdentity("workflow-child-creator:1")

    def _create(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        del intent
        self.calls += 1
        if self.raises:
            raise OSError("creation outcome unknown")
        relation = (
            _relation(dispatch)
            if self.status
            in {
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED,
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING,
            }
            else None
        )
        return ExperimentalWorkflowChildRunCoordinationEvidence(
            dispatch_identity=dispatch.identity,
            attempt_identity=attempt.identity,
            attempt_operation_identity=attempt.operation_identity,
            creation_request_identity=attempt.creation_request_identity,
            source_kind=ExperimentalWorkflowChildRunCoordinationSourceKind.CREATOR,
            authority_identity=self.authority_identity,
            status=self.status,
            relation=relation,
        )


class _Observer(ExperimentalWorkflowChildRunRegistryObserver):
    def __init__(
        self,
        *,
        status: ExperimentalWorkflowChildRunCoordinationEvidenceStatus = (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING
        ),
        raises: bool = False,
    ) -> None:
        self.calls = 0
        self.status = status
        self.raises = raises

    @property
    def authority_identity(self) -> WorkflowExternalReferenceIdentity:
        return WorkflowExternalReferenceIdentity("workflow-child-registry:1")

    def _observe(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        del intent
        self.calls += 1
        if self.raises:
            raise OSError("registry observation failed")
        relation = (
            _relation(dispatch)
            if self.status
            in {
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING,
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CONFLICT,
            }
            else None
        )
        return ExperimentalWorkflowChildRunCoordinationEvidence(
            dispatch_identity=dispatch.identity,
            attempt_identity=attempt.identity,
            attempt_operation_identity=attempt.operation_identity,
            creation_request_identity=attempt.creation_request_identity,
            source_kind=(
                ExperimentalWorkflowChildRunCoordinationSourceKind.REGISTRY_OBSERVER
            ),
            authority_identity=self.authority_identity,
            status=self.status,
            relation=relation,
        )


class _UnavailableStore(revisions.AtomicRevisionStore):
    """Signal storage loss before a child run can be dispatched."""

    def read(self, request: RevisionReadRequest) -> RevisionReadResult:
        del request
        raise OSError("storage unavailable")

    def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
        del commit
        raise OSError("storage unavailable")


@dataclass(frozen=True, slots=True)
class _Fixture:
    intent_repository: ExperimentalWorkflowChildRunIntentRepository
    intent: ExperimentalWorkflowChildRunIntent
    permit: ExperimentalWorkflowChildRunCreationPermit
    initial: ExperimentalWorkflowChildRunCreationAttempt
    creation_service: ExperimentalWorkflowChildRunCreationService
    coordination_repository: (
        ExperimentalAtomicRevisionChildRunCoordinationRepository
    )
    coordinator: ExperimentalWorkflowChildRunCoordinator
    creator: _Creator
    observer: _Observer


def _fixture(
    database: Path,
    *,
    creator: _Creator | None = None,
    observer: _Observer | None = None,
) -> _Fixture:
    store = SQLiteAtomicRevisionStore(database)
    intent_repository = ExperimentalAtomicRevisionChildRunIntentRepository(
        store
    )
    creation_repository = ExperimentalAtomicRevisionChildRunCreationRepository(
        store
    )
    coordination_repository = (
        ExperimentalAtomicRevisionChildRunCoordinationRepository(store)
    )
    intent = _intent()
    retained_intent = ExperimentalWorkflowChildRunIntentService(
        intent_repository
    ).retain(intent)
    assert retained_intent.permit is not None
    creation_service = ExperimentalWorkflowChildRunCreationService(
        intent_repository,
        creation_repository,
    )
    retained_initial = creation_service.prepare_initial_creation(
        retained_intent.permit,
        ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
        ExperimentalWorkflowChildRunIdentity("preallocated-child-workflow-run"),
    )
    assert retained_initial.attempt is not None
    selected_creator = _Creator() if creator is None else creator
    selected_observer = _Observer() if observer is None else observer
    coordinator = ExperimentalWorkflowChildRunCoordinator(
        intent_repository=intent_repository,
        creation_service=creation_service,
        repository=coordination_repository,
        creator=selected_creator,
        observer=selected_observer,
    )
    return _Fixture(
        intent_repository,
        intent,
        retained_intent.permit,
        retained_initial.attempt,
        creation_service,
        coordination_repository,
        coordinator,
        selected_creator,
        selected_observer,
    )


class TestExperimentalWorkflowChildRunCoordinator:
    """Keep creation invocation durable, singular, and exactly reconciled."""

    def test_creator_template_method_is_non_overridable(self) -> None:
        with pytest.raises(TypeError, match="non-overridable"):

            class _InvalidCreator(ExperimentalWorkflowChildRunCreator):
                @property
                def authority_identity(
                    self,
                ) -> WorkflowExternalReferenceIdentity:
                    return WorkflowExternalReferenceIdentity("invalid")

                def create(
                    self,
                    *,
                    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
                    attempt: ExperimentalWorkflowChildRunCreationAttempt,
                    intent: ExperimentalWorkflowChildRunIntent,
                ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
                    raise NotImplementedError

                def _create(
                    self,
                    *,
                    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
                    attempt: ExperimentalWorkflowChildRunCreationAttempt,
                    intent: ExperimentalWorkflowChildRunIntent,
                ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
                    raise NotImplementedError

    def test_creator_rejects_dispatch_for_another_authority(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        dispatch = ExperimentalWorkflowChildRunCreationDispatch(
            creation_request_identity=(
                fixture.initial.creation_request_identity
            ),
            initial_attempt_identity=fixture.initial.identity,
            initial_operation_identity=fixture.initial.operation_identity,
            intent_identity=fixture.intent.identity,
            permit_identity=fixture.permit.identity,
            creator_authority_identity=WorkflowExternalReferenceIdentity(
                "another-workflow-child-creator:1"
            ),
            parent_run_identity=fixture.intent.parent_run_identity,
            child_subject_identity=fixture.intent.child_subject_identity,
            expected_child_run_identity=(
                fixture.initial.expected_child_run_identity
            ),
            expected_child_definition_identity=(
                fixture.initial.expected_child_workflow_definition_identity
            ),
            expected_child_execution_plan_identity=(
                fixture.initial.expected_child_execution_plan_identity
            ),
        )

        with pytest.raises(
            ValueError, match="creator authority does not match dispatch"
        ):
            fixture.creator.create(
                dispatch=dispatch,
                attempt=fixture.initial,
                intent=fixture.intent,
            )

        assert fixture.creator.calls == 0

    def test_dispatch_invokes_creator_once_after_durable_claim(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")

        first = fixture.coordinator.dispatch(fixture.permit)
        repeated = fixture.coordinator.dispatch(fixture.permit)

        assert (
            first.status
            is ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_RECORDED
        )
        assert (
            repeated.status
            is ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_IDEMPOTENT
        )
        assert fixture.creator.calls == 1
        assert first.evidence is not None
        assert first.evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED
        )
        assert first.evidence.relation is not None
        assert (
            first.evidence.relation.preallocated_child_run_identity
            == fixture.initial.expected_child_run_identity
        )
        assert type(first.evidence.relation.actual_child_run_identity) is (
            WorkflowRunIdentity
        )

    def test_unretained_dispatch_never_invokes_creator(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        unavailable_repository = (
            ExperimentalAtomicRevisionChildRunCoordinationRepository(
                _UnavailableStore()
            )
        )
        coordinator = ExperimentalWorkflowChildRunCoordinator(
            intent_repository=fixture.intent_repository,
            creation_service=fixture.creation_service,
            repository=unavailable_repository,
            creator=fixture.creator,
            observer=fixture.observer,
        )

        result = coordinator.dispatch(fixture.permit)

        assert result.status is (
            ExperimentalWorkflowChildRunCoordinatorStatus.INDETERMINATE
        )
        assert fixture.creator.calls == 0

    def test_preclaimed_dispatch_never_causes_automatic_duplicate(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        dispatch = ExperimentalWorkflowChildRunCreationDispatch(
            creation_request_identity=(
                fixture.initial.creation_request_identity
            ),
            initial_attempt_identity=fixture.initial.identity,
            initial_operation_identity=fixture.initial.operation_identity,
            intent_identity=fixture.intent.identity,
            permit_identity=fixture.permit.identity,
            creator_authority_identity=fixture.creator.authority_identity,
            parent_run_identity=fixture.intent.parent_run_identity,
            child_subject_identity=fixture.intent.child_subject_identity,
            expected_child_run_identity=(
                fixture.initial.expected_child_run_identity
            ),
            expected_child_definition_identity=(
                fixture.initial.expected_child_workflow_definition_identity
            ),
            expected_child_execution_plan_identity=(
                fixture.initial.expected_child_execution_plan_identity
            ),
        )
        assert (
            fixture.coordination_repository.retain_dispatch(dispatch).dispatch
            == dispatch
        )

        result = fixture.coordinator.dispatch(fixture.permit)

        assert result.status is (
            ExperimentalWorkflowChildRunCoordinatorStatus.RECONCILIATION_REQUIRED
        )
        assert fixture.creator.calls == 0
        assert result.evidence is None

    def test_changed_dispatch_claim_conflicts_before_effect(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        dispatch = ExperimentalWorkflowChildRunCreationDispatch(
            creation_request_identity=(
                fixture.initial.creation_request_identity
            ),
            initial_attempt_identity=fixture.initial.identity,
            initial_operation_identity=fixture.initial.operation_identity,
            intent_identity=fixture.intent.identity,
            permit_identity=fixture.permit.identity,
            creator_authority_identity=fixture.creator.authority_identity,
            parent_run_identity=fixture.intent.parent_run_identity,
            child_subject_identity=fixture.intent.child_subject_identity,
            expected_child_run_identity=(
                fixture.initial.expected_child_run_identity
            ),
            expected_child_definition_identity=(
                fixture.initial.expected_child_workflow_definition_identity
            ),
            expected_child_execution_plan_identity=(
                fixture.initial.expected_child_execution_plan_identity
            ),
        )
        retained = fixture.coordination_repository.retain_dispatch(dispatch)
        changed = fixture.coordination_repository.retain_dispatch(
            replace(
                dispatch,
                creator_authority_identity=WorkflowExternalReferenceIdentity(
                    "another-creator:1"
                ),
            )
        )

        assert retained.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED
        )
        assert changed.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.CONFLICT
        )
        assert changed.dispatch is None
        assert fixture.creator.calls == 0

    def test_creator_exception_is_durable_indeterminate_evidence(
        self, tmp_path: Path
    ) -> None:
        creator = _Creator(raises=True)
        fixture = _fixture(
            tmp_path / "coordination.sqlite",
            creator=creator,
        )

        first = fixture.coordinator.dispatch(fixture.permit)
        repeated = fixture.coordinator.dispatch(fixture.permit)

        assert first.evidence is not None
        assert first.evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.INDETERMINATE
        )
        assert repeated.evidence == first.evidence
        assert creator.calls == 1

    def test_reconciliation_uses_observer_and_original_target(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        assert fixture.coordinator.dispatch(fixture.permit).evidence is not None

        first = fixture.coordinator.reconcile(
            fixture.permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )
        repeated = fixture.coordinator.reconcile(
            fixture.permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )

        assert first.evidence is not None
        assert first.evidence.source_kind is (
            ExperimentalWorkflowChildRunCoordinationSourceKind.REGISTRY_OBSERVER
        )
        assert first.evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING
        )
        assert repeated.status is (
            ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_IDEMPOTENT
        )
        assert fixture.observer.calls == 1
        assert fixture.creator.calls == 1
        assert first.evidence.relation is not None
        assert (
            first.evidence.relation.preallocated_child_run_identity
            == fixture.initial.expected_child_run_identity
        )

    def test_reconciliation_resumes_after_preparation_crash_window(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        assert fixture.coordinator.dispatch(fixture.permit).evidence is not None
        task_attempt_identity = ExperimentalWorkflowTaskAttemptIdentity(
            "attempt-2"
        )
        prepared = fixture.creation_service.prepare_reconciliation(
            fixture.permit,
            task_attempt_identity,
        )
        assert prepared.attempt is not None

        resumed = fixture.coordinator.reconcile(
            fixture.permit,
            task_attempt_identity,
        )

        assert resumed.evidence is not None
        assert resumed.evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING
        )
        assert fixture.observer.calls == 1
        assert fixture.creator.calls == 1

    def test_observer_exception_is_durable_error_evidence(
        self, tmp_path: Path
    ) -> None:
        observer = _Observer(raises=True)
        fixture = _fixture(
            tmp_path / "coordination.sqlite",
            observer=observer,
        )
        assert fixture.coordinator.dispatch(fixture.permit).evidence is not None

        first = fixture.coordinator.reconcile(
            fixture.permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )
        repeated = fixture.coordinator.reconcile(
            fixture.permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )

        assert first.evidence is not None
        assert first.evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.ERROR
        )
        assert repeated.evidence == first.evidence
        assert observer.calls == 1

    def test_reconciliation_without_dispatch_does_not_invoke_observer(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")

        result = fixture.coordinator.reconcile(
            fixture.permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )

        assert (
            result.status
            is ExperimentalWorkflowChildRunCoordinatorStatus.ABSENT
        )
        assert fixture.observer.calls == 0
        assert fixture.creator.calls == 0

    def test_dispatch_and_evidence_codecs_are_closed_and_canonical(
        self, tmp_path: Path
    ) -> None:
        fixture = _fixture(tmp_path / "coordination.sqlite")
        result = fixture.coordinator.dispatch(fixture.permit)
        assert result.dispatch is not None
        assert result.evidence is not None
        dispatch_codec = ExperimentalWorkflowChildRunCreationDispatchJsonCodec()
        evidence_codec = (
            ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec()
        )
        dispatch_payload = dispatch_codec.encode(result.dispatch)
        evidence_payload = evidence_codec.encode(result.evidence)

        assert dispatch_codec.decode(dispatch_payload) == result.dispatch
        assert evidence_codec.decode(evidence_payload) == result.evidence
        assert len(dispatch_payload) == 928
        assert sha256(dispatch_payload).digest() == bytes.fromhex(
            "ce7e4a90a6519614c640a561e7e0278fe0ea7af4b85a84b5204d82388d0cdc19"
        )
        assert len(evidence_payload) == 1_159
        assert sha256(evidence_payload).digest() == bytes.fromhex(
            "4144b1ae10e2cbab92369917d8a88cd603a4bb274048c4937bcf24cda7560251"
        )
        with pytest.raises(ValueError, match="not canonical"):
            dispatch_codec.decode(dispatch_payload.replace(b'":', b'": ', 1))
        document = json.loads(evidence_payload)
        document["unknown"] = True
        with pytest.raises(ValueError, match="unknown or missing"):
            evidence_codec.decode(
                json.dumps(
                    document,
                    separators=(",", ":"),
                    sort_keys=True,
                ).encode()
            )

    def test_corrupt_dispatch_revision_fails_closed(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "coordination.sqlite"
        fixture = _fixture(database)
        result = fixture.coordinator.dispatch(fixture.permit)
        assert result.dispatch is not None
        with (
            contextlib.closing(
                sqlite3.connect(database=database)
            ) as connection,
            connection,
        ):
            connection.execute(
                "UPDATE revisions SET payload = ? WHERE schema_identity = ?",
                (
                    b"{}",
                    "projectkoios.workflow."
                    "experimental-child-workflow-run-creation-dispatch:1",
                ),
            )

        loaded = fixture.coordination_repository.load_dispatch(
            fixture.initial.creation_request_identity
        )

        assert loaded.status is (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT
        )
        assert loaded.dispatch is None

    def test_actual_child_relation_cannot_reuse_parent_run(
        self, tmp_path: Path
    ) -> None:
        dispatch = _fixture(tmp_path / "coordination.sqlite")
        with pytest.raises(ValueError, match="differ from parent"):
            ExperimentalWorkflowChildRunRuntimeRelation(
                creation_request_identity=(
                    dispatch.initial.creation_request_identity
                ),
                preallocated_child_run_identity=(
                    dispatch.initial.expected_child_run_identity
                ),
                actual_child_run_identity=dispatch.intent.parent_run_identity,
                child_definition_identity=(
                    dispatch.initial.expected_child_workflow_definition_identity
                ),
                actual_definition_identity=WorkflowDefinitionIdentity(
                    "actual-child-definition"
                ),
                child_execution_plan_identity=(
                    dispatch.initial.expected_child_execution_plan_identity
                ),
                parent_run_identity=dispatch.intent.parent_run_identity,
                child_subject_identity=dispatch.intent.child_subject_identity,
            )

    def test_compact_coordination_state_contains_no_owner_payload(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "coordination.sqlite"
        fixture = _fixture(database)
        assert fixture.coordinator.dispatch(fixture.permit).evidence is not None
        with contextlib.closing(
            sqlite3.connect(database=database)
        ) as connection:
            payloads: bytes = b"\n".join(
                row[0]
                for row in connection.execute(
                    "SELECT payload FROM revisions"
                ).fetchall()
            )

        assert b"owner-payload-bytes" not in payloads
        assert b"diagnostics" not in payloads
        assert b"credential" not in payloads
        assert b"executable" not in payloads
        assert b"calculator_authority" not in payloads
        assert b"scientific_acceptance" not in payloads
