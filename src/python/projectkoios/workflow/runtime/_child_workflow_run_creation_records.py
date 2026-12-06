"""Record child Workflow run creation and reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from projectkoios.workflow.core.identities import stable_identity

from ._child_workflow_run_common import (
    diagnostics,
    digest_identity,
    exact_type,
    opaque_identity,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildRunCreationPermitIdentity,
    ExperimentalWorkflowChildRunIdempotencyIdentity,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskAttemptIdentity,
)

ATTEMPT_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-attempt:1"
)
OPERATION_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-operation:1"
)
REQUEST_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-request:1"
)
OBSERVATION_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "creation-observation:1"
)


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationAttemptIdentity:
    """Identify one exact child Workflow run creation record."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation attempt identity"
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationOperationIdentity:
    """Identify one retained creation or reconciliation operation."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation operation identity"
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationRequestIdentity:
    """Identify one occurrence-stable child Workflow run request."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation request identity"
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIdentity:
    """Identify one child Workflow run without reusing the parent run domain."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "child Workflow run identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationObservationIdentity:
    """Content identity of one exact creation observation."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation observation identity"
        )


class ExperimentalWorkflowChildRunCreationAttemptKind(StrEnum):
    """Separate sole creation from later read-only reconciliation."""

    INITIAL_CREATION = "initial_creation"
    RECONCILIATION = "reconciliation"


