"""Immutable generic colored-Petri-net graph definitions.

Definitions compose nominal colors, places, transitions, arcs, closed guards,
and inscriptions without embedding a marking, Workflow payload policy, effects,
persistence, or a wire version. Intrinsic collection identifier and total-priority
invariants are enforced here; graph references, admitted values, variable
completeness, and definition/marking compatibility belong to the structural
validator.
"""

from dataclasses import dataclass
from enum import StrEnum

from .expressions import (
    CpnGuardExpression as _CpnGuardExpression,
    CpnInputInscription as _CpnInputInscription,
    CpnOutputInscription as _CpnOutputInscription,
)
from .arc.identifier import CpnArcIdentifier as _CpnArcIdentifier
from .binding.variable.name import (
    CpnBindingVariableName as _CpnBindingVariableName,
)
from .color.identifier import CpnColorIdentifier as _CpnColorIdentifier
from .definition.identifier import (
    CpnDefinitionIdentifier as _CpnDefinitionIdentifier,
)
from .place.identifier import CpnPlaceIdentifier as _CpnPlaceIdentifier
from .transition.identifier import (
    CpnTransitionIdentifier as _CpnTransitionIdentifier,
)
from .values import CpnValueKind as _CpnValueKind


class CpnSelectionPolicy(StrEnum):
    """Definition-owned permission for binding selection.

    ``DETERMINISTIC_ONLY`` permits only canonical default selection.
    ``DIRECTED_ALLOWED`` additionally permits an explicit identifier-bound directive.
    """

    DETERMINISTIC_ONLY = "deterministic_only"
    DIRECTED_ALLOWED = "directed_allowed"


