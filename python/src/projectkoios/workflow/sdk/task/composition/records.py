"""Immutable references and connections for parent-local Task composition."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.enums import StrWireEnum
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from ...cpn.names import CpnFragmentPortName
from ..payloads import WorkflowDomainPayloadReference

_TASK_NAME = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


class TaskConnectionSourceKind(StrWireEnum):
    """Closed source alternatives for one bound child input."""

    INPUT = "INPUT"
    EXIT = "EXIT"
    PAYLOAD = "PAYLOAD"


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskInputReference(BaseTypedRecord):
    """Reference one exact Task fragment entry port.

    ``task_name=None`` identifies the containing Task's own external input.
    A non-``None`` name identifies one parent-local child Task input.
    """

    task_name: str | None
    port_name: CpnFragmentPortName

    def __post_init__(self) -> None:
        """Validate the optional parent-local Task name and exact port."""
        super().__post_init__()
        _validate_task_name(value=self.task_name)
        if type(self.port_name) is not CpnFragmentPortName:
            raise TypeError("port_name must be CpnFragmentPortName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact input-reference state."""
        return {
            "task_name": self.task_name,
            "port_name": self.port_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one input reference from exact typed state."""
        if set(values) != {"task_name", "port_name"}:
            raise ValueError("input reference fields do not match the closed schema")
        return cls(
            task_name=_optional_task_name(value=values["task_name"]),
            port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["port_name"],
                    label="port_name",
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskExitReference(BaseTypedRecord):
    """Reference one exact Task fragment exit port.

    ``task_name=None`` identifies the containing Task's own exit. A non-``None``
    name identifies one parent-local child Task exit.
    """

    task_name: str | None
    port_name: CpnFragmentPortName

    def __post_init__(self) -> None:
        """Validate the optional parent-local Task name and exact port."""
        super().__post_init__()
        _validate_task_name(value=self.task_name)
        if type(self.port_name) is not CpnFragmentPortName:
            raise TypeError("port_name must be CpnFragmentPortName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact exit-reference state."""
        return {
            "task_name": self.task_name,
            "port_name": self.port_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one exit reference from exact typed state."""
        if set(values) != {"task_name", "port_name"}:
            raise ValueError("exit reference fields do not match the closed schema")
        return cls(
            task_name=_optional_task_name(value=values["task_name"]),
            port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["port_name"],
                    label="port_name",
                )
            ),
        )


type TaskConnectionSource = (
    TaskInputReference | TaskExitReference | WorkflowDomainPayloadReference
)


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskConnection(BaseTypedRecord):
    """Bind one immutable source to one exact parent-local child input."""

    source: TaskConnectionSource
    target: TaskInputReference

    def __post_init__(self) -> None:
        """Validate the closed source union and child-only target."""
        super().__post_init__()
        if type(self.source) not in {
            TaskInputReference,
            TaskExitReference,
            WorkflowDomainPayloadReference,
        }:
            raise TypeError("source must be a closed Task connection source")
        if type(self.target) is not TaskInputReference:
            raise TypeError("target must be TaskInputReference")
        if self.target.task_name is None:
            raise ValueError("connection target must identify a child Task")
        if (
            type(self.source) is TaskInputReference
            and self.source.task_name is not None
        ):
            raise ValueError("an input source must identify the containing Task")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact connection state with a closed source discriminant."""
        if type(self.source) is TaskInputReference:
            source_kind = TaskConnectionSourceKind.INPUT
        elif type(self.source) is TaskExitReference:
            source_kind = TaskConnectionSourceKind.EXIT
        else:
            source_kind = TaskConnectionSourceKind.PAYLOAD
        return {
            "source_kind": source_kind.to_wire(),
            "source": self.source,
            "target": self.target,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one connection from exact typed state."""
        if set(values) != {"source_kind", "source", "target"}:
            raise ValueError("Task connection fields do not match the closed schema")
        source_kind = TaskConnectionSourceKind.from_wire(
            _require_string(value=values["source_kind"], label="source_kind")
        )
        source_mapping = _require_mapping(value=values["source"], label="source")
        source: TaskConnectionSource
        if source_kind is TaskConnectionSourceKind.INPUT:
            source = TaskInputReference.from_dict(source_mapping)
        elif source_kind is TaskConnectionSourceKind.EXIT:
            source = TaskExitReference.from_dict(source_mapping)
        else:
            source = WorkflowDomainPayloadReference.from_dict(source_mapping)
        return cls(
            source=source,
            target=TaskInputReference.from_dict(
                _require_mapping(value=values["target"], label="target")
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskExport(BaseTypedRecord):
    """Bind one Task or child exit to one containing Task exit boundary."""

    source: TaskExitReference
    target: TaskExitReference

    def __post_init__(self) -> None:
        """Validate exact exit references and a containing-Task target."""
        super().__post_init__()
        if type(self.source) is not TaskExitReference:
            raise TypeError("source must be TaskExitReference")
        if type(self.target) is not TaskExitReference:
            raise TypeError("target must be TaskExitReference")
        if self.target.task_name is not None:
            raise ValueError("export target must identify the containing Task")
        if self.source == self.target:
            raise ValueError("export source and target must differ")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact export state."""
        return {"source": self.source, "target": self.target}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one Task export from exact typed state."""
        if set(values) != {"source", "target"}:
            raise ValueError("Task export fields do not match the closed schema")
        return cls(
            source=TaskExitReference.from_dict(
                _require_mapping(value=values["source"], label="source")
            ),
            target=TaskExitReference.from_dict(
                _require_mapping(value=values["target"], label="target")
            ),
        )


def _validate_task_name(*, value: str | None) -> None:
    """Validate one optional bounded parent-local Task name."""
    if value is None:
        return
    if type(value) is not str:
        raise TypeError("task_name must be a string or None")
    if len(value) > 128 or not value.isascii() or _TASK_NAME.fullmatch(value) is None:
        raise ValueError("task_name must be a bounded semantic slug")


def _optional_task_name(*, value: SerializableValue) -> str | None:
    """Reconstruct one optional parent-local Task name."""
    if value is None:
        return None
    if type(value) is not str:
        raise TypeError("task_name must be a string or None")
    return value


def _require_mapping(
    *,
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value


def _require_string(*, value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    return value


__all__: tuple[str, ...] = ()
