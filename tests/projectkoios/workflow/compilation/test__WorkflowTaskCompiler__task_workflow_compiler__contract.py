"""Contract tests owned by ``WorkflowTaskPlanCompiler``."""

from dataclasses import replace

import pytest
from _source_fixture import (  # type: ignore[import-not-found]
    child_workflow_root,
    compiler_descriptor,
    implementation_selection,
    profile,
    pure_task,
    workflow_with_task,
)
from projectkoios.workflow.compilation.task_workflow_compiler import (
    WorkflowTaskPlanCompiler,
)
from projectkoios.workflow.compilation.task_workflow_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.sdk.task.boundary.records import TaskRouteKind
from projectkoios.workflow.sdk.task.source import Workflow


def _compile(*, workflow: Workflow) -> WorkflowExecutionPlanClosure:
    """Compile one fixture Workflow with exact pure selections."""
    selections = [implementation_selection(task=workflow)]
    selections.extend(
        implementation_selection(task=task) for task in workflow.tasks.values()
    )
    return WorkflowTaskPlanCompiler.compile(
        workflow=workflow,
        implementation_selections=tuple(
            sorted(
                selections,
                key=lambda item: (
                    item.task_identity.value,
                    item.method_boundary_identity.value,
                ),
            )
        ),
        cpn_execution_profile=profile(),
        compiler_descriptor=compiler_descriptor(),
    )


def _root_plan(
    *, closure: WorkflowExecutionPlanClosure
) -> WorkflowExecutionPlan:
    """Return the exact root plan retained by one closure."""
    return next(
        plan
        for plan in closure.plans
        if plan.identity == closure.root_execution_plan_identity
    )


