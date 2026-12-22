"""Canonical serialized state for one CPN transition binding."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from ..markings import CpnBinding, CpnBindingVariable
from ..transition.name import CpnTransitionName
from ..values import CpnValue
from .variable.name import CpnBindingVariableName


@dataclass(frozen=True, slots=True, kw_only=True)
class BindingVariableState(BaseTypedRecord):
    """Represent one exact variable assignment.

    Parameters
    ----------
    name
        Exact transition-local binding variable name.
    value
        Exact immutable CPN value assigned to the variable.
    """

    name: CpnBindingVariableName
    value: CpnValue

    def __post_init__(self) -> None:
        """Validate the exact immutable variable assignment."""
        super().__post_init__()

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical serialized assignment mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Exact variable name and typed CPN value state.
        """
        return {
            "variable": self.name.value,
            **self.value.to_dict(),
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        """Construct one assignment from a closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing exactly ``variable``, ``kind``, and ``value``.

        Returns
        -------
        Self
            Reconstructed immutable assignment.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The represented field set differs from the closed schema.
        """
        if set(values) != {"variable", "kind", "value"}:
            raise ValueError(
                "binding variable state fields do not match the closed schema"
            )
        variable: SerializableValue = values["variable"]
        if type(variable) is not str:
            raise TypeError("binding variable must be a string")
        return cls(
            name=CpnBindingVariableName(variable),
            value=CpnValue.from_dict(
                {"kind": values["kind"], "value": values["value"]}
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class BindingState(BaseTypedRecord):
    """Represent one immutable CPN binding through core serialization.

    Parameters
    ----------
    transition_name
        Exact transition owning the binding.
    variables
        Ordered immutable variable-assignment states.
    """

    transition_name: CpnTransitionName
    variables: tuple[BindingVariableState, ...]

    def __post_init__(self) -> None:
        """Validate exact fields and unique variable names.

        Raises
        ------
        ValueError
            A variable name occurs more than once.
        """
        super().__post_init__()
        names: tuple[CpnBindingVariableName, ...] = tuple(
            item.name for item in self.variables
        )
        if len(set(names)) != len(names):
            raise ValueError("binding variable names must be unique")

    @classmethod
    def from_binding(cls, *, binding: CpnBinding) -> Self:
        """Construct canonical state from one exact CPN binding.

        Parameters
        ----------
        binding
            Exact immutable CPN binding.

        Returns
        -------
        Self
            Canonical serialized binding state.

        Raises
        ------
        TypeError
            ``binding`` is not an exact ``CpnBinding``.
        """
        if type(binding) is not CpnBinding:
            raise TypeError("binding must be CpnBinding")
        # Preserve definition-declared variable order because ordering is part
        # of the selected binding's semantic identity; lexical sorting here
        # would silently create a different occurrence preimage.
        return cls(
            transition_name=binding.transition_name,
            variables=tuple(
                BindingVariableState(name=item.name, value=item.value)
                for item in binding.variables
            ),
        )

    def to_binding(self) -> CpnBinding:
        """Reconstruct the exact immutable CPN binding.

        Returns
        -------
        CpnBinding
            Binding with the same transition and ordered assignments.
        """
        return CpnBinding(
            transition_name=self.transition_name,
            variables=tuple(
                CpnBindingVariable(name=item.name, value=item.value)
                for item in self.variables
            ),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the canonical serialized binding mapping.

        Returns
        -------
        Mapping[str, SerializableValue]
            Transition name and ordered assignment states.
        """
        return {
            "transition": self.transition_name.value,
            "assignments": tuple(item.to_dict() for item in self.variables),
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        """Construct binding state from a closed canonical mapping.

        Parameters
        ----------
        values
            Mapping containing one transition and ordered assignments.

        Returns
        -------
        Self
            Reconstructed immutable binding state.

        Raises
        ------
        TypeError
            A represented field has the wrong type.
        ValueError
            The represented field set or assignment state is invalid.
        """
        if set(values) != {"transition", "assignments"}:
            raise ValueError("binding state fields do not match the closed schema")
        transition: SerializableValue = values["transition"]
        if type(transition) is not str:
            raise TypeError("binding transition must be a string")
        represented_variables: SerializableValue = values["assignments"]
        if type(represented_variables) is not tuple:
            raise TypeError("binding assignments must be a tuple")
        # Decode each assignment through its owning record so malformed value
        # state fails before a partially trusted BindingState can exist.
        decoded_variables: list[BindingVariableState] = []
        for item in represented_variables:
            if not isinstance(item, Mapping):
                raise TypeError("binding variable state must be a mapping")
            decoded_variables.append(BindingVariableState.from_dict(item))
        return cls(
            transition_name=CpnTransitionName(transition),
            variables=tuple(decoded_variables),
        )


def binding_state(binding: CpnBinding) -> dict[str, SerializableValue]:
    """Return the retained compatibility mapping for one binding.

    Parameters
    ----------
    binding
        Exact immutable CPN binding.

    Returns
    -------
    dict[str, SerializableValue]
        Canonical transition and ordered assignment mapping.
    """
    return dict(BindingState.from_binding(binding=binding).to_dict())


__all__: tuple[str, ...] = (
    "BindingState",
    "BindingVariableState",
    "binding_state",
)
