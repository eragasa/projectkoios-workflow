"""Visible live coordination for current-contract pure Workflow execution."""

from __future__ import annotations

from abc import ABC, abstractmethod

from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.execution.pure import correlation, firing, records
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk.firing import (
    Firer,
    WorkflowFiringFailed,
    WorkflowFiringRejected,
    WorkflowFiringRequest,
    WorkflowFiringSucceeded,
    WorkflowOccurrenceContext,
    WorkflowTransitionFirerBinding,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowRunIdentity,
    WorkflowTaskImplementationBindingIdentity,
)

from ._advancement import WorkflowPureStateAdvancer
from .records import (
    WorkflowPureAdmittedOutputs,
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


class WorkflowPureTaskRuntime(ABC):
    """Runtime-enforced adapter for one compiler-bound pure Task method."""

    __slots__: tuple[str, ...] = ()

    @property
    @abstractmethod
    def implementation_binding(self) -> WorkflowTaskImplementationBinding:
        """Return the exact compiler-emitted binding served by this adapter.

        Returns
        -------
        WorkflowTaskImplementationBinding
            Immutable binding that selects this owner runtime.
        """

    @property
    @abstractmethod
    def firer(self) -> Firer:
        """Return the exact owner Firer selected by the compiler binding.

        Returns
        -------
        Firer
            Runtime-enforced SDK integration boundary.
        """

    @abstractmethod
    def materialize_inputs(
        self,
        *,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureTaskDecision,
    ) -> tuple[WorkflowInlinePayload, ...]:
        """Materialize bounded inputs for the selected Task occurrence.

        Parameters
        ----------
        state
            Immutable predecessor execution state.
        decision
            Exact scheduler decision and compiler implementation binding.

        Returns
        -------
        tuple[WorkflowInlinePayload, ...]
            Inputs admitted by the owner for the selected descriptor.
        """

    @abstractmethod
    def admit_outputs(
        self,
        *,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureTaskDecision,
        request: WorkflowFiringRequest,
        result: WorkflowFiringSucceeded,
    ) -> WorkflowPureAdmittedOutputs:
        """Retain successful outputs and return their exact CPN projection.

        Parameters
        ----------
        state
            Immutable predecessor execution state.
        decision
            Exact selected Task decision.
        request
            Exact request invoked through the owner Firer.
        result
            Correlated successful owner result.

        Returns
        -------
        WorkflowPureAdmittedOutputs
            Retained payload references and exact external CPN output binding.
        """


class WorkflowPureExecutor:
    """Coordinate one pure-only Workflow run one transition at a time."""

    _runtimes: dict[
        WorkflowTaskImplementationBindingIdentity,
        WorkflowPureTaskRuntime,
    ]
    _maximum_transition_count: int

    __slots__: tuple[str, ...] = (
        "_runtimes",
        "_maximum_transition_count",
    )

    def __init__(
        self,
        *,
        task_runtimes: tuple[WorkflowPureTaskRuntime, ...],
        maximum_transition_count: int = 10_000,
    ) -> None:
        """Initialize one bounded pure Workflow executor.

        Parameters
        ----------
        task_runtimes
            Exact runtime adapters covering compiler-emitted pure bindings.
        maximum_transition_count
            Positive upper bound on routing and Task transition firings.

        Raises
        ------
        TypeError
            Runtime adapters or the transition bound use invalid nominal types.
        ValueError
            The bound is outside `1..100000` or binding identities repeat.
        """
        if type(task_runtimes) is not tuple or any(
            not isinstance(item, WorkflowPureTaskRuntime)
            for item in task_runtimes
        ):
            raise TypeError(
                "task_runtimes must be a tuple of WorkflowPureTaskRuntime"
            )
        if type(maximum_transition_count) is not int or not (
            1 <= maximum_transition_count <= records.MAX_TRANSITIONS
        ):
            raise ValueError("maximum_transition_count must be in 1..100000")
        identities: tuple[WorkflowTaskImplementationBindingIdentity, ...] = (
            tuple(
                item.implementation_binding.identity for item in task_runtimes
            )
        )
        if len(set(identities)) != len(identities):
            raise ValueError(
                "task runtimes must serve unique implementation bindings"
            )
        self._runtimes = {
            identity: item
            for identity, item in zip(identities, task_runtimes, strict=True)
        }
        self._maximum_transition_count = maximum_transition_count

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate executor semantics.

        Raises
        ------
        TypeError
            Always; this executor is a closed orchestration policy.
        """
        del kwargs
        raise TypeError("WorkflowPureExecutor is not subclassable")

    def execute(
        self,
        *,
        plan: WorkflowPurePlan,
        run_identity: WorkflowRunIdentity,
        initial_marking: CpnMarking,
    ) -> WorkflowPureExecutionResult:
        """Execute routing and pure Tasks without effectful dispatch.

        Parameters
        ----------
        plan
            Compiler-emitted plan admitted by the pure-only boundary.
        run_identity
            Exact identity of this Workflow run.
        initial_marking
            Complete initial marking for the plan's compiled CPN.

        Returns
        -------
        WorkflowPureExecutionResult
            Closed terminal result with the exact immutable final state.

        Raises
        ------
        TypeError
            A public argument or configured runtime uses an invalid nominal
            type.
        ValueError
            Plan, marking, runtime coverage, binding, or Firer correlation
            differs.

        Notes
        -----
        The visible loop schedules and advances exactly one transition per
        iteration. Effectful methods and child Workflows are rejected by plan
        admission and are never dispatched here.
        """
        if type(plan) is not WorkflowPurePlan:
            raise TypeError("plan must be WorkflowPurePlan")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(initial_marking) is not CpnMarking:
            raise TypeError("initial_marking must be CpnMarking")
        if initial_marking.definition_name != plan.definition.name:
            raise ValueError("initial marking belongs to another definition")
        expected_bindings: dict[
            WorkflowTaskImplementationBindingIdentity,
            WorkflowTaskImplementationBinding,
        ] = {
            item.identity: item
            for item in plan.execution_plan.task_implementation_bindings
        }
        if set(self._runtimes) != set(expected_bindings):
            raise ValueError(
                "task runtimes must exactly cover compiler-emitted "
                "pure bindings"
            )
        owners: dict[WorkflowTaskImplementationBindingIdentity, sdk.Firer] = {}
        identity: WorkflowTaskImplementationBindingIdentity
        runtime: WorkflowPureTaskRuntime
        for identity, runtime in self._runtimes.items():
            if runtime.implementation_binding != expected_bindings[identity]:
                raise ValueError(
                    "task runtime substituted its implementation binding"
                )
            firer: sdk.Firer = runtime.firer
            if (
                sdk.Firer not in type(firer).__mro__
                or type(firer).fire is not sdk.Firer.fire
            ):
                raise TypeError("task runtime firer must implement Firer")
            declared: sdk.WorkflowFirerDescriptor = firer.descriptor
            if (
                type(declared) is not sdk.WorkflowFirerDescriptor
                or declared != expected_bindings[identity].firer_descriptor
            ):
                raise ValueError(
                    "task runtime firer differs from compiler binding"
                )
            owners[identity] = firer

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
                    code=decision.code,
                )
            if type(decision) is WorkflowPureSettledDecision:
                return self._settled_result(
                    plan=plan,
                    run_identity=run_identity,
                    state=state,
                )
            if transition_count >= self._maximum_transition_count:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="transition_limit_reached",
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
                        code=f"routing_firing:{routing_failure_code}",
                    )
                state = successor
                transition_count += 1
                continue
            if type(decision) is not WorkflowPureTaskDecision:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="unsupported_scheduling_decision",
                )
            # Reject stale scheduler evidence before consulting the selected
            # runtime, including its input materializer.
            context: WorkflowOccurrenceContext = correlator.occurrence_context(
                plan=plan,
                run_id=run_identity,
                marking=state.marking,
                marking_revision=state.marking_revision,
                next_task_step_ordinal=state.next_task_step_ordinal,
                decision=decision,
            )
            selected_runtime: WorkflowPureTaskRuntime | None = (
                self._runtimes.get(decision.implementation_binding.identity)
            )
            if selected_runtime is None:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="task_runtime_missing",
                )
            try:
                inputs: tuple[WorkflowInlinePayload, ...] = (
                    selected_runtime.materialize_inputs(
                        state=state,
                        decision=decision,
                    )
                )
                if type(inputs) is not tuple or any(
                    type(item) is not WorkflowInlinePayload for item in inputs
                ):
                    raise TypeError(
                        "materialized inputs must be a tuple of "
                        "WorkflowInlinePayload"
                    )
            # The owner input authority is external to CPN state. Any owner
            # exception fails this occurrence before invocation or advancement.
            except Exception:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="input_materialization_error",
                )
            transition_binding: WorkflowTransitionFirerBinding = (
                correlator.transition_binding(plan=plan, decision=decision)
            )
            request: WorkflowFiringRequest = WorkflowFiringRequest(
                context=context,
                binding_identity=transition_binding.identity,
                firer_identity=decision.implementation_binding.firer_descriptor.identity,
                inputs=inputs,
            )
            selected: WorkflowTaskImplementationBinding = (
                decision.implementation_binding
            )
            try:
                owner_result: sdk.WorkflowFiringResult = sdk.Firer.fire(
                    self=owners[selected.identity],
                    request=request,
                    expected_descriptor=selected.firer_descriptor,
                )
            except sdk.Firer.DeploymentError as error:
                raise ValueError("invalid Task firing deployment") from error
            except sdk.Firer.InvalidResultError:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="owner_result_unsupported",
                )
            except sdk.Firer.InvocationError:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="owner_invocation_error",
                )
            if type(owner_result) is WorkflowFiringRejected:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="owner_rejected",
                )
            if type(owner_result) is WorkflowFiringFailed:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="owner_failed",
                )
            if type(owner_result) is not WorkflowFiringSucceeded:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="owner_result_unsupported",
                )
            try:
                admitted: WorkflowPureAdmittedOutputs = (
                    selected_runtime.admit_outputs(
                        state=state,
                        decision=decision,
                        request=request,
                        result=owner_result,
                    )
                )
                if type(admitted) is not WorkflowPureAdmittedOutputs:
                    raise TypeError(
                        "admit_outputs must return WorkflowPureAdmittedOutputs"
                    )
            # Owner success alone cannot advance the net. Output authority must
            # first admit retained references and their exact CPN projection.
            except Exception:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="output_admission_error",
                )
            if (
                admitted.external_output_binding.transition_name
                != decision.selected_binding.transition_name
            ):
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="output_binding_transition_mismatch",
                )
            task_firing: CpnFiringResult = transition_firer.fire_selected(
                plan=plan,
                marking=state.marking,
                decision=decision,
                external_output_binding=admitted.external_output_binding,
            )
            if task_firing.outcome is CpnFiringOutcomeKind.FAILURE:
                task_failure_code: str = (
                    "missing_failure"
                    if task_firing.failure is None
                    else task_firing.failure.code.value
                )
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code=f"task_firing:{task_failure_code}",
                )
            try:
                step: WorkflowPureTaskStep = WorkflowPureTaskStep(
                    ordinal=state.next_task_step_ordinal,
                    implementation_binding_identity=(
                        decision.implementation_binding.identity
                    ),
                    predecessor_marking_identifier=state.marking.identifier,
                    enablement_result=decision.enablement_result,
                    selection_result=decision.selection_result,
                    request=request,
                    result=owner_result,
                    admitted_outputs=admitted,
                    cpn_firing_result=task_firing,
                )
            except TypeError, ValueError:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="task_step_validation_error",
                )
            successor_marking: CpnMarking | None = task_firing.successor_marking
            if successor_marking is None:
                return self._failed_result(
                    run_identity=run_identity,
                    state=state,
                    code="task_firing:missing_successor",
                )
            state = WorkflowPureExecutionState(
                marking=successor_marking,
                marking_revision=state.marking_revision + 1,
                task_steps=state.task_steps + (step,),
                next_task_step_ordinal=state.next_task_step_ordinal + 1,
            )
            transition_count += 1

    def _settled_result(
        self,
        *,
        plan: WorkflowPurePlan,
        run_identity: WorkflowRunIdentity,
        state: WorkflowPureExecutionState,
    ) -> WorkflowPureExecutionResult:
        """Return a terminal result for one settled state.

        Parameters
        ----------
        plan
            Exact admitted plan supplying terminal-place policy.
        run_identity
            Exact Workflow run identity.
        state
            Settled immutable execution state.

        Returns
        -------
        WorkflowPureExecutionResult
            Completed, quiescent, or deadlocked result.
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
        """Return one closed failed result without changing state.

        Parameters
        ----------
        run_identity
            Exact Workflow run identity.
        state
            Last admitted immutable execution state.
        code
            Stable owner-local failure classification.
        step_limit
            Whether the configured transition bound was reached.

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
