"""Nominal identities for Workflow SDK CPN authoring records."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from ..task._task_contract_validation import validate_candidate_content_identity

_FRAGMENT_IDENTITY_PREFIX = "projectkoios.workflow.cpn-fragment:1:"


@dataclass(frozen=True, slots=True)
class CpnFragmentIdentity(BaseTypedRecord):
    """Identify one exact immutable Task-local CPN fragment."""

    value: str

    def __post_init__(self) -> None:
        """Validate the content-derived fragment identity."""
        super().__post_init__()
        validate_candidate_content_identity(
            self.value,
            prefix=_FRAGMENT_IDENTITY_PREFIX,
            label=type(self).__name__,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact fragment-identity state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one fragment identity from exact typed state."""
        if set(values) != {"value"}:
            raise ValueError("fragment identity fields do not match the closed schema")
        value = values["value"]
        if type(value) is not str:
            raise TypeError("fragment identity value must be a string")
        return cls(value)


__all__: tuple[str, ...] = ()
