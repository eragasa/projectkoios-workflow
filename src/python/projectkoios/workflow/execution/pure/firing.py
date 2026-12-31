"""Construct one canonical CPN firing from pure scheduler evidence.

No owner invocation, new selection, history append or state publication occurs.
"""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.firing import input as firing_input
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.petrinet.cpn.transition.firer import service
from projectkoios.workflow.execution.pure import records

__all__ = ("PureTransitionFirer",)


@final
class PureTransitionFirer:
    """Project one routing or Task decision into the existing CPN firer."""

    __slots__ = ()

    def fire_selected(
        self,
        *,
        plan: records.WorkflowPurePlan,
        marking: markings.CpnMarking,
        decision: records.WorkflowPureRoutingDecision
        | records.WorkflowPureTaskDecision,
        external_output_binding: markings.CpnBinding | None = None,
    ) -> record.CpnFiringResult:
        """Fire once from the predecessor without publishing a successor.

        Parameters
        ----------
        plan, marking
            Admitted compiler root and exact predecessor marking.
        decision
            The scheduler's selection, including enablement and directive.
        external_output_binding
            Required for a Task even when empty. Routing has no authority
            to supply outputs and always uses an empty binding.

        Returns
        -------
        CpnFiringResult
            Unmodified CPN success or failure and its complete evidence.

        Raises
        ------
        TypeError, ValueError
            A nominal argument, route or external binding is inappropriate.
        """
        if type(plan) is not records.WorkflowPurePlan:
            raise TypeError("expected a pure plan")
        if type(marking) is not markings.CpnMarking:
            raise TypeError("expected a CPN marking")
        if type(decision) is records.WorkflowPureRoutingDecision:
            if external_output_binding is not None:
                raise ValueError("routing cannot supply external outputs")
            if (
                decision.selected_binding.transition_name
                not in plan.execution_plan.routing_transition_names
            ):
                raise ValueError("expected a compiler routing transition")
            external_output_binding = markings.CpnBinding(
                transition_name=decision.selected_binding.transition_name,
                variables=(),
            )
        elif type(decision) is records.WorkflowPureTaskDecision:
            if type(external_output_binding) is not markings.CpnBinding:
                raise TypeError("a Task requires its admitted output binding")
            if (
                plan.task_binding(binding=decision.selected_binding)
                != decision.implementation_binding
            ):
                raise ValueError("expected the compiler Task binding")
        else:
            raise TypeError("expected a selected routing or Task decision")
        return service.CpnTransitionFirer().execute(
            firing_input=firing_input.CpnFiringInput(
                definition=plan.definition,
                transition_name=decision.selected_binding.transition_name,
                predecessor_marking=marking,
                enablement_result=decision.enablement_result,
                selection_result=decision.selection_result,
                selected_binding=decision.selected_binding,
                directive_identity=decision.selection_result.directive_identity,
                external_output_binding=external_output_binding,
            )
        )
