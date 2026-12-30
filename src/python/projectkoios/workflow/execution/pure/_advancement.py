"""Adapt shared CPN results to the in-memory pure execution state only."""

from __future__ import annotations

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.execution.pure import firing, records


class WorkflowPureStateAdvancer:
    """Construct in-memory initial and routing states without Task changes."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prohibit alternate advancement semantics.

        Raises
        ------
        TypeError
            Always; canonical CPN advancement is closed here.
        """
        raise TypeError("WorkflowPureStateAdvancer is not subclassable")

    def initial_state(
        self, *, marking: markings.CpnMarking
    ) -> records.WorkflowPureExecutionState:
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
        return records.WorkflowPureExecutionState(
            marking=marking,
            marking_revision=0,
            task_steps=(),
            next_task_step_ordinal=0,
        )

    def advance_routing(
        self,
        *,
        plan: records.WorkflowPurePlan,
        state: records.WorkflowPureExecutionState,
        decision: records.WorkflowPureRoutingDecision,
    ) -> tuple[
        records.WorkflowPureExecutionState | None, record.CpnFiringResult
    ]:
        """Fire a route and preserve the exact inline Task history.

        Parameters
        ----------
        plan, state, decision
            Admitted plan, immutable predecessor and selected route.

        Returns
        -------
        tuple of optional WorkflowPureExecutionState and CpnFiringResult
            Only success produces a new state. Both outcomes retain evidence.

        Raises
        ------
        RuntimeError
            The CPN reports success without a successor marking.
        """
        result: record.CpnFiringResult = (
            firing.PureTransitionFirer().fire_selected(
                plan=plan, marking=state.marking, decision=decision
            )
        )
        if result.outcome is record.CpnFiringOutcomeKind.FAILURE:
            return None, result
        successor: markings.CpnMarking | None = result.successor_marking
        if successor is None:
            raise RuntimeError(
                "successful CPN firing omitted its successor marking"
            )
        return (
            records.WorkflowPureExecutionState(
                marking=successor,
                marking_revision=state.marking_revision + 1,
                task_steps=state.task_steps,
                next_task_step_ordinal=state.next_task_step_ordinal,
            ),
            result,
        )


__all__: tuple[str, ...] = ()
