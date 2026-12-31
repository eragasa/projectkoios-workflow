"""Verify child Workflow run creation attempt and reconciliation evidence."""

from __future__ import annotations

import contextlib
import json
import sqlite3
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
    ExperimentalAtomicRevisionChildRunCreationRepository,
    ExperimentalAtomicRevisionChildRunIntentRepository,
    SQLiteAtomicRevisionStore,
)
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.runtime import (
    ExperimentalWorkflowBackedTaskBinding,
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildExportDeclaration,
    ExperimentalWorkflowChildExportKind,
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationAttemptJsonCodec,
    ExperimentalWorkflowChildRunCreationAttemptKind,
    ExperimentalWorkflowChildRunCreationLoadStatus,
    ExperimentalWorkflowChildRunCreationObservation,
    ExperimentalWorkflowChildRunCreationObservationJsonCodec,
    ExperimentalWorkflowChildRunCreationObservationStatus,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    ExperimentalWorkflowChildRunCreationRepository,
    ExperimentalWorkflowChildRunCreationRequestIdentity,
    ExperimentalWorkflowChildRunCreationRetentionStatus,
    ExperimentalWorkflowChildRunCreationService,
    ExperimentalWorkflowChildRunIdempotencyIdentity,
    ExperimentalWorkflowChildRunIdentity,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentService,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskAttemptIdentity,
    ExperimentalWorkflowTaskDefinitionIdentity,
    ExperimentalWorkflowTaskInstanceIdentity,
    ExperimentalWorkflowTaskInvocationIdentity,
    ExperimentalWorkflowTaskOccurrenceIdentity,
)


