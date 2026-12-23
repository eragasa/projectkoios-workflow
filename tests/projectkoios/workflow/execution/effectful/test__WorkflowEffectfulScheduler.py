"""Software verification owned by EEA-2 effectful scheduling classification.

The tests observe compiler-produced CPN definitions and immutable markings. They
establish deterministic one-step classification only; they do not fire a
transition, invoke an owner, persist history, run an engine, release, or deploy.
"""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution.effectful import (
    WorkflowEffectfulPlan,
    WorkflowEffectfulRoutingDecision,
    WorkflowEffectfulScheduler,
    WorkflowEffectfulSchedulingDecision,
    WorkflowEffectfulSchedulingFailed,
    WorkflowEffectfulSettledDecision,
    WorkflowEffectfulTaskDecision,
)

from tests.projectkoios.workflow.compilation._execution_plan_support import (
    WORKFLOW_EXECUTION_PLAN_FIXTURE,
)


class TestWorkflowEffectfulScheduler:
    """Own effectful-only one-observation scheduling verification.

    Notes
    -----
    The owner exercises the public effectful scheduler with compiler-backed
    synthetic plans and immutable markings. Literal decisions and diagnostics
    are software oracles only; no firing, owner entry, persistence, engine loop,
    release, or deployment is claimed.
    """

    def test__execute__selects_exact_compiler_effectful_binding(
        self,
    ) -> None:
        """Select the exact compiler-owned effectful implementation object.

        Notes
        -----
        Two independent wrapper instances must return equal evidence while the
        marking identifier and tokens remain unchanged. Object identity proves
        route classification used the admitted binding index.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix="/request",
        )

        first: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )
        second: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )

        # Repeated observation of one immutable marking must preserve exact
        # evidence while performing no hidden advancement.
        assert first == second
        assert type(first) is WorkflowEffectfulTaskDecision
        assert first.selected_binding.transition_name.value == (
            "effectful-workflow/run"
        )
        assert (
            first.implementation_binding
            is (root.effectful_task_method_bindings[0])
        )
        assert marking.identifier.value == "effectful-scheduling-fixture"
        assert sum(len(item.tokens) for item in marking.places) == 1

    def test__execute__classifies_unbound_transition_as_routing(
        self,
    ) -> None:
        """Classify the source-authored unbound route before the Task method.

        Notes
        -----
        The authored transition priority places ``route`` before ``run``. The
        exact literal selection is independent of implementation iteration
        order and no transition is fired by this checkpoint.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.routing_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix="/request",
        )

        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )

        assert type(decision) is WorkflowEffectfulRoutingDecision
        assert decision.selected_binding.transition_name.value == (
            "effectful-routing-workflow/route"
        )
        assert sum(len(item.tokens) for item in marking.places) == 1

    def test__execute__returns_structured_failure_for_foreign_marking(
        self,
    ) -> None:
        """Fail without classification when the marking belongs elsewhere.

        Notes
        -----
        The admitted plan and marking each come from the public compiler but
        name different CPN definitions. The literal failure code is the
        independent expectation and no exception becomes hidden run state.
        """
        admitted_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        foreign_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.routing_closure()
        )
        admitted: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(
                closure=admitted_closure
            )
        )
        foreign_root: WorkflowExecutionPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(closure=foreign_closure)
        )
        foreign_marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=foreign_root,
            token_place_suffix="/request",
        )

        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(
                plan=admitted,
                marking=foreign_marking,
            )
        )

        assert type(decision) is WorkflowEffectfulSchedulingFailed
        assert decision.code == "enablement:invalid_marking"
        assert decision.selection_result is None
        assert sum(len(item.tokens) for item in foreign_marking.places) == 1

    def test__failure_record__rejects_non_string_code(
        self,
    ) -> None:
        """Reject a non-string structured scheduling failure code.

        Notes
        -----
        The closed union and narrow call-site suppression isolate the runtime
        nominal check without weakening the production record annotation.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix=None,
        )
        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )
        invalid_code: str | int = 1

        with pytest.raises(TypeError, match="must be a string"):
            WorkflowEffectfulSchedulingFailed(
                code=invalid_code,  # type: ignore[arg-type]
                enablement_result=decision.enablement_result,
            )

    def test__failure_record__rejects_empty_code(
        self,
    ) -> None:
        """Reject an empty structured scheduling failure code.

        Notes
        -----
        A successful empty-marking observation supplies valid enablement
        evidence so the literal value failure is the only invalid partition.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix=None,
        )
        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )

        with pytest.raises(ValueError, match="must not be empty"):
            WorkflowEffectfulSchedulingFailed(
                code="",
                enablement_result=decision.enablement_result,
            )

    def test__execute__rejects_wrong_plan_nominal_type(
        self,
    ) -> None:
        """Reject a non-plan at the public scheduler boundary.

        Notes
        -----
        A closed union and narrow call-site suppression preserve the explicit
        invalid partition and the literal fail-closed diagnostic.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix=None,
        )
        invalid_plan: WorkflowEffectfulPlan | str = "not-an-effectful-plan"

        with pytest.raises(
            TypeError, match="plan must be WorkflowEffectfulPlan"
        ):
            WorkflowEffectfulScheduler().execute(
                plan=invalid_plan,  # type: ignore[arg-type]
                marking=marking,
            )

    def test__execute__rejects_wrong_marking_nominal_type(
        self,
    ) -> None:
        """Reject a non-marking at the public scheduler boundary.

        Notes
        -----
        A closed union and narrow call-site suppression preserve the explicit
        invalid partition and the literal fail-closed diagnostic.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        invalid_marking: CpnMarking | str = "not-a-marking"

        with pytest.raises(TypeError, match="marking must be CpnMarking"):
            WorkflowEffectfulScheduler().execute(
                plan=plan,
                marking=invalid_marking,  # type: ignore[arg-type]
            )

    def test__execute__reports_empty_selection_as_settled(
        self,
    ) -> None:
        """Report settlement evidence for an empty complete marking.

        Notes
        -----
        This test establishes only empty selection. EEA-3 remains responsible
        for retained settlement classification and history append behavior.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=root,
            token_place_suffix=None,
        )

        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )

        assert type(decision) is WorkflowEffectfulSettledDecision
        assert decision.selection_result.selected_binding is None
        assert sum(len(item.tokens) for item in marking.places) == 0
