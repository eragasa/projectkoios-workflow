"""Sealed nominal Task/Workflow source candidates."""

from __future__ import annotations

from abc import ABC, ABCMeta, abstractmethod
from dataclasses import is_dataclass
from typing import ClassVar, get_origin

from ._candidate_no_pickle import CandidateNoPickle
from .definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowEffectfulTaskRoute,
    WorkflowExportMapping,
    WorkflowInputMapping,
    WorkflowPureTaskRoute,
    WorkflowTaskConnection,
    WorkflowTaskDefinition,
    WorkflowTaskInstanceDeclaration,
    WorkflowTaskPortDeclaration,
)
from .identities import WorkflowTaskDefinitionIdentity

_SOURCE_BASES_READY = False
_FORBIDDEN_SUBCLASS_MEMBERS = frozenset(
    {
        "__new__",
        "__init__",
        "__init_subclass__",
        "__setattr__",
        "__delattr__",
        "__dict__",
        "__getattribute__",
        "__getattr__",
        "__getstate__",
        "__setstate__",
        "__reduce__",
        "__reduce_ex__",
        "definition",
        "_definition_snapshot",
        "_sealed",
        "_source_family",
    }
)
_FORBIDDEN_CLASS_MARKERS = frozenset(
    {
        "__attrs_attrs__",
        "__dataclass_fields__",
        "__dataclass_params__",
    }
)


class _TaskSourceMeta(ABCMeta):
    """Prevent post-declaration replacement of sealed source operations."""

    def __setattr__(cls, name: str, value: object) -> None:
        if (
            _SOURCE_BASES_READY
            and name in _FORBIDDEN_SUBCLASS_MEMBERS | _FORBIDDEN_CLASS_MARKERS
            and Task in cls.__mro__
        ):
            raise TypeError(f"Task source class member {name!r} is sealed")
        super().__setattr__(name, value)

    def __delattr__(cls, name: str) -> None:
        if (
            _SOURCE_BASES_READY
            and name in _FORBIDDEN_SUBCLASS_MEMBERS | _FORBIDDEN_CLASS_MARKERS
            and Task in cls.__mro__
        ):
            raise TypeError(f"Task source class member {name!r} is sealed")
        super().__delattr__(name)


