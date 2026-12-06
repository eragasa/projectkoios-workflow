"""Coordinate durable child Workflow run creation and reconciliation."""

from __future__ import annotations

from typing import final

from projectkoios.workflow.core.identities import (
    WorkflowExternalReferenceIdentity,
)
from projectkoios.workflow.runtime.child_workflow_run_coordination import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCoordinationEvidenceStatus,
    ExperimentalWorkflowChildRunCoordinationLoadStatus,
    ExperimentalWorkflowChildRunCoordinationRepository,
    ExperimentalWorkflowChildRunCoordinationRetentionStatus,
    ExperimentalWorkflowChildRunCoordinationSourceKind,
    ExperimentalWorkflowChildRunCoordinatorResult,
    ExperimentalWorkflowChildRunCoordinatorStatus,
    ExperimentalWorkflowChildRunCreationDispatch,
    ExperimentalWorkflowChildRunCreator,
    ExperimentalWorkflowChildRunRegistryObserver,
)
from projectkoios.workflow.runtime.child_workflow_run_creation import (
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationLoadStatus,
    ExperimentalWorkflowChildRunCreationRetentionStatus,
    ExperimentalWorkflowChildRunCreationService,
)
from projectkoios.workflow.runtime.child_workflow_run_intent import (
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentRepository,
    ExperimentalWorkflowTaskAttemptIdentity,
)


