"""Record authoritative child Workflow run coordination."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from projectkoios.workflow.core.identities import (
    WorkflowDefinitionIdentity,
    WorkflowExternalReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    stable_identity,
)

from ._child_workflow_run_common import diagnostics, digest_identity, exact_type
from ._child_workflow_run_creation_records import (
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunCreationRequestIdentity,
    ExperimentalWorkflowChildRunIdentity,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildRunCreationPermitIdentity,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowExecutionPlanIdentity,
)

DISPATCH_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-dispatch:1"
)
RELATION_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-runtime-relation:1"
)
EVIDENCE_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "coordination-evidence:1"
)


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationDispatchIdentity:
    """Content identity of one durable pre-effect dispatch claim."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(
            self.value, "child Workflow run creation dispatch identity"
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunRuntimeRelationIdentity:
    """Content identity of one explicit role-to-runtime child relation."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "child Workflow runtime relation identity")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCoordinationEvidenceIdentity:
    """Content identity of one creator or observer result."""

    value: str

    def __post_init__(self) -> None:
        digest_identity(self.value, "child coordination evidence identity")


class ExperimentalWorkflowChildRunCoordinationSourceKind(StrEnum):
    """Identify the authoritative source of coordination evidence."""

    CREATOR = "creator"
    REGISTRY_OBSERVER = "registry_observer"


class ExperimentalWorkflowChildRunCoordinationEvidenceStatus(StrEnum):
    """Closed result of creation or exact-identity observation."""

    CREATED = "created"
    EXACT_EXISTING = "exact_existing"
    ABSENT = "absent"
    REJECTED = "rejected"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCreationDispatch:
    """Durably claim the sole creator invocation for one child request."""

    creation_request_identity: (
        ExperimentalWorkflowChildRunCreationRequestIdentity
    )
    initial_attempt_identity: (
        ExperimentalWorkflowChildRunCreationAttemptIdentity
    )
    initial_operation_identity: (
        ExperimentalWorkflowChildRunCreationOperationIdentity
    )
    intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    permit_identity: ExperimentalWorkflowChildRunCreationPermitIdentity
    creator_authority_identity: WorkflowExternalReferenceIdentity
    parent_run_identity: WorkflowRunIdentity
    child_subject_identity: WorkflowSubjectIdentity
    expected_child_run_identity: ExperimentalWorkflowChildRunIdentity
    expected_child_definition_identity: (
        ExperimentalWorkflowChildDefinitionIdentity
    )
    expected_child_execution_plan_identity: (
        ExperimentalWorkflowExecutionPlanIdentity
    )

    def __post_init__(self) -> None:
        for value, expected, label in (
            (
                self.creation_request_identity,
                ExperimentalWorkflowChildRunCreationRequestIdentity,
                "creation_request_identity",
            ),
            (
                self.initial_attempt_identity,
                ExperimentalWorkflowChildRunCreationAttemptIdentity,
                "initial_attempt_identity",
            ),
            (
                self.initial_operation_identity,
                ExperimentalWorkflowChildRunCreationOperationIdentity,
                "initial_operation_identity",
            ),
            (
                self.intent_identity,
                ExperimentalWorkflowChildRunIntentIdentity,
                "intent_identity",
            ),
            (
                self.permit_identity,
                ExperimentalWorkflowChildRunCreationPermitIdentity,
                "permit_identity",
            ),
            (
                self.creator_authority_identity,
                WorkflowExternalReferenceIdentity,
                "creator_authority_identity",
            ),
            (
                self.parent_run_identity,
                WorkflowRunIdentity,
                "parent_run_identity",
            ),
            (
                self.child_subject_identity,
                WorkflowSubjectIdentity,
                "child_subject_identity",
            ),
            (
                self.expected_child_run_identity,
                ExperimentalWorkflowChildRunIdentity,
                "expected_child_run_identity",
            ),
            (
                self.expected_child_definition_identity,
                ExperimentalWorkflowChildDefinitionIdentity,
                "expected_child_definition_identity",
            ),
            (
                self.expected_child_execution_plan_identity,
                ExperimentalWorkflowExecutionPlanIdentity,
                "expected_child_execution_plan_identity",
            ),
        ):
            exact_type(value, expected, label)

    @property
    def identity(self) -> ExperimentalWorkflowChildRunCreationDispatchIdentity:
        """Return the complete dispatch content identity."""
        return ExperimentalWorkflowChildRunCreationDispatchIdentity(
            stable_identity(
                DISPATCH_IDENTITY_DOMAIN,
                self.creation_request_identity.value,
                self.initial_attempt_identity.value,
                self.initial_operation_identity.value,
                self.intent_identity.value,
                self.permit_identity.value,
                self.creator_authority_identity.value,
                self.parent_run_identity.value,
                self.child_subject_identity.value,
                self.expected_child_run_identity.value,
                self.expected_child_definition_identity.value,
                self.expected_child_execution_plan_identity.value,
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunRuntimeRelation:
    """Relate child-role identities to actual Workflow runtime identities."""

    creation_request_identity: (
        ExperimentalWorkflowChildRunCreationRequestIdentity
    )
    preallocated_child_run_identity: ExperimentalWorkflowChildRunIdentity
    actual_child_run_identity: WorkflowRunIdentity
    child_definition_identity: ExperimentalWorkflowChildDefinitionIdentity
    actual_definition_identity: WorkflowDefinitionIdentity
    child_execution_plan_identity: ExperimentalWorkflowExecutionPlanIdentity
    parent_run_identity: WorkflowRunIdentity
    child_subject_identity: WorkflowSubjectIdentity

    def __post_init__(self) -> None:
        for value, expected, label in (
            (
                self.creation_request_identity,
                ExperimentalWorkflowChildRunCreationRequestIdentity,
                "creation_request_identity",
            ),
            (
                self.preallocated_child_run_identity,
                ExperimentalWorkflowChildRunIdentity,
                "preallocated_child_run_identity",
            ),
            (
                self.actual_child_run_identity,
                WorkflowRunIdentity,
                "actual_child_run_identity",
            ),
            (
                self.child_definition_identity,
                ExperimentalWorkflowChildDefinitionIdentity,
                "child_definition_identity",
            ),
            (
                self.actual_definition_identity,
                WorkflowDefinitionIdentity,
                "actual_definition_identity",
            ),
            (
                self.child_execution_plan_identity,
                ExperimentalWorkflowExecutionPlanIdentity,
                "child_execution_plan_identity",
            ),
            (
                self.parent_run_identity,
                WorkflowRunIdentity,
                "parent_run_identity",
            ),
            (
                self.child_subject_identity,
                WorkflowSubjectIdentity,
                "child_subject_identity",
            ),
        ):
            exact_type(value, expected, label)
        if self.actual_child_run_identity == self.parent_run_identity:
            raise ValueError(
                "actual child Workflow run must differ from parent run"
            )

    @property
    def identity(self) -> ExperimentalWorkflowChildRunRuntimeRelationIdentity:
        """Return the relation's deterministic content identity."""
        return ExperimentalWorkflowChildRunRuntimeRelationIdentity(
            stable_identity(
                RELATION_IDENTITY_DOMAIN,
                self.creation_request_identity.value,
                self.preallocated_child_run_identity.value,
                self.actual_child_run_identity.value,
                self.child_definition_identity.value,
                self.actual_definition_identity.value,
                self.child_execution_plan_identity.value,
                self.parent_run_identity.value,
                self.child_subject_identity.value,
            )
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCoordinationEvidence:
    """Retain one authoritative creator or registry observation result."""

    dispatch_identity: ExperimentalWorkflowChildRunCreationDispatchIdentity
    attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity
    attempt_operation_identity: (
        ExperimentalWorkflowChildRunCreationOperationIdentity
    )
    creation_request_identity: (
        ExperimentalWorkflowChildRunCreationRequestIdentity
    )
    source_kind: ExperimentalWorkflowChildRunCoordinationSourceKind
    authority_identity: WorkflowExternalReferenceIdentity
    status: ExperimentalWorkflowChildRunCoordinationEvidenceStatus
    relation: ExperimentalWorkflowChildRunRuntimeRelation | None = None

    def __post_init__(self) -> None:
        for value, expected, label in (
            (
                self.dispatch_identity,
                ExperimentalWorkflowChildRunCreationDispatchIdentity,
                "dispatch_identity",
            ),
            (
                self.attempt_identity,
                ExperimentalWorkflowChildRunCreationAttemptIdentity,
                "attempt_identity",
            ),
            (
                self.attempt_operation_identity,
                ExperimentalWorkflowChildRunCreationOperationIdentity,
                "attempt_operation_identity",
            ),
            (
                self.creation_request_identity,
                ExperimentalWorkflowChildRunCreationRequestIdentity,
                "creation_request_identity",
            ),
            (
                self.authority_identity,
                WorkflowExternalReferenceIdentity,
                "authority_identity",
            ),
        ):
            exact_type(value, expected, label)
        if (
            type(self.source_kind)
            is not ExperimentalWorkflowChildRunCoordinationSourceKind
        ):
            raise TypeError(
                "source_kind must be "
                "ExperimentalWorkflowChildRunCoordinationSourceKind"
            )
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCoordinationEvidenceStatus
        ):
            raise TypeError(
                "status must be "
                "ExperimentalWorkflowChildRunCoordinationEvidenceStatus"
            )
        if self.status in {
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED,
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING,
        }:
            exact_type(
                self.relation,
                ExperimentalWorkflowChildRunRuntimeRelation,
                "relation",
            )
        elif (
            self.status
            is not (
                ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CONFLICT
            )
            and self.relation is not None
        ):
            raise ValueError(
                "non-child coordination evidence must not contain a relation"
            )
        elif self.relation is not None:
            exact_type(
                self.relation,
                ExperimentalWorkflowChildRunRuntimeRelation,
                "relation",
            )
        if (
            self.relation is not None
            and self.relation.creation_request_identity
            != self.creation_request_identity
        ):
            raise ValueError(
                "evidence relation belongs to another creation request"
            )

    @property
    def identity(
        self,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidenceIdentity:
        """Return the complete evidence content identity."""
        return ExperimentalWorkflowChildRunCoordinationEvidenceIdentity(
            stable_identity(
                EVIDENCE_IDENTITY_DOMAIN,
                self.dispatch_identity.value,
                self.attempt_identity.value,
                self.attempt_operation_identity.value,
                self.creation_request_identity.value,
                self.source_kind.value,
                self.authority_identity.value,
                self.status.value,
                None if self.relation is None else self.relation.identity.value,
            )
        )


class ExperimentalWorkflowChildRunCoordinationRetentionStatus(StrEnum):
    """Closed result of retaining dispatch or evidence."""

    RETAINED = "retained"
    IDEMPOTENT = "idempotent"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class ExperimentalWorkflowChildRunCoordinationLoadStatus(StrEnum):
    """Closed result of loading dispatch or evidence."""

    FOUND = "found"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class ExperimentalWorkflowChildRunCoordinatorStatus(StrEnum):
    """Closed outcome of one coordinator call."""

    EVIDENCE_RECORDED = "evidence_recorded"
    EVIDENCE_IDEMPOTENT = "evidence_idempotent"
    RECONCILIATION_REQUIRED = "reconciliation_required"
    CONFLICT = "conflict"
    REJECTED = "rejected"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunCoordinatorResult:
    """Expose only durable dispatch and evidence from one coordinator call."""

    status: ExperimentalWorkflowChildRunCoordinatorStatus
    diagnostics: tuple[str, ...]
    dispatch: ExperimentalWorkflowChildRunCreationDispatch | None = None
    evidence: ExperimentalWorkflowChildRunCoordinationEvidence | None = None

    def __post_init__(self) -> None:
        if (
            type(self.status)
            is not ExperimentalWorkflowChildRunCoordinatorStatus
        ):
            raise TypeError(
                "status must be ExperimentalWorkflowChildRunCoordinatorStatus"
            )
        diagnostics(self.diagnostics)
        evidence_status = self.status in {
            ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_RECORDED,
            ExperimentalWorkflowChildRunCoordinatorStatus.EVIDENCE_IDEMPOTENT,
        }
        if evidence_status:
            exact_type(
                self.dispatch,
                ExperimentalWorkflowChildRunCreationDispatch,
                "dispatch",
            )
            exact_type(
                self.evidence,
                ExperimentalWorkflowChildRunCoordinationEvidence,
                "evidence",
            )
        elif self.status is (
            ExperimentalWorkflowChildRunCoordinatorStatus.RECONCILIATION_REQUIRED
        ):
            exact_type(
                self.dispatch,
                ExperimentalWorkflowChildRunCreationDispatch,
                "dispatch",
            )
            if self.evidence is not None:
                raise ValueError(
                    "reconciliation-required result prohibits evidence"
                )
        elif self.dispatch is not None or self.evidence is not None:
            raise ValueError("failed coordinator result prohibits records")


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunDispatchRetentionResult:
    """Expose a dispatch claim only after durable exact retention."""

    status: ExperimentalWorkflowChildRunCoordinationRetentionStatus
    diagnostics: tuple[str, ...]
    dispatch: ExperimentalWorkflowChildRunCreationDispatch | None = None

    def __post_init__(self) -> None:
        _retention_result(
            self.status,
            self.diagnostics,
            self.dispatch,
            ExperimentalWorkflowChildRunCreationDispatch,
            "dispatch",
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunEvidenceRetentionResult:
    """Expose coordination evidence only after durable exact retention."""

    status: ExperimentalWorkflowChildRunCoordinationRetentionStatus
    diagnostics: tuple[str, ...]
    evidence: ExperimentalWorkflowChildRunCoordinationEvidence | None = None

    def __post_init__(self) -> None:
        _retention_result(
            self.status,
            self.diagnostics,
            self.evidence,
            ExperimentalWorkflowChildRunCoordinationEvidence,
            "evidence",
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunDispatchLoadResult:
    """Expose a dispatch claim only after exact closed decoding."""

    status: ExperimentalWorkflowChildRunCoordinationLoadStatus
    diagnostics: tuple[str, ...]
    dispatch: ExperimentalWorkflowChildRunCreationDispatch | None = None

    def __post_init__(self) -> None:
        _load_result(
            self.status,
            self.diagnostics,
            self.dispatch,
            ExperimentalWorkflowChildRunCreationDispatch,
            "dispatch",
        )


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowChildRunEvidenceLoadResult:
    """Expose coordination evidence only after exact closed decoding."""

    status: ExperimentalWorkflowChildRunCoordinationLoadStatus
    diagnostics: tuple[str, ...]
    evidence: ExperimentalWorkflowChildRunCoordinationEvidence | None = None

    def __post_init__(self) -> None:
        _load_result(
            self.status,
            self.diagnostics,
            self.evidence,
            ExperimentalWorkflowChildRunCoordinationEvidence,
            "evidence",
        )


def _retention_result(
    status: object,
    result_diagnostics: tuple[str, ...],
    value: object,
    value_type: type[object],
    label: str,
) -> None:
    if (
        type(status)
        is not ExperimentalWorkflowChildRunCoordinationRetentionStatus
    ):
        raise TypeError(
            "status must be "
            "ExperimentalWorkflowChildRunCoordinationRetentionStatus"
        )
    diagnostics(result_diagnostics)
    if status in {
        ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED,
        ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT,
    }:
        exact_type(value, value_type, label)
    elif value is not None:
        raise ValueError(f"failed retention must not expose {label}")


def _load_result(
    status: object,
    result_diagnostics: tuple[str, ...],
    value: object,
    value_type: type[object],
    label: str,
) -> None:
    if type(status) is not ExperimentalWorkflowChildRunCoordinationLoadStatus:
        raise TypeError(
            "status must be ExperimentalWorkflowChildRunCoordinationLoadStatus"
        )
    diagnostics(result_diagnostics)
    if status is ExperimentalWorkflowChildRunCoordinationLoadStatus.FOUND:
        exact_type(value, value_type, label)
    elif value is not None:
        raise ValueError(f"non-found load must not expose {label}")