class Task(CandidateNoPickle, ABC, metaclass=_TaskSourceMeta):
    """Nominal sealed source root for atomic and composite Tasks."""

    __slots__ = ("_definition_snapshot", "_sealed")
    _definition_snapshot: WorkflowTaskDefinition
    _sealed: bool

    def __new__(cls, *args: object, **kwargs: object) -> Task:
        if cls is Task:
            raise TypeError("Task cannot be instantiated directly")
        if cls not in {AtomicTask, Workflow}:
            _validate_owner_source_class(cls)
        _validate_sealed_implementations()
        return super().__new__(cls)

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if not _SOURCE_BASES_READY:
            if cls.__module__ != __name__ or cls.__name__ not in {
                "AtomicTask",
                "Workflow",
            }:
                raise TypeError("owners must subclass AtomicTask or Workflow")
            return
        if Task in cls.__bases__:
            raise TypeError("owners must not subclass Task directly")
        if len(cls.__bases__) != 1:
            raise TypeError("Task source multiple inheritance is not supported")
        if cls.__bases__[0] not in {AtomicTask, Workflow}:
            raise TypeError("Task owners must directly subclass one source family")
        if cls.__dict__.get("__slots__") != ():
            raise TypeError("Task source subclasses must declare __slots__ = ()")
        forbidden = _FORBIDDEN_SUBCLASS_MEMBERS.intersection(cls.__dict__)
        if forbidden:
            raise TypeError(
                "Task source subclass overrides sealed members: "
                + ", ".join(sorted(forbidden))
            )
        annotations = cls.__dict__.get("__annotations__", {})
        if type(annotations) is not dict:
            raise TypeError("Task source annotations must be a mapping")
        for name, annotation in annotations.items():
            if not _is_class_var(annotation):
                raise TypeError(f"Task source subclass field {name!r} must be ClassVar")
        for value in cls.__dict__.values():
            marker_package = type(value).__module__.partition(".")[0]
            if marker_package in {"attr", "attrs"}:
                raise TypeError("attrs instance fields are not supported")

    @property
    def definition(self) -> WorkflowTaskDefinition:
        """Return the exact definition snapshot captured at construction."""
        return self._definition_snapshot

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("Task source instances are immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("Task source instances are immutable")

    @classmethod
    @abstractmethod
    def _source_family(cls) -> str:
        raise NotImplementedError


class AtomicTask(Task):
    """Source for one exact pure or effectful atomic Task definition."""

    __slots__ = ()

    @classmethod
    def _source_family(cls) -> str:
        return "ATOMIC_TASK"

    def __init__(
        self,
        *,
        definition_identity: WorkflowTaskDefinitionIdentity,
        input_ports: tuple[WorkflowTaskPortDeclaration, ...],
        output_ports: tuple[WorkflowTaskPortDeclaration, ...],
        route: WorkflowPureTaskRoute | WorkflowEffectfulTaskRoute,
        contract_version: str,
    ) -> None:
        if hasattr(self, "_sealed"):
            raise TypeError("Task source is already initialized")
        definition = WorkflowAtomicTaskDefinition(
            definition_identity=definition_identity,
            input_ports=input_ports,
            output_ports=output_ports,
            route=route,
            contract_version=contract_version,
        )
        object.__setattr__(self, "_definition_snapshot", definition)
        object.__setattr__(self, "_sealed", True)


class Workflow(Task):
    """Source for one exact immutable composite Workflow definition."""

    __slots__ = ()

    @classmethod
    def _source_family(cls) -> str:
        return "WORKFLOW"

    def __init__(
        self,
        *,
        definition_identity: WorkflowTaskDefinitionIdentity,
        input_ports: tuple[WorkflowTaskPortDeclaration, ...],
        output_ports: tuple[WorkflowTaskPortDeclaration, ...],
        task_instances: tuple[WorkflowTaskInstanceDeclaration, ...],
        connections: tuple[WorkflowTaskConnection, ...],
        input_mappings: tuple[WorkflowInputMapping, ...],
        export_mappings: tuple[WorkflowExportMapping, ...],
        contract_version: str,
    ) -> None:
        if hasattr(self, "_sealed"):
            raise TypeError("Task source is already initialized")
        definition = WorkflowDefinition(
            definition_identity=definition_identity,
            input_ports=input_ports,
            output_ports=output_ports,
            task_instances=task_instances,
            connections=connections,
            input_mappings=input_mappings,
            export_mappings=export_mappings,
            contract_version=contract_version,
        )
        object.__setattr__(self, "_definition_snapshot", definition)
        object.__setattr__(self, "_sealed", True)


_SEALED_IMPLEMENTATIONS = {
    "Task.__new__": Task.__dict__["__new__"],
    "Task.__init_subclass__": Task.__dict__["__init_subclass__"],
    "Task.__setattr__": Task.__dict__["__setattr__"],
    "Task.__delattr__": Task.__dict__["__delattr__"],
    "Task.definition": Task.__dict__["definition"],
    "AtomicTask.__init__": AtomicTask.__dict__["__init__"],
    "AtomicTask._source_family": AtomicTask.__dict__["_source_family"],
    "Workflow.__init__": Workflow.__dict__["__init__"],
    "Workflow._source_family": Workflow.__dict__["_source_family"],
}
_SOURCE_BASES_READY = True


def _validate_owner_source_class(cls: type[object]) -> None:
    if len(cls.__bases__) != 1 or cls.__bases__[0] not in {AtomicTask, Workflow}:
        raise TypeError("Task owners must directly subclass one source family")
    if cls.__dict__.get("__slots__") != ():
        raise TypeError("Task source subclasses must declare __slots__ = ()")
    forbidden = _FORBIDDEN_SUBCLASS_MEMBERS.intersection(cls.__dict__)
    if forbidden:
        raise TypeError(
            "Task source subclass overrides sealed members: "
            + ", ".join(sorted(forbidden))
        )
    markers = _FORBIDDEN_CLASS_MARKERS.intersection(cls.__dict__)
    if markers or is_dataclass(cls):
        raise TypeError("dataclass/attrs Task source fields are not supported")
    annotations = cls.__dict__.get("__annotations__", {})
    if type(annotations) is not dict:
        raise TypeError("Task source annotations must be a mapping")
    for name, annotation in annotations.items():
        if not _is_class_var(annotation):
            raise TypeError(f"Task source subclass field {name!r} must be ClassVar")
    for value in cls.__dict__.values():
        marker_package = type(value).__module__.partition(".")[0]
        if marker_package in {"attr", "attrs"}:
            raise TypeError("attrs instance fields are not supported")


def _validate_sealed_implementations() -> None:
    current = {
        "Task.__new__": Task.__dict__["__new__"],
        "Task.__init_subclass__": Task.__dict__["__init_subclass__"],
        "Task.__setattr__": Task.__dict__["__setattr__"],
        "Task.__delattr__": Task.__dict__["__delattr__"],
        "Task.definition": Task.__dict__["definition"],
        "AtomicTask.__init__": AtomicTask.__dict__["__init__"],
        "AtomicTask._source_family": AtomicTask.__dict__["_source_family"],
        "Workflow.__init__": Workflow.__dict__["__init__"],
        "Workflow._source_family": Workflow.__dict__["_source_family"],
    }
    if any(
        current[name] is not value for name, value in _SEALED_IMPLEMENTATIONS.items()
    ):
        raise TypeError("SDK Task source implementation was replaced")


def _is_class_var(annotation: object) -> bool:
    if get_origin(annotation) is ClassVar:
        return True
    if type(annotation) is str:
        compact = annotation.replace(" ", "")
        return compact.startswith(("ClassVar[", "typing.ClassVar["))
    return False


__all__: tuple[str, ...] = ()
