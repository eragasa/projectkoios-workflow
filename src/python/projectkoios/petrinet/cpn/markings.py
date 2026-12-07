"""Immutable generic colored-Petri-net multisets and transition bindings.

A place marking represents multiplicity by repeated equal anonymous tokens in a
canonical tuple. Tokens never carry counts. Individually identified tokens may
occur at most once in a complete marking. A transition binding is an ordered
sequence of variable/value assignments; its order is definition-owned and is
therefore preserved rather than lexically rewritten here.

The records perform no definition compatibility validation, enablement, firing,
persistence, Workflow orchestration, external effect, or scientific operation.
Their tests are software verification only.
"""

from dataclasses import dataclass
from .binding.variable.name import (
    CpnBindingVariableName as _CpnBindingVariableName,
)
from .definition.identifier import (
    CpnDefinitionIdentifier as _CpnDefinitionIdentifier,
)
from .marking.identifier import CpnMarkingIdentifier as _CpnMarkingIdentifier
from .place.identifier import CpnPlaceIdentifier as _CpnPlaceIdentifier
from .transition.identifier import (
    CpnTransitionIdentifier as _CpnTransitionIdentifier,
)
from .values import (
    CpnToken as _CpnToken,
    CpnValue as _CpnValue,
    CpnValueKind as _CpnValueKind,
)


def _value_order_key(value: _CpnValue) -> tuple[str, object]:
    """Return a deterministic in-memory key for one closed tagged value."""
    active = value.value
    if value.kind is _CpnValueKind.NONE:
        return (value.kind.value, ())
    return (value.kind.value, active)


def _token_order_key(token: _CpnToken) -> tuple[object, ...]:
    """Return the contract's deterministic in-memory token ordering key."""
    identifier = token.token_identifier
    return (
        token.color_identifier.value,
        *_value_order_key(token.value),
        identifier is not None,
        "" if identifier is None else identifier.value,
    )


@dataclass(frozen=True, slots=True)
class CpnPlaceMarking:
    """Immutable semantic token multiset at one generic place.

    Parameters
    ----------
    place_identifier
        Nominal identifier of the represented place.
    tokens
        Tuple-backed token multiset. Repeated equal anonymous tokens represent
        multiplicity and are retained. An individually identified token may occur
        only once at this place. Input order is canonicalized by generic token
        semantics rather than caller order.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or ``tokens`` is mutable.
    ValueError
        One individual token identifier occurs more than once.
    """

    place_identifier: _CpnPlaceIdentifier
    tokens: tuple[_CpnToken, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the owned semantic multiset."""
        if type(self.place_identifier) is not _CpnPlaceIdentifier:
            raise TypeError("place_identifier must be CpnPlaceIdentifier")
        if type(self.tokens) is not tuple or any(
            type(token) is not _CpnToken for token in self.tokens
        ):
            raise TypeError("tokens must be a tuple of CpnToken")
        identifiers = tuple(
            token.token_identifier
            for token in self.tokens
            if token.token_identifier is not None
        )
        if len(set(identifiers)) != len(identifiers):
            raise ValueError(
                "identified token identifiers must be unique at a place"
            )
        object.__setattr__(
            self, "tokens", tuple(sorted(self.tokens, key=_token_order_key))
        )


@dataclass(frozen=True, slots=True)
class CpnMarking:
    """One complete immutable semantic marking for an exact net definition.

    Parameters
    ----------
    identifier
        Nominal identifier of this exact semantic marking.
    definition_identifier
        Exact generic definition under which the marking is interpreted.
    places
        Unique place markings, including empty places when the definition requires
        them, stored in canonical place-identifier order.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or ``places`` is mutable.
    ValueError
        Place identifiers are duplicated or one individual token identifier occurs in
        more than one place.

    Notes
    -----
    Completeness against a definition is cross-object validation and belongs to a
    later validator. Revision and wire-schema state are deliberately absent.
    """

    identifier: _CpnMarkingIdentifier
    definition_identifier: _CpnDefinitionIdentifier
    places: tuple[CpnPlaceMarking, ...]

    def __post_init__(self) -> None:
        """Validate complete owned state and canonicalize place order."""
        if type(self.identifier) is not _CpnMarkingIdentifier:
            raise TypeError("identifier must be CpnMarkingIdentifier")
        if type(self.definition_identifier) is not _CpnDefinitionIdentifier:
            raise TypeError(
                "definition_identifier must be CpnDefinitionIdentifier"
            )
        if type(self.places) is not tuple or any(
            type(place) is not CpnPlaceMarking for place in self.places
        ):
            raise TypeError("places must be a tuple of CpnPlaceMarking")
        place_ids = tuple(place.place_identifier for place in self.places)
        if len(set(place_ids)) != len(place_ids):
            raise ValueError("place identifiers must be unique")
        token_ids = tuple(
            token.token_identifier
            for place in self.places
            for token in place.tokens
            if token.token_identifier is not None
        )
        if len(set(token_ids)) != len(token_ids):
            raise ValueError(
                "identified token identifiers must be unique across the marking"
            )
        object.__setattr__(
            self,
            "places",
            tuple(
                sorted(
                    self.places, key=lambda place: place.place_identifier.value
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnBindingVariable:
    """Association of one definition-owned variable with one generic value.

    Parameters
    ----------
    name
        Transition-local name of the bound variable.
    value
        Exact immutable generic value assigned to the variable.

    Raises
    ------
    TypeError
        A field does not have its exact owner-local nominal type.
    """

    name: _CpnBindingVariableName
    value: _CpnValue

    def __post_init__(self) -> None:
        """Validate exact nominal assignment components."""
        if type(self.name) is not _CpnBindingVariableName:
            raise TypeError("name must be CpnBindingVariableName")
        if type(self.value) is not _CpnValue:
            raise TypeError("value must be CpnValue")


@dataclass(frozen=True, slots=True)
class CpnBinding:
    """One immutable ordered variable/value binding for a transition.

    Parameters
    ----------
    transition_identifier
        Nominal identifier of the transition for which values are bound.
    variables
        Complete bound variables in the owning definition's declared variable
        order. This DataObject preserves that order and requires unique names; it
        does not infer or lexically reorder policy.

    Raises
    ------
    TypeError
        A field has the wrong nominal type or ``variables`` is mutable.
    ValueError
        A variable identifier occurs more than once.
    """

    transition_identifier: _CpnTransitionIdentifier
    variables: tuple[CpnBindingVariable, ...]

    def __post_init__(self) -> None:
        """Validate the intrinsic ordered-binding structure."""
        if type(self.transition_identifier) is not _CpnTransitionIdentifier:
            raise TypeError(
                "transition_identifier must be CpnTransitionIdentifier"
            )
        if type(self.variables) is not tuple or any(
            type(item) is not CpnBindingVariable for item in self.variables
        ):
            raise TypeError("variables must be a tuple of CpnBindingVariable")
        names = tuple(item.name for item in self.variables)
        if len(set(names)) != len(names):
            raise ValueError("binding variable names must be unique")