@final
class ExperimentalWorkflowChildRunCoordinator:
    """Invoke creation once after a durable claim; reconcile without repeats."""

    __slots__ = (
        "_creation_service",
        "_creator",
        "_intent_repository",
        "_observer",
        "_repository",
    )

    def __init__(
        self,
        *,
        intent_repository: ExperimentalWorkflowChildRunIntentRepository,
        creation_service: ExperimentalWorkflowChildRunCreationService,
        repository: ExperimentalWorkflowChildRunCoordinationRepository,
        creator: ExperimentalWorkflowChildRunCreator,
        observer: ExperimentalWorkflowChildRunRegistryObserver,
    ) -> None:
        if not isinstance(
            intent_repository, ExperimentalWorkflowChildRunIntentRepository
        ):
            raise TypeError(
                "intent_repository must implement "
                "ExperimentalWorkflowChildRunIntentRepository"
            )
        if (
            type(creation_service)
            is not ExperimentalWorkflowChildRunCreationService
        ):
            raise TypeError(
                "creation_service must be "
                "ExperimentalWorkflowChildRunCreationService"
            )
        if not isinstance(
            repository, ExperimentalWorkflowChildRunCoordinationRepository
        ):
            raise TypeError(
                "repository must implement "
                "ExperimentalWorkflowChildRunCoordinationRepository"
            )
        if not isinstance(creator, ExperimentalWorkflowChildRunCreator):
            raise TypeError(
                "creator must implement ExperimentalWorkflowChildRunCreator"
            )
        if not isinstance(
            observer, ExperimentalWorkflowChildRunRegistryObserver
        ):
            raise TypeError(
                "observer must implement "
                "ExperimentalWorkflowChildRunRegistryObserver"
            )
        self._intent_repository = intent_repository
        self._creation_service = creation_service
        self._repository = repository
        self._creator = creator
        self._observer = observer

    def dispatch(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> ExperimentalWorkflowChildRunCoordinatorResult:
        """Invoke the creator only for a newly retained dispatch claim."""
        if type(permit) is not ExperimentalWorkflowChildRunCreationPermit:
            raise TypeError(
                "permit must be ExperimentalWorkflowChildRunCreationPermit"
            )
        loaded = self._load_intent_and_initial(permit)
        if isinstance(loaded, ExperimentalWorkflowChildRunCoordinatorResult):
            return loaded
        intent, attempt = loaded
        try:
            authority = self._creator.authority_identity
            if type(authority) is not WorkflowExternalReferenceIdentity:
                raise TypeError(
                    "creator authority_identity must be "
                    "WorkflowExternalReferenceIdentity"
                )
        except Exception:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.ERROR,
                "creator_authority_failed",
            )
        dispatch = _dispatch(intent, permit, attempt, authority)
        retained = self._repository.retain_dispatch(dispatch)
        if retained.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED
        ):
            evidence = self._invoke_creator(
                dispatch, attempt, intent, authority
            )
            return self._retain_evidence(dispatch, evidence)
        if retained.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT
        ):
            return self._existing_or_reconcile(dispatch, attempt)
        return _retention_failure(retained.status, retained.diagnostics)

    def reconcile(
        self,
        permit: ExperimentalWorkflowChildRunCreationPermit,
        task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunCoordinatorResult:
        """Observe the original target and never invoke the creator."""
        if type(permit) is not ExperimentalWorkflowChildRunCreationPermit:
            raise TypeError(
                "permit must be ExperimentalWorkflowChildRunCreationPermit"
            )
        if (
            type(task_attempt_identity)
            is not ExperimentalWorkflowTaskAttemptIdentity
        ):
            raise TypeError(
                "task_attempt_identity must be "
                "ExperimentalWorkflowTaskAttemptIdentity"
            )
        validation = self._intent_repository.validate_permit(permit)
        if validation.status is not (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        ):
            return _permit_failure(validation.status, validation.diagnostics)
        intent = validation.intent
        if intent is None:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "valid_permit_missing_intent",
            )
        prepared = self._creation_service.prepare_reconciliation(
            permit,
            task_attempt_identity,
        )
        if prepared.status not in {
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT,
        }:
            return _creation_retention_failure(
                prepared.status, prepared.diagnostics
            )
        attempt = prepared.attempt
        if attempt is None:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "retained_reconciliation_missing_attempt",
            )
        loaded_initial = self._creation_service.load_initial_creation(permit)
        if (
            loaded_initial.status
            is not ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        ):
            return _creation_load_failure(
                loaded_initial.status,
                loaded_initial.diagnostics,
            )
        initial = loaded_initial.attempt
        if initial is None:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "found_initial_missing_attempt",
            )
        loaded_dispatch = self._repository.load_dispatch(
            attempt.creation_request_identity
        )
        if loaded_dispatch.status is not (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.FOUND
        ):
            return _load_failure(
                loaded_dispatch.status,
                loaded_dispatch.diagnostics,
            )
        dispatch = loaded_dispatch.dispatch
        if dispatch is None or not _dispatch_matches(
            dispatch,
            intent,
            permit,
            initial,
            attempt,
        ):
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "dispatch_reconciliation_mismatch",
            )
        if prepared.status is (
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT
        ):
            existing = self._existing_or_reconcile(dispatch, attempt)
            if existing.status is not (
                ExperimentalWorkflowChildRunCoordinatorStatus.RECONCILIATION_REQUIRED
            ):
                return existing
        try:
            authority = self._observer.authority_identity
            if type(authority) is not WorkflowExternalReferenceIdentity:
                raise TypeError(
                    "observer authority_identity must be "
                    "WorkflowExternalReferenceIdentity"
                )
        except Exception:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.ERROR,
                "observer_authority_failed",
            )
        try:
            evidence = self._observer.observe(
                dispatch=dispatch,
                attempt=attempt,
                intent=intent,
            )
        except Exception:
            evidence = _uncertain_evidence(
                dispatch,
                attempt,
                authority,
                ExperimentalWorkflowChildRunCoordinationSourceKind.REGISTRY_OBSERVER,
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.ERROR,
            )
        return self._retain_evidence(dispatch, evidence)

    def _load_intent_and_initial(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> (
        tuple[
            ExperimentalWorkflowChildRunIntent,
            ExperimentalWorkflowChildRunCreationAttempt,
        ]
        | ExperimentalWorkflowChildRunCoordinatorResult
    ):
        validation = self._intent_repository.validate_permit(permit)
        if validation.status is not (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        ):
            return _permit_failure(validation.status, validation.diagnostics)
        intent = validation.intent
        if intent is None:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "valid_permit_missing_intent",
            )
        loaded = self._creation_service.load_initial_creation(permit)
        if (
            loaded.status
            is not ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        ):
            return _creation_load_failure(loaded.status, loaded.diagnostics)
        attempt = loaded.attempt
        if attempt is None:
            return _failure(
                ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                "found_initial_missing_attempt",
            )
        return intent, attempt

    def _invoke_creator(
        self,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
        authority: WorkflowExternalReferenceIdentity,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        try:
            return self._creator.create(
                dispatch=dispatch,
                attempt=attempt,
                intent=intent,
            )
        except Exception:
            return _uncertain_evidence(
                dispatch,
                attempt,
                authority,
                ExperimentalWorkflowChildRunCoordinationSourceKind.CREATOR,
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.INDETERMINATE,
            )

    def _retain_evidence(
        self,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        evidence: ExperimentalWorkflowChildRunCoordinationEvidence,
    ) -> ExperimentalWorkflowChildRunCoordinatorResult:
        retained = self._repository.retain_evidence(evidence)
        if retained.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED
        ):
            return ExperimentalWorkflowChildRunCoordinatorResult(
                status=(
                    ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_RECORDED
                ),
                diagnostics=(),
                dispatch=dispatch,
                evidence=evidence,
            )
        if retained.status is (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT
        ):
            return ExperimentalWorkflowChildRunCoordinatorResult(
                status=(
                    ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_IDEMPOTENT
                ),
                diagnostics=(),
                dispatch=dispatch,
                evidence=evidence,
            )
        return _retention_failure(retained.status, retained.diagnostics)

    def _existing_or_reconcile(
        self,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
    ) -> ExperimentalWorkflowChildRunCoordinatorResult:
        loaded = self._repository.load_evidence(attempt.identity)
        if (
            loaded.status
            is ExperimentalWorkflowChildRunCoordinationLoadStatus.FOUND
        ):
            evidence = loaded.evidence
            if evidence is None:
                return _failure(
                    ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                    "found_evidence_missing_record",
                )
            if not _evidence_matches(evidence, dispatch, attempt):
                return _failure(
                    ExperimentalWorkflowChildRunCoordinatorStatus.CORRUPT,
                    "evidence_dispatch_mismatch",
                )
            return ExperimentalWorkflowChildRunCoordinatorResult(
                status=(
                    ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_IDEMPOTENT
                ),
                diagnostics=(),
                dispatch=dispatch,
                evidence=evidence,
            )
        if (
            loaded.status
            is ExperimentalWorkflowChildRunCoordinationLoadStatus.ABSENT
        ):
            return ExperimentalWorkflowChildRunCoordinatorResult(
                status=(
                    ExperimentalWorkflowChildRunCoordinatorStatus.RECONCILIATION_REQUIRED
                ),
                diagnostics=("durable_operation_has_no_evidence",),
                dispatch=dispatch,
            )
        return _load_failure(loaded.status, loaded.diagnostics)


