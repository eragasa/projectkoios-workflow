"""One-step deterministic scheduling for pure Workflow execution.

The public scheduler preserves the established pure decision surface while
mapping common observations from the private shared kernel. It performs no CPN
firing, effectful dispatch, owner invocation, persistence, or replay mutation.
"""

from __future__ import annotations

from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.execution._scheduling import (
    WorkflowSequentialSchedulingFailed,
    WorkflowSequentialSchedulingKernel,
    WorkflowSequentialSchedulingObservation,
    WorkflowSequentialSchedulingRouteKind,
    WorkflowSequentialSchedulingSelected,
    WorkflowSequentialSchedulingSettled,
)
from projectkoios.workflow.execution.pure.records import (
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureRoutingDecision,
    WorkflowPureSchedulingDecision,
    WorkflowPureSchedulingFailed,
    WorkflowPureSettledDecision,
    WorkflowPureTaskDecision,
)


class SequentialCpnScheduler:
    """Map one shared scheduling observation to a pure public decision.

    Notes
    -----
    The CPN marking remains the sole scheduling truth. Enablement, selection,
    empty/failure handling, and compiler-route classification are delegated to
    `WorkflowSequentialSchedulingKernel`; this class owns only pure-plan
    binding resolution and pure decision records.
    """

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate scheduling semantics.

        Raises
        ------
        TypeError
            Always; CPN enablement and selection policy is closed here.
        """
        del kwargs
        raise TypeError("SequentialCpnScheduler is not subclassable")

    def execute(
        self,
        *,
        plan: WorkflowPurePlan,
        state: WorkflowPureExecutionState,
    ) -> WorkflowPureSchedulingDecision:
        """Return one closed scheduling decision without advancing state.

        Parameters
        ----------
        plan
            Exact admitted compiler plan.
        state
            Immutable state whose CPN marking is the sole scheduling truth.
        Returns
        -------
        WorkflowPureSchedulingDecision
            Settled, routing, Task, or structured scheduling-failure decision.

        Raises
        ------
        TypeError
            A public argument uses an invalid nominal type.
        RuntimeError
            The private shared kernel returns an unsupported observation type.

        Notes
        -----
        This method does not mutate state or fire a transition.
        """
        if type(plan) is not WorkflowPurePlan:
            raise TypeError("plan must be WorkflowPurePlan")
        if type(state) is not WorkflowPureExecutionState:
            raise TypeError("state must be WorkflowPureExecutionState")
        return self.decide_for_marking(plan=plan, marking=state.marking)

    def decide_for_marking(
        self, *, plan: WorkflowPurePlan, marking: markings.CpnMarking
    ) -> WorkflowPureSchedulingDecision:
        """Select the next decision without requiring an execution history.

        Parameters
        ----------
        plan, marking
            Admitted compiler plan and current CPN marking. The shared
            kernel owns enablement, selection and route classification.

        Returns
        -------
        WorkflowPureSchedulingDecision
            A route, compiler-bound Task, empty selection or failure.

        Raises
        ------
        TypeError
            The plan or marking has the wrong nominal type.
        RuntimeError
            The kernel produced an unsupported observation.
        """
        if type(plan) is not WorkflowPurePlan:
            raise TypeError("plan must be WorkflowPurePlan")
        if type(marking) is not markings.CpnMarking:
            raise TypeError("marking must be CpnMarking")
        observation: WorkflowSequentialSchedulingObservation = (
            WorkflowSequentialSchedulingKernel().execute(
                definition=plan.definition,
                marking=marking,
                routing_transition_names=(
                    plan.execution_plan.routing_transition_names
                ),
                pure_task_transition_names=tuple(
                    item.transition_name
                    for item in plan.execution_plan.task_implementation_bindings
                ),
                effectful_task_transition_names=(),
                child_workflow_transition_names=(),
            )
        )
        if type(observation) is WorkflowSequentialSchedulingFailed:
            return WorkflowPureSchedulingFailed(
                code=observation.code,
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        if type(observation) is WorkflowSequentialSchedulingSettled:
            return WorkflowPureSettledDecision(
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        if type(observation) is not WorkflowSequentialSchedulingSelected:
            raise RuntimeError(
                "shared scheduling kernel returned an unsupported observation"
            )
        if (
            observation.route_kind
            is WorkflowSequentialSchedulingRouteKind.ROUTING
        ):
            return WorkflowPureRoutingDecision(
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
                selected_binding=observation.selected_binding,
            )
        if (
            observation.route_kind
            is not WorkflowSequentialSchedulingRouteKind.PURE_TASK
        ):
            return WorkflowPureSchedulingFailed(
                code=f"route:unsupported:{observation.route_kind.value}",
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        implementation: WorkflowTaskImplementationBinding | None = (
            plan.task_binding(binding=observation.selected_binding)
        )
        if implementation is None:
            return WorkflowPureSchedulingFailed(
                code="route:pure_binding_missing",
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        return WorkflowPureTaskDecision(
            enablement_result=observation.enablement_result,
            selection_result=observation.selection_result,
            selected_binding=observation.selected_binding,
            implementation_binding=implementation,
        )


__all__: tuple[str, ...] = ()
