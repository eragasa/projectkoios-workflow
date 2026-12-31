"""Software verification of marking-only scheduling, without firing or I/O."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import records, scheduler

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestSequentialCpnScheduler:
    """Preserve empty and failed scheduling evidence across entry points."""

    @pytest.mark.parametrize(
        argnames="incomplete",
        argvalues=[
            pytest.param(False, id="complete-empty-marking"),
            pytest.param(True, id="missing-places-fails-enablement"),
        ],
    )
    def test__decide_for_marking__no_selection__keeps_failure_distinct(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        incomplete: bool,
    ) -> None:
        """An empty control inventory is not an incomplete marking.

        Parameters
        ----------
        pure_execution_fixture
            Compiled net with required places but no enabled Task or route.
        incomplete
            Removing all places must fail before selection, not settle. Both
            scheduler entry points must return the identical evidence.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix=None
        )
        if incomplete:
            marking = dataclasses.replace(marking, places=())
        policy: scheduler.SequentialCpnScheduler = (
            scheduler.SequentialCpnScheduler()
        )
        decision: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=marking)
        )
        if incomplete:
            assert type(decision) is records.WorkflowPureSchedulingFailed
            assert decision.code.startswith("enablement:")
            assert not decision.enablement_result.is_success
            assert decision.selection_result is None
        else:
            assert type(decision) is records.WorkflowPureSettledDecision
            assert decision.enablement_result.is_success
        inline: records.WorkflowPureExecutionState = (
            records.WorkflowPureExecutionState(
                marking=marking,
                marking_revision=0,
                task_steps=(),
                next_task_step_ordinal=0,
            )
        )
        assert policy.execute(plan=plan, state=inline) == decision
