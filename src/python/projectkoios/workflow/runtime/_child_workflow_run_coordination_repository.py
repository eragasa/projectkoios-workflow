"""Nominal durable repository port for child coordination evidence."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ._child_workflow_run_coordination_records import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCreationDispatch,
    ExperimentalWorkflowChildRunDispatchLoadResult,
    ExperimentalWorkflowChildRunDispatchRetentionResult,
    ExperimentalWorkflowChildRunEvidenceLoadResult,
    ExperimentalWorkflowChildRunEvidenceRetentionResult,
)
from ._child_workflow_run_creation_records import (
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationRequestIdentity,
)


class ExperimentalWorkflowChildRunCoordinationRepository(ABC):
    """Durably retain pre-effect dispatch and authoritative evidence."""

    __slots__ = ()

    @abstractmethod
    def retain_dispatch(
        self, dispatch: ExperimentalWorkflowChildRunCreationDispatch
    ) -> ExperimentalWorkflowChildRunDispatchRetentionResult:
        """Retain the sole dispatch claim for one creation request."""

    @abstractmethod
    def load_dispatch(
        self,
        request_identity: ExperimentalWorkflowChildRunCreationRequestIdentity,
    ) -> ExperimentalWorkflowChildRunDispatchLoadResult:
        """Load one exact creation-request dispatch claim."""

    @abstractmethod
    def retain_evidence(
        self, evidence: ExperimentalWorkflowChildRunCoordinationEvidence
    ) -> ExperimentalWorkflowChildRunEvidenceRetentionResult:
        """Retain the sole authoritative evidence for one attempt."""

    @abstractmethod
    def load_evidence(
        self,
        attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunEvidenceLoadResult:
        """Load one exact attempt's authoritative evidence."""