@dataclass(frozen=True, slots=True)
class CpnColorDefinition:
    """One generic token color and its admitted tagged value kinds.

    Parameters
    ----------
    identifier
        Nominal color identifier.
    allowed_value_kinds
        Nonempty unique admitted generic kinds, stored in canonical enum-value
        order. Workflow payload-type identifiers do not belong to this record.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or the kind collection is mutable.
    ValueError
        The admitted kind set is empty or contains duplicates.

    Notes
    -----
    A legacy no-payload color is represented explicitly by the singleton
    ``NONE`` kind rather than an empty admitted set.
    """

    identifier: _CpnColorIdentifier
    allowed_value_kinds: tuple[_CpnValueKind, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the owned admitted-kind set."""
        if type(self.identifier) is not _CpnColorIdentifier:
            raise TypeError("identifier must be CpnColorIdentifier")
        if type(self.allowed_value_kinds) is not tuple or any(
            not isinstance(kind, _CpnValueKind)
            for kind in self.allowed_value_kinds
        ):
            raise TypeError(
                "allowed_value_kinds must be a tuple of CpnValueKind"
            )
        if not self.allowed_value_kinds:
            raise ValueError("allowed_value_kinds must not be empty")
        if len(set(self.allowed_value_kinds)) != len(self.allowed_value_kinds):
            raise ValueError("allowed_value_kinds must be unique")
        object.__setattr__(
            self,
            "allowed_value_kinds",
            tuple(
                sorted(self.allowed_value_kinds, key=lambda kind: kind.value)
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnPlaceDefinition:
    """One generic place and its admitted color set.

    Parameters
    ----------
    identifier
        Nominal place identifier.
    allowed_color_identifiers
        Nonempty unique admitted colors in canonical identifier order.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or the color collection is mutable.
    ValueError
        The admitted color set is empty or contains duplicates.
    """

    identifier: _CpnPlaceIdentifier
    allowed_color_identifiers: tuple[_CpnColorIdentifier, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the owned admitted-color set."""
        if type(self.identifier) is not _CpnPlaceIdentifier:
            raise TypeError("identifier must be CpnPlaceIdentifier")
        if type(self.allowed_color_identifiers) is not tuple or any(
            type(color) is not _CpnColorIdentifier
            for color in self.allowed_color_identifiers
        ):
            raise TypeError(
                "allowed_color_identifiers must be a tuple of CpnColorIdentifier"
            )
        if not self.allowed_color_identifiers:
            raise ValueError("allowed_color_identifiers must not be empty")
        if len(set(self.allowed_color_identifiers)) != len(
            self.allowed_color_identifiers
        ):
            raise ValueError("allowed_color_identifiers must be unique")
        object.__setattr__(
            self,
            "allowed_color_identifiers",
            tuple(
                sorted(
                    self.allowed_color_identifiers, key=lambda item: item.value
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnTransitionDefinition:
    """One generic transition with declared variable order and a pure guard.

    Parameters
    ----------
    identifier
        Nominal transition identifier.
    input_variable_names
        Unique variables in exact definition-declared input-binding order.
    external_output_variable_names
        Unique variables supplied only through the future explicit external-output
        binding. The two collections are disjoint.
    guard
        Closed pure guard; use ``TRUE`` for an unconditional transition.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or variable collection is mutable.
    ValueError
        A binding variable identifier occurs more than once.
    """

    identifier: _CpnTransitionIdentifier
    input_variable_names: tuple[_CpnBindingVariableName, ...]
    external_output_variable_names: tuple[_CpnBindingVariableName, ...]
    guard: _CpnGuardExpression

    def __post_init__(self) -> None:
        """Validate intrinsic transition fields while preserving variable order."""
        if type(self.identifier) is not _CpnTransitionIdentifier:
            raise TypeError("identifier must be CpnTransitionIdentifier")
        for field_name in (
            "input_variable_names",
            "external_output_variable_names",
        ):
            variables = getattr(self, field_name)
            if type(variables) is not tuple or any(
                type(item) is not _CpnBindingVariableName for item in variables
            ):
                raise TypeError(
                    f"{field_name} must be a tuple of CpnBindingVariableName"
                )
            if len(set(variables)) != len(variables):
                raise ValueError(f"{field_name} must be unique")
        if set(self.input_variable_names) & set(
            self.external_output_variable_names
        ):
            raise ValueError(
                "input and external-output variables must be disjoint"
            )
        if type(self.guard) is not _CpnGuardExpression:
            raise TypeError("guard must be CpnGuardExpression")


@dataclass(frozen=True, slots=True)
class CpnArcDefinition:
    """One identified directed arc with exactly one inscription variant.

    Parameters
    ----------
    identifier
        Nominal arc identifier.
    place_identifier
        Referenced nominal place identifier.
    transition_identifier
        Referenced nominal transition identifier.
    input_inscription
        Input demand for a place-to-transition arc, mutually exclusive with output.
    output_inscription
        Output templates for a transition-to-place arc, mutually exclusive with input.

    Raises
    ------
    TypeError
        A field has the wrong nominal type.
    ValueError
        Both inscription variants are present or both are absent.

    Notes
    -----
    Direction is derived from the closed inscription variant and is not duplicated
    as independent state.
    """

    identifier: _CpnArcIdentifier
    place_identifier: _CpnPlaceIdentifier
    transition_identifier: _CpnTransitionIdentifier
    input_inscription: _CpnInputInscription | None = None
    output_inscription: _CpnOutputInscription | None = None

    def __post_init__(self) -> None:
        """Validate nominal references and exact inscription discrimination."""
        if type(self.identifier) is not _CpnArcIdentifier:
            raise TypeError("identifier must be CpnArcIdentifier")
        if type(self.place_identifier) is not _CpnPlaceIdentifier:
            raise TypeError("place_identifier must be CpnPlaceIdentifier")
        if type(self.transition_identifier) is not _CpnTransitionIdentifier:
            raise TypeError(
                "transition_identifier must be CpnTransitionIdentifier"
            )
        if self.input_inscription is not None and (
            type(self.input_inscription) is not _CpnInputInscription
        ):
            raise TypeError(
                "input_inscription must be CpnInputInscription or None"
            )
        if self.output_inscription is not None and (
            type(self.output_inscription) is not _CpnOutputInscription
        ):
            raise TypeError(
                "output_inscription must be CpnOutputInscription or None"
            )
        if (self.input_inscription is None) == (
            self.output_inscription is None
        ):
            raise ValueError(
                "exactly one arc inscription variant must be present"
            )


@dataclass(frozen=True, slots=True)
class CpnDefinition:
    """One immutable identified generic colored-Petri-net definition.

    Parameters
    ----------
    identifier
        Nominal identifier of this exact definition.
    colors, places, transitions, arcs
        Unique definition components stored in canonical nominal-identifier order.
    transition_priority
        Exact permutation of every transition identifier from highest to lowest
        definition-owned selection priority.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or a collection is mutable.
    ValueError
        Component identifiers are duplicated or priority is not an exact transition
        identifier permutation.

    Notes
    -----
    The definition contains no schema version, initial marking, descriptions,
    Workflow payload identifiers, or external behavior. Cross-reference integrity
    and semantic compatibility belong to ``CpnDefinitionValidator``.
    """

    identifier: _CpnDefinitionIdentifier
    colors: tuple[CpnColorDefinition, ...]
    places: tuple[CpnPlaceDefinition, ...]
    transitions: tuple[CpnTransitionDefinition, ...]
    arcs: tuple[CpnArcDefinition, ...]
    transition_priority: tuple[_CpnTransitionIdentifier, ...]
    selection_policy: CpnSelectionPolicy = CpnSelectionPolicy.DETERMINISTIC_ONLY

    def __post_init__(self) -> None:
        """Validate intrinsic collections, canonicalize them, and close priority."""
        if type(self.identifier) is not _CpnDefinitionIdentifier:
            raise TypeError("identifier must be CpnDefinitionIdentifier")
        collections = (
            ("colors", CpnColorDefinition),
            ("places", CpnPlaceDefinition),
            ("transitions", CpnTransitionDefinition),
            ("arcs", CpnArcDefinition),
        )
        for field_name, member_type in collections:
            values = getattr(self, field_name)
            if type(values) is not tuple or any(
                type(value) is not member_type for value in values
            ):
                raise TypeError(
                    f"{field_name} must be a tuple of {member_type.__name__}"
                )
            identifiers = tuple(value.identifier for value in values)
            if len(set(identifiers)) != len(identifiers):
                raise ValueError(f"{field_name} identifiers must be unique")
            object.__setattr__(
                self,
                field_name,
                tuple(sorted(values, key=lambda value: value.identifier.value)),
            )
        if not isinstance(self.selection_policy, CpnSelectionPolicy):
            raise TypeError("selection_policy must be CpnSelectionPolicy")
        if type(self.transition_priority) is not tuple or any(
            type(item) is not _CpnTransitionIdentifier
            for item in self.transition_priority
        ):
            raise TypeError(
                "transition_priority must be a tuple of CpnTransitionIdentifier"
            )
        transition_ids = tuple(item.identifier for item in self.transitions)
        if len(set(self.transition_priority)) != len(self.transition_priority):
            raise ValueError("transition_priority identifiers must be unique")
        if set(self.transition_priority) != set(transition_ids):
            raise ValueError(
                "transition_priority must contain every transition identifier "
                "exactly once"
            )
