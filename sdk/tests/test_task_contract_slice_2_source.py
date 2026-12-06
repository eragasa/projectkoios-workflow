from __future__ import annotations

import inspect
from dataclasses import dataclass
from typing import ClassVar

import projectkoios.workflow_sdk as workflow_sdk
import projectkoios.workflow_sdk.definitions as definition_module
import projectkoios.workflow_sdk.source as source_module
import pytest
from projectkoios.workflow_sdk.definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowPureTaskRoute,
    WorkflowTaskDefinition,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowTaskActionContractIdentity,
    WorkflowTaskDefinitionIdentity,
)
from projectkoios.workflow_sdk.source import AtomicTask, Task, Workflow

_VERSION = "0.2.0a1"


def _route() -> WorkflowPureTaskRoute:
    return WorkflowPureTaskRoute(
        action_contract_identity=WorkflowTaskActionContractIdentity("test.action"),
        input_roles=(),
        output_roles=(),
        evidence_roles=(),
        contract_version=_VERSION,
    )


class _OwnerAtomic(AtomicTask):
    __slots__ = ()
    OWNER: ClassVar[str] = "simulations"

    def owner_label(self) -> str:
        return self.OWNER


class _OwnerWorkflow(Workflow):
    __slots__ = ()


def _atomic() -> _OwnerAtomic:
    return _OwnerAtomic(
        definition_identity=WorkflowTaskDefinitionIdentity("test.atomic"),
        input_ports=(),
        output_ports=(),
        route=_route(),
        contract_version=_VERSION,
    )


def _workflow() -> _OwnerWorkflow:
    return _OwnerWorkflow(
        definition_identity=WorkflowTaskDefinitionIdentity("test.workflow"),
        input_ports=(),
        output_ports=(),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )


def test_owner_sources_capture_one_identical_frozen_snapshot() -> None:
    task = _atomic()
    workflow = _workflow()
    first = task.definition
    second = task.definition
    assert first is second
    assert type(first) is WorkflowAtomicTaskDefinition
    assert first.definition_identity == WorkflowTaskDefinitionIdentity("test.atomic")
    workflow_definition = workflow.definition
    assert type(workflow_definition) is WorkflowDefinition
    assert workflow_definition.definition_identity == WorkflowTaskDefinitionIdentity(
        "test.workflow"
    )
    assert task.owner_label() == "simulations"
    assert not hasattr(task, "__dict__")
    assert not hasattr(workflow, "__dict__")


def test_source_instance_assignment_deletion_and_repeat_init_fail() -> None:
    task = _atomic()
    with pytest.raises(AttributeError):
        task.extra = "mutable"
    with pytest.raises(AttributeError):
        task._definition_snapshot = task.definition
    with pytest.raises(AttributeError):
        del task._sealed
    with pytest.raises(TypeError):
        _OwnerAtomic.__init__(
            task,
            definition_identity=WorkflowTaskDefinitionIdentity("other"),
            input_ports=(),
            output_ports=(),
            route=_route(),
            contract_version=_VERSION,
        )


