"""Nominal runtime ports for effectful Workflow history and owner records."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass

from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.serialization.enums import StrWireEnum
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.runtime.effectful_task_methods import (
    validate_effectful_task_method_outcome,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
)
from projectkoios.workflow.sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationBounds,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

from .history import EventKind, HistoryEvent, RunAdmitted, RunHistory
from .keys import (
    AuthorizationReference,
    EventKey,
    FailureReference,
    HistoryKey,
    OwnerReference,
    RepositoryReference,
)

_MAX_LOAD_EVENTS: int = 1_000_000


class HistoryLoadStatus(StrWireEnum):
    """Closed run-history load outcomes."""

    ABSENT = "ABSENT"
    LOADED = "LOADED"
    INCOMPATIBLE = "INCOMPATIBLE"
    CORRUPT = "CORRUPT"
    INDETERMINATE = "INDETERMINATE"
    ERROR = "ERROR"


class HistoryAppendStatus(StrWireEnum):
    """Closed run-history append outcomes."""

    APPENDED = "APPENDED"
    IDEMPOTENT = "IDEMPOTENT"
    CONFLICT = "CONFLICT"
    INCOMPATIBLE = "INCOMPATIBLE"
    CORRUPT = "CORRUPT"
    INDETERMINATE = "INDETERMINATE"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True, kw_only=True)
class HistoryLoadResult(BaseTypedRecord):
    """Return one bounded complete run-history load result.

    Parameters
    ----------
    load_status
        Closed run-history load status.
    run_history
        Trusted complete run history only for ``LOADED``.
    failure_reference
        Compact failure reference for failed load statuses.
    """

    load_status: HistoryLoadStatus
    run_history: RunHistory | None
    failure_reference: FailureReference | None

    def __post_init__(self) -> None:
        """Validate the closed load-status payload partition.

        Raises
        ------
        ValueError
            Status, history, and failure fields do not form a valid partition.
        """
        super().__post_init__()
        if self.load_status is HistoryLoadStatus.ABSENT:
            if (
                self.run_history is not None
                or self.failure_reference is not None
            ):
                raise ValueError("ABSENT must not contain history or failure")
        elif self.load_status is HistoryLoadStatus.LOADED:
            if self.run_history is None or self.failure_reference is not None:
                raise ValueError("LOADED requires history and no failure")
        elif self.load_status in {
            HistoryLoadStatus.INCOMPATIBLE,
            HistoryLoadStatus.CORRUPT,
            HistoryLoadStatus.INDETERMINATE,
            HistoryLoadStatus.ERROR,
        }:
            if self.run_history is not None or self.failure_reference is None:
                raise ValueError(
                    "failed load requires failure and no trusted history"
                )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical load-result mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact status, trusted history, and failure reference.
        """
        return {
            "load_status": self.load_status.to_wire(),
            "run_history": self.run_history,
            "failure_reference": self.failure_reference,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> HistoryLoadResult:
        """Construct one load result from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing status, optional history, and optional failure.

        Returns
        -------
        HistoryLoadResult
            Reconstructed closed load result.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or result partition is invalid.
        """
        expected: set[str] = {
            "load_status",
            "run_history",
            "failure_reference",
        }
        if set(values) != expected:
            raise ValueError("history load fields differ from the contract")
        load_status: SerializableValue = values["load_status"]
        run_history: SerializableValue = values["run_history"]
        failure_reference: SerializableValue = values["failure_reference"]
        if type(load_status) is not str:
            raise TypeError("load_status must be a built-in str")
        if run_history is not None and not isinstance(run_history, Mapping):
            raise TypeError("run_history must be a mapping or None")
        if failure_reference is not None and not isinstance(
            failure_reference, Mapping
        ):
            raise TypeError("failure_reference must be a mapping or None")
        return cls(
            load_status=HistoryLoadStatus.from_wire(load_status),
            run_history=(
                None
                if run_history is None
                else RunHistory.from_dict(run_history)
            ),
            failure_reference=(
                None
                if failure_reference is None
                else FailureReference.from_dict(failure_reference)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class HistoryAppendResult(BaseTypedRecord):
    """Return one compare-and-append result.

    Parameters
    ----------
    append_status
        Closed run-history append status.
    history_event
        Trusted acknowledged event for committed statuses.
    failure_reference
        Compact failure reference for failed append statuses.
    """

    append_status: HistoryAppendStatus
    history_event: HistoryEvent | None
    failure_reference: FailureReference | None

    def __post_init__(self) -> None:
        """Validate the closed append-status payload partition.

        Raises
        ------
        ValueError
            Status, event, and failure fields do not form a valid partition.
        """
        super().__post_init__()
        if self.append_status in {
            HistoryAppendStatus.APPENDED,
            HistoryAppendStatus.IDEMPOTENT,
        }:
            if self.history_event is None or self.failure_reference is not None:
                raise ValueError(
                    "committed append requires event and no failure"
                )
        elif self.append_status in {
            HistoryAppendStatus.CONFLICT,
            HistoryAppendStatus.INCOMPATIBLE,
            HistoryAppendStatus.CORRUPT,
            HistoryAppendStatus.INDETERMINATE,
            HistoryAppendStatus.ERROR,
        }:
            if self.history_event is not None or self.failure_reference is None:
                raise ValueError(
                    "failed append requires failure and no trusted event"
                )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical append-result mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact status, trusted event, and failure reference.
        """
        return {
            "append_status": self.append_status.to_wire(),
            "history_event": self.history_event,
            "failure_reference": self.failure_reference,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> HistoryAppendResult:
        """Construct one append result from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing status, optional event, and optional failure.

        Returns
        -------
        HistoryAppendResult
            Reconstructed closed append result.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or result partition is invalid.
        """
        expected: set[str] = {
            "append_status",
            "history_event",
            "failure_reference",
        }
        if set(values) != expected:
            raise ValueError("append result fields differ from the contract")
        append_status: SerializableValue = values["append_status"]
        history_event: SerializableValue = values["history_event"]
        failure_reference: SerializableValue = values["failure_reference"]
        if type(append_status) is not str:
            raise TypeError("append_status must be a built-in str")
        if history_event is not None and not isinstance(history_event, Mapping):
            raise TypeError("history_event must be a mapping or None")
        if failure_reference is not None and not isinstance(
            failure_reference, Mapping
        ):
            raise TypeError("failure_reference must be a mapping or None")
        return cls(
            append_status=HistoryAppendStatus.from_wire(append_status),
            history_event=(
                None
                if history_event is None
                else HistoryEvent.from_dict(history_event)
            ),
            failure_reference=(
                None
                if failure_reference is None
                else FailureReference.from_dict(failure_reference)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RetainedIntent(BaseTypedRecord):
    """Carry one exact owner-retained intent and compact owner reference.

    Parameters
    ----------
    owner_reference
        Opaque immutable owner intent reference.
    intent
        Exact owner-retained SDK intent.
    """

    owner_reference: OwnerReference
    intent: EffectfulTaskMethodIntent

    def __post_init__(self) -> None:
        """Validate the exact retained intent fields."""
        super().__post_init__()

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical retained-intent mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact owner reference and SDK intent.
        """
        return {
            "owner_reference": self.owner_reference,
            "intent": self.intent,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RetainedIntent:
        """Construct a retained intent from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing an owner reference and SDK intent.

        Returns
        -------
        RetainedIntent
            Reconstructed retained intent.

        Raises
        ------
        TypeError
            A represented field is not a mapping.
        ValueError
            The field set or represented record is invalid.
        """
        if set(values) != {"owner_reference", "intent"}:
            raise ValueError("retained intent fields differ from the contract")
        owner_reference: SerializableValue = values["owner_reference"]
        intent: SerializableValue = values["intent"]
        if not isinstance(owner_reference, Mapping):
            raise TypeError("owner_reference must be a mapping")
        if not isinstance(intent, Mapping):
            raise TypeError("intent must be a mapping")
        return cls(
            owner_reference=OwnerReference.from_dict(owner_reference),
            intent=EffectfulTaskMethodIntent.from_dict(intent),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RetainedOutcome(BaseTypedRecord):
    """Carry one exact owner-retained outcome and compact owner reference.

    Parameters
    ----------
    owner_reference
        Opaque immutable owner outcome reference.
    outcome
        Exact owner-retained SDK outcome.
    """

    owner_reference: OwnerReference
    outcome: EffectfulTaskMethodOutcome

    def __post_init__(self) -> None:
        """Validate the exact retained outcome fields."""
        super().__post_init__()

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical retained-outcome mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact owner reference and SDK outcome.
        """
        return {
            "owner_reference": self.owner_reference,
            "outcome": self.outcome,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RetainedOutcome:
        """Construct a retained outcome from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing an owner reference and SDK outcome.

        Returns
        -------
        RetainedOutcome
            Reconstructed retained outcome.

        Raises
        ------
        TypeError
            A represented field is not a mapping.
        ValueError
            The field set or represented record is invalid.
        """
        if set(values) != {"owner_reference", "outcome"}:
            raise ValueError("retained outcome fields differ from the contract")
        owner_reference: SerializableValue = values["owner_reference"]
        outcome: SerializableValue = values["outcome"]
        if not isinstance(owner_reference, Mapping):
            raise TypeError("owner_reference must be a mapping")
        if not isinstance(outcome, Mapping):
            raise TypeError("outcome must be a mapping")
        return cls(
            owner_reference=OwnerReference.from_dict(owner_reference),
            outcome=EffectfulTaskMethodOutcome.from_dict(outcome),
        )


class TaskMethodPreparationDisposition(StrWireEnum):
    """Closed owner-supplied dispositions after durable preparation."""

    NEWLY_REGISTERED_PRISTINE = "NEWLY_REGISTERED_PRISTINE"
    EXISTING_OR_DUPLICATE = "EXISTING_OR_DUPLICATE"
    PRIOR_START_CLAIM = "PRIOR_START_CLAIM"
    PRIOR_EFFECT_ENTRY = "PRIOR_EFFECT_ENTRY"
    PRIOR_OUTCOME = "PRIOR_OUTCOME"
    INDETERMINATE = "INDETERMINATE"


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskMethodPreparationResult(BaseTypedRecord):
    """Carry one retained intent and its durable owner disposition.

    Parameters
    ----------
    retained_intent
        Exact owner-retained intent and opaque owner reference.
    disposition
        Closed owner-supplied start-eligibility disposition.
    """

    retained_intent: RetainedIntent
    disposition: TaskMethodPreparationDisposition

    def __post_init__(self) -> None:
        """Validate the exact nominal preparation fields."""
        super().__post_init__()

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical preparation-result mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact retained intent and closed owner disposition.
        """
        return {
            "retained_intent": self.retained_intent,
            "disposition": self.disposition.to_wire(),
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> TaskMethodPreparationResult:
        """Construct one preparation result from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing the retained intent and owner disposition.

        Returns
        -------
        TaskMethodPreparationResult
            Reconstructed closed preparation result.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or disposition is invalid.
        """
        if set(values) != {"retained_intent", "disposition"}:
            raise ValueError(
                "preparation result fields differ from the contract"
            )
        retained_intent: SerializableValue = values["retained_intent"]
        disposition: SerializableValue = values["disposition"]
        if not isinstance(retained_intent, Mapping):
            raise TypeError("retained_intent must be a mapping")
        if type(disposition) is not str:
            raise TypeError("disposition must be a built-in str")
        return cls(
            retained_intent=RetainedIntent.from_dict(retained_intent),
            disposition=TaskMethodPreparationDisposition.from_wire(disposition),
        )


class StartAuthorizationAdmissionKind(StrWireEnum):
    """Closed final application start-authorization outcomes."""

    ADMITTED = "ADMITTED"
    NOT_ADMITTED_OR_STALE = "NOT_ADMITTED_OR_STALE"
    INDETERMINATE = "INDETERMINATE"


@dataclass(frozen=True, slots=True, kw_only=True)
class StartAuthorizationAdmissionResult(BaseTypedRecord):
    """Return one final non-effecting authorization admission decision.

    Parameters
    ----------
    admission_kind
        Closed final authorization result family.
    run_identity
        Exact Workflow run identity evaluated by the application adapter.
    implementation_binding_content_identity
        Exact plan-owned implementation-binding content identity.
    occurrence_identity
        Exact retained Workflow occurrence identity.
    attempt_identity
        Exact derived Workflow attempt identity.
    intent_content_identity
        Exact retained SDK intent content identity.
    owner_intent_reference
        Exact opaque owner reference for the retained intent.
    authorization_reference
        Exact correlation-only authorization reference.
    """

    admission_kind: StartAuthorizationAdmissionKind
    run_identity: WorkflowRunIdentity
    implementation_binding_content_identity: str
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    intent_content_identity: str
    owner_intent_reference: OwnerReference
    authorization_reference: AuthorizationReference

    def __post_init__(self) -> None:
        """Validate bounded lexical correlation fields.

        Raises
        ------
        TypeError
            A lexical field has the wrong exact type.
        ValueError
            A lexical field is empty or outside its bound.
        """
        super().__post_init__()
        if type(self.implementation_binding_content_identity) is not str:
            raise TypeError(
                "implementation_binding_content_identity must be a built-in str"
            )
        if (
            not self.implementation_binding_content_identity
            or len(self.implementation_binding_content_identity) > 4_096
        ):
            raise ValueError(
                "implementation_binding_content_identity must be nonempty "
                "and bounded"
            )
        if type(self.intent_content_identity) is not str:
            raise TypeError("intent_content_identity must be a built-in str")
        if (
            not self.intent_content_identity
            or len(self.intent_content_identity) > 4_096
        ):
            raise ValueError(
                "intent_content_identity must be nonempty and bounded"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical authorization-admission mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Closed decision and exact bounded correlation identities.
        """
        return {
            "admission_kind": self.admission_kind.to_wire(),
            "run_identity": self.run_identity.value,
            "implementation_binding_content_identity": (
                self.implementation_binding_content_identity
            ),
            "occurrence_identity": self.occurrence_identity,
            "attempt_identity": self.attempt_identity,
            "intent_content_identity": self.intent_content_identity,
            "owner_intent_reference": self.owner_intent_reference,
            "authorization_reference": self.authorization_reference,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> StartAuthorizationAdmissionResult:
        """Construct one final authorization result from a closed mapping.

        Parameters
        ----------
        values
            Mapping containing the result family and exact correlations.

        Returns
        -------
        StartAuthorizationAdmissionResult
            Reconstructed final authorization admission result.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or represented result is invalid.
        """
        expected: set[str] = {
            "admission_kind",
            "run_identity",
            "implementation_binding_content_identity",
            "occurrence_identity",
            "attempt_identity",
            "intent_content_identity",
            "owner_intent_reference",
            "authorization_reference",
        }
        if set(values) != expected:
            raise ValueError(
                "authorization admission fields differ from the contract"
            )
        admission_kind: SerializableValue = values["admission_kind"]
        run_identity: SerializableValue = values["run_identity"]
        implementation_binding_content_identity: SerializableValue = values[
            "implementation_binding_content_identity"
        ]
        occurrence_identity: SerializableValue = values["occurrence_identity"]
        attempt_identity: SerializableValue = values["attempt_identity"]
        intent_content_identity: SerializableValue = values[
            "intent_content_identity"
        ]
        owner_intent_reference: SerializableValue = values[
            "owner_intent_reference"
        ]
        authorization_reference: SerializableValue = values[
            "authorization_reference"
        ]
        if type(admission_kind) is not str:
            raise TypeError("admission_kind must be a built-in str")
        if type(run_identity) is not str:
            raise TypeError("run_identity must be a built-in str")
        if type(implementation_binding_content_identity) is not str:
            raise TypeError(
                "implementation_binding_content_identity must be a built-in str"
            )
        if not isinstance(occurrence_identity, Mapping):
            raise TypeError("occurrence_identity must be a mapping")
        if not isinstance(attempt_identity, Mapping):
            raise TypeError("attempt_identity must be a mapping")
        if type(intent_content_identity) is not str:
            raise TypeError("intent_content_identity must be a built-in str")
        if not isinstance(owner_intent_reference, Mapping):
            raise TypeError("owner_intent_reference must be a mapping")
        if not isinstance(authorization_reference, Mapping):
            raise TypeError("authorization_reference must be a mapping")
        return cls(
            admission_kind=StartAuthorizationAdmissionKind.from_wire(
                admission_kind
            ),
            run_identity=WorkflowRunIdentity(run_identity),
            implementation_binding_content_identity=(
                implementation_binding_content_identity
            ),
            occurrence_identity=WorkflowOccurrenceIdentity.from_dict(
                occurrence_identity
            ),
            attempt_identity=WorkflowAttemptIdentity.from_dict(
                attempt_identity
            ),
            intent_content_identity=intent_content_identity,
            owner_intent_reference=OwnerReference.from_dict(
                owner_intent_reference
            ),
            authorization_reference=AuthorizationReference.from_dict(
                authorization_reference
            ),
        )


class StartAuthorizationAdmitter(ABC):
    """Nominal final non-effecting application authorization boundary."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclasses that replace the final admission operation.

        Parameters
        ----------
        **kwargs
            Standard class-construction keyword arguments.

        Raises
        ------
        TypeError
            A subclass replaces the final public operation.
        """
        super().__init_subclass__(**kwargs)
        if cls.admit is not StartAuthorizationAdmitter.admit:
            raise TypeError(
                "StartAuthorizationAdmitter.admit is non-overridable"
            )

    def admit(
        self,
        *,
        execution_plan: WorkflowExecutionPlan,
        run_identity: WorkflowRunIdentity,
        implementation_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        ),
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_identity: WorkflowAttemptIdentity,
        retained_intent: RetainedIntent,
        authorization_reference: AuthorizationReference,
    ) -> StartAuthorizationAdmissionResult:
        """Evaluate current application grants immediately before start.

        Parameters
        ----------
        execution_plan
            Exact admitted compiler plan owning the implementation binding.
        run_identity
            Exact Workflow run identity.
        implementation_binding
            Exact plan-owned compiler binding.
        occurrence_identity
            Exact retained occurrence identity.
        attempt_identity
            Exact derived attempt identity.
        retained_intent
            Exact owner-retained intent proposed for possible entry.
        authorization_reference
            Opaque correlation-only authorization reference.

        Returns
        -------
        StartAuthorizationAdmissionResult
            Closed current-grant result with exact correlation fields.

        Raises
        ------
        TypeError
            An argument or adapter result has the wrong exact type.
        ValueError
            Plan ownership or result correlation is invalid.
        """
        if type(execution_plan) is not WorkflowExecutionPlan:
            raise TypeError("execution_plan must be WorkflowExecutionPlan")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(implementation_binding) is not (
            WorkflowEffectfulTaskMethodImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowEffectfulTaskMethodImplementationBinding"
            )
        if type(occurrence_identity) is not WorkflowOccurrenceIdentity:
            raise TypeError(
                "occurrence_identity must be WorkflowOccurrenceIdentity"
            )
        if type(attempt_identity) is not WorkflowAttemptIdentity:
            raise TypeError("attempt_identity must be WorkflowAttemptIdentity")
        if type(retained_intent) is not RetainedIntent:
            raise TypeError("retained_intent must be RetainedIntent")
        if type(authorization_reference) is not AuthorizationReference:
            raise TypeError(
                "authorization_reference must be AuthorizationReference"
            )
        if not any(
            candidate is implementation_binding
            for candidate in execution_plan.effectful_task_method_bindings
        ):
            raise ValueError(
                "implementation_binding is not the plan-owned binding"
            )
        intent: EffectfulTaskMethodIntent = retained_intent.intent
        if intent.binding_content_identity != (
            implementation_binding.content_identity
        ):
            raise ValueError("retained intent names another binding")
        if intent.occurrence_identifier != occurrence_identity.value:
            raise ValueError("retained intent names another occurrence")
        if intent.attempt_identifier != attempt_identity.value:
            raise ValueError("retained intent names another attempt")
        result: StartAuthorizationAdmissionResult = self._admit(
            execution_plan=execution_plan,
            run_identity=run_identity,
            implementation_binding=implementation_binding,
            occurrence_identity=occurrence_identity,
            attempt_identity=attempt_identity,
            retained_intent=retained_intent,
            authorization_reference=authorization_reference,
        )
        if type(result) is not StartAuthorizationAdmissionResult:
            raise TypeError(
                "authorization result must be StartAuthorizationAdmissionResult"
            )
        if result.run_identity != run_identity:
            raise ValueError("authorization result names another run")
        if result.implementation_binding_content_identity != (
            implementation_binding.content_identity
        ):
            raise ValueError("authorization result names another binding")
        if result.occurrence_identity != occurrence_identity:
            raise ValueError("authorization result names another occurrence")
        if result.attempt_identity != attempt_identity:
            raise ValueError("authorization result names another attempt")
        if result.intent_content_identity != intent.content_identity:
            raise ValueError("authorization result names another intent")
        if result.owner_intent_reference != retained_intent.owner_reference:
            raise ValueError(
                "authorization result names another owner intent reference"
            )
        if result.authorization_reference != authorization_reference:
            raise ValueError(
                "authorization result names another authorization reference"
            )
        return result

    @abstractmethod
    def _admit(
        self,
        *,
        execution_plan: WorkflowExecutionPlan,
        run_identity: WorkflowRunIdentity,
        implementation_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        ),
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_identity: WorkflowAttemptIdentity,
        retained_intent: RetainedIntent,
        authorization_reference: AuthorizationReference,
    ) -> StartAuthorizationAdmissionResult:
        """Return the application-owned current-grant admission result.

        Parameters
        ----------
        execution_plan
            Exact admitted compiler plan.
        run_identity
            Exact Workflow run identity.
        implementation_binding
            Exact plan-owned compiler binding.
        occurrence_identity
            Exact retained occurrence identity.
        attempt_identity
            Exact derived attempt identity.
        retained_intent
            Exact owner-retained intent proposed for possible entry.
        authorization_reference
            Opaque correlation-only authorization reference.

        Returns
        -------
        StartAuthorizationAdmissionResult
            Candidate result validated by the final public boundary.
        """


class RunHistoryRepository(ABC):
    """Nominal bounded-load and compare-and-append history authority."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclasses that replace final repository operations.

        Parameters
        ----------
        **kwargs
            Standard class-construction keyword arguments.

        Raises
        ------
        TypeError
            A subclass replaces a final public operation.
        """
        super().__init_subclass__(**kwargs)
        for name in ("load", "compare_and_append"):
            if name in cls.__dict__:
                raise TypeError(
                    f"RunHistoryRepository.{name} is non-overridable"
                )

    @property
    @abstractmethod
    def repository_reference(self) -> RepositoryReference:
        """Return this repository authority's stable reference.

        Returns
        -------
        RepositoryReference
            Stable opaque identity of the configured repository authority.
        """

    def load(
        self, *, history_key: HistoryKey, maximum_event_count: int
    ) -> HistoryLoadResult:
        """Load one complete bounded history prefix.

        Parameters
        ----------
        history_key
            Exact requested run-history stream key.
        maximum_event_count
            Positive hard maximum number of returned events.

        Returns
        -------
        HistoryLoadResult
            Closed repository result correlated to this authority.

        Raises
        ------
        TypeError
            An argument, authority property, or adapter result has the wrong
            type.
        ValueError
            A bound or returned history correlation is invalid.
        """
        if type(history_key) is not HistoryKey:
            raise TypeError("history_key must be HistoryKey")
        if type(maximum_event_count) is not int:
            raise TypeError("maximum_event_count must be a built-in int")
        if not 1 <= maximum_event_count <= _MAX_LOAD_EVENTS:
            raise ValueError("maximum_event_count is outside its hard bound")
        repository_reference: RepositoryReference = self.repository_reference
        if type(repository_reference) is not RepositoryReference:
            raise TypeError("repository_reference must be RepositoryReference")
        # Validate the adapter's authority before delegating so a backend cannot
        # return trusted history under an unconfigured repository identity.
        result: HistoryLoadResult = self._load(
            history_key=history_key,
            maximum_event_count=maximum_event_count,
        )
        if type(result) is not HistoryLoadResult:
            raise TypeError("load result must be HistoryLoadResult")
        if result.run_history is not None:
            if result.run_history.history_key != history_key:
                raise ValueError(
                    "loaded history differs from the requested key"
                )
            if result.run_history.repository_reference != repository_reference:
                raise ValueError("loaded history names another repository")
            if len(result.run_history.events) > maximum_event_count:
                raise ValueError("repository exceeded the requested load bound")
        return result

    def compare_and_append(
        self,
        *,
        history_key: HistoryKey,
        expected_head: EventKey | None,
        event: HistoryEvent,
    ) -> HistoryAppendResult:
        """Append one exact event against an expected predecessor key.

        Parameters
        ----------
        history_key
            Exact target stream key.
        expected_head
            Expected predecessor key, or ``None`` for admission.
        event
            Exact event proposed for compare-and-append.

        Returns
        -------
        HistoryAppendResult
            Closed repository acknowledgement or failure.

        Raises
        ------
        TypeError
            An argument, authority property, or adapter result has the wrong
            type.
        ValueError
            Event or acknowledgement correlation is invalid.
        """
        if type(history_key) is not HistoryKey:
            raise TypeError("history_key must be HistoryKey")
        if expected_head is not None and type(expected_head) is not EventKey:
            raise TypeError("expected_head must be EventKey")
        if type(event) is not HistoryEvent:
            raise TypeError("event must be HistoryEvent")
        repository_reference: RepositoryReference = self.repository_reference
        if type(repository_reference) is not RepositoryReference:
            raise TypeError("repository_reference must be RepositoryReference")
        if event.history_key != history_key:
            raise ValueError("event belongs to another history key")
        if event.predecessor != expected_head:
            raise ValueError("event predecessor differs from expected_head")
        # The first event binds the run to this repository authority. Later
        # loads validate the same correlation from the retained admission.
        if event.kind is EventKind.RUN_ADMITTED:
            if type(event.body) is not RunAdmitted:
                raise TypeError("run admission event body must be RunAdmitted")
            admission: RunAdmitted = event.body
            if admission.repository_reference != repository_reference:
                raise ValueError("run admission names another repository")
        result: HistoryAppendResult = self._compare_and_append(
            history_key=history_key,
            expected_head=expected_head,
            event=event,
        )
        if type(result) is not HistoryAppendResult:
            raise TypeError("append result must be HistoryAppendResult")
        if result.history_event is not None and result.history_event != event:
            raise ValueError("append acknowledgement names another event")
        return result

    @abstractmethod
    def _load(
        self, *, history_key: HistoryKey, maximum_event_count: int
    ) -> HistoryLoadResult:
        """Load one history prefix from the configured repository.

        Parameters
        ----------
        history_key
            Exact requested stream key.
        maximum_event_count
            Positive maximum number of returned events.

        Returns
        -------
        HistoryLoadResult
            Adapter-specific closed load result.
        """

    @abstractmethod
    def _compare_and_append(
        self,
        *,
        history_key: HistoryKey,
        expected_head: EventKey | None,
        event: HistoryEvent,
    ) -> HistoryAppendResult:
        """Compare and append in the configured repository.

        Parameters
        ----------
        history_key
            Exact target stream key.
        expected_head
            Expected predecessor key.
        event
            Exact event proposed for append.

        Returns
        -------
        HistoryAppendResult
            Adapter-specific closed append result.
        """


class InputMaterializer(ABC):
    """Nominal pure boundary for bounded pre-attempt input materialization."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclasses that replace final materialization.

        Parameters
        ----------
        **kwargs
            Standard class-construction keyword arguments.

        Raises
        ------
        TypeError
            A subclass replaces the final public operation.
        """
        super().__init_subclass__(**kwargs)
        if "materialize" in cls.__dict__:
            raise TypeError("InputMaterializer.materialize is non-overridable")

    def materialize(
        self,
        *,
        execution_plan: WorkflowExecutionPlan,
        marking_state: CpnMarkingState,
        binding_state: BindingState,
        implementation_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        ),
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_ordinal: int,
        authorization_reference: AuthorizationReference,
    ) -> tuple[WorkflowInlinePayload, ...]:
        """Materialize exact inputs before an attempt identity exists.

        Parameters
        ----------
        execution_plan
            Admitted compiled execution plan.
        marking_state
            Current CPN marking state.
        binding_state
            Exact selected CPN binding state.
        implementation_binding
            Plan-owned compiler binding selected for the occurrence.
        occurrence_identity
            Retained occurrence identity.
        attempt_ordinal
            Proposed nonnegative attempt ordinal.
        authorization_reference
            Opaque separately owned authorization reference.

        Returns
        -------
        tuple[WorkflowInlinePayload, ...]
            Exact ordered bounded payloads matching descriptor contracts.

        Raises
        ------
        TypeError
            An argument or adapter result has the wrong exact type.
        ValueError
            Plan ownership, CPN correlation, contracts, or bounds are invalid.
        """
        if type(execution_plan) is not WorkflowExecutionPlan:
            raise TypeError("execution_plan must be WorkflowExecutionPlan")
        if type(marking_state) is not CpnMarkingState:
            raise TypeError("marking_state must be CpnMarkingState")
        if type(binding_state) is not BindingState:
            raise TypeError("binding_state must be BindingState")
        if type(implementation_binding) is not (
            WorkflowEffectfulTaskMethodImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowEffectfulTaskMethodImplementationBinding"
            )
        if type(occurrence_identity) is not WorkflowOccurrenceIdentity:
            raise TypeError(
                "occurrence_identity must be WorkflowOccurrenceIdentity"
            )
        if type(attempt_ordinal) is not int:
            raise TypeError("attempt_ordinal must be a built-in int")
        if attempt_ordinal < 0:
            raise ValueError("attempt_ordinal must be nonnegative")
        if type(authorization_reference) is not AuthorizationReference:
            raise TypeError(
                "authorization_reference must be AuthorizationReference"
            )
        # Structural equality is insufficient here: only the exact object held
        # by the admitted compiler plan carries plan-membership provenance.
        if not any(
            candidate is implementation_binding
            for candidate in execution_plan.effectful_task_method_bindings
        ):
            raise ValueError(
                "implementation_binding is not the plan-owned binding"
            )
        if (
            binding_state.transition_name
            != implementation_binding.transition_name
        ):
            raise ValueError(
                "binding transition differs from implementation binding"
            )
        if (
            marking_state.marking.definition_name
            != execution_plan.compiled_cpn_definition.definition.name
        ):
            raise ValueError("marking_state belongs to another compiled CPN")
        inputs: tuple[WorkflowInlinePayload, ...] = self._materialize(
            execution_plan=execution_plan,
            marking_state=marking_state,
            binding_state=binding_state,
            implementation_binding=implementation_binding,
            occurrence_identity=occurrence_identity,
            attempt_ordinal=attempt_ordinal,
            authorization_reference=authorization_reference,
        )
        if type(inputs) is not tuple or any(
            type(item) is not WorkflowInlinePayload for item in inputs
        ):
            raise TypeError(
                "materialized inputs must be a tuple of WorkflowInlinePayload"
            )
        # Revalidate every owner-independent payload against the compiler
        # descriptor before witnesses or attempt identities can be constructed.
        contracts: tuple[WorkflowPayloadContract, ...] = (
            implementation_binding.descriptor.input_contracts
        )
        if len(inputs) != len(contracts):
            raise ValueError("materialized inputs differ from descriptor roles")
        for payload, contract in zip(inputs, contracts, strict=True):
            if (
                payload.role != contract.role
                or payload.owner_identity != contract.owner_identity
                or payload.payload_type_identity
                != contract.payload_type_identity
                or payload.schema_identity != contract.schema_identity
                or payload.codec_identity != contract.codec_identity
                or payload.representation_identity
                != contract.representation_identity
                or payload.media_type != contract.media_type
                or payload.byte_length > contract.maximum_byte_length
            ):
                raise ValueError(
                    "materialized input differs from its descriptor contract"
                )
        total_bytes: int = sum(item.byte_length for item in inputs)
        bounds: EffectfulTaskMethodImplementationBounds = (
            implementation_binding.descriptor.bounds
        )
        if len(inputs) > bounds.maximum_input_count:
            raise ValueError(
                "materialized inputs exceed the descriptor count bound"
            )
        if (
            total_bytes > bounds.maximum_input_bytes
            or total_bytes > bounds.maximum_total_bytes
        ):
            raise ValueError(
                "materialized inputs exceed descriptor byte bounds"
            )
        return inputs

    @abstractmethod
    def _materialize(
        self,
        *,
        execution_plan: WorkflowExecutionPlan,
        marking_state: CpnMarkingState,
        binding_state: BindingState,
        implementation_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        ),
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_ordinal: int,
        authorization_reference: AuthorizationReference,
    ) -> tuple[WorkflowInlinePayload, ...]:
        """Return owner-independent payloads for the selected descriptor.

        Parameters
        ----------
        execution_plan, marking_state, binding_state, implementation_binding
            Exact admitted plan and selected CPN implementation context.
        occurrence_identity, attempt_ordinal, authorization_reference
            Retained occurrence and proposed authorized-attempt context.

        Returns
        -------
        tuple[WorkflowInlinePayload, ...]
            Candidate ordered payloads validated by the final public boundary.
        """


class OwnerRecordLoader(ABC):
    """Nominal side-effect-free loader for exact owner-retained records."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclasses that replace final retained-record loads.

        Parameters
        ----------
        **kwargs
            Standard class-construction keyword arguments.

        Raises
        ------
        TypeError
            A subclass replaces a final public operation.
        """
        super().__init_subclass__(**kwargs)
        for name in ("load_intent", "load_outcome"):
            if name in cls.__dict__:
                raise TypeError(f"OwnerRecordLoader.{name} is non-overridable")

    def load_intent(self, *, owner_reference: OwnerReference) -> RetainedIntent:
        """Load one exact retained intent without invoking the owner effect.

        Parameters
        ----------
        owner_reference
            Exact opaque owner intent reference.

        Returns
        -------
        RetainedIntent
            Correlated retained intent record.

        Raises
        ------
        TypeError
            The reference or adapter result has the wrong type.
        ValueError
            The loaded record names another reference.
        """
        if type(owner_reference) is not OwnerReference:
            raise TypeError("owner_reference must be OwnerReference")
        retained: RetainedIntent = self._load_intent(
            owner_reference=owner_reference
        )
        if type(retained) is not RetainedIntent:
            raise TypeError("retained intent must be RetainedIntent")
        if retained.owner_reference != owner_reference:
            raise ValueError("loaded intent reference differs from request")
        return retained

    def load_outcome(
        self, *, owner_reference: OwnerReference
    ) -> RetainedOutcome:
        """Load one exact retained outcome without owner reconciliation.

        Parameters
        ----------
        owner_reference
            Exact opaque owner outcome reference.

        Returns
        -------
        RetainedOutcome
            Correlated retained outcome record.

        Raises
        ------
        TypeError
            The reference or adapter result has the wrong type.
        ValueError
            The loaded record names another reference.
        """
        if type(owner_reference) is not OwnerReference:
            raise TypeError("owner_reference must be OwnerReference")
        retained: RetainedOutcome = self._load_outcome(
            owner_reference=owner_reference
        )
        if type(retained) is not RetainedOutcome:
            raise TypeError("retained outcome must be RetainedOutcome")
        if retained.owner_reference != owner_reference:
            raise ValueError("loaded outcome reference differs from request")
        return retained

    @abstractmethod
    def _load_intent(
        self, *, owner_reference: OwnerReference
    ) -> RetainedIntent:
        """Load one exact owner-retained intent record.

        Parameters
        ----------
        owner_reference
            Exact opaque owner intent reference.

        Returns
        -------
        RetainedIntent
            Candidate retained intent validated by the public boundary.
        """

    @abstractmethod
    def _load_outcome(
        self, *, owner_reference: OwnerReference
    ) -> RetainedOutcome:
        """Load one exact owner-retained outcome record.

        Parameters
        ----------
        owner_reference
            Exact opaque owner outcome reference.

        Returns
        -------
        RetainedOutcome
            Candidate retained outcome validated by the public boundary.
        """


class TaskMethodHost(ABC):
    """Nominal sole owner preparation and possible-entry boundary."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclasses that replace final host operations.

        Parameters
        ----------
        **kwargs
            Standard class-construction keyword arguments.

        Raises
        ------
        TypeError
            A subclass replaces a final public operation.
        """
        super().__init_subclass__(**kwargs)
        for name in ("prepare", "start"):
            if name in cls.__dict__:
                raise TypeError(f"TaskMethodHost.{name} is non-overridable")

    @property
    @abstractmethod
    def implementation_binding(
        self,
    ) -> WorkflowEffectfulTaskMethodImplementationBinding:
        """Return the exact compiler-emitted binding hosted here.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationBinding
            Plan-owned implementation binding configured for this host.
        """

    @property
    @abstractmethod
    def owner_record_loader(self) -> OwnerRecordLoader:
        """Return the side-effect-free retained-record loader.

        Returns
        -------
        OwnerRecordLoader
            Query-only loader for this host's retained records.
        """

    def prepare(
        self,
        *,
        intent: EffectfulTaskMethodIntent,
        authorization_reference: AuthorizationReference,
    ) -> TaskMethodPreparationResult:
        """Durably retain an exact intent and classify start eligibility.

        Parameters
        ----------
        intent
            Exact SDK intent correlated to the hosted compiler binding.
        authorization_reference
            Opaque authorization reference admitted by the owner adapter.

        Returns
        -------
        TaskMethodPreparationResult
            Exact retained intent and closed durable owner disposition.

        Raises
        ------
        TypeError
            An argument, host property, or adapter result has the wrong type.
        ValueError
            Binding or returned-intent correlation is invalid.
        """
        if type(intent) is not EffectfulTaskMethodIntent:
            raise TypeError("intent must be EffectfulTaskMethodIntent")
        if type(authorization_reference) is not AuthorizationReference:
            raise TypeError(
                "authorization_reference must be AuthorizationReference"
            )
        implementation_binding = self.implementation_binding
        if (
            type(implementation_binding)
            is not WorkflowEffectfulTaskMethodImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowEffectfulTaskMethodImplementationBinding"
            )
        if not isinstance(self.owner_record_loader, OwnerRecordLoader):
            raise TypeError("owner_record_loader must be an OwnerRecordLoader")
        if (
            intent.binding_content_identity
            != implementation_binding.content_identity
        ):
            raise ValueError(
                "intent binding differs from host implementation binding"
            )
        # Preparation may persist owner state, so generic binding and loader
        # invariants must fail closed before crossing that owner boundary.
        result: TaskMethodPreparationResult = self._prepare(
            intent=intent, authorization_reference=authorization_reference
        )
        if type(result) is not TaskMethodPreparationResult:
            raise TypeError(
                "preparation result must be TaskMethodPreparationResult"
            )
        if result.retained_intent.intent != intent:
            raise ValueError("retained intent differs from request")
        return result

    def start(
        self,
        *,
        retained_intent: RetainedIntent,
        authorization_reference: AuthorizationReference,
    ) -> RetainedOutcome:
        """Enter at most once under owner authority for one retained intent.

        Parameters
        ----------
        retained_intent
            Exact owner-retained intent returned by ``prepare``.
        authorization_reference
            Opaque authorization reference admitted by the owner adapter.

        Returns
        -------
        RetainedOutcome
            Exact validated retained outcome and compact owner reference.

        Raises
        ------
        TypeError
            An argument, host property, or adapter result has the wrong type.
        ValueError
            The retained binding or returned outcome correlation is invalid.
        """
        if type(retained_intent) is not RetainedIntent:
            raise TypeError("retained_intent must be RetainedIntent")
        if type(authorization_reference) is not AuthorizationReference:
            raise TypeError(
                "authorization_reference must be AuthorizationReference"
            )
        implementation_binding = self.implementation_binding
        if (
            type(implementation_binding)
            is not WorkflowEffectfulTaskMethodImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowEffectfulTaskMethodImplementationBinding"
            )
        if not isinstance(self.owner_record_loader, OwnerRecordLoader):
            raise TypeError("owner_record_loader must be an OwnerRecordLoader")
        if (
            retained_intent.intent.binding_content_identity
            != implementation_binding.content_identity
        ):
            raise ValueError(
                "retained intent binding differs from host "
                "implementation binding"
            )
        # This is the sole possible-entry seam. The binding fence above must run
        # before delegation because post-return validation cannot undo an
        # effect.
        retained: RetainedOutcome = self._start(
            retained_intent=retained_intent,
            authorization_reference=authorization_reference,
        )
        if type(retained) is not RetainedOutcome:
            raise TypeError("retained outcome must be RetainedOutcome")
        # Revalidation is correlation defense only; Workflow does not replace
        # the owner's classification or retain the owner's evidence journal.
        validate_effectful_task_method_outcome(
            binding=implementation_binding,
            intent=retained_intent.intent,
            outcome=retained.outcome,
        )
        return retained

    @abstractmethod
    def _prepare(
        self,
        *,
        intent: EffectfulTaskMethodIntent,
        authorization_reference: AuthorizationReference,
    ) -> TaskMethodPreparationResult:
        """Persist one exact intent and return its durable disposition.

        Parameters
        ----------
        intent
            Exact SDK intent correlated to the hosted binding.
        authorization_reference
            Opaque owner-admitted authorization reference.

        Returns
        -------
        TaskMethodPreparationResult
            Candidate preparation result validated by the public boundary.
        """

    @abstractmethod
    def _start(
        self,
        *,
        retained_intent: RetainedIntent,
        authorization_reference: AuthorizationReference,
    ) -> RetainedOutcome:
        """Invoke or observe owner state and retain one classified outcome.

        Parameters
        ----------
        retained_intent
            Exact owner-retained intent.
        authorization_reference
            Opaque owner-admitted authorization reference.

        Returns
        -------
        RetainedOutcome
            Candidate outcome validated by the public boundary.
        """


__all__: tuple[str, ...] = ()
