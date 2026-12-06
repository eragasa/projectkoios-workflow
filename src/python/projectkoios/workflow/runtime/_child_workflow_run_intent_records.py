"""Record durable child Workflow run intent for workflow-backed Tasks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from projectkoios.workflow.core.identities import (
    WorkflowDefinitionIdentity,
    WorkflowExternalReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowStateIdentity,
    WorkflowSubjectIdentity,
    stable_identity,
)

from ._child_workflow_run_common import (
    bounded_name,
    diagnostics,
    digest_identity,
    exact_type,
    opaque_identity,
)

MAX_NAME_CHARACTERS = 256
MAX_EXPORTS = 128
MAX_OWNER_CORRELATIONS = 128
MAX_EXPORT_BYTES = 2_147_483_647
EXPORT_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-export-declaration:1"
)
BINDING_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-workflow-backed-task-binding:1"
)
INTENT_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-intent:1"
)
IDEMPOTENCY_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-idempotency:1"
)
PERMIT_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-permit:1"
)


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowTaskDefinitionIdentity:
    """Identify one reusable generic Task definition without owner semantics."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "Task definition identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowTaskInstanceIdentity:
    """Identify one Task instance in one containing Workflow definition."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "Task instance identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowTaskInvocationIdentity:
    """Identify one parent request to invoke one Task instance."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "Task invocation identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowTaskOccurrenceIdentity:
    """Identify one occurrence of a Task route in one parent run."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "Task occurrence identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowTaskAttemptIdentity:
    """Identify one retry attempt under one stable Task occurrence."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "Task attempt identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowExecutionPlanIdentity:
    """Identify one separately compiled immutable Workflow execution plan."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "execution plan identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildDefinitionIdentity:
    """Identify a child Workflow definition in a distinct nominal role."""

    value: str

    def __post_init__(self) -> None:
        opaque_identity(self.value, "child Workflow definition identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildExportDeclarationIdentity:
    """Identify one declared child Workflow export contract."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "child export declaration identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowBackedTaskBindingIdentity:
    """Content identity of one workflow-backed Task binding."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "workflow-backed Task binding identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIntentIdentity:
    """Identify one exact parent-to-child Workflow run intent."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "child Workflow run intent identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIdempotencyIdentity:
    """Stable idempotency identity for one Task occurrence's child intent."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "child Workflow run idempotency identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationPermitIdentity:
    """Content identity of one retained-intent orchestration permit."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation permit identity"
        )


