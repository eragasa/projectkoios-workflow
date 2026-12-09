"""Canonical CpnBindingVariableName declaration."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue


@dataclass(frozen=True, slots=True)
class CpnBindingVariableName(BaseTypedRecord):
    """Transition-local name of one variable in a transition binding.

    Parameters
    ----------
    value
        Nonempty owner-local lexical name.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in string.
    ValueError
        ``value`` is empty.
    """

    value: str

    def __post_init__(self) -> None:
        """Validate the exact built-in nonempty string boundary."""
        super().__post_init__()
        if type(self.value) is not str:
            raise TypeError("binding variable name value must be a string")
        if not self.value:
            raise ValueError("binding variable name value must not be empty")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact variable-name state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct the variable name from exact typed state."""
        if set(values) != {"value"}:
            raise ValueError(
                "binding variable name fields do not match the closed schema"
            )
        value = values["value"]
        if type(value) is not str:
            raise TypeError("binding variable name value must be a string")
        return cls(value)
