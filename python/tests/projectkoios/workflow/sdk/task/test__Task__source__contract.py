"""Software verification for immutable SDK Task authoring values."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypedDict

import pytest
from projectkoios.tasks.base import Task as MothershipTask

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.task.boundary.records import TaskConstructorBoundary
from projectkoios.workflow.sdk.task.source import Task, Workflow

pytestmark = pytest.mark.software_verification


class _TaskMetadata(TypedDict):
    task_id: str
    title: str
    objective: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    acceptance: tuple[str, ...]
    non_goals: tuple[str, ...]


def _metadata(task_id: str) -> _TaskMetadata:
    """Return valid generic Mothership Task fields."""
    return {
        "task_id": task_id,
        "title": f"Title for {task_id}",
        "objective": f"Objective for {task_id}",
        "inputs": (),
        "outputs": (),
        "acceptance": ("The Task contract is validated.",),
        "non_goals": ("This authoring value is not runtime state.",),
    }


def _fragment(name: str) -> CpnFragment:
    """Return one valid fragment with one constructor control exit."""
    color_name = CpnColorName("control")
    place_name = CpnPlaceName("control")
    definition = CpnDefinition(
        CpnDefinitionName(name),
        (CpnColorDefinition(color_name, (CpnValueKind.NONE,)),),
        (CpnPlaceDefinition(place_name, (color_name,)),),
        (),
        (),
        (),
    )
    return CpnFragment(
        definition=definition,
        entry_ports=(),
        exit_ports=(
            CpnFragmentPort(
                name=CpnFragmentPortName("control"),
                place_name=place_name,
                color_name=color_name,
            ),
        ),
        contract_version="0.2.0a1",
    )


def _constructor() -> TaskConstructorBoundary:
    """Return one no-argument constructor producing initial control."""
    return TaskConstructorBoundary(
        arguments=(),
        initial_control_port_name=CpnFragmentPortName("control"),
        admission_errors=(),
        contract_version="0.2.0a1",
    )


def _task(task_id: str = "leaf-task") -> Task:
    """Return one valid leaf Task authoring value."""
    return Task(
        **_metadata(task_id),
        fragment=_fragment(f"test-{task_id}"),
        constructor_boundary=_constructor(),
        method_boundaries=(),
        tasks={},
    )


class TestTask:
    """Own contract tests for ``Task`` and its sole ``Workflow`` specialization."""

    def test_hierarchy__sdk_task__uses_mothership_root(self) -> None:
        """The nominal hierarchy contains only Mothership Task and Workflow."""
        assert issubclass(Task, MothershipTask)
        assert issubclass(Workflow, Task)
        assert Task.__bases__ == (MothershipTask,)
        assert Workflow.__bases__ == (Task,)

    def test_hierarchy__additional_specialization__rejects_subclass(self) -> None:
        """Workflow remains the only admitted SDK Task specialization."""
        with pytest.raises(TypeError, match="only SDK Task specialization"):

            class UnsupportedTask(Task):
                pass

    def test_constructor__leaf_authoring_value__is_frozen_and_slotted(self) -> None:
        """A leaf retains exact CPN and boundary state without mutable children."""
        task = _task()

        assert type(task.fragment) is CpnFragment
        assert type(task.constructor_boundary) is TaskConstructorBoundary
        assert task.method_boundaries == ()
        assert isinstance(task.tasks, Mapping)
        assert dict(task.tasks) == {}
        assert not hasattr(task, "__dict__")
        with pytest.raises(AttributeError):
            task.title = "changed"  # type: ignore[misc]

    def test_constructor__invalid_mothership_field__chains_validation(self) -> None:
        """Inherited Mothership invariants execute before SDK graph admission."""
        metadata = _metadata("leaf-task")
        metadata["task_id"] = "NOT VALID"

        with pytest.raises(ValueError, match="task_id"):
            Task(
                **metadata,
                fragment=_fragment("invalid-task"),
                constructor_boundary=_constructor(),
                method_boundaries=(),
                tasks={},
            )

    def test_children__caller_mapping__is_copied_sorted_and_immutable(self) -> None:
        """Parent-local child mappings do not retain caller-owned mutation."""
        first = _task("first-task")
        second = _task("second-task")
        supplied = {"second": second, "first": first}
        parent = Task(
            **_metadata("parent-task"),
            fragment=_fragment("parent-task"),
            constructor_boundary=_constructor(),
            method_boundaries=(),
            tasks=supplied,
        )
        supplied.clear()

        assert tuple(parent.tasks) == ("first", "second")
        assert parent.tasks["first"] is first
        with pytest.raises(TypeError):
            parent.tasks["third"] = _task("third-task")  # type: ignore[index]

    def test_children__invalid_names_values_and_bounds__reject(self) -> None:
        """Child maps enforce semantic names, nominal values, and count bounds."""
        child = _task()
        common = {
            "fragment": _fragment("parent"),
            "constructor_boundary": _constructor(),
            "method_boundaries": (),
        }
        with pytest.raises(ValueError, match="semantic slugs"):
            Task(
                **_metadata("bad-name-parent"),
                **common,  # type: ignore[arg-type]
                tasks={"Bad Name": child},
            )
        with pytest.raises(TypeError, match="Task instances"):
            Task(
                **_metadata("bad-value-parent"),
                **common,  # type: ignore[arg-type]
                tasks={"child": object()},  # type: ignore[dict-item]
            )
        with pytest.raises(ValueError, match="4096"):
            Task(
                **_metadata("too-many-children"),
                **common,  # type: ignore[arg-type]
                tasks={f"child-{index}": child for index in range(4097)},
            )

    def test_children__cyclic_and_overdeep_graphs__reject(self) -> None:
        """Child graphs reject cycles and nesting beyond the accepted depth."""
        cyclic = _task("cyclic-task")
        object.__setattr__(cyclic, "tasks", {"self": cyclic})
        with pytest.raises(ValueError, match="acyclic"):
            Task(
                **_metadata("cyclic-parent"),
                fragment=_fragment("cyclic-parent"),
                constructor_boundary=_constructor(),
                method_boundaries=(),
                tasks={"child": cyclic},
            )

        descendant = _task("depth-leaf")
        for level in "abcdefghijklmnop":
            descendant = Task(
                **_metadata(f"depth-level-{level}"),
                fragment=_fragment(f"depth-level-{level}"),
                constructor_boundary=_constructor(),
                method_boundaries=(),
                tasks={"child": descendant},
            )
        with pytest.raises(ValueError, match="16 levels"):
            Task(
                **_metadata("overdeep-parent"),
                fragment=_fragment("overdeep-parent"),
                constructor_boundary=_constructor(),
                method_boundaries=(),
                tasks={"child": descendant},
            )

    def test_workflow__same_authoring_state__marks_execution_boundary(self) -> None:
        """Workflow adds nominal execution ownership without definition wrappers."""
        workflow = Workflow(
            **_metadata("workflow-boundary"),
            fragment=_fragment("workflow-boundary"),
            constructor_boundary=_constructor(),
            method_boundaries=(),
            tasks={"child": _task()},
        )

        assert type(workflow) is Workflow
        assert isinstance(workflow, Task)

    def test_mapping__composite_workflow__round_trips_nominal_graph(self) -> None:
        """Mothership mapping reconstruction retains Workflow child boundaries."""
        workflow = Workflow(
            **_metadata("workflow-boundary"),
            fragment=_fragment("workflow-boundary"),
            constructor_boundary=_constructor(),
            method_boundaries=(),
            tasks={"child": _task()},
        )

        assert Task.from_mapping(values=workflow.to_mapping()) == workflow
