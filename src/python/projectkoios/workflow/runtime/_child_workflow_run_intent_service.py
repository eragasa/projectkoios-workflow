"""Retain workflow-backed Task child Workflow run intent."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import final

from ._child_workflow_run_common import exact_type
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationPermitValidationResult,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowChildRunIntentLoadResult,
    ExperimentalWorkflowChildRunIntentRetentionResult,
)


class ExperimentalWorkflowChildRunIntentRepository(ABC):
    """Nominal durable boundary for child Workflow run intents."""

    __slots__ = ()

    @abstractmethod
    def retain(
        self, intent: ExperimentalWorkflowChildRunIntent
    ) -> ExperimentalWorkflowChildRunIntentRetentionResult:
        """Durably retain exact intent or return a closed failure."""

    @abstractmethod
    def load(
        self, intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    ) -> ExperimentalWorkflowChildRunIntentLoadResult:
        """Load one exact retained intent without ambient latest selection."""

    @abstractmethod
    def validate_permit(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> ExperimentalWorkflowChildRunCreationPermitValidationResult:
        """Revalidate exact retained intent before downstream orchestration."""


@final
class ExperimentalWorkflowChildRunIntentService:
    """Expose child orchestration only after exact intent retention."""

    __slots__ = ("_repository",)

    def __init__(
        self, repository: ExperimentalWorkflowChildRunIntentRepository
    ) -> None:
        if not isinstance(
            repository, ExperimentalWorkflowChildRunIntentRepository
        ):
            raise TypeError(
                "repository must implement "
                "ExperimentalWorkflowChildRunIntentRepository"
            )
        self._repository = repository

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowChildRunIntentService is not subclassable"
        )

    def retain(
        self, intent: ExperimentalWorkflowChildRunIntent
    ) -> ExperimentalWorkflowChildRunIntentRetentionResult:
        """Return a creation permit only after durable exact retention."""
        exact_type(intent, ExperimentalWorkflowChildRunIntent, "intent")
        return self._repository.retain(intent)

    def load(
        self, intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    ) -> ExperimentalWorkflowChildRunIntentLoadResult:
        """Load one exact intent through the owned repository."""
        exact_type(
            intent_identity,
            ExperimentalWorkflowChildRunIntentIdentity,
            "intent_identity",
        )
        return self._repository.load(intent_identity)

    def validate_permit(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> ExperimentalWorkflowChildRunCreationPermitValidationResult:
        """Revalidate one exact retained-intent permit."""
        exact_type(
            permit,
            ExperimentalWorkflowChildRunCreationPermit,
            "permit",
        )
        return self._repository.validate_permit(permit)

    def owns_repository(self, repository: object) -> bool:
        """Return whether this service owns the exact repository instance."""
        return repository is self._repository
