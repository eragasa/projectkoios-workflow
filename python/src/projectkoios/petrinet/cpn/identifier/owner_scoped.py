"""Shared owner-scoped CPN identifier semantics."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue


@dataclass(frozen=True, slots=True)
class CpnOwnerScopedIdentifier(BaseTypedRecord, ABC):
    """Runtime identifier with an explicit owner-scoped domain."""

    value: str

    @classmethod
    @abstractmethod
    def identifier_domain(cls) -> str:
        """Return the exact owner-scoped identifier domain."""

    def __post_init__(self) -> None:
        """Enforce the shared owner-scoped lexical invariant."""
        super().__post_init__()
        label = self.identifier_domain().replace("_", " ")
        if type(self.value) is not str:
            raise TypeError(f"{label} identifier value must be a string")
        if not self.value:
            raise ValueError(f"{label} identifier value must not be empty")

    def semantic_key(self) -> tuple[str, str]:
        """Return the domain-qualified runtime identifier key."""
        return (self.identifier_domain(), self.value)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact identifier state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct the identifier from exact typed state."""
        if set(values) != {"value"}:
            raise ValueError("identifier fields do not match the closed schema")
        value = values["value"]
        if type(value) is not str:
            raise TypeError("identifier value must be a string")
        return cls(value)
