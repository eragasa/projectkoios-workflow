"""Define child Workflow run creation persistence and services."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import final

from projectkoios.workflow.core.identities import stable_identity

from ._child_workflow_run_common import exact_type
from ._child_workflow_run_creation_records import (
    OPERATION_IDENTITY_DOMAIN,
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationAttemptKind,
    ExperimentalWorkflowChildRunCreationAttemptLoadResult,
    ExperimentalWorkflowChildRunCreationAttemptRetentionResult,
    ExperimentalWorkflowChildRunCreationLoadStatus,
    ExperimentalWorkflowChildRunCreationObservation,
    ExperimentalWorkflowChildRunCreationObservationLoadResult,
    ExperimentalWorkflowChildRunCreationObservationRetentionResult,
    ExperimentalWorkflowChildRunCreationObservationStatus,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunCreationRetentionStatus,
    ExperimentalWorkflowChildRunIdentity,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    ExperimentalWorkflowChildRunIdempotencyIdentity,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowTaskAttemptIdentity,
)
from ._child_workflow_run_intent_service import (
    ExperimentalWorkflowChildRunIntentRepository,
)

_ObservationRetentionResult = (
    ExperimentalWorkflowChildRunCreationObservationRetentionResult
)


class ExperimentalWorkflowChildRunCreationRepository(ABC):
    """Nominal durable boundary for creation attempts and observations."""

    __slots__ = ()

    @abstractmethod
    def retain_attempt(
        self, attempt: ExperimentalWorkflowChildRunCreationAttempt
    ) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
        """Retain one exact creation or reconciliation attempt."""

    @abstractmethod
    def load_attempt(
        self,
        operation_identity: (
            ExperimentalWorkflowChildRunCreationOperationIdentity
        ),
    ) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
        """Load one exact operation stream."""

    @abstractmethod
    def retain_observation(
        self, observation: ExperimentalWorkflowChildRunCreationObservation
    ) -> ExperimentalWorkflowChildRunCreationObservationRetentionResult:
        """Retain the sole exact observation for one attempt."""

    @abstractmethod
    def load_observation(
        self,
        attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunCreationObservationLoadResult:
        """Load the exact observation stream for one attempt."""


@final
class ExperimentalWorkflowChildRunCreationService:
    """Prepare and reconcile creation without invoking effects."""

    __slots__ = ("_creation_repository", "_intent_repository")

    def __init__(
        self,
        intent_repository: ExperimentalWorkflowChildRunIntentRepository,
        creation_repository: ExperimentalWorkflowChildRunCreationRepository,
    ) -> None:
        if not isinstance(
            intent_repository, ExperimentalWorkflowChildRunIntentRepository
        ):
            raise TypeError(
                "intent_repository must implement "
                "ExperimentalWorkflowChildRunIntentRepository"
            )
        if not isinstance(
            creation_repository, ExperimentalWorkflowChildRunCreationRepository
        ):
            raise TypeError(
                "creation_repository must implement "
                "ExperimentalWorkflowChildRunCreationRepository"
            )
        self._intent_repository = intent_repository
        self._creation_repository = creation_repository

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowChildRunCreationService is not subclassable"
        )

    def prepare_initial_creation(
        self,
        permit: ExperimentalWorkflowChildRunCreationPermit,
        task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity,
        child_run_identity: ExperimentalWorkflowChildRunIdentity,
    ) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
        """Retain the sole exact initial creation record for one occurrence."""
        exact_type(permit, ExperimentalWorkflowChildRunCreationPermit, "permit")
        exact_type(
            task_attempt_identity,
            ExperimentalWorkflowTaskAttemptIdentity,
            "task_attempt_identity",
        )
        exact_type(
            child_run_identity,
            ExperimentalWorkflowChildRunIdentity,
            "child_run_identity",
        )
        validation = self._intent_repository.validate_permit(permit)
        if validation.status is not (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        ):
            return _permit_retention_failure(
                validation.status, validation.diagnostics
            )
        intent = validation.intent
        if intent is None:
            return _corrupt_attempt_retention("valid_permit_missing_intent")
        attempt = _attempt_from_intent(
            kind=ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION,
            intent=intent,
            permit=permit,
            task_attempt_identity=task_attempt_identity,
            child_run_identity=child_run_identity,
        )
        return self._creation_repository.retain_attempt(attempt)

    def load_initial_creation(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
        """Recover the sole initial operation from an exact retained permit."""
        exact_type(permit, ExperimentalWorkflowChildRunCreationPermit, "permit")
        validation = self._intent_repository.validate_permit(permit)
        if validation.status is not (
            ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        ):
            return _permit_load_failure(
                validation.status,
                validation.diagnostics,
            )
        intent = validation.intent
        if intent is None:
            return _corrupt_attempt_load("valid_permit_missing_intent")
        operation_identity = _operation_identity(
            ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION,
            intent.idempotency_identity,
            None,
        )
        loaded = self._creation_repository.load_attempt(operation_identity)
        if (
            loaded.status
            is not ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        ):
            return loaded
        attempt = loaded.attempt
        if attempt is None:
            return _corrupt_attempt_load("found_attempt_missing_record")
        if not _attempt_matches_intent(attempt, intent, permit):
            return _corrupt_attempt_load("initial_attempt_intent_mismatch")
        return loaded

    def prepare_reconciliation(
        self,
        permit: ExperimentalWorkflowChildRunCreationPermit,
        task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
        """Retain reconciliation against the original child Workflow run."""
        exact_type(permit, ExperimentalWorkflowChildRunCreationPermit, "permit")
        exact_type(
            task_attempt_identity,
            ExperimentalWorkflowTaskAttemptIdentity,
            "task_attempt_identity",
        )
        loaded = self.load_initial_creation(permit)
        if (
            loaded.status
            is not ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        ):
            return _attempt_load_failure(loaded.status, loaded.diagnostics)
        initial = loaded.attempt
        if initial is None:
            return _corrupt_attempt_retention("found_attempt_missing_record")
        attempt = ExperimentalWorkflowChildRunCreationAttempt(
            kind=ExperimentalWorkflowChildRunCreationAttemptKind.RECONCILIATION,
            intent_identity=initial.intent_identity,
            intent_idempotency_identity=initial.intent_idempotency_identity,
            permit_identity=initial.permit_identity,
            task_attempt_identity=task_attempt_identity,
            expected_child_run_identity=initial.expected_child_run_identity,
            expected_child_workflow_definition_identity=(
                initial.expected_child_workflow_definition_identity
            ),
            expected_child_execution_plan_identity=(
                initial.expected_child_execution_plan_identity
            ),
        )
        return self._creation_repository.retain_attempt(attempt)

    def record_observation(
        self, observation: ExperimentalWorkflowChildRunCreationObservation
    ) -> ExperimentalWorkflowChildRunCreationObservationRetentionResult:
        """Validate and retain one observation without creating any child."""
        exact_type(
            observation,
            ExperimentalWorkflowChildRunCreationObservation,
            "observation",
        )
        loaded = self._creation_repository.load_attempt(
            observation.attempt_operation_identity
        )
        if (
            loaded.status
            is not ExperimentalWorkflowChildRunCreationLoadStatus.FOUND
        ):
            return _observation_load_failure(loaded.status, loaded.diagnostics)
        attempt = loaded.attempt
        if attempt is None:
            return _corrupt_observation_retention(
                "found_attempt_missing_record"
            )
        if attempt.identity != observation.attempt_identity:
            return _ObservationRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
                ),
                diagnostics=("observation_attempt_mismatch",),
            )
        observed = (
            observation.observed_child_run_identity,
            observation.observed_child_workflow_definition_identity,
            observation.observed_child_execution_plan_identity,
        )
        expected = (
            attempt.expected_child_run_identity,
            attempt.expected_child_workflow_definition_identity,
            attempt.expected_child_execution_plan_identity,
        )
        status_kind = ExperimentalWorkflowChildRunCreationObservationStatus
        if (
            observation.status is status_kind.EXACT_CHILD_RUN_FOUND
            and observed != expected
        ):
            return _ObservationRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
                ),
                diagnostics=("claimed_exact_child_mismatch",),
            )
        if observation.status is status_kind.CONFLICT and observed == expected:
            return _ObservationRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunCreationRetentionStatus.REJECTED
                ),
                diagnostics=("claimed_conflict_matches_expected_child",),
            )
        return self._creation_repository.retain_observation(observation)

    def load_attempt(
        self,
        operation_identity: (
            ExperimentalWorkflowChildRunCreationOperationIdentity
        ),
    ) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
        exact_type(
            operation_identity,
            ExperimentalWorkflowChildRunCreationOperationIdentity,
            "operation_identity",
        )
        return self._creation_repository.load_attempt(operation_identity)

    def load_observation(
        self,
        attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunCreationObservationLoadResult:
        exact_type(
            attempt_identity,
            ExperimentalWorkflowChildRunCreationAttemptIdentity,
            "attempt_identity",
        )
        return self._creation_repository.load_observation(attempt_identity)


def _operation_identity(
    kind: ExperimentalWorkflowChildRunCreationAttemptKind,
    intent_idempotency_identity: (
        ExperimentalWorkflowChildRunIdempotencyIdentity
    ),
    task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity | None,
) -> ExperimentalWorkflowChildRunCreationOperationIdentity:
    parts = [intent_idempotency_identity.value, kind.value]
    if kind is ExperimentalWorkflowChildRunCreationAttemptKind.RECONCILIATION:
        if task_attempt_identity is None:
            raise ValueError("reconciliation operation requires Task attempt")
        parts.append(task_attempt_identity.value)
    return ExperimentalWorkflowChildRunCreationOperationIdentity(
        stable_identity(OPERATION_IDENTITY_DOMAIN, *parts)
    )


def _attempt_from_intent(
    *,
    kind: ExperimentalWorkflowChildRunCreationAttemptKind,
    intent: ExperimentalWorkflowChildRunIntent,
    permit: ExperimentalWorkflowChildRunCreationPermit,
    task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity,
    child_run_identity: ExperimentalWorkflowChildRunIdentity,
) -> ExperimentalWorkflowChildRunCreationAttempt:
    return ExperimentalWorkflowChildRunCreationAttempt(
        kind=kind,
        intent_identity=intent.identity,
        intent_idempotency_identity=intent.idempotency_identity,
        permit_identity=permit.identity,
        task_attempt_identity=task_attempt_identity,
        expected_child_run_identity=child_run_identity,
        expected_child_workflow_definition_identity=(
            intent.binding.child_workflow_definition_identity
        ),
        expected_child_execution_plan_identity=(
            intent.binding.child_execution_plan_identity
        ),
    )


def _attempt_matches_intent(
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
    intent: ExperimentalWorkflowChildRunIntent,
    permit: ExperimentalWorkflowChildRunCreationPermit,
) -> bool:
    return (
        attempt.kind
        is ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION
        and attempt.intent_identity == intent.identity
        and attempt.intent_idempotency_identity == intent.idempotency_identity
        and attempt.permit_identity == permit.identity
        and attempt.expected_child_workflow_definition_identity
        == intent.binding.child_workflow_definition_identity
        and attempt.expected_child_execution_plan_identity
        == intent.binding.child_execution_plan_identity
    )


def _permit_retention_failure(
    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
    return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
        status=_permit_to_retention_status(status),
        diagnostics=failure_diagnostics,
    )


def _permit_load_failure(
    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
    return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
        status=_permit_to_load_status(status),
        diagnostics=failure_diagnostics,
    )


def _attempt_load_failure(
    status: ExperimentalWorkflowChildRunCreationLoadStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
    return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
        status=_load_to_retention_status(status),
        diagnostics=failure_diagnostics,
    )


def _observation_load_failure(
    status: ExperimentalWorkflowChildRunCreationLoadStatus,
    failure_diagnostics: tuple[str, ...],
) -> ExperimentalWorkflowChildRunCreationObservationRetentionResult:
    return ExperimentalWorkflowChildRunCreationObservationRetentionResult(
        status=_load_to_retention_status(status),
        diagnostics=failure_diagnostics,
    )


def _permit_to_retention_status(
    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus,
) -> ExperimentalWorkflowChildRunCreationRetentionStatus:
    return ExperimentalWorkflowChildRunCreationRetentionStatus(status.value)


def _permit_to_load_status(
    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus,
) -> ExperimentalWorkflowChildRunCreationLoadStatus:
    return ExperimentalWorkflowChildRunCreationLoadStatus(status.value)


def _load_to_retention_status(
    status: ExperimentalWorkflowChildRunCreationLoadStatus,
) -> ExperimentalWorkflowChildRunCreationRetentionStatus:
    return ExperimentalWorkflowChildRunCreationRetentionStatus(status.value)


def _corrupt_attempt_retention(
    diagnostic: str,
) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
    return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
        status=ExperimentalWorkflowChildRunCreationRetentionStatus.CORRUPT,
        diagnostics=(diagnostic,),
    )


def _corrupt_attempt_load(
    diagnostic: str,
) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
    return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
        status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
        diagnostics=(diagnostic,),
    )


def _corrupt_observation_retention(
    diagnostic: str,
) -> ExperimentalWorkflowChildRunCreationObservationRetentionResult:
    return ExperimentalWorkflowChildRunCreationObservationRetentionResult(
        status=ExperimentalWorkflowChildRunCreationRetentionStatus.CORRUPT,
        diagnostics=(diagnostic,),
    )
