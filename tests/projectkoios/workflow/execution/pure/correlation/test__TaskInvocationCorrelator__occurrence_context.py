"""Software verification of pure occurrence coordinates without owner calls."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import correlation, records, scheduler
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestTaskInvocationCorrelator:
    """Verify that route and Task progress cannot be conflated."""

    @pytest.mark.parametrize(
        argnames=("revision", "ordinal", "error"),
        argvalues=[
            pytest.param(True, 0, TypeError, id="boolean-revision"),
            pytest.param(1, False, TypeError, id="boolean-ordinal"),
            pytest.param(1, -1, ValueError, id="negative-ordinal"),
            pytest.param(1, 2, ValueError, id="more-tasks-than-firings"),
            pytest.param(100_000, 1, ValueError, id="no-budget-for-task"),
        ],
    )
    def test__occurrence_context__invalid_position__rejects_before_hashing(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        revision: int,
        ordinal: int,
        error: type[TypeError] | type[ValueError],
    ) -> None:
        """Check independent position bounds without constructing history.

        Parameters
        ----------
        pure_execution_fixture
            One selected Task from an admitted synthetic definition.
        revision, ordinal, error
            Invalid predecessor coordinates and expected exception category.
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
        with pytest.raises(expected_exception=error, match="integers|position"):
            correlation.TaskInvocationCorrelator().occurrence_context(
                plan=plan,
                run_id=identities.WorkflowRunIdentity(value="demo"),
                marking=marking,
                marking_revision=revision,
                next_task_step_ordinal=ordinal,
                decision=task,
            )

    @pytest.mark.parametrize(
        argnames="copies",
        argvalues=[
            pytest.param(0, id="same-id-task-no-longer-enabled"),
            pytest.param(2, id="same-id-same-binding-different-multiplicity"),
        ],
    )
    def test__occurrence_context__reused_id__rejects_stale_decision(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        copies: int,
    ) -> None:
        """A matching marking label cannot authorize the old Task selection.

        Parameters
        ----------
        pure_execution_fixture
            One anonymous request token enables the compiled Task. A separate
            but equal marking must still reproduce the original context.
        copies
            Removing the token settles the net; doubling it preserves the
            selected binding but changes the complete enablement evidence.
            Reject both before constructing an SDK request, without firing.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        original: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        changed: markings.CpnMarking = dataclasses.replace(
            original,
            places=tuple(
                dataclasses.replace(place, tokens=place.tokens * copies)
                for place in original.places
            ),
        )
        assert changed.identifier == original.identifier
        assert changed != original
        policy: scheduler.SequentialCpnScheduler = (
            scheduler.SequentialCpnScheduler()
        )
        task: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=original)
        )
        assert type(task) is records.WorkflowPureTaskDecision
        current: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=changed)
        )
        if copies == 0:
            assert type(current) is records.WorkflowPureSettledDecision
        else:
            assert type(current) is records.WorkflowPureTaskDecision
            assert current.selected_binding == task.selected_binding
            assert current.implementation_binding == task.implementation_binding
            assert current.enablement_result != task.enablement_result
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        run_id: identities.WorkflowRunIdentity = identities.WorkflowRunIdentity(
            value="demo"
        )
        context: sdk.WorkflowOccurrenceContext = correlator.occurrence_context(
            plan=plan,
            run_id=run_id,
            marking=original,
            marking_revision=0,
            next_task_step_ordinal=0,
            decision=task,
        )
        assert (
            correlator.occurrence_context(
                plan=plan,
                run_id=run_id,
                marking=dataclasses.replace(original),
                marking_revision=0,
                next_task_step_ordinal=0,
                decision=task,
            )
            == context
        )
        with pytest.raises(
            expected_exception=ValueError, match="another marking"
        ):
            correlator.occurrence_context(
                plan=plan,
                run_id=run_id,
                marking=changed,
                marking_revision=0,
                next_task_step_ordinal=0,
                decision=task,
            )

    def test__occurrence_context__stale_selection__rejects_different_marking(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Require the marking that supplied the scheduler's evidence.

        Parameters
        ----------
        pure_execution_fixture
            Identical tokens under two distinct marking identifiers. An
            occurrence must not silently move to the other marking.
        """
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        original: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        other: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix="/request", identifier="other"
        )
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=original
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        with pytest.raises(
            expected_exception=ValueError, match="another marking"
        ):
            correlation.TaskInvocationCorrelator().occurrence_context(
                plan=plan,
                run_id=identities.WorkflowRunIdentity(value="demo"),
                marking=other,
                marking_revision=0,
                next_task_step_ordinal=0,
                decision=task,
            )
