"""Immutable Task and Workflow authoring values."""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Self, cast

from projectkoios.serialization.mapping_json import TypedJsonMappingDeserializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.tasks.base import Task as MothershipTask

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definitions import CpnColorDefinition

from ..cpn.fragment import CpnFragment
from ..cpn.names import CpnFragmentPortName
from ._content_identity import content_identity
from .boundary.contracts import TaskPayloadResultContract
from .boundary.records import TaskConstructorBoundary, TaskMethodBoundary
from .composition.records import (
    TaskConnection,
    TaskExitReference,
    TaskExport,
    TaskInputReference,
)
from .identities import TaskContentIdentity
from .payloads import WorkflowDomainPayloadReference, WorkflowTaskPayloadContract

_MAX_CHILD_TASKS = 4096
_MAX_TASK_DEPTH = 16
_MAX_METHOD_BOUNDARIES = 64
_CHILD_TASK_NAME = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_TYPED_JSON_DESERIALIZER = TypedJsonMappingDeserializer()


@dataclass(frozen=True, slots=True)
class _PortSemantics:
    """Allowed reference type, payload contract and CPN color of a declared port."""

    reference_type: type[TaskInputReference] | type[TaskExitReference]
    payload_contract: WorkflowTaskPayloadContract | None
    color_name: CpnColorName
    color_definition: CpnColorDefinition


