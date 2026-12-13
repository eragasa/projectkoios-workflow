"""Software verification owned by `WorkflowPureReplay`.

The tests exercise owner-free deterministic reconstruction from retained pure
Task steps and exact completion evidence. They do not establish durable journal
recovery, external-owner adoption, effects, production readiness, release, or
deployment acceptance.
"""

from dataclasses import replace

import pytest
from _support import PureExecutionFixture  # type: ignore[import-not-found]
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.execution.pure import (
    WorkflowPureExecutionResult,
    WorkflowPureExecutor,
    WorkflowPurePlan,
    WorkflowPureReplay,
    WorkflowPureResultKind,
    WorkflowPureTaskStep,
)
from projectkoios.workflow.sdk.firing import (
    WorkflowFiringRequest,
    WorkflowFiringSucceeded,
)
from projectkoios.workflow.sdk.identities import WorkflowOccurrenceIdentity
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity


class TestWorkflowPureReplay:
    """Own owner-free retained-step replay behavior.

    Supported usage supplies the same compiler plan, run identity, initial
    marking, retained successful Task steps, and expected terminal result.
    Replay reschedules and refires the CPN without a `Firer` or payload
    authority.
    """

    def test__constructor__rejects_a_boolean_transition_limit(self) -> None:
        """Reject the Boolean-versus-integer replay-bound lookalike.

        Notes
        -----
        Python Boolean values are integer subclasses, but replay requires an
        exact built-in integer. Acceptance is the exact fail-closed
        `ValueError`; no plan or retained evidence is consumed.
        """
        with pytest.raises(ValueError, match="must be in 1..100000"):
            WorkflowPureReplay(maximum_transition_count=True)

    def test__execute__reconstructs_the_exact_completed_state(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reconstruct exact equality for a route-plus-Task completion.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        Live execution first creates retained evidence through the real public
        boundaries. Replay receives no owner adapter. Acceptance is exact result
        equality, including marking, revision, request/result evidence, and Task
        steps. This remains in-memory software verification.
        """
        source: Workflow = pure_execution_fixture.routing_workflow()
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(workflow=source)
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity(
            value="replay-run"
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
        )

        replayed: WorkflowPureExecutionResult = WorkflowPureReplay().execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
            retained_task_steps=live.final_state.task_steps,
            expected_result=live,
        )

        assert replayed == live

    def test__execute__completes_exactly_at_the_transition_limit(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Classify the terminal replay marking before enforcing its limit.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        Live execution retains one successful Task step. Replay configured for
        one transition must consume it, observe the terminal successor, and
        return exact equality rather than a transition-limit result.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity(
            value="replay-exact-limit-run"
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
        )

        replayed: WorkflowPureExecutionResult = WorkflowPureReplay(
            maximum_transition_count=1
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
            retained_task_steps=live.final_state.task_steps,
            expected_result=live,
        )

        assert replayed == live
        assert replayed.kind is WorkflowPureResultKind.COMPLETED

    def test__execute__rejects_a_substituted_implementation_binding(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject a retained step attributed to another compiler binding.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The alternate identity is taken from another exact binding in the same
        compiler plan; no fabricated alias is accepted. Replay must fail before
        CPN advancement with the exact substitution classification.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity(
            value="substitution-run"
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
        )
        step: WorkflowPureTaskStep = live.final_state.task_steps[0]
        other_binding: WorkflowTaskImplementationBinding = next(
            item
            for item in plan.task_implementation_bindings
            if item.identity != step.implementation_binding_identity
        )
        substituted: WorkflowPureTaskStep = replace(
            step,
            implementation_binding_identity=other_binding.identity,
        )

        replayed: WorkflowPureExecutionResult = WorkflowPureReplay().execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
            retained_task_steps=(substituted,),
            expected_result=live,
        )

        assert replayed.kind is WorkflowPureResultKind.FAILED
        assert replayed.failure_code == "replay_task_step_mismatch"

    def test__execute__rejects_a_coherently_substituted_request_context(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject request/result evidence forged around another occurrence.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The request, successful result, Task step, final state, and expected
        result are replaced consistently, so intrinsic record validation still
        succeeds. Replay must independently derive the run-bound occurrence
        context and reject the coherent substitution before CPN advancement.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity(
            value="coherent-substitution-run"
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
        )
        step: WorkflowPureTaskStep = live.final_state.task_steps[0]
        substituted_occurrence: WorkflowOccurrenceIdentity = (
            WorkflowOccurrenceIdentity(value="substituted-occurrence")
        )
        substituted_request: WorkflowFiringRequest = replace(
            step.request,
            context=replace(
                step.request.context,
                occurrence_identity=substituted_occurrence,
            ),
        )
        substituted_result: WorkflowFiringSucceeded = replace(
            step.result,
            request_identity=substituted_request.identity,
            occurrence_identity=substituted_occurrence,
        )
        substituted_step: WorkflowPureTaskStep = replace(
            step,
            request=substituted_request,
            result=substituted_result,
        )
        substituted_expected: WorkflowPureExecutionResult = replace(
            live,
            final_state=replace(
                live.final_state,
                task_steps=(substituted_step,),
            ),
        )

        replayed: WorkflowPureExecutionResult = WorkflowPureReplay().execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
            retained_task_steps=(substituted_step,),
            expected_result=substituted_expected,
        )

        assert replayed.kind is WorkflowPureResultKind.FAILED
        assert replayed.failure_code == "replay_task_request_mismatch"

    def test__execute__rejects_a_nonsettled_expected_result(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject owner-failure evidence outside replay's completed-run scope.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        Replay retains only successful Task steps and cannot reconstruct a
        rejected or failed owner invocation. Replacing an otherwise valid live
        completion with a failed result must raise before rescheduling.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity(
            value="failed-result-run"
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=run_identity,
            initial_marking=initial,
        )
        failed: WorkflowPureExecutionResult = replace(
            live,
            kind=WorkflowPureResultKind.FAILED,
            failure_code="owner_failed",
        )

        with pytest.raises(ValueError, match="settled completion"):
            WorkflowPureReplay().execute(
                plan=admitted,
                run_identity=run_identity,
                initial_marking=initial,
                retained_task_steps=live.final_state.task_steps,
                expected_result=failed,
            )

    def test__execute__requires_the_exact_run_identity(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject an expected completion retained for another run identity.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The expected result is valid for `original-run`; replay is requested for
        `substituted-run`. The public boundary must raise before rescheduling.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        admitted: WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=compiled[0]
        )
        initial: CpnMarking = pure_execution_fixture.marking(
            plan=plan,
            token_place_suffix="/request",
        )
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=admitted,
            run_identity=WorkflowRunIdentity(value="original-run"),
            initial_marking=initial,
        )

        with pytest.raises(ValueError, match="another run"):
            WorkflowPureReplay().execute(
                plan=admitted,
                run_identity=WorkflowRunIdentity(value="substituted-run"),
                initial_marking=initial,
                retained_task_steps=live.final_state.task_steps,
                expected_result=live,
            )
