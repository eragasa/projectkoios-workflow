"""Immutable generic colored-Petri-net graph definitions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .arc.name import CpnArcName as _CpnArcName
from .binding.variable.name import (
    CpnBindingVariableName as _CpnBindingVariableName,
)
from .color.name import CpnColorName as _CpnColorName
from .definition.name import (
    CpnDefinitionName as _CpnDefinitionName,
)
from .expressions import (
    CpnGuardExpression as _CpnGuardExpression,
    CpnInputInscription as _CpnInputInscription,
    CpnOutputInscription as _CpnOutputInscription,
)
from .place.name import CpnPlaceName as _CpnPlaceName
from .transition.name import (
    CpnTransitionName as _CpnTransitionName,
)
from .values import CpnValueKind as _CpnValueKind


class CpnSelectionPolicy(StrEnum):
    """Definition-owned permission for binding selection."""

    DETERMINISTIC_ONLY = "deterministic_only"
    DIRECTED_ALLOWED = "directed_allowed"


@dataclass(frozen=True, slots=True)
class CpnColorDefinition(BaseTypedRecord):
    """One generic token color and its admitted tagged value kinds."""

    name: _CpnColorName
    allowed_value_kinds: tuple[_CpnValueKind, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the owned admitted-kind set."""
        super().__post_init__()
        if type(self.name) is not _CpnColorName:
            raise TypeError("name must be CpnColorName")
        if type(self.allowed_value_kinds) is not tuple or any(
            not isinstance(kind, _CpnValueKind) for kind in self.allowed_value_kinds
        ):
            raise TypeError("allowed_value_kinds must be a tuple of CpnValueKind")
        if not self.allowed_value_kinds:
            raise ValueError("allowed_value_kinds must not be empty")
        if len(set(self.allowed_value_kinds)) != len(self.allowed_value_kinds):
            raise ValueError("allowed_value_kinds must be unique")
        object.__setattr__(
            self,
            "allowed_value_kinds",
            tuple(sorted(self.allowed_value_kinds, key=lambda kind: kind.value)),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact color-definition state."""
        return {
            "name": self.name,
            "allowed_value_kinds": tuple(
                kind.value for kind in self.allowed_value_kinds
            ),
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one color definition from exact typed state."""
        _require_fields(
            values=values,
            expected={"name", "allowed_value_kinds"},
            label="color definition",
        )
        return cls(
            name=_CpnColorName.from_dict(_require_mapping(values["name"], "name")),
            allowed_value_kinds=tuple(
                _CpnValueKind(_require_string(item, "allowed value kind"))
                for item in _require_tuple(
                    values["allowed_value_kinds"], "allowed_value_kinds"
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnPlaceDefinition(BaseTypedRecord):
    """One generic place and its admitted color set."""

    name: _CpnPlaceName
    allowed_color_names: tuple[_CpnColorName, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the owned admitted-color set."""
        super().__post_init__()
        if type(self.name) is not _CpnPlaceName:
            raise TypeError("name must be CpnPlaceName")
        if type(self.allowed_color_names) is not tuple or any(
            type(color) is not _CpnColorName for color in self.allowed_color_names
        ):
            raise TypeError("allowed_color_names must be a tuple of CpnColorName")
        if not self.allowed_color_names:
            raise ValueError("allowed_color_names must not be empty")
        if len(set(self.allowed_color_names)) != len(self.allowed_color_names):
            raise ValueError("allowed_color_names must be unique")
        object.__setattr__(
            self,
            "allowed_color_names",
            tuple(sorted(self.allowed_color_names, key=lambda item: item.value)),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact place-definition state."""
        return {
            "name": self.name,
            "allowed_color_names": self.allowed_color_names,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one place definition from exact typed state."""
        _require_fields(
            values=values,
            expected={"name", "allowed_color_names"},
            label="place definition",
        )
        return cls(
            name=_CpnPlaceName.from_dict(_require_mapping(values["name"], "name")),
            allowed_color_names=tuple(
                _CpnColorName.from_dict(_require_mapping(item, "allowed color name"))
                for item in _require_tuple(
                    values["allowed_color_names"],
                    "allowed_color_names",
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnTransitionDefinition(BaseTypedRecord):
    """One generic transition with declared variables and a pure guard."""

    name: _CpnTransitionName
    input_variable_names: tuple[_CpnBindingVariableName, ...]
    external_output_variable_names: tuple[_CpnBindingVariableName, ...]
    guard: _CpnGuardExpression

    def __post_init__(self) -> None:
        """Validate intrinsic transition fields while preserving variable order."""
        super().__post_init__()
        if type(self.name) is not _CpnTransitionName:
            raise TypeError("name must be CpnTransitionName")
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
        if set(self.input_variable_names) & set(self.external_output_variable_names):
            raise ValueError("input and external-output variables must be disjoint")
        if type(self.guard) is not _CpnGuardExpression:
            raise TypeError("guard must be CpnGuardExpression")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact transition-definition state."""
        return {
            "name": self.name,
            "input_variable_names": self.input_variable_names,
            "external_output_variable_names": self.external_output_variable_names,
            "guard": self.guard,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one transition definition from exact typed state."""
        _require_fields(
            values=values,
            expected={
                "name",
                "input_variable_names",
                "external_output_variable_names",
                "guard",
            },
            label="transition definition",
        )
        return cls(
            name=_CpnTransitionName.from_dict(_require_mapping(values["name"], "name")),
            input_variable_names=tuple(
                _CpnBindingVariableName.from_dict(
                    _require_mapping(item, "input variable name")
                )
                for item in _require_tuple(
                    values["input_variable_names"], "input_variable_names"
                )
            ),
            external_output_variable_names=tuple(
                _CpnBindingVariableName.from_dict(
                    _require_mapping(item, "external output variable name")
                )
                for item in _require_tuple(
                    values["external_output_variable_names"],
                    "external_output_variable_names",
                )
            ),
            guard=_CpnGuardExpression.from_dict(
                _require_mapping(values["guard"], "guard")
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnArcDefinition(BaseTypedRecord):
    """One identified directed arc with exactly one inscription variant."""

    name: _CpnArcName
    place_name: _CpnPlaceName
    transition_name: _CpnTransitionName
    input_inscription: _CpnInputInscription | None = None
    output_inscription: _CpnOutputInscription | None = None

    def __post_init__(self) -> None:
        """Validate nominal references and exact inscription discrimination."""
        super().__post_init__()
        if type(self.name) is not _CpnArcName:
            raise TypeError("name must be CpnArcName")
        if type(self.place_name) is not _CpnPlaceName:
            raise TypeError("place_name must be CpnPlaceName")
        if type(self.transition_name) is not _CpnTransitionName:
            raise TypeError("transition_name must be CpnTransitionName")
        if self.input_inscription is not None and (
            type(self.input_inscription) is not _CpnInputInscription
        ):
            raise TypeError("input_inscription must be CpnInputInscription or None")
        if self.output_inscription is not None and (
            type(self.output_inscription) is not _CpnOutputInscription
        ):
            raise TypeError("output_inscription must be CpnOutputInscription or None")
        if (self.input_inscription is None) == (self.output_inscription is None):
            raise ValueError("exactly one arc inscription variant must be present")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact arc-definition state."""
        return {
            "name": self.name,
            "place_name": self.place_name,
            "transition_name": self.transition_name,
            "input_inscription": self.input_inscription,
            "output_inscription": self.output_inscription,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one arc definition from exact typed state."""
        _require_fields(
            values=values,
            expected={
                "name",
                "place_name",
                "transition_name",
                "input_inscription",
                "output_inscription",
            },
            label="arc definition",
        )
        input_value = values["input_inscription"]
        output_value = values["output_inscription"]
        return cls(
            name=_CpnArcName.from_dict(_require_mapping(values["name"], "name")),
            place_name=_CpnPlaceName.from_dict(
                _require_mapping(values["place_name"], "place_name")
            ),
            transition_name=_CpnTransitionName.from_dict(
                _require_mapping(values["transition_name"], "transition_name")
            ),
            input_inscription=(
                None
                if input_value is None
                else _CpnInputInscription.from_dict(
                    _require_mapping(input_value, "input_inscription")
                )
            ),
            output_inscription=(
                None
                if output_value is None
                else _CpnOutputInscription.from_dict(
                    _require_mapping(output_value, "output_inscription")
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnDefinition(BaseTypedRecord):
    """One immutable identified generic colored-Petri-net definition."""

    name: _CpnDefinitionName
    colors: tuple[CpnColorDefinition, ...]
    places: tuple[CpnPlaceDefinition, ...]
    transitions: tuple[CpnTransitionDefinition, ...]
    arcs: tuple[CpnArcDefinition, ...]
    transition_priority: tuple[_CpnTransitionName, ...]
    selection_policy: CpnSelectionPolicy = CpnSelectionPolicy.DETERMINISTIC_ONLY

    def __post_init__(self) -> None:
        """Validate intrinsic collections, canonicalize them, and close priority."""
        super().__post_init__()
        if type(self.name) is not _CpnDefinitionName:
            raise TypeError("name must be CpnDefinitionName")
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
            names = tuple(value.name for value in values)
            if len(set(names)) != len(names):
                raise ValueError(f"{field_name} names must be unique")
            object.__setattr__(
                self,
                field_name,
                tuple(sorted(values, key=lambda value: value.name.value)),
            )
        if not isinstance(self.selection_policy, CpnSelectionPolicy):
            raise TypeError("selection_policy must be CpnSelectionPolicy")
        if type(self.transition_priority) is not tuple or any(
            type(item) is not _CpnTransitionName for item in self.transition_priority
        ):
            raise TypeError("transition_priority must be a tuple of CpnTransitionName")
        transition_ids = tuple(item.name for item in self.transitions)
        if len(set(self.transition_priority)) != len(self.transition_priority):
            raise ValueError("transition_priority names must be unique")
        if set(self.transition_priority) != set(transition_ids):
            raise ValueError(
                "transition_priority must contain every transition name exactly once"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact complete definition state."""
        return {
            "name": self.name,
            "colors": self.colors,
            "places": self.places,
            "transitions": self.transitions,
            "arcs": self.arcs,
            "transition_priority": self.transition_priority,
            "selection_policy": self.selection_policy.value,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one complete definition from exact typed state."""
        _require_fields(
            values=values,
            expected={
                "name",
                "colors",
                "places",
                "transitions",
                "arcs",
                "transition_priority",
                "selection_policy",
            },
            label="CPN definition",
        )
        return cls(
            name=_CpnDefinitionName.from_dict(_require_mapping(values["name"], "name")),
            colors=tuple(
                CpnColorDefinition.from_dict(_require_mapping(item, "color definition"))
                for item in _require_tuple(values["colors"], "colors")
            ),
            places=tuple(
                CpnPlaceDefinition.from_dict(_require_mapping(item, "place definition"))
                for item in _require_tuple(values["places"], "places")
            ),
            transitions=tuple(
                CpnTransitionDefinition.from_dict(
                    _require_mapping(item, "transition definition")
                )
                for item in _require_tuple(values["transitions"], "transitions")
            ),
            arcs=tuple(
                CpnArcDefinition.from_dict(_require_mapping(item, "arc definition"))
                for item in _require_tuple(values["arcs"], "arcs")
            ),
            transition_priority=tuple(
                _CpnTransitionName.from_dict(
                    _require_mapping(item, "transition priority name")
                )
                for item in _require_tuple(
                    values["transition_priority"], "transition_priority"
                )
            ),
            selection_policy=CpnSelectionPolicy(
                _require_string(values["selection_policy"], "selection_policy")
            ),
        )


def _require_fields(
    *,
    values: Mapping[str, SerializableValue],
    expected: set[str],
    label: str,
) -> None:
    """Require one exact closed field inventory."""
    if set(values) != expected:
        raise ValueError(f"{label} fields do not match the closed schema")


def _require_mapping(
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value


def _require_tuple(
    value: SerializableValue,
    label: str,
) -> tuple[SerializableValue, ...]:
    """Require one decoded typed tuple."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return value


def _require_string(value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    return value
