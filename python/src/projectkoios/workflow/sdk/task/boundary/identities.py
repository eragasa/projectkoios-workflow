"""Content-derived identities for immutable Task boundaries."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .._task_contract_validation import validate_candidate_content_identity

_CONSTRUCTOR_PREFIX = "projectkoios.workflow.task-constructor-boundary:1:"
_METHOD_PREFIX = "projectkoios.workflow.task-method-boundary:1:"


@dataclass(frozen=True, slots=True)
class TaskConstructorBoundaryIdentity(BaseTypedRecord):
    """Identify one exact immutable constructor boundary."""

    value: str

    def __post_init__(self) -> None:
        """Validate the constructor-boundary content identity."""
        super().__post_init__()
        validate_candidate_content_identity(
            self.value,
            prefix=_CONSTRUCTOR_PREFIX,
            label=type(self).__name__,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact identity state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one identity from exact typed state."""
        return cls(
            _identity_value(values=values, label="constructor boundary identity")
        )


@dataclass(frozen=True, slots=True)
class TaskMethodBoundaryIdentity(BaseTypedRecord):
    """Identify one exact immutable method boundary."""

    value: str

    def __post_init__(self) -> None:
        """Validate the method-boundary content identity."""
        super().__post_init__()
        validate_candidate_content_identity(
            self.value,
            prefix=_METHOD_PREFIX,
            label=type(self).__name__,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact identity state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one identity from exact typed state."""
        return cls(_identity_value(values=values, label="method boundary identity"))


def _identity_value(
    *,
    values: Mapping[str, SerializableValue],
    label: str,
) -> str:
    """Return one exact identity value from a closed mapping."""
    if set(values) != {"value"}:
        raise ValueError(f"{label} fields do not match the closed schema")
    value = values["value"]
    if type(value) is not str:
        raise TypeError(f"{label} value must be a string")
    return value


__all__: tuple[str, ...] = ()
