"""Software verification owned by `SequentialCpnScheduler`.

The tests exercise deterministic one-observation scheduling against compiler
plans and immutable CPN markings. They establish only bounded software behavior;
they do not establish concurrency, fairness, distributed scheduling, production
throughput, external-owner adoption, release, or deployment acceptance.
"""

from _support import PureExecutionFixture  # type: ignore[import-not-found]
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution.pure import (
    SequentialCpnScheduler,
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureRoutingDecision,
    WorkflowPureSchedulingDecision,
    WorkflowPureTaskDecision,
)
from projectkoios.workflow.sdk.task.source import Workflow


class TestSequentialCpnScheduler:
    """Own deterministic one-observation CPN scheduling behavior.

    Supported usage observes one immutable marking and classifies one selected
    binding without advancing state. The tests use compiler-emitted definitions
    and source-authored routing, not a duplicate scheduling algorithm.
    """

    def test__execute__selects_the_compiler_bound_task_deterministically(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Select the same compiler-bound Task for repeated observations.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The source fixture gives the nested operation higher CPN priority. Two
        independent scheduler instances must return exact equal decisions while
        the input state's revision remains zero. This does not prove concurrent
        fairness or production scheduling performance.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        state: WorkflowPureExecutionState = WorkflowPureExecutionState(
            marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
            marking_revision=0,
            task_steps=(),
            next_task_step_ordinal=0,
        )

        first: WorkflowPureSchedulingDecision = (
            SequentialCpnScheduler().execute(
                plan=admitted,
                state=state,
            )
        )
        second: WorkflowPureSchedulingDecision = (
            SequentialCpnScheduler().execute(
                plan=admitted,
                state=state,
            )
        )

        assert first == second
        assert type(first) is WorkflowPureTaskDecision
        assert first.selected_binding.transition_name.value == (
            "root-workflow/operation/run"
        )
        assert first.implementation_binding in plan.task_implementation_bindings
        assert state.marking_revision == 0

    def test__execute__classifies_an_unbound_internal_transition_as_routing(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Classify one source-authored internal transition as routing.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The source declares `route` without a Task method boundary and gives it
        first priority. Acceptance requires the exact routing decision and no
        state mutation. The later firing is tested by the executor owner.
        """
        source: Workflow = pure_execution_fixture.routing_workflow()
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(workflow=source)
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        state: WorkflowPureExecutionState = WorkflowPureExecutionState(
            marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
            marking_revision=0,
            task_steps=(),
            next_task_step_ordinal=0,
        )

        decision: WorkflowPureSchedulingDecision = (
            SequentialCpnScheduler().execute(plan=admitted, state=state)
        )

        assert type(decision) is WorkflowPureRoutingDecision
        assert decision.selected_binding.transition_name.value.endswith(
            "/route"
        )
        assert state.marking_revision == 0