class ExperimentalWorkflowChildExportKind(StrEnum):
    """Separate parent-admitted owner values from retained evidence."""

    OWNER_VALUE = "owner_value"
    EVIDENCE = "evidence"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildExportDeclaration:
    """Declare one bounded owner-controlled child export."""

    name: str
    kind: ExperimentalWorkflowChildExportKind
    owner_contract_identity: WorkflowExternalReferenceIdentity
    maximum_bytes: int

    def __post_init__(self) -> None:
        bounded_name(self.name, "child export name", MAX_NAME_CHARACTERS)
        if type(self.kind) is not ExperimentalWorkflowChildExportKind:
            raise TypeError("kind must be ExperimentalWorkflowChildExportKind")
        exact_type(
            self.owner_contract_identity,
            WorkflowExternalReferenceIdentity,
            "owner_contract_identity",
        )
        if type(self.maximum_bytes) is not int:
            raise TypeError("maximum_bytes must be a built-in int")
        if not 0 <= self.maximum_bytes <= MAX_EXPORT_BYTES:
            raise ValueError("maximum_bytes is outside its bound")

    @property
    def identity(self) -> ExperimentalWorkflowChildExportDeclarationIdentity:
        """Return the declaration's deterministic content identity."""
        return ExperimentalWorkflowChildExportDeclarationIdentity(
            stable_identity(
                EXPORT_IDENTITY_DOMAIN,
                self.name,
                self.kind.value,
                self.owner_contract_identity.value,
                self.maximum_bytes,
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowBackedTaskBinding:
    """Bind one parent Task instance to one separately compiled child plan."""

    parent_workflow_definition_identity: WorkflowDefinitionIdentity
    task_definition_identity: ExperimentalWorkflowTaskDefinitionIdentity
    task_instance_identity: ExperimentalWorkflowTaskInstanceIdentity
    child_workflow_definition_identity: (
        ExperimentalWorkflowChildDefinitionIdentity
    )
    child_execution_plan_identity: ExperimentalWorkflowExecutionPlanIdentity
    export_declarations: tuple[ExperimentalWorkflowChildExportDeclaration, ...]

    def __post_init__(self) -> None:
        exact_type(
            self.parent_workflow_definition_identity,
            WorkflowDefinitionIdentity,
            "parent_workflow_definition_identity",
        )
        exact_type(
            self.task_definition_identity,
            ExperimentalWorkflowTaskDefinitionIdentity,
            "task_definition_identity",
        )
        exact_type(
            self.task_instance_identity,
            ExperimentalWorkflowTaskInstanceIdentity,
            "task_instance_identity",
        )
        exact_type(
            self.child_workflow_definition_identity,
            ExperimentalWorkflowChildDefinitionIdentity,
            "child_workflow_definition_identity",
        )
        exact_type(
            self.child_execution_plan_identity,
            ExperimentalWorkflowExecutionPlanIdentity,
            "child_execution_plan_identity",
        )
        if (
            self.parent_workflow_definition_identity.value
            == self.child_workflow_definition_identity.value
        ):
            raise ValueError("a Workflow cannot directly target itself")
        if type(self.export_declarations) is not tuple:
            raise TypeError("export_declarations must be a tuple")
        if len(self.export_declarations) > MAX_EXPORTS:
            raise ValueError("export_declarations exceed their bound")
        names: set[str] = set()
        identities: set[ExperimentalWorkflowChildExportDeclarationIdentity] = (
            set()
        )
        for declaration in self.export_declarations:
            exact_type(
                declaration,
                ExperimentalWorkflowChildExportDeclaration,
                "export declaration",
            )
            if declaration.name in names or declaration.identity in identities:
                raise ValueError("child export declarations must be unique")
            names.add(declaration.name)
            identities.add(declaration.identity)

    @property
    def identity(self) -> ExperimentalWorkflowBackedTaskBindingIdentity:
        """Return the binding's deterministic content identity."""
        return ExperimentalWorkflowBackedTaskBindingIdentity(
            stable_identity(
                BINDING_IDENTITY_DOMAIN,
                self.parent_workflow_definition_identity.value,
                self.task_definition_identity.value,
                self.task_instance_identity.value,
                self.child_workflow_definition_identity.value,
                self.child_execution_plan_identity.value,
                tuple(
                    declaration.identity.value
                    for declaration in self.export_declarations
                ),
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIntent:
    """Retain exact child Workflow run intent before creation."""

    binding: ExperimentalWorkflowBackedTaskBinding
    parent_run_identity: WorkflowRunIdentity
    parent_state_identity: WorkflowStateIdentity
    parent_state_revision: int
    task_invocation_identity: ExperimentalWorkflowTaskInvocationIdentity
    task_occurrence_identity: ExperimentalWorkflowTaskOccurrenceIdentity
    child_subject_identity: WorkflowSubjectIdentity
    owner_correlation_identities: tuple[
        WorkflowExternalReferenceIdentity, ...
    ] = ()

    def __post_init__(self) -> None:
        exact_type(
            self.binding,
            ExperimentalWorkflowBackedTaskBinding,
            "binding",
        )
        exact_type(
            self.parent_run_identity,
            WorkflowRunIdentity,
            "parent_run_identity",
        )
        exact_type(
            self.parent_state_identity,
            WorkflowStateIdentity,
            "parent_state_identity",
        )
        if type(self.parent_state_revision) is not int:
            raise TypeError("parent_state_revision must be a built-in int")
        if self.parent_state_revision < 0:
            raise ValueError("parent_state_revision must be nonnegative")
        exact_type(
            self.task_invocation_identity,
            ExperimentalWorkflowTaskInvocationIdentity,
            "task_invocation_identity",
        )
        exact_type(
            self.task_occurrence_identity,
            ExperimentalWorkflowTaskOccurrenceIdentity,
            "task_occurrence_identity",
        )
        exact_type(
            self.child_subject_identity,
            WorkflowSubjectIdentity,
            "child_subject_identity",
        )
        if type(self.owner_correlation_identities) is not tuple:
            raise TypeError("owner_correlation_identities must be a tuple")
        if len(self.owner_correlation_identities) > MAX_OWNER_CORRELATIONS:
            raise ValueError("owner correlations exceed their bound")
        seen: set[WorkflowExternalReferenceIdentity] = set()
        for correlation in self.owner_correlation_identities:
            exact_type(
                correlation,
                WorkflowExternalReferenceIdentity,
                "owner correlation identity",
            )
            if correlation in seen:
                raise ValueError("owner correlation identities must be unique")
            seen.add(correlation)

    @property
    def idempotency_identity(
        self,
    ) -> ExperimentalWorkflowChildRunIdempotencyIdentity:
        """Return the stable parent-run and occurrence idempotency identity."""
        return ExperimentalWorkflowChildRunIdempotencyIdentity(
            stable_identity(
                IDEMPOTENCY_IDENTITY_DOMAIN,
                self.parent_run_identity.value,
                self.task_occurrence_identity.value,
            )
        )

    @property
    def identity(self) -> ExperimentalWorkflowChildRunIntentIdentity:
        """Return the complete intent content identity."""
        return ExperimentalWorkflowChildRunIntentIdentity(
            stable_identity(
                INTENT_IDENTITY_DOMAIN,
                self.binding.identity.value,
                self.parent_run_identity.value,
                self.parent_state_identity.value,
                self.parent_state_revision,
                self.task_invocation_identity.value,
                self.task_occurrence_identity.value,
                self.child_subject_identity.value,
                tuple(
                    identity.value
                    for identity in self.owner_correlation_identities
                ),
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationPermit:
    """Prove only that exact child Workflow run intent was retained."""

    intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    idempotency_identity: ExperimentalWorkflowChildRunIdempotencyIdentity
    retained_revision_identity: str

    def __post_init__(self) -> None:
        exact_type(
            self.intent_identity,
            ExperimentalWorkflowChildRunIntentIdentity,
            "intent_identity",
        )
        exact_type(
            self.idempotency_identity,
            ExperimentalWorkflowChildRunIdempotencyIdentity,
            "idempotency_identity",
        )
        opaque_identity(
            self.retained_revision_identity,
            "retained revision identity",
        )

    @property
    def identity(self) -> ExperimentalWorkflowChildRunCreationPermitIdentity:
        """Return the permit's deterministic content identity."""
        return ExperimentalWorkflowChildRunCreationPermitIdentity(
            stable_identity(
                PERMIT_IDENTITY_DOMAIN,
                self.intent_identity.value,
                self.idempotency_identity.value,
                self.retained_revision_identity,
            )
        )


class ExperimentalWorkflowChildRunIntentRetentionStatus(StrEnum):
    """Closed result of retaining child Workflow run intent."""

    RETAINED = "retained"
    IDEMPOTENT = "idempotent"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class ExperimentalWorkflowChildRunIntentLoadStatus(StrEnum):
    """Closed result of loading exact child Workflow run intent."""

    FOUND = "found"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class ExperimentalWorkflowChildRunCreationPermitValidationStatus(StrEnum):
    """Closed result of revalidating one retained-intent permit."""

    VALID = "valid"
    REJECTED = "rejected"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIntentRetentionResult:
    """Expose an orchestration permit only after durable intent retention."""

    status: ExperimentalWorkflowChildRunIntentRetentionStatus
    diagnostics: tuple[str, ...]
    permit: ExperimentalWorkflowChildRunCreationPermit | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunIntentRetentionStatus
        ):
            raise TypeError(
                "status must be "
                "ExperimentalWorkflowChildRunIntentRetentionStatus"
            )
        diagnostics(self.diagnostics)
        successful = self.status in {
            ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunIntentRetentionStatus.IDEMPOTENT,
        }
        if successful:
            exact_type(
                self.permit,
                ExperimentalWorkflowChildRunCreationPermit,
                "permit",
            )
        elif self.permit is not None:
            raise ValueError("failed retention must not expose a permit")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunIntentLoadResult:
    """Expose intent state only after exact closed decoding."""

    status: ExperimentalWorkflowChildRunIntentLoadStatus
    diagnostics: tuple[str, ...]
    intent: ExperimentalWorkflowChildRunIntent | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunIntentLoadStatus
        ):
            raise TypeError(
                "status must be ExperimentalWorkflowChildRunIntentLoadStatus"
            )
        diagnostics(self.diagnostics)
        if self.status is ExperimentalWorkflowChildRunIntentLoadStatus.FOUND:
            exact_type(
                self.intent,
                ExperimentalWorkflowChildRunIntent,
                "intent",
            )
        elif self.intent is not None:
            raise ValueError("non-found load result must not expose intent")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationPermitValidationResult:
    """Expose an intent only when its retained permit is currently valid."""

    status: ExperimentalWorkflowChildRunCreationPermitValidationStatus
    diagnostics: tuple[str, ...]
    intent: ExperimentalWorkflowChildRunIntent | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCreationPermitValidationStatus
        ):
            raise TypeError(
                "status must be ExperimentalWorkflowChildRunCreationPermit"
                "ValidationStatus"
            )
        diagnostics(self.diagnostics)
        if (
            self.status
            is ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID
        ):
            exact_type(
                self.intent,
                ExperimentalWorkflowChildRunIntent,
                "intent",
            )
        elif self.intent is not None:
            raise ValueError(
                "non-valid permit validation must not expose intent"
            )