class ExperimentalWorkflowChildRunCreationObservationStatus(StrEnum):
    """Classify observation of a prepared child Workflow run operation."""

    EXACT_CHILD_RUN_FOUND = "exact_child_workflow_run_found"
    ABSENT = "absent"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationAttempt:
    """Relate one Task attempt to a stable intended child Workflow run."""

    kind: ExperimentalWorkflowChildRunCreationAttemptKind
    intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    intent_idempotency_identity: ExperimentalWorkflowChildRunIdempotencyIdentity
    permit_identity: ExperimentalWorkflowChildRunCreationPermitIdentity
    task_attempt_identity: ExperimentalWorkflowTaskAttemptIdentity
    expected_child_run_identity: ExperimentalWorkflowChildRunIdentity
    expected_child_workflow_definition_identity: (
        ExperimentalWorkflowChildDefinitionIdentity
    )
    expected_child_execution_plan_identity: (
        ExperimentalWorkflowExecutionPlanIdentity
    )

    def __post_init__(self) -> None:
        if (
            type(self.kind)
            is not ExperimentalWorkflowChildRunCreationAttemptKind
        ):
            raise TypeError(
                "kind must be ExperimentalWorkflowChildRunCreationAttemptKind"
            )
        exact_type(
            self.intent_identity,
            ExperimentalWorkflowChildRunIntentIdentity,
            "intent_identity",
        )
        exact_type(
            self.intent_idempotency_identity,
            ExperimentalWorkflowChildRunIdempotencyIdentity,
            "intent_idempotency_identity",
        )
        exact_type(
            self.permit_identity,
            ExperimentalWorkflowChildRunCreationPermitIdentity,
            "permit_identity",
        )
        exact_type(
            self.task_attempt_identity,
            ExperimentalWorkflowTaskAttemptIdentity,
            "task_attempt_identity",
        )
        exact_type(
            self.expected_child_run_identity,
            ExperimentalWorkflowChildRunIdentity,
            "expected_child_run_identity",
        )
        exact_type(
            self.expected_child_workflow_definition_identity,
            ExperimentalWorkflowChildDefinitionIdentity,
            "expected_child_workflow_definition_identity",
        )
        exact_type(
            self.expected_child_execution_plan_identity,
            ExperimentalWorkflowExecutionPlanIdentity,
            "expected_child_execution_plan_identity",
        )

    @property
    def creation_request_identity(
        self,
    ) -> ExperimentalWorkflowChildRunCreationRequestIdentity:
        """Return the occurrence-stable creation request identity."""
        return ExperimentalWorkflowChildRunCreationRequestIdentity(
            stable_identity(
                REQUEST_IDENTITY_DOMAIN,
                self.intent_idempotency_identity.value,
            )
        )

    @property
    def operation_identity(
        self,
    ) -> ExperimentalWorkflowChildRunCreationOperationIdentity:
        """Return the stable identity for this operation kind."""
        parts = [self.intent_idempotency_identity.value, self.kind.value]
        if (
            self.kind
            is ExperimentalWorkflowChildRunCreationAttemptKind.RECONCILIATION
        ):
            parts.append(self.task_attempt_identity.value)
        return ExperimentalWorkflowChildRunCreationOperationIdentity(
            stable_identity(OPERATION_IDENTITY_DOMAIN, *parts)
        )

    @property
    def identity(self) -> ExperimentalWorkflowChildRunCreationAttemptIdentity:
        """Return the complete attempt content identity."""
        return ExperimentalWorkflowChildRunCreationAttemptIdentity(
            stable_identity(
                ATTEMPT_IDENTITY_DOMAIN,
                self.kind.value,
                self.creation_request_identity.value,
                self.intent_identity.value,
                self.intent_idempotency_identity.value,
                self.permit_identity.value,
                self.task_attempt_identity.value,
                self.expected_child_run_identity.value,
                self.expected_child_workflow_definition_identity.value,
                self.expected_child_execution_plan_identity.value,
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationObservation:
    """Record one exact observation without implying child completion."""

    attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity
    attempt_operation_identity: (
        ExperimentalWorkflowChildRunCreationOperationIdentity
    )
    status: ExperimentalWorkflowChildRunCreationObservationStatus
    observed_child_run_identity: ExperimentalWorkflowChildRunIdentity | None = (
        None
    )
    observed_child_workflow_definition_identity: (
        ExperimentalWorkflowChildDefinitionIdentity | None
    ) = None
    observed_child_execution_plan_identity: (
        ExperimentalWorkflowExecutionPlanIdentity | None
    ) = None

    def __post_init__(self) -> None:
        exact_type(
            self.attempt_identity,
            ExperimentalWorkflowChildRunCreationAttemptIdentity,
            "attempt_identity",
        )
        exact_type(
            self.attempt_operation_identity,
            ExperimentalWorkflowChildRunCreationOperationIdentity,
            "attempt_operation_identity",
        )
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationObservationStatus
        ):
            raise TypeError(
                "status must be "
                "ExperimentalWorkflowChildRunCreationObservationStatus"
            )
        observed = (
            self.observed_child_run_identity,
            self.observed_child_workflow_definition_identity,
            self.observed_child_execution_plan_identity,
        )
        carries_child = self.status in {
            ExperimentalWorkflowChildRunCreationObservationStatus.EXACT_CHILD_RUN_FOUND,
            ExperimentalWorkflowChildRunCreationObservationStatus.CONFLICT,
        }
        if carries_child:
            exact_type(
                self.observed_child_run_identity,
                ExperimentalWorkflowChildRunIdentity,
                "observed_child_run_identity",
            )
            exact_type(
                self.observed_child_workflow_definition_identity,
                ExperimentalWorkflowChildDefinitionIdentity,
                "observed_child_workflow_definition_identity",
            )
            exact_type(
                self.observed_child_execution_plan_identity,
                ExperimentalWorkflowExecutionPlanIdentity,
                "observed_child_execution_plan_identity",
            )
        elif any(value is not None for value in observed):
            raise ValueError(
                "non-child observation must not contain observed child fields"
            )

    @property
    def identity(
        self,
    ) -> ExperimentalWorkflowChildRunCreationObservationIdentity:
        """Return the complete observation content identity."""
        return ExperimentalWorkflowChildRunCreationObservationIdentity(
            stable_identity(
                OBSERVATION_IDENTITY_DOMAIN,
                self.attempt_identity.value,
                self.attempt_operation_identity.value,
                self.status.value,
                None
                if self.observed_child_run_identity is None
                else self.observed_child_run_identity.value,
                None
                if self.observed_child_workflow_definition_identity is None
                else self.observed_child_workflow_definition_identity.value,
                None
                if self.observed_child_execution_plan_identity is None
                else self.observed_child_execution_plan_identity.value,
            )
        )


class ExperimentalWorkflowChildRunCreationRetentionStatus(StrEnum):
    """Closed result of retaining a creation attempt or observation."""

    RETAINED = "retained"
    IDEMPOTENT = "idempotent"
    CONFLICT = "conflict"
    REJECTED = "rejected"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class ExperimentalWorkflowChildRunCreationLoadStatus(StrEnum):
    """Closed result of loading exact creation evidence."""

    FOUND = "found"
    REJECTED = "rejected"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
    """Expose an attempt only after durable exact retention."""

    status: ExperimentalWorkflowChildRunCreationRetentionStatus
    diagnostics: tuple[str, ...]
    attempt: ExperimentalWorkflowChildRunCreationAttempt | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationRetentionStatus
        ):
            raise TypeError(
                "status must be "
                "ExperimentalWorkflowChildRunCreationRetentionStatus"
            )
        diagnostics(self.diagnostics)
        if self.status in {
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT,
        }:
            exact_type(
                self.attempt,
                ExperimentalWorkflowChildRunCreationAttempt,
                "attempt",
            )
        elif self.attempt is not None:
            raise ValueError("failed retention must not expose an attempt")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationObservationRetentionResult:
    """Expose an observation only after durable exact retention."""

    status: ExperimentalWorkflowChildRunCreationRetentionStatus
    diagnostics: tuple[str, ...]
    observation: ExperimentalWorkflowChildRunCreationObservation | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationRetentionStatus
        ):
            raise TypeError(
                "status must be "
                "ExperimentalWorkflowChildRunCreationRetentionStatus"
            )
        diagnostics(self.diagnostics)
        if self.status in {
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT,
        }:
            exact_type(
                self.observation,
                ExperimentalWorkflowChildRunCreationObservation,
                "observation",
            )
        elif self.observation is not None:
            raise ValueError("failed retention must not expose an observation")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationAttemptLoadResult:
    """Expose one attempt only after exact closed decoding."""

    status: ExperimentalWorkflowChildRunCreationLoadStatus
    diagnostics: tuple[str, ...]
    attempt: ExperimentalWorkflowChildRunCreationAttempt | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationLoadStatus
        ):
            raise TypeError(
                "status must be ExperimentalWorkflowChildRunCreationLoadStatus"
            )
        diagnostics(self.diagnostics)
        if self.status is ExperimentalWorkflowChildRunCreationLoadStatus.FOUND:
            exact_type(
                self.attempt,
                ExperimentalWorkflowChildRunCreationAttempt,
                "attempt",
            )
        elif self.attempt is not None:
            raise ValueError("non-found load must not expose an attempt")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationObservationLoadResult:
    """Expose one observation only after exact closed decoding."""

    status: ExperimentalWorkflowChildRunCreationLoadStatus
    diagnostics: tuple[str, ...]
    observation: ExperimentalWorkflowChildRunCreationObservation | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationLoadStatus
        ):
            raise TypeError(
                "status must be ExperimentalWorkflowChildRunCreationLoadStatus"
            )
        diagnostics(self.diagnostics)
        if self.status is ExperimentalWorkflowChildRunCreationLoadStatus.FOUND:
            exact_type(
                self.observation,
                ExperimentalWorkflowChildRunCreationObservation,
                "observation",
            )
        elif self.observation is not None:
            raise ValueError("non-found load must not expose an observation")
