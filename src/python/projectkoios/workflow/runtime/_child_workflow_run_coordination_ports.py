"""Define child Workflow run creator and registry observer ports."""

from __future__ import annotations

from abc import ABC, abstractmethod

from projectkoios.workflow.core.identities import (
    WorkflowExternalReferenceIdentity,
)

from ._child_workflow_run_common import exact_type
from ._child_workflow_run_coordination_records import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCoordinationEvidenceStatus,
    ExperimentalWorkflowChildRunCoordinationSourceKind,
    ExperimentalWorkflowChildRunCreationDispatch,
)
from ._child_workflow_run_creation_records import (
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationAttemptKind,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildRunIntent,
)


class ExperimentalWorkflowChildRunCreator(ABC):
    """Nominal creator invoked only after durable dispatch retention."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "create" in cls.__dict__:
            raise TypeError(
                "ExperimentalWorkflowChildRunCreator.create is non-overridable"
            )

    @property
    @abstractmethod
    def authority_identity(self) -> WorkflowExternalReferenceIdentity:
        """Return the configured creation authority identity."""

    def create(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        """Validate and invoke one child Workflow run creation request."""
        _validate_inputs(dispatch, attempt, intent)
        if attempt.kind is not (
            ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION
        ):
            raise ValueError("creator requires an initial creation attempt")
        authority = self.authority_identity
        exact_type(
            authority,
            WorkflowExternalReferenceIdentity,
            "authority_identity",
        )
        if dispatch.creator_authority_identity != authority:
            raise ValueError("creator authority does not match dispatch")
        evidence = self._create(
            dispatch=dispatch,
            attempt=attempt,
            intent=intent,
        )
        exact_type(
            evidence,
            ExperimentalWorkflowChildRunCoordinationEvidence,
            "creator evidence",
        )
        _validate_evidence(
            evidence,
            dispatch,
            attempt,
            authority,
            ExperimentalWorkflowChildRunCoordinationSourceKind.CREATOR,
        )
        if evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.ABSENT
        ):
            raise ValueError("creator cannot report an absent observation")
        return evidence

    @abstractmethod
    def _create(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        """Perform the configured child Workflow run creation operation."""


class ExperimentalWorkflowChildRunRegistryObserver(ABC):
    """Nominal source for exact child Workflow run registry observations."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "observe" in cls.__dict__:
            raise TypeError(
                "ExperimentalWorkflowChildRunRegistryObserver.observe is "
                "non-overridable"
            )

    @property
    @abstractmethod
    def authority_identity(self) -> WorkflowExternalReferenceIdentity:
        """Return the configured registry observation authority identity."""

    def observe(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        """Validate, observe, and correlate one exact reconciliation query."""
        _validate_inputs(dispatch, attempt, intent)
        if attempt.kind is not (
            ExperimentalWorkflowChildRunCreationAttemptKind.RECONCILIATION
        ):
            raise ValueError("observer requires a reconciliation attempt")
        authority = self.authority_identity
        exact_type(
            authority,
            WorkflowExternalReferenceIdentity,
            "authority_identity",
        )
        evidence = self._observe(
            dispatch=dispatch,
            attempt=attempt,
            intent=intent,
        )
        exact_type(
            evidence,
            ExperimentalWorkflowChildRunCoordinationEvidence,
            "observer evidence",
        )
        _validate_evidence(
            evidence,
            dispatch,
            attempt,
            authority,
            ExperimentalWorkflowChildRunCoordinationSourceKind.REGISTRY_OBSERVER,
        )
        if evidence.status is (
            ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED
        ):
            raise ValueError(
                "registry observer cannot report child Workflow run creation"
            )
        return evidence

    @abstractmethod
    def _observe(
        self,
        *,
        dispatch: ExperimentalWorkflowChildRunCreationDispatch,
        attempt: ExperimentalWorkflowChildRunCreationAttempt,
        intent: ExperimentalWorkflowChildRunIntent,
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        """Observe the preallocated target without creating a Workflow run."""


def _validate_inputs(
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
    intent: ExperimentalWorkflowChildRunIntent,
) -> None:
    exact_type(
        dispatch,
        ExperimentalWorkflowChildRunCreationDispatch,
        "dispatch",
    )
    exact_type(
        attempt,
        ExperimentalWorkflowChildRunCreationAttempt,
        "attempt",
    )
    exact_type(intent, ExperimentalWorkflowChildRunIntent, "intent")
    if (
        attempt.intent_identity != intent.identity
        or attempt.intent_idempotency_identity != intent.idempotency_identity
        or dispatch.intent_identity != intent.identity
        or dispatch.creation_request_identity
        != attempt.creation_request_identity
        or dispatch.permit_identity != attempt.permit_identity
        or dispatch.parent_run_identity != intent.parent_run_identity
        or dispatch.child_subject_identity != intent.child_subject_identity
        or dispatch.expected_child_run_identity
        != attempt.expected_child_run_identity
        or dispatch.expected_child_definition_identity
        != attempt.expected_child_workflow_definition_identity
        or dispatch.expected_child_execution_plan_identity
        != attempt.expected_child_execution_plan_identity
    ):
        raise ValueError("child coordination inputs are inconsistent")
    if (
        attempt.kind
        is ExperimentalWorkflowChildRunCreationAttemptKind.INITIAL_CREATION
        and dispatch.initial_attempt_identity != attempt.identity
    ):
        raise ValueError("initial attempt differs from dispatch claim")


def _validate_evidence(
    evidence: ExperimentalWorkflowChildRunCoordinationEvidence,
    dispatch: ExperimentalWorkflowChildRunCreationDispatch,
    attempt: ExperimentalWorkflowChildRunCreationAttempt,
    authority: WorkflowExternalReferenceIdentity,
    source_kind: ExperimentalWorkflowChildRunCoordinationSourceKind,
) -> None:
    if (
        evidence.dispatch_identity != dispatch.identity
        or evidence.attempt_identity != attempt.identity
        or evidence.attempt_operation_identity != attempt.operation_identity
        or evidence.creation_request_identity
        != dispatch.creation_request_identity
        or evidence.authority_identity != authority
        or evidence.source_kind is not source_kind
    ):
        raise ValueError("child coordination evidence correlation failed")
    if evidence.relation is None:
        return
    relation = evidence.relation
    if relation.creation_request_identity != dispatch.creation_request_identity:
        raise ValueError("child relation request correlation failed")
    if evidence.status in {
        ExperimentalWorkflowChildRunCoordinationEvidenceStatus.CREATED,
        ExperimentalWorkflowChildRunCoordinationEvidenceStatus.EXACT_EXISTING,
    } and (
        relation.preallocated_child_run_identity
        != dispatch.expected_child_run_identity
        or relation.child_definition_identity
        != dispatch.expected_child_definition_identity
        or relation.child_execution_plan_identity
        != dispatch.expected_child_execution_plan_identity
        or relation.parent_run_identity != dispatch.parent_run_identity
        or relation.child_subject_identity != dispatch.child_subject_identity
    ):
        raise ValueError(
            "exact child Workflow run relation does not match dispatch"
        )