def test_source_constructors_reject_mutable_collections() -> None:
    with pytest.raises(TypeError):
        _OwnerAtomic(
            definition_identity=WorkflowTaskDefinitionIdentity("mutable-input"),
            input_ports=[],  # type: ignore[arg-type]
            output_ports=(),
            route=_route(),
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        _OwnerWorkflow(
            definition_identity=WorkflowTaskDefinitionIdentity("mutable-workflow"),
            input_ports=(),
            output_ports=(),
            task_instances=[],  # type: ignore[arg-type]
            connections=(),
            input_mappings=(),
            export_mappings=(),
            contract_version=_VERSION,
        )


def test_task_is_abstract_while_sdk_specializations_are_directly_constructible() -> (
    None
):
    with pytest.raises(TypeError):
        Task()  # type: ignore[abstract]
    atomic = AtomicTask(
        definition_identity=WorkflowTaskDefinitionIdentity("base"),
        input_ports=(),
        output_ports=(),
        route=_route(),
        contract_version=_VERSION,
    )
    workflow = Workflow(
        definition_identity=WorkflowTaskDefinitionIdentity("base-workflow"),
        input_ports=(),
        output_ports=(),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    assert type(atomic) is AtomicTask
    assert type(atomic.definition) is WorkflowAtomicTaskDefinition
    assert type(workflow) is Workflow
    assert type(workflow.definition) is WorkflowDefinition
    assert list(inspect.signature(AtomicTask).parameters) == [
        "definition_identity",
        "input_ports",
        "output_ports",
        "route",
        "contract_version",
    ]
    assert list(inspect.signature(Workflow).parameters) == [
        "definition_identity",
        "input_ports",
        "output_ports",
        "task_instances",
        "connections",
        "input_mappings",
        "export_mappings",
        "contract_version",
    ]
    assert all(
        parameter.kind is inspect.Parameter.KEYWORD_ONLY
        for parameter in inspect.signature(AtomicTask).parameters.values()
    )
    with pytest.raises(TypeError):

        class DirectTask(Task):
            __slots__ = ()

            @classmethod
            def _source_family(cls) -> str:
                return "invalid"


def test_source_subclass_shape_is_closed() -> None:
    with pytest.raises(TypeError):

        class DeepOwner(_OwnerAtomic):
            __slots__ = ()

    with pytest.raises(TypeError):

        class DictionaryOwner(AtomicTask):
            pass

    with pytest.raises(TypeError):

        class SlotOwner(AtomicTask):
            __slots__ = ("state",)

    with pytest.raises(TypeError):

        class FieldOwner(AtomicTask):
            __slots__ = ()
            state: str

    with pytest.raises(TypeError):

        @dataclass
        class DataclassOwner(AtomicTask):
            __slots__ = ()
            state: str

    with pytest.raises(TypeError):

        @dataclass
        class EmptyDataclassOwner(AtomicTask):
            __slots__ = ()

    class Helper:
        __slots__ = ()

    with pytest.raises(TypeError):

        class MultipleOwner(AtomicTask, Helper):
            __slots__ = ()

    with pytest.raises(TypeError):

        class MixedOwner(AtomicTask, Workflow):
            __slots__ = ()


def test_every_source_state_operation_is_non_overridable() -> None:
    replacements: dict[str, object] = {
        "__new__": object.__new__,
        "__init__": lambda self: None,
        "__init_subclass__": classmethod(lambda cls: None),
        "__setattr__": object.__setattr__,
        "__delattr__": object.__delattr__,
        "__dict__": property(lambda self: {}),
        "__getattribute__": object.__getattribute__,
        "__getattr__": lambda self, name: None,
        "__getstate__": lambda self: None,
        "__setstate__": lambda self, state: None,
        "__reduce__": lambda self: None,
        "__reduce_ex__": lambda self, protocol: None,
        "definition": property(lambda self: None),
        "_definition_snapshot": None,
        "_sealed": False,
        "_source_family": classmethod(lambda cls: "changed"),
    }
    for name, replacement in replacements.items():
        with pytest.raises(TypeError):
            type(
                f"Override{name}",
                (AtomicTask,),
                {"__slots__": (), name: replacement},
            )


def test_post_creation_sealed_member_replacement_is_rejected() -> None:
    class Owner(AtomicTask):
        __slots__ = ()

    with pytest.raises(TypeError, match="sealed"):
        Owner.__init__ = lambda self: None  # type: ignore[method-assign, assignment, misc]
    with pytest.raises(TypeError, match="sealed"):
        Owner.definition = property(lambda self: None)  # type: ignore[assignment]
    with pytest.raises(TypeError, match="sealed"):
        del Owner.__setattr__


def test_snapshot_has_only_bounded_definition_state() -> None:
    task = _atomic()
    definition = task.definition
    assert type(definition) is WorkflowAtomicTaskDefinition
    assert definition.input_ports == ()
    assert definition.output_ports == ()
    assert type(definition.route) is WorkflowPureTaskRoute
    assert not callable(definition.route.action_contract_identity)
    forbidden = {
        "child",
        "credential",
        "firer",
        "handler",
        "marking",
        "path",
        "payload",
        "provider",
        "repository",
        "run",
    }
    assert forbidden.isdisjoint(name.lower() for name in definition.__slots__)
    assert isinstance(definition, WorkflowTaskDefinition)


def test_attrs_style_field_markers_are_rejected_without_an_attrs_dependency() -> None:
    marker_type = type("_CountingAttr", (), {"__module__": "attrs._make"})
    marker = marker_type()
    with pytest.raises(TypeError, match="attrs"):
        type(
            "AttrsOwner",
            (AtomicTask,),
            {"__slots__": (), "state": marker},
        )

    class MutatedAttrsOwner(AtomicTask):
        __slots__ = ()

    MutatedAttrsOwner.state = marker
    with pytest.raises(TypeError, match="attrs"):
        MutatedAttrsOwner(
            definition_identity=WorkflowTaskDefinitionIdentity("attrs-mutated"),
            input_ports=(),
            output_ports=(),
            route=_route(),
            contract_version=_VERSION,
        )


def test_post_declaration_dataclass_and_annotation_mutation_are_rejected() -> None:
    class MutatedOwner(AtomicTask):
        __slots__ = ()
        LABEL: ClassVar[str] = "initial"

    MutatedOwner.__annotations__["state"] = str
    MutatedOwner.state = "class-default"
    with pytest.raises(TypeError):
        dataclass(init=False)(MutatedOwner)
    with pytest.raises(TypeError, match="dataclass|ClassVar"):
        MutatedOwner(
            definition_identity=WorkflowTaskDefinitionIdentity("dataclass-mutated"),
            input_ports=(),
            output_ports=(),
            route=_route(),
            contract_version=_VERSION,
        )


def test_class_level_convenience_state_cannot_change_snapshot_identity() -> None:
    class ConvenienceTask(AtomicTask):
        __slots__ = ()
        LABELS: ClassVar[list[str]] = ["first"]

        @classmethod
        def label(cls) -> str:
            return cls.LABELS[-1]

    task = ConvenienceTask(
        definition_identity=WorkflowTaskDefinitionIdentity("convenience"),
        input_ports=(),
        output_ports=(),
        route=_route(),
        contract_version=_VERSION,
    )
    identity = task.definition.revision_identity
    ConvenienceTask.LABELS.append("second")
    assert ConvenienceTask.label() == "second"
    assert task.definition.revision_identity == identity


def test_candidate_modules_do_not_promote_root_exports() -> None:
    assert definition_module.__all__ == ()
    assert source_module.__all__ == ()
    assert workflow_sdk.__all__ == [
        "WORKFLOW_SDK_CONTRACT_ID",
        "WORKFLOW_SDK_VERSION",
    ]
    for name in (
        "AtomicTask",
        "Task",
        "Workflow",
        "WorkflowDefinition",
        "WorkflowTaskDefinitionIdentity",
    ):
        assert not hasattr(workflow_sdk, name)
