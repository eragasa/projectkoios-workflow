"""One-transition state advancement shared by live execution and replay."""

from __future__ import annotations

from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.selection.result.record import CpnSelectionResult
from projectkoios.petrinet.cpn.transition.firer.service import (
    CpnTransitionFirer,
)

from .records import (
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureRoutingDecision,
)


class WorkflowPureStateAdvancer:
    """Own canonical one-transition CPN advancement for pure execution."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prohibit alternate advancement semantics.

        Raises
        ------
        TypeError
            Always; canonical CPN advancement is closed here.
        """
        del kwargs
        raise TypeError("WorkflowPureStateAdvancer is not subclassable")

    def initial_state(
        self, *, marking: CpnMarking
    ) -> WorkflowPureExecutionState:
        """Construct the initial immutable execution state.

        Parameters
        ----------
        marking
            Exact initial CPN marking for the admitted plan.

        Returns
        -------
        WorkflowPureExecutionState
            Revision-zero state with no retained Task steps.

        Raises
        ------
        TypeError
            `marking` is not an exact `CpnMarking`.
        """
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        return WorkflowPureExecutionState(
            marking=marking,
            marking_revision=0,
            task_steps=(),
            next_task_step_ordinal=0,
        )

    def fire_selected(
        self,
        *,
        plan: WorkflowPurePlan,
        state: WorkflowPureExecutionState,
        enablement_result: CpnEnablementResult,
        selection_result: CpnSelectionResult,
        selected_binding: CpnBinding,
        external_output_binding: CpnBinding,
    ) -> CpnFiringResult:
        """Fire one selected binding through the canonical CPN firer.

        Parameters
        ----------
        plan
            Exact admitted compiler plan.
        state
            Immutable predecessor execution state.
        enablement_result
            Exact enablement evidence observed for the predecessor marking.
        selection_result
            Exact selection evidence for the chosen binding.
        selected_binding
            Exact enabled CPN binding selected by the scheduler.
        external_output_binding
            Owner-admitted external output values for this transition.

        Returns
        -------
        CpnFiringResult
            Canonical closed CPN firing result.

        Raises
        ------
        TypeError
            Enablement or selection evidence uses an invalid nominal type.
        """
        if type(enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        firing_input: CpnFiringInput = CpnFiringInput(
            definition=plan.definition,
            transition_name=selected_binding.transition_name,
            predecessor_marking=state.marking,
            enablement_result=enablement_result,
            selection_result=selection_result,
            selected_binding=selected_binding,
            directive_identity=selection_result.directive_identity,
            external_output_binding=external_output_binding,
        )
        return CpnTransitionFirer().execute(firing_input=firing_input)

    def advance_routing(
        self,
        *,
        plan: WorkflowPurePlan,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureRoutingDecision,
    ) -> tuple[WorkflowPureExecutionState | None, CpnFiringResult]:
        """Fire one routing decision and return at most one successor state.

        Parameters
        ----------
        plan
            Exact admitted compiler plan.
        state
            Immutable predecessor execution state.
        decision
            Exact selected routing decision.

        Returns
        -------
        tuple[WorkflowPureExecutionState | None, CpnFiringResult]
            Successor state and firing result, or `None` plus a failed firing.

        Raises
        ------
        RuntimeError
            The canonical CPN reports success without a successor marking.
        """
        external: CpnBinding = CpnBinding(
            transition_name=decision.selected_binding.transition_name,
            variables=(),
        )
        firing: CpnFiringResult = self.fire_selected(
            plan=plan,
            state=state,
            enablement_result=decision.enablement_result,
            selection_result=decision.selection_result,
            selected_binding=decision.selected_binding,
            external_output_binding=external,
        )
        if firing.outcome is CpnFiringOutcomeKind.FAILURE:
            return None, firing
        successor: CpnMarking | None = firing.successor_marking
        if successor is None:
            raise RuntimeError(
                "successful CPN firing omitted its successor marking"
            )
        return (
            WorkflowPureExecutionState(
                marking=successor,
                marking_revision=state.marking_revision + 1,
                task_steps=state.task_steps,
                next_task_step_ordinal=state.next_task_step_ordinal,
            ),
            firing,
        )


__all__: tuple[str, ...] = ()
