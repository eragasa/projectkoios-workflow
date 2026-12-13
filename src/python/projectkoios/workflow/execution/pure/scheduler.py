"""One-step deterministic scheduling for pure Workflow execution."""

from __future__ import annotations

from projectkoios.petrinet.cpn.binding.selector.service import (
    CpnBindingSelector,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
    CpnSelectionResult,
)
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)

from .records import (
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureRoutingDecision,
    WorkflowPureSchedulingDecision,
    WorkflowPureSchedulingFailed,
    WorkflowPureSettledDecision,
    WorkflowPureTaskDecision,
)


class SequentialCpnScheduler:
    """Observe and classify exactly one enabled CPN binding."""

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

        Notes
        -----
        This method does not mutate state or fire a transition.
        """
        if type(plan) is not WorkflowPurePlan:
            raise TypeError("plan must be WorkflowPurePlan")
        if type(state) is not WorkflowPureExecutionState:
            raise TypeError("state must be WorkflowPureExecutionState")
        enablement: CpnEnablementResult = CpnTransitionEnabler().execute(
            definition=plan.definition,
            marking=state.marking,
        )
        if not enablement.is_success:
            if enablement.failure is None:
                return WorkflowPureSchedulingFailed(
                    code="enablement:missing_failure",
                    enablement_result=enablement,
                )
            return WorkflowPureSchedulingFailed(
                code=f"enablement:{enablement.failure.code.value}",
                enablement_result=enablement,
            )
        selection: CpnSelectionResult = CpnBindingSelector().execute(
            definition=plan.definition,
            enablement=enablement,
            directive=None,
        )
        if selection.outcome is CpnSelectionOutcomeKind.EMPTY:
            return WorkflowPureSettledDecision(
                enablement_result=enablement,
                selection_result=selection,
            )
        if selection.outcome is not CpnSelectionOutcomeKind.SELECTED:
            suffix: str = (
                "unknown"
                if selection.failure_code is None
                else selection.failure_code.value
            )
            return WorkflowPureSchedulingFailed(
                code=f"selection:{selection.outcome.value}:{suffix}",
                enablement_result=enablement,
                selection_result=selection,
            )
        selected: CpnBinding | None = selection.selected_binding
        if selected is None:
            return WorkflowPureSchedulingFailed(
                code="selection:selected_binding_missing",
                enablement_result=enablement,
                selection_result=selection,
            )
        implementation: WorkflowTaskImplementationBinding | None = (
            plan.task_binding(binding=selected)
        )
        if implementation is None:
            return WorkflowPureRoutingDecision(
                enablement_result=enablement,
                selection_result=selection,
                selected_binding=selected,
            )
        return WorkflowPureTaskDecision(
            enablement_result=enablement,
            selection_result=selection,
            selected_binding=selected,
            implementation_binding=implementation,
        )


__all__: tuple[str, ...] = ()
