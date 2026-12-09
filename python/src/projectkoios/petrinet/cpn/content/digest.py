"""Content digest derivation through Project Koios typed records."""

from collections.abc import Mapping
from hashlib import sha256
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue


class _CpnContentStateRecord(BaseTypedRecord):
    """Adapt one CPN identity state to the standard typed-record boundary."""

    __slots__ = ("_values",)

    def __init__(self, values: Mapping[str, SerializableValue]) -> None:
        """Retain one private copy of the domain-owned state mapping."""
        if not isinstance(values, Mapping):
            raise TypeError("values must be a mapping")
        self._values = dict(values)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the domain-owned state mapping."""
        return self._values

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct the typed record from its exact mapping."""
        return cls(values)


def content_digest(state: Mapping[str, SerializableValue]) -> str:
    """Return SHA-256 over standard Project Koios canonical JSON."""
    record = _CpnContentStateRecord.from_dict(state)
    return sha256(record.to_json()).hexdigest()
