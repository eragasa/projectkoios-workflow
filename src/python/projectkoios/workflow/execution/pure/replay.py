"""Owner-free replay for retained pure Workflow Task steps."""

from __future__ import annotations

from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.workflow.execution.pure import correlation, firing, records
from projectkoios.workflow.sdk.firing import (
    WorkflowOccurrenceContext,
    WorkflowTransitionFirerBinding,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

from ._advancement import WorkflowPureStateAdvancer
from .records import (
    WorkflowPureExecutionResult,
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureResultKind,
    WorkflowPureRoutingDecision,
    WorkflowPureSchedulingDecision,
    WorkflowPureSchedulingFailed,
    WorkflowPureSettledDecision,
    WorkflowPureTaskDecision,
    WorkflowPureTaskStep,
)
from .scheduler import SequentialCpnScheduler


class WorkflowPureReplay:
    """Replay one completed pure Workflow without owner invocation."""

    _maximum_transition_count: int

    __slots__: tuple[str, ...] = ("_maximum_transition_count",)

    def __init__(self, *, maximum_transition_count: int = 10_000) -> None:
        """Initialize bounded owner-free replay.

        Parameters
        ----------
        maximum_transition_count
            Positive upper bound on replayed routing and Task transitions.

        Raises
        ------
        ValueError
            The bound is not an exact integer in `1..100000`.
        """
        if type(maximum_transition_count) is not int or not (
            1 <= maximum_transition_count <= records.MAX_TRANSITIONS
        ):
            raise ValueError("maximum_transition_count must be in 1..100000")
        self._maximum_transition_count = maximum_transition_count

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate replay semantics.

        Raises
        ------
        TypeError
            Always; replay is a closed deterministic policy.
        """
        del kwargs
        raise TypeError("WorkflowPureReplay is not subclassable")

    def execute(
        self,
        *,
        plan: WorkflowPurePlan,
        run_identity: WorkflowRunIdentity,
        initial_marking: CpnMarking,
        retained_task_steps: tuple[WorkflowPureTaskStep, ...],
        expected_result: WorkflowPureExecutionResult,
    ) -> WorkflowPureExecutionResult:
        """Reconstruct exact state and compare the retained completion.

        Parameters
        ----------
        plan
            Exact admitted compiler plan used by live execution.
        run_identity
            Exact identity of the replayed Workflow run.
        initial_marking
            Exact initial CPN marking used by live execution.
        retained_task_steps
            Ordered successful Task steps retained by live execution.
        expected_result
            Exact terminal result retained for comparison.

        Returns
        -------
        WorkflowPureExecutionResult
            Exact reconstructed completion or a closed replay failure.

        Raises
        ------
        TypeError
            A public argument uses an invalid nominal type.
        ValueError
            Plan, marking, or expected run correlation differs.

        Notes
        -----
        Replay receives no owner Firer or payload authority. It reschedules the
        marking and refires retained admitted CPN output bindings only.
        """
        if type(plan) is not WorkflowPurePlan:
            raise TypeError("plan must be WorkflowPurePlan")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(initial_marking) is not CpnMarking:
            raise TypeError("initial_marking must be CpnMarking")
        if initial_marking.definition_name != plan.definition.name:
            raise ValueError("initial marking belongs to another definition")
        if type(retained_task_steps) is not tuple or any(
            type(item) is not WorkflowPureTaskStep
            for item in retained_task_steps
        ):
            raise TypeError(
                "retained_task_steps must be a tuple of WorkflowPureTaskStep"
            )
        if type(expected_result) is not WorkflowPureExecutionResult:
            raise TypeError(
                "expected_result must be WorkflowPureExecutionResult"
            )
        if expected_result.run_identity != run_identity:
            raise ValueError("expected result belongs to another run")
        if expected_result.kind in {
            WorkflowPureResultKind.FAILED,
            WorkflowPureResultKind.STEP_LIMIT_REACHED,
        }:
            raise ValueError("expected result must be a settled completion")

        advancer: WorkflowPureStateAdvancer = WorkflowPureStateAdvancer()
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        transition_firer: firing.PureTransitionFirer = (
            firing.PureTransitionFirer()
        )
        state: WorkflowPureExecutionState = advancer.initial_state(
            marking=initial_marking
        )
        scheduler: SequentialCpnScheduler = SequentialCpnScheduler()
        retained_index: int = 0
        transition_count: int = 0
        while True:
            decision: WorkflowPureSchedulingDecision = scheduler.execute(
                plan=plan,
                state=state,
            )
            if type(decision) is WorkflowPureSchedulingFailed:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code=f"replay:{decision.code}",
                )
            if type(decision) is WorkflowPureSettledDecision:
                if retained_index != len(retained_task_steps):
                    return self._failed_result(
                        run_identity=run_identity,
                        state=state,
                        code="replay_unconsumed_task_steps",
                    )
                reconstructed: WorkflowPureExecutionResult = (
                    self._settled_result(
                        plan=plan,
                        run_identity=run_identity,
                        state=state,
                    )
                )
                if reconstructed != expected_result:
                    return self._failed_result(
                        run_identity=run_identity,
                        state=state,
                        code="replay_completion_mismatch",
                    )
                return reconstructed
            if transition_count >= self._maximum_transition_count:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_transition_limit_reached",
                    step_limit=True,
                )
            if type(decision) is WorkflowPureRoutingDecision:
                successor: WorkflowPureExecutionState | None
                routing_firing: CpnFiringResult
                successor, routing_firing = advancer.advance_routing(
                    plan=plan,
                    state=state,
                    decision=decision,
                )
                if successor is None:
                    routing_failure_code: str = (
                        "missing_failure"
                        if routing_firing.failure is None
                        else routing_firing.failure.code.value
                    )
                    return self._failed_result(
                        run_identity=run_identity,
                        state=state,
                        code=f"replay_routing:{routing_failure_code}",
                    )
                state = successor
                transition_count += 1
                continue
            if type(decision) is not WorkflowPureTaskDecision:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_unsupported_scheduling_decision",
                )
            if retained_index >= len(retained_task_steps):
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_missing_task_step",
                )
            step: WorkflowPureTaskStep = retained_task_steps[retained_index]
            if (
                step.ordinal != state.next_task_step_ordinal
                or step.implementation_binding_identity
                != decision.implementation_binding.identity
                or step.predecessor_marking_identifier
                != state.marking.identifier
                or step.enablement_result != decision.enablement_result
                or step.selection_result != decision.selection_result
            ):
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_task_step_mismatch",
                )
            expected_context: WorkflowOccurrenceContext = (
                correlator.occurrence_context(
                    plan=plan,
                    run_id=run_identity,
                    marking=state.marking,
                    marking_revision=state.marking_revision,
                    next_task_step_ordinal=state.next_task_step_ordinal,
                    decision=decision,
                )
            )
            expected_binding: WorkflowTransitionFirerBinding = (
                correlator.transition_binding(plan=plan, decision=decision)
            )
            if (
                step.request.context != expected_context
                or step.request.binding_identity != expected_binding.identity
                or step.request.firer_identity
                != decision.implementation_binding.firer_descriptor.identity
            ):
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_task_request_mismatch",
                )
            task_firing: CpnFiringResult = transition_firer.fire_selected(
                plan=plan,
                marking=state.marking,
                decision=decision,
                external_output_binding=(
                    step.admitted_outputs.external_output_binding
                ),
            )
            if (
                task_firing.outcome is not CpnFiringOutcomeKind.SUCCESS
                or task_firing != step.cpn_firing_result
            ):
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_cpn_firing_mismatch",
                )
            successor_marking: CpnMarking | None = task_firing.successor_marking
            if successor_marking is None:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="replay_cpn_firing_missing_successor",
                )
            state = WorkflowPureExecutionState(
                marking=successor_marking,
                marking_revision=state.marking_revision + 1,
                task_steps=state.task_steps + (step,),
                next_task_step_ordinal=state.next_task_step_ordinal + 1,
            )
            retained_index += 1
            transition_count += 1

    def _settled_result(
        self,
        *,
        plan: WorkflowPurePlan,
        run_identity: WorkflowRunIdentity,
        state: WorkflowPureExecutionState,
    ) -> WorkflowPureExecutionResult:
        """Return a terminal result for one settled replay state.

        Parameters
        ----------
        plan
            Exact admitted plan supplying terminal-place policy.
        run_identity
            Exact Workflow run identity.
        state
            Settled reconstructed state.

        Returns
        -------
        WorkflowPureExecutionResult
            Completed, quiescent, or deadlocked reconstructed result.
        """
        del self
        return WorkflowPureExecutionResult(
            run_identity=run_identity,
            kind=plan.classify_settled_state(state=state),
            final_state=state,
        )

    def _failed_result(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        state: WorkflowPureExecutionState,
        code: str,
        step_limit: bool = False,
    ) -> WorkflowPureExecutionResult:
        """Return one closed replay failure without changing state.

        Parameters
        ----------
        run_identity
            Exact Workflow run identity.
        state
            Last successfully reconstructed immutable state.
        code
            Stable replay failure classification.
        step_limit
            Whether the configured replay transition bound was reached.

        Returns
        -------
        WorkflowPureExecutionResult
            Failed or transition-limit result retaining the supplied state.
        """
        del self
        kind: WorkflowPureResultKind = (
            WorkflowPureResultKind.STEP_LIMIT_REACHED
            if step_limit
            else WorkflowPureResultKind.FAILED
        )
        return WorkflowPureExecutionResult(
            run_identity=run_identity,
            kind=kind,
            final_state=state,
            failure_code=code,
        )


__all__: tuple[str, ...] = ()
