"""Parent-local lexical names for Workflow SDK CPN authoring."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

_PORT_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


@dataclass(frozen=True, slots=True)
class CpnFragmentPortName(BaseTypedRecord):
    """Name one parent-local entry or exit port within a CPN fragment."""

    value: str

    def __post_init__(self) -> None:
        """Validate one bounded semantic port name."""
        super().__post_init__()
        if type(self.value) is not str:
            raise TypeError("fragment port name value must be a string")
        if not self.value.isascii():
            raise ValueError("fragment port name value must be ASCII")
        if len(self.value) > 128 or _PORT_NAME_PATTERN.fullmatch(self.value) is None:
            raise ValueError("fragment port name must be a bounded semantic slug")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact fragment-port name state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one fragment-port name from exact typed state."""
        if set(values) != {"value"}:
            raise ValueError("fragment port name fields do not match the closed schema")
        value = values["value"]
        if type(value) is not str:
            raise TypeError("fragment port name value must be a string")
        return cls(value)


__all__: tuple[str, ...] = ()
