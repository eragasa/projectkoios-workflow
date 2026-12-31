"""Software verification of the pure CPN firing boundary, not owner behavior."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.firing import failure
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.execution.pure import firing, records, scheduler

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestPureTransitionFirer:
    """Keep internal routing distinct from explicit owner admission."""

    def test__fire_selected__routing__prohibits_external_admission(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Reject even an empty externally supplied routing binding.

        Parameters
        ----------
        pure_execution_fixture
            A route is enabled before the synthetic Task. Its output binding
            is formed internally, never supplied by a runtime.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile(workflow=fixture.routing_workflow())
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        marking: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        route: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=marking
            )
        )
        assert type(route) is records.WorkflowPureRoutingDecision
        external: markings.CpnBinding = markings.CpnBinding(
            transition_name=route.selected_binding.transition_name, variables=()
        )
        with pytest.raises(expected_exception=ValueError, match="routing"):
            firing.PureTransitionFirer().fire_selected(
                plan=plan,
                marking=marking,
                decision=route,
                external_output_binding=external,
            )

    def test__fire_selected__task__requires_binding_and_preserves_cpn_failure(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Do not replace a missing or invalid Task binding with empty output.

        Parameters
        ----------
        pure_execution_fixture
            The Task has a control input but no external variables. Passing
            the selected input as output must yield a structured CPN failure,
            not a made-up success or a second scheduling decision.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=marking
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        firer: firing.PureTransitionFirer = firing.PureTransitionFirer()
        with pytest.raises(
            expected_exception=TypeError, match="admitted output"
        ):
            firer.fire_selected(plan=plan, marking=marking, decision=task)
        assert task.selected_binding.variables
        result: record.CpnFiringResult = firer.fire_selected(
            plan=plan,
            marking=marking,
            decision=task,
            external_output_binding=task.selected_binding,
        )
        assert result.outcome is record.CpnFiringOutcomeKind.FAILURE
        assert result.successor_marking is None
        assert result.failure is not None
        assert (
            result.failure.code
            is failure.CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH
        )
        assert result.firing_input.selection_result == task.selection_result
        assert (
            result.firing_input.external_output_binding == task.selected_binding
        )
