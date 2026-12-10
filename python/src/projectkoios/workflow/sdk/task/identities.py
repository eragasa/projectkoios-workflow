"""Nominal identities for the unreleased Task/Workflow SDK candidate."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .._validation import validate_identity
from ._task_contract_validation import validate_candidate_content_identity


@dataclass(frozen=True, slots=True)
class TaskContentIdentity(BaseTypedRecord):
    """Identify one exact immutable SDK Task authoring value."""

    value: str

    def __post_init__(self) -> None:
        """Validate the Task content-derived identity."""
        super().__post_init__()
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task:1:",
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
        """Reconstruct one Task content identity from exact typed state."""
        if set(values) != {"value"}:
            raise ValueError(
                "Task content identity fields do not match the closed schema"
            )
        value = values["value"]
        if type(value) is not str:
            raise TypeError("Task content identity value must be a string")
        return cls(value)


@dataclass(frozen=True, slots=True)
class _LexicalIdentity:
    value: str

    def __post_init__(self) -> None:
        validate_identity(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class WorkflowTaskPayloadContractIdentity:
    """Identify one exact role-free Task payload contract candidate."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-payload-contract:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowDomainPayloadReferenceIdentity:
    """Identify one exact six-field domain payload reference candidate."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.payload-reference:1:",
            label=type(self).__name__,
        )