class _ImmutableTaskMapping(Mapping[str, "Task"]):
    """Store one deterministic immutable parent-local child Task mapping."""

    __slots__ = ("_items", "_values")

    def __init__(self, items: tuple[tuple[str, Task], ...]) -> None:
        self._items = items
        self._values = dict(items)

    def __getitem__(self, key: str) -> Task:
        return self._values[key]

    def __iter__(self) -> Iterator[str]:
        return (name for name, _ in self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __hash__(self) -> int:
        return hash(self._items)


@dataclass(frozen=True, slots=True, kw_only=True)
class Task(MothershipTask):
    """Represent one immutable leaf or parent-local composite mini-CPN Task."""

    identity: TaskContentIdentity = field(init=False)
    fragment: CpnFragment
    constructor_boundary: TaskConstructorBoundary
    method_boundaries: tuple[TaskMethodBoundary, ...]
    connections: tuple[TaskConnection, ...] = ()
    exports: tuple[TaskExport, ...] = ()
    tasks: Mapping[str, Task] = field(default_factory=dict)

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if cls.__module__ != __name__ or cls.__name__ != "Workflow":
            raise TypeError("Workflow is the only SDK Task specialization")

    def __post_init__(self) -> None:
        """Validate Mothership fields and complete Task authoring state."""
        super().__post_init__()
        if type(self.fragment) is not CpnFragment:
            raise TypeError("fragment must be CpnFragment")
        if type(self.constructor_boundary) is not TaskConstructorBoundary:
            raise TypeError("constructor_boundary must be TaskConstructorBoundary")
        _validate_method_boundaries(self.method_boundaries)
        _validate_boundary_ports(
            fragment=self.fragment,
            constructor_boundary=self.constructor_boundary,
            method_boundaries=self.method_boundaries,
        )
        normalized = _normalize_tasks(self.tasks)
        _validate_acyclic_tasks(normalized)
        object.__setattr__(self, "tasks", normalized)
        _validate_composition(
            fragment=self.fragment,
            constructor_boundary=self.constructor_boundary,
            method_boundaries=self.method_boundaries,
            tasks=normalized,
            connections=self.connections,
            exports=self.exports,
        )
        object.__setattr__(
            self,
            "identity",
            TaskContentIdentity(
                content_identity(
                    prefix="projectkoios.workflow.task:1:",
                    values=self._identity_mapping(),
                )
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        """Return semantic authoring state covered by the Task identity."""
        return {
            "task_kind": "WORKFLOW" if type(self) is Workflow else "TASK",
            "task_id": self.task_id,
            "title": self.title,
            "objective": self.objective,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "acceptance": self.acceptance,
            "non_goals": self.non_goals,
            "fragment": self.fragment,
            "constructor_boundary": self.constructor_boundary,
            "method_boundaries": self.method_boundaries,
            "connections": self.connections,
            "exports": self.exports,
            "tasks": tuple((name, task.identity) for name, task in self.tasks.items()),
        }

    def to_mapping(self) -> Mapping[str, SerializableValue]:
        """Return the complete Task authoring mapping."""
        return {
            "identity": self.identity.to_dict(),
            "task_kind": "WORKFLOW" if type(self) is Workflow else "TASK",
            "task_id": self.task_id,
            "title": self.title,
            "objective": self.objective,
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "acceptance": list(self.acceptance),
            "non_goals": list(self.non_goals),
            "fragment": _record_mapping(self.fragment.to_json()),
            "constructor_boundary": _record_mapping(
                self.constructor_boundary.to_json()
            ),
            "method_boundaries": tuple(
                _record_mapping(boundary.to_json())
                for boundary in self.method_boundaries
            ),
            "connections": tuple(
                _record_mapping(connection.to_json()) for connection in self.connections
            ),
            "exports": tuple(
                _record_mapping(export.to_json()) for export in self.exports
            ),
            "tasks": {name: task.to_mapping() for name, task in self.tasks.items()},
        }

    @classmethod
    def from_mapping(
        cls,
        *,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one Task graph from its exact authoring mapping."""
        expected = {
            "identity",
            "task_kind",
            "task_id",
            "title",
            "objective",
            "inputs",
            "outputs",
            "acceptance",
            "non_goals",
            "fragment",
            "constructor_boundary",
            "method_boundaries",
            "connections",
            "exports",
            "tasks",
        }
        if not isinstance(values, Mapping):
            raise TypeError("task values must be a mapping")
        if set(values) != expected:
            raise ValueError("SDK Task fields must be exact")
        represented_identity = TaskContentIdentity.from_dict(
            _require_mapping(value=values["identity"], label="identity")
        )
        task_kind = _require_string(value=values["task_kind"], label="task_kind")
        if task_kind not in {"TASK", "WORKFLOW"}:
            raise ValueError("task_kind must be TASK or WORKFLOW")
        if cls is Workflow and task_kind != "WORKFLOW":
            raise ValueError("Workflow mapping must use WORKFLOW task_kind")
        target: type[Task] = Workflow if task_kind == "WORKFLOW" else Task
        represented_tasks = _require_mapping(value=values["tasks"], label="tasks")
        tasks: dict[str, Task] = {}
        for name, represented_task in represented_tasks.items():
            tasks[name] = Task.from_mapping(
                values=_require_mapping(
                    value=represented_task,
                    label=f"task {name}",
                )
            )
        method_values = _require_tuple(
            value=values["method_boundaries"], label="method_boundaries"
        )
        value = target(
            task_id=_require_string(value=values["task_id"], label="task_id"),
            title=_require_string(value=values["title"], label="title"),
            objective=_require_string(value=values["objective"], label="objective"),
            inputs=_require_string_tuple(value=values["inputs"], label="inputs"),
            outputs=_require_string_tuple(value=values["outputs"], label="outputs"),
            acceptance=_require_string_tuple(
                value=values["acceptance"], label="acceptance"
            ),
            non_goals=_require_string_tuple(
                value=values["non_goals"], label="non_goals"
            ),
            fragment=CpnFragment.from_dict(
                _require_mapping(value=values["fragment"], label="fragment")
            ),
            constructor_boundary=TaskConstructorBoundary.from_dict(
                _require_mapping(
                    value=values["constructor_boundary"],
                    label="constructor_boundary",
                )
            ),
            method_boundaries=tuple(
                TaskMethodBoundary.from_dict(
                    _require_mapping(value=item, label="method boundary")
                )
                for item in method_values
            ),
            connections=tuple(
                TaskConnection.from_dict(
                    _require_mapping(value=item, label="Task connection")
                )
                for item in _require_tuple(
                    value=values["connections"], label="connections"
                )
            ),
            exports=tuple(
                TaskExport.from_dict(_require_mapping(value=item, label="Task export"))
                for item in _require_tuple(value=values["exports"], label="exports")
            ),
            tasks=tasks,
        )
        if value.identity != represented_identity:
            raise ValueError("Task identity differs from its content")
        return cast(Self, value)


@dataclass(frozen=True, slots=True, kw_only=True)
class Workflow(Task):
    """Represent a Task compiled and persisted as its own execution boundary."""

    def __post_init__(self) -> None:
        """Validate the inherited complete Task authoring state."""
        super().__post_init__()


def _validate_method_boundaries(value: tuple[TaskMethodBoundary, ...]) -> None:
    """Validate one canonical closed method-boundary inventory."""
    if type(value) is not tuple or any(
        type(boundary) is not TaskMethodBoundary for boundary in value
    ):
        raise TypeError("method_boundaries must be a tuple of TaskMethodBoundary")
    if len(value) > _MAX_METHOD_BOUNDARIES:
        raise ValueError(f"method_boundaries exceeds {_MAX_METHOD_BOUNDARIES} entries")
    method_names = tuple(boundary.method_name for boundary in value)
    if len(set(method_names)) != len(method_names):
        raise ValueError("method boundary names must be unique")
    if method_names != tuple(sorted(method_names)):
        raise ValueError("method_boundaries must use canonical method-name order")
    transition_names = tuple(boundary.transition_name for boundary in value)
    if len(set(transition_names)) != len(transition_names):
        raise ValueError("method boundary transition names must be unique")


def _validate_boundary_ports(
    *,
    fragment: CpnFragment,
    constructor_boundary: TaskConstructorBoundary,
    method_boundaries: tuple[TaskMethodBoundary, ...],
) -> None:
    """Require every declared boundary port to exist in the right direction."""
    entry_ports = {port.name for port in fragment.entry_ports}
    exit_ports = {port.name for port in fragment.exit_ports}
    transitions = {transition.name for transition in fragment.definition.transitions}
    constructor_entries = {
        argument.port_name for argument in constructor_boundary.arguments
    }
    if not constructor_entries <= entry_ports:
        raise ValueError("constructor arguments reference unknown entry ports")
    constructor_exits = {
        constructor_boundary.initial_control_port_name,
        *(error.port_name for error in constructor_boundary.admission_errors),
    }
    if not constructor_exits <= exit_ports:
        raise ValueError("constructor outcomes reference unknown exit ports")
    for method in method_boundaries:
        if method.transition_name not in transitions:
            raise ValueError("method boundary references an unknown transition")
        method_entries = {
            method.request_port_name,
            *(argument.port_name for argument in method.arguments),
        }
        if not method_entries <= entry_ports:
            raise ValueError("method inputs reference unknown entry ports")
        method_exits = {
            method.result.port_name,
            *(error.port_name for error in method.errors),
        }
        if not method_exits <= exit_ports:
            raise ValueError("method outcomes reference unknown exit ports")


def _validate_composition(
    *,
    fragment: CpnFragment,
    constructor_boundary: TaskConstructorBoundary,
    method_boundaries: tuple[TaskMethodBoundary, ...],
    tasks: Mapping[str, Task],
    connections: tuple[TaskConnection, ...],
    exports: tuple[TaskExport, ...],
) -> None:
    """Validate canonical composition with exact-only port compatibility."""
    parent_semantics = _port_semantics(
        fragment=fragment,
        constructor_boundary=constructor_boundary,
        method_boundaries=method_boundaries,
    )
    child_semantics = {
        name: _port_semantics(
            fragment=task.fragment,
            constructor_boundary=task.constructor_boundary,
            method_boundaries=task.method_boundaries,
        )
        for name, task in tasks.items()
    }
    if type(connections) is not tuple or any(
        type(connection) is not TaskConnection for connection in connections
    ):
        raise TypeError("connections must be a tuple of TaskConnection")
    connection_keys = tuple(
        (connection.target.task_name, connection.target.port_name.value)
        for connection in connections
    )
    if len(set(connection_keys)) != len(connection_keys):
        raise ValueError("connection targets must be unique")
    if connection_keys != tuple(sorted(connection_keys)):
        raise ValueError("connections must use canonical target order")
    expected_targets = {
        (name, port.name)
        for name, task in tasks.items()
        for port in task.fragment.entry_ports
    }
    actual_targets = {
        (connection.target.task_name, connection.target.port_name)
        for connection in connections
    }
    if actual_targets != expected_targets:
        raise ValueError("connections must bind every child entry port exactly once")
    for connection in connections:
        task_name = connection.target.task_name
        assert task_name is not None
        target = _require_semantics(
            semantics=child_semantics[task_name],
            reference=connection.target,
            label="connection target",
        )
        source = connection.source
        if type(source) is TaskInputReference:
            if source.task_name is not None:
                raise ValueError("input sources must identify the containing Task")
            source_semantics = _require_semantics(
                semantics=parent_semantics,
                reference=source,
                label="input source",
            )
            _validate_exact_port_match(source=source_semantics, target=target)
        elif type(source) is TaskExitReference:
            source_semantics = _exit_semantics(
                reference=source,
                parent_semantics=parent_semantics,
                child_semantics=child_semantics,
            )
            _validate_exact_port_match(source=source_semantics, target=target)
        else:
            assert type(source) is WorkflowDomainPayloadReference
            _validate_payload_binding(source=source, target=target)

    if type(exports) is not tuple or any(
        type(export) is not TaskExport for export in exports
    ):
        raise TypeError("exports must be a tuple of TaskExport")
    export_keys = tuple(export.target.port_name.value for export in exports)
    if len(set(export_keys)) != len(export_keys):
        raise ValueError("export targets must be unique")
    if export_keys != tuple(sorted(export_keys)):
        raise ValueError("exports must use canonical target order")
    for export in exports:
        target = _require_semantics(
            semantics=parent_semantics,
            reference=export.target,
            label="export target",
        )
        source_semantics = _exit_semantics(
            reference=export.source,
            parent_semantics=parent_semantics,
            child_semantics=child_semantics,
        )
        _validate_exact_port_match(source=source_semantics, target=target)


def _port_semantics(
    *,
    fragment: CpnFragment,
    constructor_boundary: TaskConstructorBoundary,
    method_boundaries: tuple[TaskMethodBoundary, ...],
) -> dict[CpnFragmentPortName, _PortSemantics]:
    """Resolve every declared boundary port to its exact semantic contract."""
    contracts: dict[
        CpnFragmentPortName,
        WorkflowTaskPayloadContract | None,
    ] = {}

    def declare(
        name: CpnFragmentPortName,
        contract: WorkflowTaskPayloadContract | None,
    ) -> None:
        if name in contracts:
            raise ValueError("a fragment port is declared by multiple boundaries")
        contracts[name] = contract

    for argument in constructor_boundary.arguments:
        declare(argument.port_name, argument.payload_contract)
    declare(constructor_boundary.initial_control_port_name, None)
    for error in constructor_boundary.admission_errors:
        declare(error.port_name, error.contract.payload_contract)
    for method in method_boundaries:
        declare(method.request_port_name, None)
        for argument in method.arguments:
            declare(argument.port_name, argument.payload_contract)
        result_contract = method.result.contract
        declare(
            method.result.port_name,
            result_contract.payload_contract
            if type(result_contract) is TaskPayloadResultContract
            else None,
        )
        for error in method.errors:
            declare(error.port_name, error.contract.payload_contract)

    # The fragment owns direction. Equal colors and payload contracts alone
    # cannot distinguish an input from an exit in the same Task.
    ports: dict[
        CpnFragmentPortName,
        tuple[type[TaskInputReference] | type[TaskExitReference], CpnColorName],
    ] = {
        port.name: (reference_type, port.color_name)
        for reference_type, group in (
            (TaskInputReference, fragment.entry_ports),
            (TaskExitReference, fragment.exit_ports),
        )
        for port in group
    }
    colors: dict[CpnColorName, CpnColorDefinition] = {
        color.name: color for color in fragment.definition.colors
    }
    resolved: dict[CpnFragmentPortName, _PortSemantics] = {}
    for name, contract in contracts.items():
        reference_type, color_name = ports[name]
        resolved[name] = _PortSemantics(
            reference_type=reference_type,
            payload_contract=contract,
            color_name=color_name,
            color_definition=colors[color_name],
        )
    return resolved


def _require_semantics(
    *,
    semantics: Mapping[CpnFragmentPortName, _PortSemantics],
    reference: TaskInputReference | TaskExitReference,
    label: str,
) -> _PortSemantics:
    """Resolve a declared port only in the reference's required direction."""
    result: _PortSemantics | None = semantics.get(reference.port_name)
    if result is None:
        raise ValueError(f"{label} is not declared by a Task boundary")
    if type(reference) is not result.reference_type:
        direction: str = "entry" if type(reference) is TaskInputReference else "exit"
        raise ValueError(f"{label} must reference an {direction} port")
    return result


def _exit_semantics(
    *,
    reference: TaskExitReference,
    parent_semantics: Mapping[CpnFragmentPortName, _PortSemantics],
    child_semantics: Mapping[
        str,
        Mapping[CpnFragmentPortName, _PortSemantics],
    ],
) -> _PortSemantics:
    """Return exact semantics for a containing-Task or child exit reference."""
    if reference.task_name is None:
        return _require_semantics(
            semantics=parent_semantics,
            reference=reference,
            label="exit reference",
        )
    semantics = child_semantics.get(reference.task_name)
    if semantics is None:
        raise ValueError("exit reference identifies an unknown child Task")
    return _require_semantics(
        semantics=semantics,
        reference=reference,
        label="exit reference",
    )


def _validate_exact_port_match(
    *,
    source: _PortSemantics,
    target: _PortSemantics,
) -> None:
    """Require exact semantic and CPN color equality for a direct edge."""
    if (source.payload_contract is None) != (target.payload_contract is None):
        raise ValueError("direct connection mixes control and payload ports")
    if source.payload_contract != target.payload_contract:
        raise ValueError("direct connection payload contracts differ")
    if (
        source.color_name != target.color_name
        or source.color_definition != target.color_definition
    ):
        raise ValueError("direct connection CPN color definitions differ")


def _validate_payload_binding(
    *,
    source: WorkflowDomainPayloadReference,
    target: _PortSemantics,
) -> None:
    """Require one payload reference to satisfy its exact target declaration."""
    contract = target.payload_contract
    if contract is None:
        raise ValueError("payload references cannot bind control ports")
    if (
        source.schema_identity != contract.schema_identity
        or source.media_type != contract.media_type
        or source.byte_size > contract.maximum_owner_byte_length
    ):
        raise ValueError("payload reference does not satisfy the target contract")


def _normalize_tasks(value: Mapping[str, Task]) -> _ImmutableTaskMapping:
    if not isinstance(value, Mapping):
        raise TypeError("tasks must be a mapping")
    if len(value) > _MAX_CHILD_TASKS:
        raise ValueError(f"tasks exceeds {_MAX_CHILD_TASKS} entries")
    items: list[tuple[str, Task]] = []
    for name, task in value.items():
        if type(name) is not str or _CHILD_TASK_NAME.fullmatch(name) is None:
            raise ValueError("task names must be lowercase semantic slugs")
        if not isinstance(task, Task):
            raise TypeError("tasks values must be Task instances")
        items.append((name, task))
    return _ImmutableTaskMapping(tuple(sorted(items)))


def _validate_acyclic_tasks(tasks: Mapping[str, Task]) -> None:
    def visit(task: Task, active: frozenset[int], depth: int) -> None:
        if depth > _MAX_TASK_DEPTH:
            raise ValueError(f"tasks exceeds {_MAX_TASK_DEPTH} levels")
        identity = id(task)
        if identity in active:
            raise ValueError("tasks must be acyclic")
        descendants = active | {identity}
        for child in task.tasks.values():
            visit(child, descendants, depth + 1)

    for child in tasks.values():
        visit(child, frozenset(), 1)


def _record_mapping(wire: bytes) -> Mapping[str, SerializableValue]:
    """Decode one standard typed-record document to its mapping value."""
    value = _TYPED_JSON_DESERIALIZER.deserialize(wire)
    if not isinstance(value, Mapping):
        raise TypeError("typed record document must decode to a mapping")
    return value


def _require_mapping(
    *,
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one string-keyed mapping."""
    if not isinstance(value, Mapping) or any(type(key) is not str for key in value):
        raise TypeError(f"{label} must be a string-keyed mapping")
    return value


def _require_tuple(
    *,
    value: SerializableValue,
    label: str,
) -> tuple[SerializableValue, ...]:
    """Require one typed tuple."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return value


def _require_string(*, value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    return value


def _require_string_tuple(
    *,
    value: SerializableValue,
    label: str,
) -> tuple[str, ...]:
    """Reconstruct one exact tuple from a string list."""
    if type(value) is not list:
        raise TypeError(f"{label} must be a list")
    result: list[str] = []
    for item in value:
        if type(item) is not str:
            raise TypeError(f"{label} values must be strings")
        result.append(item)
    return tuple(result)


__all__: tuple[str, ...] = ()
