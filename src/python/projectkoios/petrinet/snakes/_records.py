"""Immutable operation-local records for restricted SNAKES translation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier
from projectkoios.petrinet.cpn.expressions import CpnInputMode
from projectkoios.petrinet.cpn.firing.audit import (
    CpnInhibitorEvaluation,
    CpnTokenOccurrence,
)
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)


class SnakesOccurrenceOrigin(StrEnum):
    """Structurally disjoint origins for operation-local token wrappers."""

    PREDECESSOR = "predecessor"
    PRODUCED = "produced"
    INHIBITOR_SENTINEL = "inhibitor_sentinel"


@dataclass(frozen=True, slots=True)
class SnakesTokenOccurrence:
    """One operation-local, nonpersistent SNAKES token occurrence."""

    place_identifier: str
    occurrence_key: str
    origin: SnakesOccurrenceOrigin
    color_identifier: str
    value_kind: str
    value: None | bool | int | float | str | tuple[str, ...]
    token_identifier: str | None

    @classmethod
    def from_canonical(
        cls,
        place_identifier: str,
        occurrence_key: str,
        token: CpnToken,
    ) -> SnakesTokenOccurrence:
        """Wrap one canonical occurrence without changing semantics."""
        return cls(
            place_identifier,
            occurrence_key,
            SnakesOccurrenceOrigin.PREDECESSOR,
            token.color_identifier.value,
            token.value.kind.value,
            token.value.value,
            None
            if token.token_identifier is None
            else token.token_identifier.value,
        )

    def to_canonical(self) -> CpnToken:
        """Convert this private wrapper back to one canonical token."""
        identity = (
            None
            if self.token_identifier is None
            else CpnTokenIdentifier(self.token_identifier)
        )
        return CpnToken(
            CpnColorIdentifier(self.color_identifier),
            CpnValue(CpnValueKind(self.value_kind), self.value),
            identity,
        )


@dataclass(frozen=True, slots=True)
class InputDemand:
    """Translation coordinates for one canonical input-pattern demand."""

    variable_name: CpnBindingVariableName
    snake_variable: str
    arc_identifier: CpnArcIdentifier
    place_identifier: CpnPlaceIdentifier
    pattern_index: int
    mode: CpnInputMode
    allowed_colors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InhibitorDemand:
    """Translation coordinates for one canonical inhibitor pattern."""

    arc_identifier: CpnArcIdentifier
    place_identifier: CpnPlaceIdentifier
    pattern_index: int
    allowed_colors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OutputCoordinate:
    """Translation coordinates for one generated output occurrence."""

    arc_identifier: CpnArcIdentifier
    place_identifier: CpnPlaceIdentifier
    template_index: int
    occurrence_key: str


@dataclass(frozen=True, slots=True)
class TransitionDemands:
    """Immutable translation coordinates for one exact transition."""

    transition_identifier: str
    inputs: tuple[InputDemand, ...]
    inhibitors: tuple[InhibitorDemand, ...]
    outputs: tuple[OutputCoordinate, ...]


@dataclass(frozen=True, slots=True)
class ConstructedSnakesNet:
    """One ephemeral net plus operation-local translation coordinates."""

    net: Any
    transition_demands: tuple[TransitionDemands, ...]

    def translation_for(self, transition_identifier: str) -> TransitionDemands:
        """Return coordinates for one exact transition identity."""
        return next(
            item
            for item in self.transition_demands
            if item.transition_identifier == transition_identifier
        )


@dataclass(frozen=True, slots=True)
class EnumeratedSnakesMode:
    """One converted canonical binding and its ephemeral SNAKES mode."""

    binding: CpnBinding
    substitution: Any
    occurrence_keys: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SelectedSnakesFiring:
    """One selected substitution plus independently converted input audit."""

    substitution: Any
    consumed_occurrences: tuple[CpnTokenOccurrence, ...]
    read_occurrences: tuple[CpnTokenOccurrence, ...]
    inhibitor_evaluations: tuple[CpnInhibitorEvaluation, ...]


OUTPUT_CONSTRUCTOR_NAME = "_projectkoios_make_output_occurrence"


def make_output_occurrence(
    place_identifier: str,
    occurrence_key: str,
    color_identifier: str,
    value_kind: str,
    value: None | bool | int | float | str | tuple[str, ...],
    token_identifier: str | None,
) -> SnakesTokenOccurrence:
    """Construct an output wrapper for adapter-generated expressions only."""
    return SnakesTokenOccurrence(
        place_identifier,
        occurrence_key,
        SnakesOccurrenceOrigin.PRODUCED,
        color_identifier,
        value_kind,
        value,
        token_identifier,
    )
