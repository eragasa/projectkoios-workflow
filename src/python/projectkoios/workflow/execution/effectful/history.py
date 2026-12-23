"""Generic append-only history records for effectful Workflow execution."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.firing.result.identity import (
    CpnFiringResultContentIdentity,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.selection.result.identity import (
    CpnSelectionResultContentIdentity,
)
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.enums import StrWireEnum
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodOutcomeKind,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
)

from .keys import (
    HISTORY_CONTRACT_VERSION,
    AuthorizationReference,
    BindingKey,
    EventKey,
    FailureReference,
    HistoryKey,
    OwnerReference,
    RepositoryReference,
    RequestCommitment,
)

_MAX_TRANSITIONS: int = 100_000
_MAX_HISTORY_EVENTS: int = 1_000_000
_SUCCESS_ADMISSION_PREFIX: str = (
    "projectkoios.workflow.effectful-success-admission:1:"
)


class EventKind(StrWireEnum):
    """Closed generic effectful-history event kinds."""

    RUN_ADMITTED = "RUN_ADMITTED"
    ROUTING_COMMITTED = "ROUTING_COMMITTED"
    EFFECTFUL_OCCURRENCE_SELECTED = "EFFECTFUL_OCCURRENCE_SELECTED"
    EFFECTFUL_INTENT_LINKED = "EFFECTFUL_INTENT_LINKED"
    EFFECTFUL_OUTCOME_LINKED = "EFFECTFUL_OUTCOME_LINKED"
    EFFECTFUL_SUCCESS_COMMITTED = "EFFECTFUL_SUCCESS_COMMITTED"
    RUN_SETTLED = "RUN_SETTLED"


class SettlementKind(StrWireEnum):
    """Closed Workflow settlement values for an effectful run."""

    COMPLETED = "COMPLETED"
    QUIESCENT = "QUIESCENT"
    DEADLOCKED = "DEADLOCKED"
    TRANSITION_LIMIT_REACHED = "TRANSITION_LIMIT_REACHED"


@dataclass(frozen=True, slots=True, kw_only=True)
class RunAdmitted(BaseTypedRecord):
    """Fix the immutable authorities and bounds for one run.

    Parameters
    ----------
    run_identity
        Exact admitted Workflow run identity.
    execution_plan_closure_identity
        Exact admitted execution-plan closure identity.
    execution_plan_identity
        Exact admitted execution-plan identity.
    canonical_cpn_definition_identity
        Exact canonical CPN definition identity.
    initial_marking
        Exact initial marking state.
    initial_marking_revision
        Exact zero initial marking revision.
    repository_reference
        Sole generic history repository authority.
    terminal_place_names
        Canonically ordered nonempty terminal-place names.
    maximum_transition_count
        Positive admitted maximum committed transition count.
    contract_version
        Exact pre-durability history contract version.
    """

    run_identity: WorkflowRunIdentity
    execution_plan_closure_identity: WorkflowExecutionPlanClosureIdentity
    execution_plan_identity: WorkflowExecutionPlanIdentity
    canonical_cpn_definition_identity: WorkflowCanonicalCpnDefinitionIdentity
    initial_marking: CpnMarkingState
    initial_marking_revision: int
    repository_reference: RepositoryReference
    terminal_place_names: tuple[CpnPlaceName, ...]
    maximum_transition_count: int
    contract_version: str = HISTORY_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Validate the admitted run and its bounded execution policy.

        Raises
        ------
        TypeError
            A field has the wrong exact type.
        ValueError
            Initial revision, terminal places, transition limit, or version is
            invalid.
        """
        super().__post_init__()
        if self.initial_marking_revision != 0:
            raise ValueError("initial_marking_revision must be zero")
        if not self.terminal_place_names:
            raise ValueError("terminal_place_names must not be empty")
        if len(set(self.terminal_place_names)) != len(
            self.terminal_place_names
        ):
            raise ValueError("terminal_place_names must be unique")
        if self.terminal_place_names != tuple(
            sorted(self.terminal_place_names, key=lambda item: item.value)
        ):
            raise ValueError("terminal_place_names must use canonical order")
        if type(self.maximum_transition_count) is not int:
            raise TypeError("maximum_transition_count must be a built-in int")
        if not 1 <= self.maximum_transition_count <= _MAX_TRANSITIONS:
            raise ValueError("maximum_transition_count must be in 1..100000")
        if self.contract_version != HISTORY_CONTRACT_VERSION:
            raise ValueError("unsupported effectful history contract version")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical run-admission mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact admitted authorities, marking, terminal places, and bounds.
        """
        return {
            "run_identity": self.run_identity.value,
            "execution_plan_closure_identity": (
                self.execution_plan_closure_identity.value
            ),
            "execution_plan_identity": (self.execution_plan_identity.value),
            "canonical_cpn_definition_identity": (
                self.canonical_cpn_definition_identity.value
            ),
            "initial_marking": self.initial_marking,
            "initial_marking_revision": self.initial_marking_revision,
            "repository_reference": self.repository_reference,
            "terminal_place_names": self.terminal_place_names,
            "maximum_transition_count": self.maximum_transition_count,
            "contract_version": self.contract_version,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RunAdmitted:
        """Construct a run admission from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact admission field set.

        Returns
        -------
        RunAdmitted
            Reconstructed immutable run admission.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or admission value is invalid.
        """
        expected: set[str] = {
            "run_identity",
            "execution_plan_closure_identity",
            "execution_plan_identity",
            "canonical_cpn_definition_identity",
            "initial_marking",
            "initial_marking_revision",
            "repository_reference",
            "terminal_place_names",
            "maximum_transition_count",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError("run admission fields differ from the contract")
        run_identity: SerializableValue = values["run_identity"]
        execution_plan_closure_identity: SerializableValue = values[
            "execution_plan_closure_identity"
        ]
        execution_plan_identity: SerializableValue = values[
            "execution_plan_identity"
        ]
        canonical_cpn_definition_identity: SerializableValue = values[
            "canonical_cpn_definition_identity"
        ]
        initial_marking: SerializableValue = values["initial_marking"]
        initial_marking_revision: SerializableValue = values[
            "initial_marking_revision"
        ]
        repository_reference: SerializableValue = values["repository_reference"]
        terminal_place_names: SerializableValue = values["terminal_place_names"]
        maximum_transition_count: SerializableValue = values[
            "maximum_transition_count"
        ]
        contract_version: SerializableValue = values["contract_version"]
        if type(run_identity) is not str:
            raise TypeError("run_identity must be a built-in str")
        if type(execution_plan_closure_identity) is not str:
            raise TypeError(
                "execution_plan_closure_identity must be a built-in str"
            )
        if type(execution_plan_identity) is not str:
            raise TypeError("execution_plan_identity must be a built-in str")
        if type(canonical_cpn_definition_identity) is not str:
            raise TypeError(
                "canonical_cpn_definition_identity must be a built-in str"
            )
        if not isinstance(initial_marking, Mapping):
            raise TypeError("initial_marking must be a mapping")
        if type(initial_marking_revision) is not int:
            raise TypeError("initial_marking_revision must be a built-in int")
        if not isinstance(repository_reference, Mapping):
            raise TypeError("repository_reference must be a mapping")
        if type(terminal_place_names) is not tuple:
            raise TypeError("terminal_place_names must be a tuple")
        decoded_terminal_places: list[CpnPlaceName] = []
        item: SerializableValue
        for item in terminal_place_names:
            if not isinstance(item, Mapping):
                raise TypeError("terminal place names must be mappings")
            decoded_terminal_places.append(CpnPlaceName.from_dict(item))
        if type(maximum_transition_count) is not int:
            raise TypeError("maximum_transition_count must be a built-in int")
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a built-in str")
        return cls(
            run_identity=WorkflowRunIdentity(run_identity),
            execution_plan_closure_identity=WorkflowExecutionPlanClosureIdentity(
                execution_plan_closure_identity
            ),
            execution_plan_identity=WorkflowExecutionPlanIdentity(
                execution_plan_identity
            ),
            canonical_cpn_definition_identity=WorkflowCanonicalCpnDefinitionIdentity(
                canonical_cpn_definition_identity
            ),
            initial_marking=CpnMarkingState.from_dict(initial_marking),
            initial_marking_revision=initial_marking_revision,
            repository_reference=RepositoryReference.from_dict(
                repository_reference
            ),
            terminal_place_names=tuple(decoded_terminal_places),
            maximum_transition_count=maximum_transition_count,
            contract_version=contract_version,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RoutingCommitted(BaseTypedRecord):
    """Retain one deterministic routing firing.

    Parameters
    ----------
    selection_result_identity
        Exact canonical CPN selection content identity.
    firing_result_identity
        Exact canonical CPN firing content identity.
    transition_name
        Exact selected transition name.
    binding_key
        Exact selected binding key.
    predecessor_marking_identifier
        Exact predecessor marking identity.
    predecessor_marking_revision
        Exact predecessor marking revision.
    successor_marking
        Exact successor marking state.
    successor_marking_revision
        Exact contiguous successor revision.
    """

    selection_result_identity: CpnSelectionResultContentIdentity
    firing_result_identity: CpnFiringResultContentIdentity
    transition_name: CpnTransitionName
    binding_key: BindingKey
    predecessor_marking_identifier: CpnMarkingIdentifier
    predecessor_marking_revision: int
    successor_marking: CpnMarkingState
    successor_marking_revision: int

    def __post_init__(self) -> None:
        """Validate one routing commit and its marking revisions.

        Raises
        ------
        TypeError
            A revision field has the wrong type.
        ValueError
            A revision or successor-marking relation is invalid.
        """
        super().__post_init__()
        if type(self.predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if self.predecessor_marking_revision < 0:
            raise ValueError("predecessor_marking_revision must be nonnegative")
        if type(self.successor_marking_revision) is not int:
            raise TypeError("successor_marking_revision must be a built-in int")
        if self.successor_marking_revision < 0:
            raise ValueError("successor_marking_revision must be nonnegative")
        if (
            self.successor_marking_revision
            != self.predecessor_marking_revision + 1
        ):
            raise ValueError("successor marking revision must increment by one")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical routing-commit mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact selection, firing, and predecessor/successor state.
        """
        return {
            "selection_result_identity": self.selection_result_identity.value,
            "firing_result_identity": self.firing_result_identity.value,
            "transition_name": self.transition_name,
            "binding_key": self.binding_key,
            "predecessor_marking_identifier": (
                self.predecessor_marking_identifier
            ),
            "predecessor_marking_revision": (self.predecessor_marking_revision),
            "successor_marking": self.successor_marking,
            "successor_marking_revision": self.successor_marking_revision,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RoutingCommitted:
        """Construct a routing commit from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact routing-commit field set.

        Returns
        -------
        RoutingCommitted
            Reconstructed immutable routing commit.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or commit value is invalid.
        """
        expected: set[str] = {
            "selection_result_identity",
            "firing_result_identity",
            "transition_name",
            "binding_key",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "successor_marking",
            "successor_marking_revision",
        }
        if set(values) != expected:
            raise ValueError("routing commit fields differ from the contract")
        selection_result_identity: SerializableValue = values[
            "selection_result_identity"
        ]
        firing_result_identity: SerializableValue = values[
            "firing_result_identity"
        ]
        transition_name: SerializableValue = values["transition_name"]
        binding_key: SerializableValue = values["binding_key"]
        predecessor_marking_identifier: SerializableValue = values[
            "predecessor_marking_identifier"
        ]
        predecessor_marking_revision: SerializableValue = values[
            "predecessor_marking_revision"
        ]
        successor_marking: SerializableValue = values["successor_marking"]
        successor_marking_revision: SerializableValue = values[
            "successor_marking_revision"
        ]
        if type(selection_result_identity) is not str:
            raise TypeError("selection_result_identity must be a built-in str")
        if type(firing_result_identity) is not str:
            raise TypeError("firing_result_identity must be a built-in str")
        if not isinstance(transition_name, Mapping):
            raise TypeError("transition_name must be a mapping")
        if not isinstance(binding_key, Mapping):
            raise TypeError("binding_key must be a mapping")
        if not isinstance(predecessor_marking_identifier, Mapping):
            raise TypeError("predecessor_marking_identifier must be a mapping")
        if type(predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if not isinstance(successor_marking, Mapping):
            raise TypeError("successor_marking must be a mapping")
        if type(successor_marking_revision) is not int:
            raise TypeError("successor_marking_revision must be a built-in int")
        return cls(
            selection_result_identity=CpnSelectionResultContentIdentity(
                selection_result_identity
            ),
            firing_result_identity=CpnFiringResultContentIdentity(
                firing_result_identity
            ),
            transition_name=CpnTransitionName.from_dict(transition_name),
            binding_key=BindingKey.from_dict(binding_key),
            predecessor_marking_identifier=CpnMarkingIdentifier.from_dict(
                predecessor_marking_identifier
            ),
            predecessor_marking_revision=predecessor_marking_revision,
            successor_marking=CpnMarkingState.from_dict(successor_marking),
            successor_marking_revision=successor_marking_revision,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OccurrenceSelected(BaseTypedRecord):
    """Retain one effectful occurrence without changing the marking.

    Parameters
    ----------
    occurrence_identity
        Deterministic Workflow occurrence identity.
    implementation_binding_content_identity
        Exact compiler binding content identity.
    transition_name
        Exact selected transition name.
    binding_key
        Exact selected binding key.
    predecessor_marking_identifier
        Exact selected predecessor marking identity.
    predecessor_marking_revision
        Exact selected predecessor marking revision.
    occurrence_ordinal
        Zero-based occurrence ordinal in the run history.
    """

    occurrence_identity: WorkflowOccurrenceIdentity
    implementation_binding_content_identity: str
    transition_name: CpnTransitionName
    binding_key: BindingKey
    predecessor_marking_identifier: CpnMarkingIdentifier
    predecessor_marking_revision: int
    occurrence_ordinal: int

    def __post_init__(self) -> None:
        """Validate one selected effectful occurrence.

        Raises
        ------
        TypeError
            A binding identity, revision, or ordinal has the wrong type.
        ValueError
            A lexical field, revision, or ordinal is invalid.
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
                "implementation binding identity must be nonempty and bounded"
            )
        if type(self.predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if self.predecessor_marking_revision < 0:
            raise ValueError("predecessor_marking_revision must be nonnegative")
        if type(self.occurrence_ordinal) is not int:
            raise TypeError("occurrence_ordinal must be a built-in int")
        if self.occurrence_ordinal < 0:
            raise ValueError("occurrence_ordinal must be nonnegative")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical occurrence-selection mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact occurrence preimage and implementation-binding correlation.
        """
        return {
            "occurrence_identity": self.occurrence_identity,
            "implementation_binding_content_identity": (
                self.implementation_binding_content_identity
            ),
            "transition_name": self.transition_name,
            "binding_key": self.binding_key,
            "predecessor_marking_identifier": (
                self.predecessor_marking_identifier
            ),
            "predecessor_marking_revision": (self.predecessor_marking_revision),
            "occurrence_ordinal": self.occurrence_ordinal,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> OccurrenceSelected:
        """Construct an occurrence selection from its closed mapping.

        Parameters
        ----------
        values
            Mapping containing the exact occurrence-selection field set.

        Returns
        -------
        OccurrenceSelected
            Reconstructed immutable occurrence selection.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or selection value is invalid.
        """
        expected: set[str] = {
            "occurrence_identity",
            "implementation_binding_content_identity",
            "transition_name",
            "binding_key",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "occurrence_ordinal",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful occurrence selection fields differ from the contract"
            )
        occurrence_identity: SerializableValue = values["occurrence_identity"]
        implementation_binding_content_identity: SerializableValue = values[
            "implementation_binding_content_identity"
        ]
        transition_name: SerializableValue = values["transition_name"]
        binding_key: SerializableValue = values["binding_key"]
        predecessor_marking_identifier: SerializableValue = values[
            "predecessor_marking_identifier"
        ]
        predecessor_marking_revision: SerializableValue = values[
            "predecessor_marking_revision"
        ]
        occurrence_ordinal: SerializableValue = values["occurrence_ordinal"]
        if not isinstance(occurrence_identity, Mapping):
            raise TypeError("occurrence_identity must be a mapping")
        if type(implementation_binding_content_identity) is not str:
            raise TypeError(
                "implementation_binding_content_identity must be a built-in str"
            )
        if not isinstance(transition_name, Mapping):
            raise TypeError("transition_name must be a mapping")
        if not isinstance(binding_key, Mapping):
            raise TypeError("binding_key must be a mapping")
        if not isinstance(predecessor_marking_identifier, Mapping):
            raise TypeError("predecessor_marking_identifier must be a mapping")
        if type(predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if type(occurrence_ordinal) is not int:
            raise TypeError("occurrence_ordinal must be a built-in int")
        return cls(
            occurrence_identity=WorkflowOccurrenceIdentity.from_dict(
                occurrence_identity
            ),
            implementation_binding_content_identity=implementation_binding_content_identity,
            transition_name=CpnTransitionName.from_dict(transition_name),
            binding_key=BindingKey.from_dict(binding_key),
            predecessor_marking_identifier=CpnMarkingIdentifier.from_dict(
                predecessor_marking_identifier
            ),
            predecessor_marking_revision=predecessor_marking_revision,
            occurrence_ordinal=occurrence_ordinal,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class IntentLinked(BaseTypedRecord):
    """Link one authorized retained intent before possible owner entry.

    Parameters
    ----------
    occurrence_identity
        Exact Workflow occurrence identity.
    attempt_identity
        Exact Workflow attempt identity.
    implementation_binding_content_identity
        Exact compiler binding content identity.
    attempt_ordinal
        Exact attempt ordinal.
    authorization_reference
        Opaque authorization reference.
    request_commitment
        Acyclic request commitment.
    intent_content_identity
        Exact retained SDK intent content identity.
    owner_intent_reference
        Opaque owner intent-record reference.
    """

    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    implementation_binding_content_identity: str
    attempt_ordinal: int
    authorization_reference: AuthorizationReference
    request_commitment: RequestCommitment
    intent_content_identity: str
    owner_intent_reference: OwnerReference

    def __post_init__(self) -> None:
        """Validate one committed generic intent linkage.

        Raises
        ------
        TypeError
            A binding identity, attempt ordinal, or intent identity has the
            wrong type.
        ValueError
            A lexical field or attempt ordinal is invalid.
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
                "implementation binding identity must be nonempty and bounded"
            )
        if type(self.attempt_ordinal) is not int:
            raise TypeError("attempt_ordinal must be a built-in int")
        if self.attempt_ordinal < 0:
            raise ValueError("attempt_ordinal must be nonnegative")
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
        """Return the canonical intent-link mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact attempt, request, authorization, and owner references.
        """
        return {
            "occurrence_identity": self.occurrence_identity,
            "attempt_identity": self.attempt_identity,
            "implementation_binding_content_identity": (
                self.implementation_binding_content_identity
            ),
            "attempt_ordinal": self.attempt_ordinal,
            "authorization_reference": (self.authorization_reference),
            "request_commitment": (self.request_commitment),
            "intent_content_identity": self.intent_content_identity,
            "owner_intent_reference": (self.owner_intent_reference),
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> IntentLinked:
        """Construct an intent link from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact intent-link field set.

        Returns
        -------
        IntentLinked
            Reconstructed immutable intent linkage.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or linkage value is invalid.
        """
        expected: set[str] = {
            "occurrence_identity",
            "attempt_identity",
            "implementation_binding_content_identity",
            "attempt_ordinal",
            "authorization_reference",
            "request_commitment",
            "intent_content_identity",
            "owner_intent_reference",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful intent link fields differ from the contract"
            )
        occurrence_identity: SerializableValue = values["occurrence_identity"]
        attempt_identity: SerializableValue = values["attempt_identity"]
        implementation_binding_content_identity: SerializableValue = values[
            "implementation_binding_content_identity"
        ]
        attempt_ordinal: SerializableValue = values["attempt_ordinal"]
        authorization_reference: SerializableValue = values[
            "authorization_reference"
        ]
        request_commitment: SerializableValue = values["request_commitment"]
        intent_content_identity: SerializableValue = values[
            "intent_content_identity"
        ]
        owner_intent_reference: SerializableValue = values[
            "owner_intent_reference"
        ]
        if type(implementation_binding_content_identity) is not str:
            raise TypeError(
                "implementation_binding_content_identity must be a built-in str"
            )
        if type(attempt_ordinal) is not int:
            raise TypeError("attempt_ordinal must be a built-in int")
        if type(intent_content_identity) is not str:
            raise TypeError("intent_content_identity must be a built-in str")
        if not isinstance(occurrence_identity, Mapping):
            raise TypeError("occurrence_identity must be a mapping")
        if not isinstance(attempt_identity, Mapping):
            raise TypeError("attempt_identity must be a mapping")
        if not isinstance(authorization_reference, Mapping):
            raise TypeError("authorization_reference must be a mapping")
        if not isinstance(request_commitment, Mapping):
            raise TypeError("request_commitment must be a mapping")
        if not isinstance(owner_intent_reference, Mapping):
            raise TypeError("owner_intent_reference must be a mapping")
        return cls(
            occurrence_identity=WorkflowOccurrenceIdentity.from_dict(
                occurrence_identity
            ),
            attempt_identity=WorkflowAttemptIdentity.from_dict(
                attempt_identity
            ),
            implementation_binding_content_identity=implementation_binding_content_identity,
            attempt_ordinal=attempt_ordinal,
            authorization_reference=AuthorizationReference.from_dict(
                authorization_reference
            ),
            request_commitment=RequestCommitment.from_dict(request_commitment),
            intent_content_identity=intent_content_identity,
            owner_intent_reference=OwnerReference.from_dict(
                owner_intent_reference
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OutcomeLinked(BaseTypedRecord):
    """Link one exact retained outcome without owner evidence bodies.

    Parameters
    ----------
    occurrence_identity
        Exact Workflow occurrence identity.
    attempt_identity
        Exact Workflow attempt identity.
    intent_content_identity
        Exact retained SDK intent content identity.
    outcome_content_identity
        Exact retained SDK outcome content identity.
    owner_outcome_reference
        Opaque immutable owner outcome reference.
    outcome_kind
        One of the five existing SDK effectful outcome kinds.
    """

    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    intent_content_identity: str
    outcome_content_identity: str
    owner_outcome_reference: OwnerReference
    outcome_kind: EffectfulTaskMethodOutcomeKind

    def __post_init__(self) -> None:
        """Validate one committed generic outcome linkage.

        Raises
        ------
        TypeError
            An intent or outcome identity has the wrong type.
        ValueError
            An intent or outcome identity is empty or unbounded.
        """
        super().__post_init__()
        if type(self.intent_content_identity) is not str:
            raise TypeError("intent_content_identity must be a built-in str")
        if (
            not self.intent_content_identity
            or len(self.intent_content_identity) > 4_096
        ):
            raise ValueError(
                "intent_content_identity must be nonempty and bounded"
            )
        if type(self.outcome_content_identity) is not str:
            raise TypeError("outcome_content_identity must be a built-in str")
        if (
            not self.outcome_content_identity
            or len(self.outcome_content_identity) > 4_096
        ):
            raise ValueError(
                "outcome_content_identity must be nonempty and bounded"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical outcome-link mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact attempt, outcome, owner reference, and outcome kind.
        """
        return {
            "occurrence_identity": self.occurrence_identity,
            "attempt_identity": self.attempt_identity,
            "intent_content_identity": self.intent_content_identity,
            "outcome_content_identity": self.outcome_content_identity,
            "owner_outcome_reference": (self.owner_outcome_reference),
            "outcome_kind": self.outcome_kind.to_wire(),
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> OutcomeLinked:
        """Construct an outcome link from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact outcome-link field set.

        Returns
        -------
        OutcomeLinked
            Reconstructed immutable outcome linkage.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or linkage value is invalid.
        """
        expected: set[str] = {
            "occurrence_identity",
            "attempt_identity",
            "intent_content_identity",
            "outcome_content_identity",
            "owner_outcome_reference",
            "outcome_kind",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful outcome link fields differ from the contract"
            )
        occurrence_identity: SerializableValue = values["occurrence_identity"]
        attempt_identity: SerializableValue = values["attempt_identity"]
        intent_content_identity: SerializableValue = values[
            "intent_content_identity"
        ]
        outcome_content_identity: SerializableValue = values[
            "outcome_content_identity"
        ]
        owner_outcome_reference: SerializableValue = values[
            "owner_outcome_reference"
        ]
        outcome_kind: SerializableValue = values["outcome_kind"]
        if not isinstance(occurrence_identity, Mapping):
            raise TypeError("occurrence_identity must be a mapping")
        if not isinstance(attempt_identity, Mapping):
            raise TypeError("attempt_identity must be a mapping")
        if type(intent_content_identity) is not str:
            raise TypeError("intent_content_identity must be a built-in str")
        if type(outcome_content_identity) is not str:
            raise TypeError("outcome_content_identity must be a built-in str")
        if not isinstance(owner_outcome_reference, Mapping):
            raise TypeError("owner_outcome_reference must be a mapping")
        if type(outcome_kind) is not str:
            raise TypeError("outcome_kind must be a built-in str")
        return cls(
            occurrence_identity=WorkflowOccurrenceIdentity.from_dict(
                occurrence_identity
            ),
            attempt_identity=WorkflowAttemptIdentity.from_dict(
                attempt_identity
            ),
            intent_content_identity=intent_content_identity,
            outcome_content_identity=outcome_content_identity,
            owner_outcome_reference=OwnerReference.from_dict(
                owner_outcome_reference
            ),
            outcome_kind=EffectfulTaskMethodOutcomeKind.from_wire(outcome_kind),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class SuccessCommitted(BaseTypedRecord):
    """Retain admitted success and its deterministic CPN successor.

    Parameters
    ----------
    occurrence_identity
        Exact successful occurrence identity.
    attempt_identity
        Exact successful attempt identity.
    outcome_content_identity
        Exact successful owner outcome content identity.
    success_admission_identity
        Exact generic success-admission identity.
    firing_result_identity
        Exact canonical CPN firing identity.
    predecessor_marking_identifier
        Exact predecessor marking identity.
    predecessor_marking_revision
        Exact predecessor marking revision.
    successor_marking
        Exact successor marking state.
    successor_marking_revision
        Exact contiguous successor revision.
    """

    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    outcome_content_identity: str
    success_admission_identity: str
    firing_result_identity: CpnFiringResultContentIdentity
    predecessor_marking_identifier: CpnMarkingIdentifier
    predecessor_marking_revision: int
    successor_marking: CpnMarkingState
    successor_marking_revision: int

    def __post_init__(self) -> None:
        """Validate one successful effectful CPN commit.

        Raises
        ------
        TypeError
            A lexical or revision field has the wrong type.
        ValueError
            A lexical field, revision, or successor relation is invalid.
        """
        super().__post_init__()
        if type(self.outcome_content_identity) is not str:
            raise TypeError("outcome_content_identity must be a built-in str")
        if (
            not self.outcome_content_identity
            or len(self.outcome_content_identity) > 4_096
        ):
            raise ValueError(
                "outcome_content_identity must be nonempty and bounded"
            )
        if type(self.success_admission_identity) is not str:
            raise TypeError("success_admission_identity must be a built-in str")
        if (
            not self.success_admission_identity
            or len(self.success_admission_identity) > 4_096
        ):
            raise ValueError(
                "success_admission_identity must be nonempty and bounded"
            )
        if type(self.predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if self.predecessor_marking_revision < 0:
            raise ValueError("predecessor_marking_revision must be nonnegative")
        if type(self.successor_marking_revision) is not int:
            raise TypeError("successor_marking_revision must be a built-in int")
        if self.successor_marking_revision < 0:
            raise ValueError("successor_marking_revision must be nonnegative")
        if (
            self.successor_marking_revision
            != self.predecessor_marking_revision + 1
        ):
            raise ValueError("successor marking revision must increment by one")

    @classmethod
    def derive_admission_identity(
        cls,
        *,
        implementation_binding_content_identity: str,
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_identity: WorkflowAttemptIdentity,
        outcome_content_identity: str,
    ) -> str:
        """Derive the exact identity of one admitted successful result.

        Parameters
        ----------
        implementation_binding_content_identity
            Exact compiler binding content identity.
        occurrence_identity
            Exact retained Workflow occurrence identity.
        attempt_identity
            Exact retained Workflow attempt identity.
        outcome_content_identity
            Exact validated SDK outcome content identity.

        Returns
        -------
        str
            Versioned deterministic success-admission identity.

        Raises
        ------
        TypeError
            A lexical or nominal preimage component has the wrong type.
        ValueError
            A lexical preimage component is empty or unbounded.
        """
        if type(implementation_binding_content_identity) is not str:
            raise TypeError(
                "implementation_binding_content_identity must be a built-in str"
            )
        if (
            not implementation_binding_content_identity
            or len(implementation_binding_content_identity) > 4_096
        ):
            raise ValueError(
                "implementation binding identity must be nonempty and bounded"
            )
        if type(occurrence_identity) is not WorkflowOccurrenceIdentity:
            raise TypeError(
                "occurrence_identity must be WorkflowOccurrenceIdentity"
            )
        if type(attempt_identity) is not WorkflowAttemptIdentity:
            raise TypeError("attempt_identity must be WorkflowAttemptIdentity")
        if type(outcome_content_identity) is not str:
            raise TypeError("outcome_content_identity must be a built-in str")
        if (
            not outcome_content_identity
            or len(outcome_content_identity) > 4_096
        ):
            raise ValueError(
                "outcome_content_identity must be nonempty and bounded"
            )
        # The admitted identity binds success to the exact compiler route and
        # retained attempt without copying owner payload material into history.
        serializer: TypedJsonMappingSerializer = TypedJsonMappingSerializer()
        digest: str = hashlib.sha256(
            serializer.serialize(
                record={
                    "implementation_binding_content_identity": (
                        implementation_binding_content_identity
                    ),
                    "occurrence_identity": occurrence_identity.value,
                    "attempt_identity": attempt_identity.value,
                    "outcome_content_identity": outcome_content_identity,
                    "history_contract_version": HISTORY_CONTRACT_VERSION,
                }
            )
        ).hexdigest()
        return _SUCCESS_ADMISSION_PREFIX + digest

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical success-commit mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact successful outcome and CPN predecessor/successor state.
        """
        return {
            "occurrence_identity": self.occurrence_identity,
            "attempt_identity": self.attempt_identity,
            "outcome_content_identity": self.outcome_content_identity,
            "success_admission_identity": self.success_admission_identity,
            "firing_result_identity": self.firing_result_identity.value,
            "predecessor_marking_identifier": (
                self.predecessor_marking_identifier
            ),
            "predecessor_marking_revision": (self.predecessor_marking_revision),
            "successor_marking": self.successor_marking,
            "successor_marking_revision": self.successor_marking_revision,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> SuccessCommitted:
        """Construct a success commit from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact success-commit field set.

        Returns
        -------
        SuccessCommitted
            Reconstructed immutable successful commit.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or commit value is invalid.
        """
        expected: set[str] = {
            "occurrence_identity",
            "attempt_identity",
            "outcome_content_identity",
            "success_admission_identity",
            "firing_result_identity",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "successor_marking",
            "successor_marking_revision",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful success commit fields differ from the contract"
            )
        occurrence_identity: SerializableValue = values["occurrence_identity"]
        attempt_identity: SerializableValue = values["attempt_identity"]
        outcome_content_identity: SerializableValue = values[
            "outcome_content_identity"
        ]
        success_admission_identity: SerializableValue = values[
            "success_admission_identity"
        ]
        firing_result_identity: SerializableValue = values[
            "firing_result_identity"
        ]
        predecessor_marking_identifier: SerializableValue = values[
            "predecessor_marking_identifier"
        ]
        predecessor_marking_revision: SerializableValue = values[
            "predecessor_marking_revision"
        ]
        successor_marking: SerializableValue = values["successor_marking"]
        successor_marking_revision: SerializableValue = values[
            "successor_marking_revision"
        ]
        if not isinstance(occurrence_identity, Mapping):
            raise TypeError("occurrence_identity must be a mapping")
        if not isinstance(attempt_identity, Mapping):
            raise TypeError("attempt_identity must be a mapping")
        if type(outcome_content_identity) is not str:
            raise TypeError("outcome_content_identity must be a built-in str")
        if type(success_admission_identity) is not str:
            raise TypeError("success_admission_identity must be a built-in str")
        if type(firing_result_identity) is not str:
            raise TypeError("firing_result_identity must be a built-in str")
        if not isinstance(predecessor_marking_identifier, Mapping):
            raise TypeError("predecessor_marking_identifier must be a mapping")
        if type(predecessor_marking_revision) is not int:
            raise TypeError(
                "predecessor_marking_revision must be a built-in int"
            )
        if not isinstance(successor_marking, Mapping):
            raise TypeError("successor_marking must be a mapping")
        if type(successor_marking_revision) is not int:
            raise TypeError("successor_marking_revision must be a built-in int")
        return cls(
            occurrence_identity=WorkflowOccurrenceIdentity.from_dict(
                occurrence_identity
            ),
            attempt_identity=WorkflowAttemptIdentity.from_dict(
                attempt_identity
            ),
            outcome_content_identity=outcome_content_identity,
            success_admission_identity=success_admission_identity,
            firing_result_identity=CpnFiringResultContentIdentity(
                firing_result_identity
            ),
            predecessor_marking_identifier=CpnMarkingIdentifier.from_dict(
                predecessor_marking_identifier
            ),
            predecessor_marking_revision=predecessor_marking_revision,
            successor_marking=CpnMarkingState.from_dict(successor_marking),
            successor_marking_revision=successor_marking_revision,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RunSettled(BaseTypedRecord):
    """Retain deterministic terminal classification for one run.

    Parameters
    ----------
    settlement_kind
        Closed terminal classification.
    marking_identifier
        Exact terminal marking identity.
    marking_revision
        Exact terminal marking revision.
    transition_count
        Reconstructed committed transition count.
    maximum_transition_count
        Admitted maximum transition count.
    failure_reference
        Optional compact scheduling-failure reference.
    """

    settlement_kind: SettlementKind
    marking_identifier: CpnMarkingIdentifier
    marking_revision: int
    transition_count: int
    maximum_transition_count: int
    failure_reference: FailureReference | None = None

    def __post_init__(self) -> None:
        """Validate one terminal run classification.

        Raises
        ------
        TypeError
            A marking revision or transition-count field has the wrong type.
        ValueError
            A marking revision, count, limit, or settlement is invalid.
        """
        super().__post_init__()
        if type(self.marking_revision) is not int:
            raise TypeError("marking_revision must be a built-in int")
        if self.marking_revision < 0:
            raise ValueError("marking_revision must be nonnegative")
        if type(self.transition_count) is not int:
            raise TypeError("transition_count must be a built-in int")
        if self.transition_count < 0:
            raise ValueError("transition_count must be nonnegative")
        if type(self.maximum_transition_count) is not int:
            raise TypeError("maximum_transition_count must be a built-in int")
        if not 1 <= self.maximum_transition_count <= _MAX_TRANSITIONS:
            raise ValueError("maximum_transition_count must be in 1..100000")
        if self.transition_count > self.maximum_transition_count:
            raise ValueError(
                "transition_count exceeds maximum_transition_count"
            )
        if (
            self.settlement_kind is SettlementKind.TRANSITION_LIMIT_REACHED
            and self.transition_count != self.maximum_transition_count
        ):
            raise ValueError(
                "TRANSITION_LIMIT_REACHED requires the exact admitted bound"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical run-settlement mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact settlement, marking, transition count, and failure reference.
        """
        return {
            "settlement_kind": self.settlement_kind.to_wire(),
            "marking_identifier": self.marking_identifier,
            "marking_revision": self.marking_revision,
            "transition_count": self.transition_count,
            "maximum_transition_count": self.maximum_transition_count,
            "failure_reference": self.failure_reference,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RunSettled:
        """Construct a run settlement from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact settlement field set.

        Returns
        -------
        RunSettled
            Reconstructed immutable run settlement.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set or settlement value is invalid.
        """
        expected: set[str] = {
            "settlement_kind",
            "marking_identifier",
            "marking_revision",
            "transition_count",
            "maximum_transition_count",
            "failure_reference",
        }
        if set(values) != expected:
            raise ValueError("run settlement fields differ from the contract")
        settlement_kind: SerializableValue = values["settlement_kind"]
        marking_identifier: SerializableValue = values["marking_identifier"]
        marking_revision: SerializableValue = values["marking_revision"]
        transition_count: SerializableValue = values["transition_count"]
        maximum_transition_count: SerializableValue = values[
            "maximum_transition_count"
        ]
        failure_reference: SerializableValue = values["failure_reference"]
        if type(settlement_kind) is not str:
            raise TypeError("settlement_kind must be a built-in str")
        if not isinstance(marking_identifier, Mapping):
            raise TypeError("marking_identifier must be a mapping")
        if type(marking_revision) is not int:
            raise TypeError("marking_revision must be a built-in int")
        if type(transition_count) is not int:
            raise TypeError("transition_count must be a built-in int")
        if type(maximum_transition_count) is not int:
            raise TypeError("maximum_transition_count must be a built-in int")
        if failure_reference is not None and not isinstance(
            failure_reference, Mapping
        ):
            raise TypeError("failure_reference must be a mapping or None")
        return cls(
            settlement_kind=SettlementKind.from_wire(settlement_kind),
            marking_identifier=CpnMarkingIdentifier.from_dict(
                marking_identifier
            ),
            marking_revision=marking_revision,
            transition_count=transition_count,
            maximum_transition_count=maximum_transition_count,
            failure_reference=(
                None
                if failure_reference is None
                else FailureReference.from_dict(failure_reference)
            ),
        )


type EventBody = (
    RunAdmitted
    | RoutingCommitted
    | OccurrenceSelected
    | IntentLinked
    | OutcomeLinked
    | SuccessCommitted
    | RunSettled
)

_BODY_TYPES: dict[EventKind, type[EventBody]] = {
    EventKind.RUN_ADMITTED: RunAdmitted,
    EventKind.ROUTING_COMMITTED: (RoutingCommitted),
    EventKind.EFFECTFUL_OCCURRENCE_SELECTED: (OccurrenceSelected),
    EventKind.EFFECTFUL_INTENT_LINKED: (IntentLinked),
    EventKind.EFFECTFUL_OUTCOME_LINKED: (OutcomeLinked),
    EventKind.EFFECTFUL_SUCCESS_COMMITTED: (SuccessCommitted),
    EventKind.RUN_SETTLED: RunSettled,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class HistoryEvent(BaseTypedRecord):
    """Envelope one event in a complete predecessor-linked history stream.

    Parameters
    ----------
    history_key
        Exact owning history stream key.
    sequence
        Contiguous event sequence.
    predecessor
        Exact predecessor event key.
    kind
        Closed event kind.
    body
        Exact semantic body matching the event kind.
    contract_version
        Exact pre-durability history contract version.

    Attributes
    ----------
    key
        Deterministic event key derived from the complete semantic preimage.
    """

    key: EventKey = field(init=False)
    history_key: HistoryKey
    sequence: int
    predecessor: EventKey | None
    kind: EventKind
    body: EventBody
    contract_version: str = HISTORY_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Validate envelope correlation and derive its event key.

        Raises
        ------
        TypeError
            Sequence, body kind, or contract version has the wrong type.
        ValueError
            Sequence, predecessor, version, or represented event key is invalid.
        """
        super().__post_init__()
        if type(self.sequence) is not int:
            raise TypeError("sequence must be a built-in int")
        if self.sequence < 0:
            raise ValueError("sequence must be nonnegative")
        expected_type: type[EventBody] = _BODY_TYPES[self.kind]
        if type(self.body) is not expected_type:
            raise TypeError(
                f"{self.kind.value} body must be {expected_type.__name__}"
            )
        if self.sequence == 0 and self.predecessor is not None:
            raise ValueError("the first event must not have a predecessor")
        if self.sequence > 0 and self.predecessor is None:
            raise ValueError("non-first events require a predecessor")
        if self.contract_version != HISTORY_CONTRACT_VERSION:
            raise ValueError("unsupported effectful history contract version")
        object.__setattr__(
            self,
            "key",
            self.history_key.event(
                sequence=self.sequence,
                predecessor=self.predecessor,
                kind=self.kind.to_wire(),
                body=self.body.to_dict(),
            ),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical history-event envelope mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact stream key, sequence, predecessor, kind, body, and event key.
        """
        return {
            "key": self.key,
            "history_key": self.history_key,
            "sequence": self.sequence,
            "predecessor": self.predecessor,
            "kind": self.kind.to_wire(),
            "body": self.body,
            "contract_version": self.contract_version,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> HistoryEvent:
        """Construct a history event from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact event-envelope field set.

        Returns
        -------
        HistoryEvent
            Reconstructed immutable history event.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set, body kind, or event key is invalid.
        """
        expected: set[str] = {
            "key",
            "history_key",
            "sequence",
            "predecessor",
            "kind",
            "body",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful history event fields differ from the contract"
            )
        represented_key: SerializableValue = values["key"]
        history_key: SerializableValue = values["history_key"]
        sequence: SerializableValue = values["sequence"]
        predecessor: SerializableValue = values["predecessor"]
        represented_kind: SerializableValue = values["kind"]
        body: SerializableValue = values["body"]
        contract_version: SerializableValue = values["contract_version"]
        if not isinstance(represented_key, Mapping):
            raise TypeError("key must be a mapping")
        if not isinstance(history_key, Mapping):
            raise TypeError("history_key must be a mapping")
        if type(sequence) is not int:
            raise TypeError("sequence must be a built-in int")
        if predecessor is not None and not isinstance(predecessor, Mapping):
            raise TypeError("predecessor must be a mapping or None")
        if type(represented_kind) is not str:
            raise TypeError("kind must be a built-in str")
        if not isinstance(body, Mapping):
            raise TypeError("body must be a mapping")
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a built-in str")
        kind: EventKind = EventKind.from_wire(represented_kind)
        body_type: type[EventBody] = _BODY_TYPES[kind]
        event: HistoryEvent = cls(
            history_key=HistoryKey.from_dict(history_key),
            sequence=sequence,
            predecessor=(
                None if predecessor is None else EventKey.from_dict(predecessor)
            ),
            kind=kind,
            body=body_type.from_dict(body),
            contract_version=contract_version,
        )
        if event.key != EventKey.from_dict(represented_key):
            raise ValueError("event key differs from semantic content")
        return event


@dataclass(frozen=True, slots=True, kw_only=True)
class RunHistory(BaseTypedRecord):
    """Retain and validate one complete generic effectful run-history prefix.

    Parameters
    ----------
    history_key
        Exact owning stream key.
    repository_reference
        Sole repository authority admitted for the stream.
    events
        Complete ordered predecessor-linked event tuple.
    contract_version
        Exact pre-durability history contract version.
    """

    history_key: HistoryKey
    repository_reference: RepositoryReference
    events: tuple[HistoryEvent, ...]
    contract_version: str = HISTORY_CONTRACT_VERSION

    def __post_init__(self) -> None:
        """Validate the complete append-only history prefix.

        Raises
        ------
        TypeError
            The event tuple contains an invalid body type.
        ValueError
            Stream ownership, chain structure, or event semantics are invalid.
        """
        super().__post_init__()
        if not self.events:
            raise ValueError("history must contain RUN_ADMITTED")
        if len(self.events) > _MAX_HISTORY_EVENTS:
            raise ValueError("history exceeds its event-count bound")
        if self.contract_version != HISTORY_CONTRACT_VERSION:
            raise ValueError("unsupported effectful history contract version")
        self._validate_chain()
        self._validate_semantics()

    @property
    def head_key(self) -> EventKey:
        """Return the exact retained head event key.

        Returns
        -------
        EventKey
            Key of the final event in this verified nonempty history.
        """
        return self.events[-1].key

    @property
    def admission(self) -> RunAdmitted:
        """Return the exact run-admission body.

        Returns
        -------
        RunAdmitted
            First event body after exact nominal validation.

        Raises
        ------
        TypeError
            The first event body is not an exact ``RunAdmitted``.
        """
        body: EventBody = self.events[0].body
        if type(body) is not RunAdmitted:
            raise TypeError("first event body must be RunAdmitted")
        return body

    def _validate_chain(self) -> None:
        """Validate stream ownership, sequence, and predecessor linkage.

        Raises
        ------
        ValueError
            An event belongs to another stream or breaks contiguous linkage.
        """
        predecessor: EventKey | None = None
        sequence: int
        event: HistoryEvent
        for sequence, event in enumerate(self.events):
            if event.history_key != self.history_key:
                raise ValueError("event belongs to another history stream")
            if event.sequence != sequence:
                raise ValueError("event sequence is not contiguous")
            if event.predecessor != predecessor:
                raise ValueError("event predecessor chain is inconsistent")
            predecessor = event.key

    def _validate_semantics(self) -> None:
        """Replay pure event invariants without invoking external owners.

        Raises
        ------
        TypeError
            An event body has the wrong exact nominal type.
        ValueError
            Event ordering, identity, correlation, or transition bounds fail.
        """
        first: HistoryEvent = self.events[0]
        if first.kind is not EventKind.RUN_ADMITTED:
            raise ValueError("history must begin with RUN_ADMITTED")
        admission: RunAdmitted = self.admission
        expected_stream: HistoryKey = HistoryKey.from_run(
            run=admission.run_identity
        )
        if self.history_key != expected_stream:
            raise ValueError("history stream differs from admission run")
        if self.repository_reference != admission.repository_reference:
            raise ValueError(
                "history repository reference differs from run admission"
            )

        # Reconstruct only the compact state needed to validate the log. This
        # fold never schedules a binding, invokes an owner, or mutates a CPN.
        marking_identity: CpnMarkingIdentifier = (
            admission.initial_marking.marking.identifier
        )
        marking_revision: int = admission.initial_marking_revision
        transition_count: int = 0
        occurrence_count: int = 0
        pending_occurrence: OccurrenceSelected | None = None
        pending_intent: IntentLinked | None = None
        pending_outcome: OutcomeLinked | None = None
        attempt_counts: dict[WorkflowOccurrenceIdentity, int] = {}
        index: int
        event: HistoryEvent

        for index, event in enumerate(self.events[1:], start=1):
            body: EventBody = event.body
            # Settlement wins once the committed count reaches the admission
            # bound. Rejecting before event dispatch prevents a retained log
            # from representing work selected after exhaustion.
            if (
                transition_count == admission.maximum_transition_count
                and event.kind is not EventKind.RUN_SETTLED
            ):
                raise ValueError(
                    "only settlement may follow the exact transition limit"
                )
            if event.kind is EventKind.RUN_ADMITTED:
                raise ValueError("RUN_ADMITTED may occur only once")
            # Routing commits advance the sole reconstructed marking state and
            # cannot skip an effectful occurrence that is awaiting resolution.
            if event.kind is EventKind.ROUTING_COMMITTED:
                if pending_occurrence is not None:
                    raise ValueError(
                        "routing cannot bypass a pending occurrence"
                    )
                if type(body) is not RoutingCommitted:
                    raise TypeError(
                        "routing event body must be RoutingCommitted"
                    )
                if (
                    body.predecessor_marking_identifier != marking_identity
                    or body.predecessor_marking_revision != marking_revision
                ):
                    raise ValueError(
                        "committed firing predecessor marking differs"
                    )
                if (
                    body.successor_marking.marking.definition_name
                    != admission.initial_marking.marking.definition_name
                ):
                    raise ValueError("routing successor uses another CPN")
                marking_identity = body.successor_marking.marking.identifier
                marking_revision = body.successor_marking_revision
                transition_count += 1
            # One durable occurrence names the selected CPN position. Attempts
            # attach beneath it and therefore cannot create a second scheduler
            # identity for the same retained selection.
            elif event.kind is (EventKind.EFFECTFUL_OCCURRENCE_SELECTED):
                if pending_occurrence is not None:
                    raise ValueError("a second occurrence cannot be selected")
                if type(body) is not OccurrenceSelected:
                    raise TypeError(
                        "occurrence event body must be OccurrenceSelected"
                    )
                if (
                    body.predecessor_marking_identifier != marking_identity
                    or body.predecessor_marking_revision != marking_revision
                ):
                    raise ValueError("occurrence predecessor marking differs")
                if body.occurrence_ordinal != occurrence_count:
                    raise ValueError("occurrence ordinal is not contiguous")
                expected_occurrence: WorkflowOccurrenceIdentity = (
                    body.binding_key.occurrence(
                        run=admission.run_identity,
                        plan=admission.execution_plan_identity,
                        cpn=admission.canonical_cpn_definition_identity,
                        transition=body.transition_name,
                        marking=body.predecessor_marking_identifier,
                        marking_revision=body.predecessor_marking_revision,
                        ordinal=body.occurrence_ordinal,
                    )
                )
                if body.occurrence_identity != expected_occurrence:
                    raise ValueError("occurrence key differs from its preimage")
                occurrence_count += 1
                pending_occurrence = body
                attempt_counts[body.occurrence_identity] = 0
            # Intent linkage is the generic invocation fence: ordinals must be
            # contiguous, and a succeeded outcome must be committed before any
            # further attempt can appear in history.
            elif event.kind is (EventKind.EFFECTFUL_INTENT_LINKED):
                if type(body) is not IntentLinked:
                    raise TypeError("intent event body must be IntentLinked")
                if pending_occurrence is None:
                    raise ValueError(
                        "intent link requires a retained occurrence"
                    )
                if pending_intent is not None and pending_outcome is None:
                    raise ValueError("an attempt is already awaiting outcome")
                if (
                    pending_outcome is not None
                    and pending_outcome.outcome_kind
                    is EffectfulTaskMethodOutcomeKind.SUCCEEDED
                ):
                    raise ValueError(
                        "succeeded outcome requires success commit"
                    )
                if (
                    body.occurrence_identity
                    != pending_occurrence.occurrence_identity
                ):
                    raise ValueError(
                        "intent link belongs to another occurrence"
                    )
                if body.implementation_binding_content_identity != (
                    pending_occurrence.implementation_binding_content_identity
                ):
                    raise ValueError(
                        "intent link binding differs from occurrence"
                    )
                expected_attempt: int = attempt_counts[body.occurrence_identity]
                if body.attempt_ordinal != expected_attempt:
                    raise ValueError("attempt ordinal is not contiguous")
                expected_attempt_key: WorkflowAttemptIdentity = (
                    body.request_commitment.attempt(
                        occurrence=body.occurrence_identity,
                        implementation=(
                            body.implementation_binding_content_identity
                        ),
                        ordinal=body.attempt_ordinal,
                        authorization=body.authorization_reference,
                    )
                )
                if body.attempt_identity != expected_attempt_key:
                    raise ValueError("attempt key differs from its preimage")
                attempt_counts[body.occurrence_identity] = expected_attempt + 1
                pending_intent = body
                pending_outcome = None
            # Workflow accepts only exact correlation to the unmatched intent;
            # owner evidence and classification details remain in the owner
            # journal behind the compact reference.
            elif event.kind is (EventKind.EFFECTFUL_OUTCOME_LINKED):
                if type(body) is not OutcomeLinked:
                    raise TypeError("outcome event body must be OutcomeLinked")
                if pending_intent is None or pending_outcome is not None:
                    raise ValueError(
                        "outcome link requires one unmatched intent"
                    )
                if (
                    body.occurrence_identity
                    != pending_intent.occurrence_identity
                    or body.attempt_identity != pending_intent.attempt_identity
                    or body.intent_content_identity
                    != pending_intent.intent_content_identity
                ):
                    raise ValueError(
                        "outcome link correlation differs from intent"
                    )
                pending_outcome = body
            # Only a linked SUCCEEDED outcome may advance the reconstructed CPN
            # state. Non-success outcomes leave the occurrence unresolved for
            # separately authorized policy action.
            elif event.kind is (EventKind.EFFECTFUL_SUCCESS_COMMITTED):
                if type(body) is not SuccessCommitted:
                    raise TypeError(
                        "success event body must be SuccessCommitted"
                    )
                if (
                    pending_occurrence is None
                    or pending_intent is None
                    or pending_outcome is None
                    or pending_outcome.outcome_kind
                    is not EffectfulTaskMethodOutcomeKind.SUCCEEDED
                ):
                    raise ValueError("success commit requires linked SUCCEEDED")
                if (
                    body.occurrence_identity
                    != pending_outcome.occurrence_identity
                    or body.attempt_identity != pending_outcome.attempt_identity
                    or body.outcome_content_identity
                    != pending_outcome.outcome_content_identity
                ):
                    raise ValueError("success commit correlation differs")
                success_binding_identity: str = (
                    pending_occurrence.implementation_binding_content_identity
                )
                expected_success_admission_identity: str = (
                    SuccessCommitted.derive_admission_identity(
                        implementation_binding_content_identity=(
                            success_binding_identity
                        ),
                        occurrence_identity=body.occurrence_identity,
                        attempt_identity=body.attempt_identity,
                        outcome_content_identity=body.outcome_content_identity,
                    )
                )
                if (
                    body.success_admission_identity
                    != expected_success_admission_identity
                ):
                    raise ValueError(
                        "success admission identity differs from its preimage"
                    )
                if (
                    body.predecessor_marking_identifier != marking_identity
                    or body.predecessor_marking_revision != marking_revision
                ):
                    raise ValueError(
                        "committed firing predecessor marking differs"
                    )
                if (
                    body.successor_marking.marking.definition_name
                    != admission.initial_marking.marking.definition_name
                ):
                    raise ValueError("effectful successor uses another CPN")
                marking_identity = body.successor_marking.marking.identifier
                marking_revision = body.successor_marking_revision
                transition_count += 1
                pending_occurrence = None
                pending_intent = None
                pending_outcome = None
            else:
                # Settlement closes the stream at the exact reconstructed
                # marking; pending owner work cannot be hidden by a terminal
                # classification.
                if event.kind is not EventKind.RUN_SETTLED:
                    raise TypeError("unknown effectful history event kind")
                if type(body) is not RunSettled:
                    raise TypeError("settlement event body must be RunSettled")
                if index != len(self.events) - 1:
                    raise ValueError("RUN_SETTLED must be the final event")
                if pending_occurrence is not None:
                    raise ValueError("a pending occurrence cannot be settled")
                if (
                    body.marking_identifier != marking_identity
                    or body.marking_revision != marking_revision
                    or body.transition_count != transition_count
                    or body.maximum_transition_count
                    != admission.maximum_transition_count
                ):
                    raise ValueError(
                        "settlement differs from reconstructed state"
                    )

        if transition_count > admission.maximum_transition_count:
            raise ValueError("history exceeds the admission transition bound")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical complete-history mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact stream authority and complete ordered event tuple.
        """
        return {
            "history_key": self.history_key,
            "repository_reference": self.repository_reference,
            "events": self.events,
            "contract_version": self.contract_version,
        }

    @classmethod
    def from_mapping(
        cls, values: Mapping[str, SerializableValue]
    ) -> RunHistory:
        """Construct complete history from its closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing the exact complete-history field set.

        Returns
        -------
        RunHistory
            Reconstructed and semantically verified history prefix.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The field set, event chain, or history semantics are invalid.
        """
        expected: set[str] = {
            "history_key",
            "repository_reference",
            "events",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError(
                "effectful history fields differ from the contract"
            )
        history_key: SerializableValue = values["history_key"]
        repository_reference: SerializableValue = values["repository_reference"]
        events: SerializableValue = values["events"]
        contract_version: SerializableValue = values["contract_version"]
        if not isinstance(history_key, Mapping):
            raise TypeError("history_key must be a mapping")
        if not isinstance(repository_reference, Mapping):
            raise TypeError("repository_reference must be a mapping")
        if type(events) is not tuple:
            raise TypeError("events must be a tuple")
        decoded_events: list[HistoryEvent] = []
        item: SerializableValue
        for item in events:
            if not isinstance(item, Mapping):
                raise TypeError("effectful history event must be a mapping")
            decoded_events.append(HistoryEvent.from_dict(item))
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a built-in str")
        return cls(
            history_key=HistoryKey.from_dict(history_key),
            repository_reference=RepositoryReference.from_dict(
                repository_reference
            ),
            events=tuple(decoded_events),
            contract_version=contract_version,
        )


__all__: tuple[str, ...] = ()