def _dispatch(
    intent: ExperimentalWorkflowChildRunIntent,
    permit: ExperimentalWorkflowChildRunCreationPermit,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
    authority: WorkflowExternalReferenceIdentity,
) -> ExperimentalWorkflowChildRunCreationDispatch:
    return ExperimentalWorkflowChildRunCreationDispatch(
        creation_request_identity=attempt.creation_request_identity,
        initial_attempt_identity=attempt.identity,
        initial_operation_identity=attempt.operation_identity,
        intent_identity=intent.identity,
        permit_identity=permit.identity,
        creator_authority_identity=authority,
        parent_run_identity=intent.parent_run_identity,
        child_subject_identity=intent.child_subject_identity,
        expected_child_run_identity=attempt.expected_child_run_identity,
        expected_child_definition_identity=(
            attempt.expected_child_workflow_definition_identity
        ),
        expected_child_execution_plan_identity=(
            attempt.expected_child_execution_plan_identity
        ),
    )


def _dispatch_matches(
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
    intent: ExperimentalWorkflowChildRunIntent,
    permit: ExperimentalWorkflowChildRunCreationPermit,
    initial: ExperimentalWorkflowChildRunCreationAttempt,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
) -> bool:
    return (
        dispatch.creation_request_identity == attempt.creation_request_identity
        and dispatch.initial_attempt_identity == initial.identity
        and dispatch.initial_operation_identity == initial.operation_identity
        and dispatch.intent_identity == intent.identity
        and dispatch.permit_identity == permit.identity
        and dispatch.parent_run_identity == intent.parent_run_identity
        and dispatch.child_subject_identity == intent.child_subject_identity
        and dispatch.expected_child_run_identity
        == attempt.expected_child_run_identity
        and dispatch.expected_child_definition_identity
        == attempt.expected_child_workflow_definition_identity
        and dispatch.expected_child_execution_plan_identity
        == attempt.expected_child_execution_plan_identity
    )