def _intent(
    occurrence: str = "task-occurrence-1",
) -> ExperimentalWorkflowChildRunIntent:
    binding = ExperimentalWorkflowBackedTaskBinding(
        parent_workflow_definition_identity=WorkflowDefinitionIdentity(
            "parent-workflow"
        ),
        task_definition_identity=ExperimentalWorkflowTaskDefinitionIdentity(
            "workflow-backed-task"
        ),
        task_instance_identity=ExperimentalWorkflowTaskInstanceIdentity(
            "workflow-backed-task-instance"
        ),
        child_workflow_definition_identity=(
            ExperimentalWorkflowChildDefinitionIdentity("child-workflow")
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
    return ExperimentalWorkflowChildRunIntent(
        binding=binding,
        parent_run_identity=WorkflowRunIdentity("parent-run"),
        parent_state_identity=WorkflowStateIdentity("parent-state"),
        parent_state_revision=4,
        task_invocation_identity=ExperimentalWorkflowTaskInvocationIdentity(
            f"invocation-{occurrence}"
        ),
        task_occurrence_identity=ExperimentalWorkflowTaskOccurrenceIdentity(
            occurrence
        ),
        child_subject_identity=WorkflowSubjectIdentity("child-subject"),
        owner_correlation_identities=(
            WorkflowExternalReferenceIdentity("owner-correlation"),
        ),
    )


def _retained_services(
    database: Path,
    intent: ExperimentalWorkflowChildRunIntent | None = None,
) -> tuple[
    ExperimentalWorkflowChildRunIntentService,
    ExperimentalWorkflowChildRunCreationService,
    ExperimentalWorkflowChildRunCreationPermit,
]:
    selected_intent = _intent() if intent is None else intent
    store = SQLiteAtomicRevisionStore(database)
    intent_repository = ExperimentalAtomicRevisionChildRunIntentRepository(
        store
    )
    creation_repository = ExperimentalAtomicRevisionChildRunCreationRepository(
        store
    )
    intent_service = ExperimentalWorkflowChildRunIntentService(
        intent_repository
    )
    retained = intent_service.retain(selected_intent)
    assert retained.permit is not None
    return (
        intent_service,
        ExperimentalWorkflowChildRunCreationService(
            intent_repository,
            creation_repository,
        ),
        retained.permit,
    )


def _exact_observation(
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
) -> ExperimentalWorkflowChildRunCreationObservation:
    return ExperimentalWorkflowChildRunCreationObservation(
        attempt_identity=attempt.identity,
        attempt_operation_identity=attempt.operation_identity,
        status=(
            ExperimentalWorkflowChildRunCreationObservationStatus.EXACT_CHILD_RUN_FOUND
        ),
        observed_child_run_identity=attempt.expected_child_run_identity,
        observed_child_workflow_definition_identity=(
            attempt.expected_child_workflow_definition_identity
        ),
        observed_child_execution_plan_identity=(
            attempt.expected_child_execution_plan_identity
        ),
    )


class _StructuralCreationRepository:
    def retain_attempt(self, attempt: object) -> object:
        return attempt

    def load_attempt(self, identity: object) -> object:
        return identity

    def retain_observation(self, observation: object) -> object:
        return observation

    def load_observation(self, identity: object) -> object:
        return identity


class _RaisingRevisionStore(revisions.AtomicRevisionStore):
    """Raise on both operations to exercise creation uncertainty handling."""

    def commit(
        self, commit: revisions.RevisionCommit
    ) -> revisions.RevisionCommitResult:
        """Simulate losing the outcome of the creation append."""
        del commit
        raise OSError("creation commit outcome unknown")

    def read(
        self, request: revisions.RevisionReadRequest
    ) -> revisions.RevisionReadResult:
        """Simulate an unavailable creation read."""
        del request
        raise OSError("creation read failed")


class TestExperimentalWorkflowChildRunCreation:
    """Keep creation preparation exact, durable, and effect-free."""

    def test_creation_repository_is_nominal(self) -> None:
        assert not isinstance(
            _StructuralCreationRepository(),
            ExperimentalWorkflowChildRunCreationRepository,
        )

    def test_permit_is_revalidated_against_durable_intent(
        self, tmp_path: Path
    ) -> None:
        intent_service, creation_service, permit = _retained_services(
            tmp_path / "creation.sqlite"
        )
        forged_revision = ExperimentalWorkflowChildRunCreationPermit(
            intent_identity=permit.intent_identity,
            idempotency_identity=permit.idempotency_identity,
            retained_revision_identity="forged-revision",
        )
        forged_idempotency = ExperimentalWorkflowChildRunCreationPermit(
            intent_identity=permit.intent_identity,
            idempotency_identity=(
                ExperimentalWorkflowChildRunIdempotencyIdentity("0" * 64)
            ),
            retained_revision_identity=permit.retained_revision_identity,
        )

        valid = intent_service.validate_permit(permit)
        rejected_revision = intent_service.validate_permit(forged_revision)
        rejected_idempotency = intent_service.validate_permit(
            forged_idempotency
        )
        rejected_load = creation_service.load_initial_creation(forged_revision)

        assert (
            valid.status
            is ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        )
        assert valid.intent == _intent()
        assert rejected_revision.status is (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.REJECTED
        )
        assert rejected_revision.intent is None
        assert rejected_idempotency.status is (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.REJECTED
        )
        assert rejected_idempotency.intent is None
        assert (
            rejected_load.status
            is ExperimentalWorkflowChildRunCreationLoadStatus.REJECTED
        )
        assert rejected_load.attempt is None

    def test_initial_creation_is_durable_and_occurrence_stable(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "creation.sqlite"
        _, service, permit = _retained_services(database)
        task_attempt = ExperimentalWorkflowTaskAttemptIdentity("attempt-1")
        child_run = ExperimentalWorkflowChildRunIdentity(
            "child-workflow-run-allocated-before-effect"
        )
        with pytest.raises(
            TypeError, match="ExperimentalWorkflowChildRunIdentity"
        ):
            service.prepare_initial_creation(
                permit,
                task_attempt,
                WorkflowRunIdentity(
                    "parent-domain-is-not-a-child-workflow-run"
                ),  # type: ignore[arg-type]
            )

        retained = service.prepare_initial_creation(
            permit, task_attempt, child_run
        )
        repeated = service.prepare_initial_creation(
            permit, task_attempt, child_run
        )
        changed_retry = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
            child_run,
        )
        changed_child = service.prepare_initial_creation(
            permit,
            task_attempt,
            ExperimentalWorkflowChildRunIdentity(
                "automatic-duplicate-forbidden"
            ),
        )
        _, restarted_service, restarted_permit = _retained_services(database)
        recovered = restarted_service.load_initial_creation(restarted_permit)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED
        )
        assert (
            repeated.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT
        )
        assert retained.attempt == repeated.attempt
        assert retained.attempt is not None
        assert (
            retained.attempt.kind
            is ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION
        )
        assert retained.attempt.expected_child_run_identity == child_run
        assert repeated.attempt is not None
        assert (
            retained.attempt.creation_request_identity
            == repeated.attempt.creation_request_identity
        )
        assert (
            recovered.status
            is ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        )
        assert recovered.attempt == retained.attempt
        assert (
            changed_retry.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
        )
        assert changed_retry.attempt is None
        assert (
            changed_child.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
        )
        assert changed_child.attempt is None

    def test_recurrence_gets_a_distinct_creation_operation(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "creation.sqlite"
        _, first_service, first_permit = _retained_services(
            database, _intent("occurrence-1")
        )
        first = first_service.prepare_initial_creation(
            first_permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        _, recurrence_service, recurrence_permit = _retained_services(
            database, _intent("occurrence-2")
        )
        recurrence = recurrence_service.prepare_initial_creation(
            recurrence_permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-2"),
        )

        assert first.attempt is not None
        assert recurrence.attempt is not None
        assert (
            first.attempt.operation_identity
            != recurrence.attempt.operation_identity
        )

    def test_reconciliation_requires_and_reuses_initial_target(
        self, tmp_path: Path
    ) -> None:
        _, service, permit = _retained_services(tmp_path / "creation.sqlite")
        absent = service.prepare_reconciliation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )
        initial = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        reconciled = service.prepare_reconciliation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )
        repeated = service.prepare_reconciliation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )

        assert (
            absent.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.ABSENT
        )
        assert initial.attempt is not None
        assert reconciled.attempt is not None
        assert (
            reconciled.attempt.kind
            is ExperimentalWorkflowChildRunCreationAttemptKind.RECONCILIATION
        )
        assert (
            reconciled.attempt.expected_child_run_identity
            == initial.attempt.expected_child_run_identity
        )
        assert (
            reconciled.attempt.intent_idempotency_identity
            == initial.attempt.intent_idempotency_identity
        )
        assert (
            reconciled.attempt.creation_request_identity
            == initial.attempt.creation_request_identity
        )
        assert (
            repeated.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT
        )

    def test_attempt_and_observation_codecs_are_closed_and_canonical(
        self, tmp_path: Path
    ) -> None:
        _, service, permit = _retained_services(tmp_path / "creation.sqlite")
        retained = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        assert retained.attempt is not None
        observation = _exact_observation(retained.attempt)
        attempt_codec = ExperimentalWorkflowChildRunCreationAttemptJsonCodec()
        observation_codec = (
            ExperimentalWorkflowChildRunCreationObservationJsonCodec()
        )
        attempt_payload = attempt_codec.encode(retained.attempt)
        observation_payload = observation_codec.encode(observation)

        assert attempt_codec.decode(attempt_payload) == retained.attempt
        assert observation_codec.decode(observation_payload) == observation
        assert len(attempt_payload) == 854
        assert sha256(attempt_payload).digest() == bytes.fromhex(
            "481ce006ff8c39ff45e3d88e15f90c0aa66979f19cf2c0dcae7369d21f45a521"
        )
        assert len(observation_payload) == 570
        assert sha256(observation_payload).digest() == bytes.fromhex(
            "657829b7eb2f5fc0bf1598afd48c5028d0e4f70a9d3c9ab9a5b1e5a8ab79b032"
        )
        with pytest.raises(ValueError, match="not canonical"):
            attempt_codec.decode(attempt_payload.replace(b'":', b'": ', 1))
        document = json.loads(observation_payload)
        document["unknown"] = True
        with pytest.raises(ValueError, match="unknown or missing"):
            observation_codec.decode(
                json.dumps(
                    document,
                    separators=(",", ":"),
                    sort_keys=True,
                ).encode()
            )
        with pytest.raises(ValueError, match="duplicate JSON object member"):
            attempt_codec.decode(b'{"schema":"a","schema":"b"}')

    def test_exact_observation_is_durable_but_not_a_terminal_outcome(
        self, tmp_path: Path
    ) -> None:
        _, service, permit = _retained_services(tmp_path / "creation.sqlite")
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        assert prepared.attempt is not None
        observation = _exact_observation(prepared.attempt)

        retained = service.record_observation(observation)
        repeated = service.record_observation(observation)
        loaded = service.load_observation(prepared.attempt.identity)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED
        )
        assert (
            repeated.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT
        )
        assert (
            loaded.status
            is ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        )
        assert loaded.observation == observation
        assert not hasattr(observation, "terminal_outcome")
        assert not hasattr(observation, "scientific_acceptance")
        assert not hasattr(observation, "provider_status")

    def test_false_exact_and_false_conflict_are_not_admitted(
        self, tmp_path: Path
    ) -> None:
        _, service, permit = _retained_services(tmp_path / "creation.sqlite")
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-expected"),
        )
        assert prepared.attempt is not None
        attempt = prepared.attempt
        false_exact = ExperimentalWorkflowChildRunCreationObservation(
            attempt_identity=attempt.identity,
            attempt_operation_identity=attempt.operation_identity,
            status=(
                ExperimentalWorkflowChildRunCreationObservationStatus.EXACT_CHILD_RUN_FOUND
            ),
            observed_child_run_identity=(
                ExperimentalWorkflowChildRunIdentity("wrong-child")
            ),
            observed_child_workflow_definition_identity=(
                attempt.expected_child_workflow_definition_identity
            ),
            observed_child_execution_plan_identity=(
                attempt.expected_child_execution_plan_identity
            ),
        )
        false_conflict = ExperimentalWorkflowChildRunCreationObservation(
            attempt_identity=attempt.identity,
            attempt_operation_identity=attempt.operation_identity,
            status=ExperimentalWorkflowChildRunCreationObservationStatus.CONFLICT,
            observed_child_run_identity=attempt.expected_child_run_identity,
            observed_child_workflow_definition_identity=(
                attempt.expected_child_workflow_definition_identity
            ),
            observed_child_execution_plan_identity=(
                attempt.expected_child_execution_plan_identity
            ),
        )

        exact_result = service.record_observation(false_exact)
        conflict_result = service.record_observation(false_conflict)

        assert (
            exact_result.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
        )
        assert (
            conflict_result.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.REJECTED
        )

    def test_indeterminate_observation_cannot_be_overwritten_and_reconciles(
        self, tmp_path: Path
    ) -> None:
        _, service, permit = _retained_services(tmp_path / "creation.sqlite")
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-expected"),
        )
        assert prepared.attempt is not None
        uncertain = ExperimentalWorkflowChildRunCreationObservation(
            attempt_identity=prepared.attempt.identity,
            attempt_operation_identity=prepared.attempt.operation_identity,
            status=(
                ExperimentalWorkflowChildRunCreationObservationStatus.INDETERMINATE
            ),
        )
        assert service.record_observation(uncertain).observation == uncertain
        conflicting_rewrite = service.record_observation(
            ExperimentalWorkflowChildRunCreationObservation(
                attempt_identity=prepared.attempt.identity,
                attempt_operation_identity=prepared.attempt.operation_identity,
                status=ExperimentalWorkflowChildRunCreationObservationStatus.ABSENT,
            )
        )
        reconciliation = service.prepare_reconciliation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-2"),
        )

        assert (
            conflicting_rewrite.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
        )
        assert reconciliation.attempt is not None
        assert (
            reconciliation.attempt.expected_child_run_identity
            == prepared.attempt.expected_child_run_identity
        )

    def test_store_exceptions_fail_closed(self, tmp_path: Path) -> None:
        _, service, permit = _retained_services(tmp_path / "source.sqlite")
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        assert prepared.attempt is not None
        repository = ExperimentalAtomicRevisionChildRunCreationRepository(
            store=_RaisingRevisionStore()
        )

        retained = repository.retain_attempt(prepared.attempt)
        loaded = repository.load_attempt(prepared.attempt.operation_identity)

        assert (
            retained.status
            is ExperimentalWorkflowChildRunCreationRetentionStatus.INDETERMINATE
        )
        assert retained.attempt is None
        assert (
            loaded.status
            is ExperimentalWorkflowChildRunCreationLoadStatus.ERROR
        )
        assert loaded.attempt is None

    def test_corruption_fails_closed(self, tmp_path: Path) -> None:
        database = tmp_path / "creation.sqlite"
        _, service, permit = _retained_services(database)
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        assert prepared.attempt is not None
        with (
            contextlib.closing(
                sqlite3.connect(database=database)
            ) as connection,
            connection,
        ):
            connection.execute(
                "UPDATE revisions SET payload = ? WHERE schema_identity = ?",
                (
                    b"corrupt",
                    "projectkoios.workflow.experimental-child-workflow-run-creation-attempt:1",
                ),
            )

        loaded = service.load_attempt(prepared.attempt.operation_identity)

        assert (
            loaded.status
            is ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT
        )
        assert loaded.attempt is None

    def test_compact_creation_state_contains_no_owner_payload_or_authority(
        self, tmp_path: Path
    ) -> None:
        database = tmp_path / "creation.sqlite"
        _, service, permit = _retained_services(database)
        prepared = service.prepare_initial_creation(
            permit,
            ExperimentalWorkflowTaskAttemptIdentity("attempt-1"),
            ExperimentalWorkflowChildRunIdentity("child-workflow-run-1"),
        )
        assert prepared.attempt is not None
        assert (
            service.record_observation(
                _exact_observation(prepared.attempt)
            ).observation
            is not None
        )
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

    def test_creation_identity_domains_remain_distinct(self) -> None:
        value = "0" * 64
        identities = (
            WorkflowRunIdentity(value),
            ExperimentalWorkflowChildRunIdentity(value),
            ExperimentalWorkflowChildRunCreationAttemptIdentity(value),
            ExperimentalWorkflowChildRunCreationOperationIdentity(value),
            ExperimentalWorkflowChildRunCreationRequestIdentity(value),
        )

        assert len({type(identity) for identity in identities}) == len(
            identities
        )
        assert all(
            left != right
            for left, right in zip(identities, identities[1:], strict=False)
        )
