"""Software verification of settled marking policy; no operational claims."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import records, scheduler

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestWorkflowPurePlan:
    """Apply the compiler plan's terminal policy without inline Task history."""

    @pytest.mark.parametrize(
        argnames=("place", "expected"),
        argvalues=[
            pytest.param(
                None, records.WorkflowPureResultKind.QUIESCENT, id="no-tokens"
            ),
            pytest.param(
                "/ready",
                records.WorkflowPureResultKind.DEADLOCKED,
                id="stranded-control",
            ),
            pytest.param(
                "/result",
                records.WorkflowPureResultKind.COMPLETED,
                id="marked-terminal",
            ),
        ],
    )
    def test__classify_settled_marking__tokens__match_terminal_policy(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        place: str | None,
        expected: records.WorkflowPureResultKind,
    ) -> None:
        """Require the authored result place rather than any marked place.

        Parameters
        ----------
        pure_execution_fixture
            Synthetic compiler plan with a single terminal result place.
        place, expected
            No token, a stranded token or a terminal token, and the exact
            classification after the scheduler confirms an empty selection.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix=place
        )
        decision: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=marking
            )
        )
        assert type(decision) is records.WorkflowPureSettledDecision
        assert plan.classify_settled_marking(marking=marking) is expected

    def test__classify_settled_marking__missing_terminal__cannot_be_quiescent(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Reject an omitted result place instead of counting it as empty.

        Parameters
        ----------
        pure_execution_fixture
            Complete synthetic marking with no tokens. Removing the terminal
            invalidates the input even if every other place is empty.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix=None
        )
        incomplete: markings.CpnMarking = dataclasses.replace(
            marking,
            places=tuple(
                place
                for place in marking.places
                if place.place_name not in plan.terminal_place_names
            ),
        )
        with pytest.raises(
            expected_exception=ValueError, match="terminal place"
        ):
            plan.classify_settled_marking(marking=incomplete)