def _evidence_matches(
    evidence: ExperimentalWorkflowChildRunCoordinationEvidence,
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
) -> bool:
    relation = evidence.relation
    return (
        evidence.dispatch_identity == dispatch.identity
        and evidence.attempt_identity == attempt.identity
        and evidence.attempt_operation_identity == attempt.operation_identity
        and evidence.creation_request_identity
        == dispatch.creation_request_identity
        and (
            relation is None
            or (
                relation.creation_request_identity
                == dispatch.creation_request_identity
                and relation.preallocated_child_run_identity
                == dispatch.expected_child_run_identity
                and relation.child_definition_identity
                == dispatch.expected_child_definition_identity
                and relation.child_execution_plan_identity
                == dispatch.expected_child_execution_plan_identity
                and relation.parent_run_identity == dispatch.parent_run_identity
                and relation.child_subject_identity
                == dispatch.child_subject_identity
            )
        )
    )


def _uncertain_evidence(
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
    authority: WorkflowExternalReferenceIdentity,
    source_kind: ExperimentalWorkflowChildRunCoordinationSourceKind,
    status: ExperimentalWorkflowChildRunCoordinationEvidenceStatus,
) -> ExperimentalWorkflowChildRunCoordinationEvidence:
    return ExperimentalWorkflowChildRunCoordinationEvidence(
        dispatch_identity=dispatch.identity,
        attempt_identity=attempt.identity,
        attempt_operation_identity=attempt.operation_identity,
        creation_request_identity=attempt.creation_request_identity,
        source_kind=source_kind,
        authority_identity=authority,
        status=status,
    )


def _permit_failure(
    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return _failure(
        ExperimentalWorkflowChildRunCoordinatorStatus(status.value),
        *(failure_diagnostics or ("permit_validation_failed",)),
    )


def _creation_load_failure(
    status: ExperimentalWorkflowChildRunCreationLoadStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return _failure(
        ExperimentalWorkflowChildRunCoordinatorStatus(status.value),
        *(failure_diagnostics or ("creation_load_failed",)),
    )


def _creation_retention_failure(
    status: ExperimentalWorkflowChildRunCreationRetentionStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return _failure(
        ExperimentalWorkflowChildRunCoordinatorStatus(status.value),
        *(failure_diagnostics or ("creation_retention_failed",)),
    )


def _retention_failure(
    status: ExperimentalWorkflowChildRunCoordinationRetentionStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return _failure(
        ExperimentalWorkflowChildRunCoordinatorStatus(status.value),
        *(failure_diagnostics or ("coordination_retention_failed",)),
    )


def _load_failure(
    status: ExperimentalWorkflowChildRunCoordinationLoadStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return _failure(
        ExperimentalWorkflowChildRunCoordinatorStatus(status.value),
        *(failure_diagnostics or ("coordination_load_failed",)),
    )


def _failure(
    status: ExperimentalWorkflowChildRunCoordinatorStatus,
    *failure_diagnostics: str,
) -> ExperimentalWorkflowChildRunCoordinatorResult:
    return ExperimentalWorkflowChildRunCoordinatorResult(
        status=status,
        diagnostics=tuple(failure_diagnostics),
    )


__all__ = ["ExperimentalWorkflowChildRunCoordinator"]
