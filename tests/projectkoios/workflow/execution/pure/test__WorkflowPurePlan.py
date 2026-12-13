"""Software verification owned by `WorkflowPurePlan` admission.

The tests exercise compiler-emitted pure, effectful, and child-plan partitions
through public construction boundaries. They establish only bounded software
behavior; they do not establish external-owner adoption, effect execution,
durable recovery, release readiness, or deployment acceptance.
"""

from types import ModuleType

import pytest
from _support import PureExecutionFixture  # type: ignore[import-not-found]
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.execution.pure import WorkflowPurePlan
from projectkoios.workflow.sdk.task.boundary.records import TaskMethodRouteKind
from projectkoios.workflow.sdk.task.source import Task, Workflow


class TestWorkflowPurePlan:
    """Own pure-only compiler-plan admission behavior.

    Supported usage admits the exact root plan returned by `WorkflowCompiler`
    while rejecting effectful and child Workflow boundaries. The synthetic
    fixtures prove contract partitioning only, not production owner operation.
    """

    def test__admission__uses_the_exact_compiler_root_plan(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Preserve the exact compiler plan and definition during admission.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The independently expected transition inventory comes from the authored
        fixture's two pure method routes. Acceptance requires exact plan object,
        closure membership, definition object, and transition-name equality.
        Passing does not prove that arbitrary directly constructed plans came
        from a compiler process.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        closure: WorkflowExecutionPlanClosure = compiled[0]
        plan: WorkflowExecutionPlan = compiled[1]

        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )

        assert admitted.execution_plan_closure is closure
        assert admitted.execution_plan is plan
        assert plan in closure.plans
        assert admitted.definition is plan.compiled_cpn_definition.definition
        assert {
            item.transition_name for item in plan.task_implementation_bindings
        } == {item.name for item in admitted.definition.transitions}

    def test__admission__rejects_effectful_task_methods(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject a root plan containing an effectful Task-method binding.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The source differs only in the nested method's route kind. The public
        compiler emits the effectful binding, and admission must raise the exact
        fail-closed `ValueError`. No owner effect is invoked.
        """
        source_fixture: ModuleType = pure_execution_fixture.source_fixture
        child: Task = source_fixture.pure_task(
            route_kind=TaskMethodRouteKind.EFFECTFUL
        )
        source: Workflow = source_fixture.workflow_with_task(task=child)
        closure: WorkflowExecutionPlanClosure = WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(
                source_fixture.implementation_selection(task=source),
            ),
            effectful_implementation_selections=(
                source_fixture.effectful_implementation_selection(task=child),
            ),
            cpn_execution_profile=source_fixture.profile(),
            compiler_descriptor=source_fixture.compiler_descriptor(),
        )
        with pytest.raises(ValueError, match="rejects effectful bindings"):
            pure_execution_fixture.admitted_plan(closure=closure)

    def test__admission__rejects_child_workflow_plans(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject a root plan that delegates to a child Workflow plan.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The compiler closure is independently required to contain two plans.
        Admission of its root must fail rather than flattening or executing the
        child. Passing does not verify child-run creation behavior.
        """
        source: Workflow = (
            pure_execution_fixture.source_fixture.child_workflow_root()
        )
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(workflow=source)
        )
        closure: WorkflowExecutionPlanClosure = compiled[0]

        assert len(closure.plans) == 2
        with pytest.raises(ValueError, match="rejects child plan bindings"):
            pure_execution_fixture.admitted_plan(closure=closure)