class TestWorkflowTaskPlanCompiler:
    """Own software-verification tests for source-model compilation."""

    def test__compile__same_source_is_deterministic_and_closed(self) -> None:
        """Equivalent immutable source values produce the same closed plan."""
        workflow = workflow_with_task()

        first = _compile(workflow=workflow)
        second = _compile(workflow=workflow_with_task())

        assert first == second
        assert first.identity == second.identity
        assert len(first.plans) == 1
        assert _root_plan(closure=first).workflow_identity == workflow.identity

    def test__compile__ordinary_nested_task_flattens_into_parent_cpn(
        self,
    ) -> None:
        """An ordinary nested Task contributes to the parent CPN."""
        closure = _compile(workflow=workflow_with_task())
        root = _root_plan(closure=closure)

        assert tuple(
            binding.task_path for binding in root.task_implementation_bindings
        ) == (("root-workflow",), ("root-workflow", "operation"))
        definition = root.compiled_cpn_definition.definition
        assert tuple(
            transition.name.value for transition in definition.transitions
        ) == (
            "root-workflow/operation/run",
            "root-workflow/run",
        )
        consume_arcs = tuple(
            arc
            for arc in definition.arcs
            if arc.name.value.endswith("consume-request")
        )
        produce_arcs = tuple(
            arc
            for arc in definition.arcs
            if arc.name.value.endswith("produce-result")
        )
        assert len(consume_arcs) == 2
        assert len({arc.place_name for arc in consume_arcs}) == 1
        assert len(produce_arcs) == 2
        assert len({arc.place_name for arc in produce_arcs}) == 1
        assert root.child_plan_bindings == ()

    def test__compile__child_workflow_retains_separate_plan_boundary(
        self,
    ) -> None:
        """A nested Workflow remains opaque and receives a separate plan."""
        workflow = child_workflow_root()
        child = workflow.tasks["child"]
        selections = tuple(
            sorted(
                (
                    implementation_selection(task=workflow),
                    implementation_selection(task=child),
                ),
                key=lambda item: (
                    item.task_identity.value,
                    item.method_boundary_identity.value,
                ),
            )
        )

        closure = WorkflowTaskPlanCompiler.compile(
            workflow=workflow,
            implementation_selections=selections,
            cpn_execution_profile=profile(),
            compiler_descriptor=compiler_descriptor(),
        )
        root = _root_plan(closure=closure)

        assert len(closure.plans) == 2
        assert len(root.child_plan_bindings) == 1
        assert root.child_plan_bindings[0].task_path == (
            "root-workflow",
            "child",
        )
        assert root.child_plan_bindings[0].task_identity == child.identity
        root_transitions = root.compiled_cpn_definition.definition.transitions
        assert tuple(
            transition.name.value for transition in root_transitions
        ) == ("root-workflow/run",)
        child_plan = next(
            plan
            for plan in closure.plans
            if plan.identity
            == root.child_plan_bindings[0].child_execution_plan_identity
        )
        child_transitions = (
            child_plan.compiled_cpn_definition.definition.transitions
        )
        assert tuple(
            transition.name.value for transition in child_transitions
        ) == ("child-workflow/run",)

    def test__compile__missing_pure_selection_rejects_incomplete_plan(
        self,
    ) -> None:
        """Every pure method requires one exact implementation selection."""
        workflow = workflow_with_task()

        with pytest.raises(ValueError, match="no implementation selection"):
            WorkflowTaskPlanCompiler.compile(
                workflow=workflow,
                implementation_selections=(
                    implementation_selection(task=workflow),
                ),
                cpn_execution_profile=profile(),
                compiler_descriptor=compiler_descriptor(),
            )

    def test__compile__effectful_method_rejects_unsupported_lifecycle(
        self,
    ) -> None:
        """Effectful methods fail closed without a durable lifecycle."""
        workflow = workflow_with_task(
            task=pure_task(route_kind=TaskRouteKind.EFFECTFUL)
        )

        with pytest.raises(
            ValueError,
            match="effectful Task compilation is unsupported",
        ):
            WorkflowTaskPlanCompiler.compile(
                workflow=workflow,
                implementation_selections=(
                    implementation_selection(task=workflow),
                ),
                cpn_execution_profile=profile(),
                compiler_descriptor=compiler_descriptor(),
            )

    def test__compile__selection_order_must_be_canonical(self) -> None:
        """Caller order cannot alter implementation-selection identity."""
        workflow = workflow_with_task()
        root = implementation_selection(task=workflow)
        child = implementation_selection(task=workflow.tasks["operation"])
        canonical = tuple(
            sorted(
                (root, child),
                key=lambda item: (
                    item.task_identity.value,
                    item.method_boundary_identity.value,
                ),
            )
        )

        with pytest.raises(ValueError, match="canonically ordered"):
            WorkflowTaskPlanCompiler.compile(
                workflow=workflow,
                implementation_selections=tuple(reversed(canonical)),
                cpn_execution_profile=profile(),
                compiler_descriptor=compiler_descriptor(),
            )

    def test__compile__changed_compiler_changes_plan_identity(self) -> None:
        """Compiler evidence contributes to plan and closure identity."""
        workflow = workflow_with_task()
        selections = tuple(
            sorted(
                (
                    implementation_selection(task=workflow),
                    implementation_selection(task=workflow.tasks["operation"]),
                ),
                key=lambda item: (
                    item.task_identity.value,
                    item.method_boundary_identity.value,
                ),
            )
        )
        first = WorkflowTaskPlanCompiler.compile(
            workflow=workflow,
            implementation_selections=selections,
            cpn_execution_profile=profile(),
            compiler_descriptor=compiler_descriptor(),
        )
        changed = WorkflowTaskPlanCompiler.compile(
            workflow=workflow,
            implementation_selections=selections,
            cpn_execution_profile=profile(),
            compiler_descriptor=replace(
                compiler_descriptor(),
                compiler_version="1.0.1",
            ),
        )

        assert first.identity != changed.identity
        assert (
            _root_plan(closure=first).identity
            != _root_plan(closure=changed).identity
        )

    def test__compile__ordinary_task_root_rejects_non_workflow_boundary(
        self,
    ) -> None:
        """The compiler accepts only the nominal root Workflow boundary."""
        with pytest.raises(TypeError, match="workflow must be Workflow"):
            WorkflowTaskPlanCompiler.compile(
                workflow=pure_task(),
                implementation_selections=(),
                cpn_execution_profile=profile(),
                compiler_descriptor=compiler_descriptor(),
            )
