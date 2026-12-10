"""Immutable operation-local records for restricted SNAKES translation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.expressions import CpnInputMode
from projectkoios.petrinet.cpn.firing.audit import (
    CpnInhibitorEvaluation,
    CpnTokenOccurrence,
)
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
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

    place_name: str
    occurrence_key: str
    origin: SnakesOccurrenceOrigin
    color_name: str
    value_kind: str
    value: None | bool | int | float | str | tuple[str, ...]
    token_identifier: str | None

    @classmethod
    def from_canonical(
        cls,
        place_name: str,
        occurrence_key: str,
        token: CpnToken,
    ) -> SnakesTokenOccurrence:
        """Wrap one canonical occurrence without changing semantics."""
        return cls(
            place_name,
            occurrence_key,
            SnakesOccurrenceOrigin.PREDECESSOR,
            token.color_name.value,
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
            CpnColorName(self.color_name),
            CpnValue(CpnValueKind(self.value_kind), self.value),
            identity,
        )


@dataclass(frozen=True, slots=True)
class InputDemand:
    """Translation coordinates for one canonical input-pattern demand."""

    variable_name: CpnBindingVariableName
    snake_variable: str
    arc_name: CpnArcName
    place_name: CpnPlaceName
    pattern_index: int
    mode: CpnInputMode
    allowed_colors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InhibitorDemand:
    """Translation coordinates for one canonical inhibitor pattern."""

    arc_name: CpnArcName
    place_name: CpnPlaceName
    pattern_index: int
    allowed_colors: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OutputCoordinate:
    """Translation coordinates for one generated output occurrence."""

    arc_name: CpnArcName
    place_name: CpnPlaceName
    template_index: int
    occurrence_key: str


@dataclass(frozen=True, slots=True)
class TransitionDemands:
    """Immutable translation coordinates for one exact transition."""

    transition_name: str
    inputs: tuple[InputDemand, ...]
    inhibitors: tuple[InhibitorDemand, ...]
    outputs: tuple[OutputCoordinate, ...]


@dataclass(frozen=True, slots=True)
class ConstructedSnakesNet:
    """One ephemeral net plus operation-local translation coordinates."""

    net: Any
    transition_demands: tuple[TransitionDemands, ...]

    def translation_for(self, transition_name: str) -> TransitionDemands:
        """Return coordinates for one exact transition identity."""
        return next(
            item
            for item in self.transition_demands
            if item.transition_name == transition_name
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
    place_name: str,
    occurrence_key: str,
    color_name: str,
    value_kind: str,
    value: None | bool | int | float | str | tuple[str, ...],
    token_identifier: str | None,
) -> SnakesTokenOccurrence:
    """Construct an output wrapper for adapter-generated expressions only."""
    return SnakesTokenOccurrence(
        place_name,
        occurrence_key,
        SnakesOccurrenceOrigin.PRODUCED,
        color_name,
        value_kind,
        value,
        token_identifier,
    )
