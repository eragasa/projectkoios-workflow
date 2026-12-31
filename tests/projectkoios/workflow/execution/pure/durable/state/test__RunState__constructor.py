"""Software verification of RunState counters and body-free inventory.

These synthetic views check local invariants, not a durable replay or owner.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    firing,
    state,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import identities as sdk_ids
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestRunState:
    """Keep Task history distinct from routes, pending work and settlement."""

    @pytest.mark.parametrize(
        argnames=("revision", "error"),
        argvalues=[
            pytest.param(True, TypeError, id="boolean-not-a-revision"),
            pytest.param(1.0, TypeError, id="float-not-a-revision"),
            pytest.param(-1, ValueError, id="before-start"),
            pytest.param(100_001, ValueError, id="past-hard-cap"),
        ],
    )
    def test__constructor__invalid_revision__rejects_impossible_progress(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        revision: int | float,
        error: type[TypeError] | type[ValueError],
    ) -> None:
        """Reject non-integer or out-of-profile routing counts.

        Parameters
        ----------
        pure_execution_fixture
            Supplies a marking; the empty step tuple deliberately allows routes.
        revision, error
            Deliberately malformed public argument and required rejection.
        """
        _, plan = pure_execution_fixture.compile()
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=plan, token_place_suffix=None
        )
        with pytest.raises(expected_exception=error, match="revision"):
            state.RunState(
                run_id=identities.WorkflowRunIdentity(value="run"),
                marking=marking,
                marking_revision=revision,  # type: ignore[arg-type]
                task_steps=(),
            )

    @pytest.mark.parametrize(
        argnames=("revision", "direct"),
        argvalues=[
            pytest.param(2, False, id="missing-link-between-adjacent-tasks"),
            pytest.param(3, True, id="direct-link-skips-required-route"),
            pytest.param(3, False, id="route-gap-with-distinct-predecessor"),
        ],
    )
    def test__constructor__routing_gap__checks_predecessor_link(
        self,
        *,
        task_pair: tuple[events.RunEvent, events.RunEvent],
        pure_execution_fixture: _support.PureExecutionFixture,
        revision: int,
        direct: bool,
    ) -> None:
        """Check the relationship between Task links and marking revisions.

        Parameters
        ----------
        task_pair
            Fixed first Task ending at revision two.
        pure_execution_fixture
            Supplies the nominal final marking, not a replay oracle.
        revision, direct
            Second request's revision and whether it points directly to the
            first commit. Only revision two permits a direct link. A distinct
            digest at revision three leaves a route for later verification.
        """
        request, commit = task_pair
        first: state.CommittedTaskStep = state.CommittedTaskStep(
            request_event=request, commit_event=commit
        )
        assert type(request.payload) is firing.TaskRequested
        assert type(commit.payload) is events.TaskCommitted
        # Rebuild SDK commitments so both pairs pass their own local checks.
        context: sdk.WorkflowOccurrenceContext = dataclasses.replace(
            request.payload.context,
            predecessor_revision=revision,
            occurrence_identity=sdk_ids.WorkflowOccurrenceIdentity(
                value="next"
            ),
            attempt_identity=sdk_ids.WorkflowAttemptIdentity(
                value="next-first"
            ),
        )
        call: sdk.WorkflowFiringRequest = sdk.WorkflowFiringRequest(
            context=context,
            binding_identity=request.payload.binding_digest,
            firer_identity=request.payload.firer_id,
            inputs=(),
        )
        response: sdk.WorkflowFiringSucceeded = sdk.WorkflowFiringSucceeded(
            request_identity=call.identity,
            occurrence_identity=context.occurrence_identity,
            attempt_identity=context.attempt_identity,
            firer_identity=call.firer_identity,
            outputs=(),
            evidence=(),
        )
        pending: events.RunEvent = dataclasses.replace(
            request,
            event_ordinal=revision + 2,
            marking_revision=revision,
            committed_task_count=1,
            predecessor_event_digest=commit.digest
            if direct
            else digests.EventDigest(value="e" * 64),
            payload=firing.TaskRequested.from_request(
                task_step_ordinal=1,
                implementation_binding_id=request.payload.implementation_binding_id,
                request=call,
            ),
        )
        retained: events.RunEvent = dataclasses.replace(
            commit,
            event_ordinal=revision + 3,
            marking_revision=revision + 1,
            committed_task_count=2,
            predecessor_event_digest=pending.digest,
            payload=dataclasses.replace(
                commit.payload,
                request_event_digest=pending.digest,
                firing_result=firing.FiringResultSummary.from_result(
                    result=response
                ),
            ),
        )
        second: state.CommittedTaskStep = state.CommittedTaskStep(
            request_event=pending, commit_event=retained
        )
        _, plan = pure_execution_fixture.compile()
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=plan, token_place_suffix=None, identifier="end"
        )
        if revision == 3 and not direct:
            view: state.RunState = state.RunState(
                run_id=request.run_id,
                marking=marking,
                marking_revision=4,
                task_steps=(first, second),
            )
            assert view.next_task_step_ordinal == 2
        else:
            with pytest.raises(expected_exception=ValueError, match="link"):
                state.RunState(
                    run_id=request.run_id,
                    marking=marking,
                    marking_revision=revision + 1,
                    task_steps=(first, second),
                )

    def test__constructor__committed_history__keeps_only_predecessor_fields(
        self,
        *,
        task_pair: tuple[events.RunEvent, events.RunEvent],
        pure_execution_fixture: _support.PureExecutionFixture,
    ) -> None:
        """Accept routing gaps but check the last Task's exact revision.

        Parameters
        ----------
        task_pair
            Synthetic golden commit at revision two, successor named end.
        pure_execution_fixture
            Supplies nominal markings. Their contents are not a CPN replay
            oracle; only the independently fixed identifier is tested here.
        """
        request, commit = task_pair
        step: state.CommittedTaskStep = state.CommittedTaskStep(
            request_event=request, commit_event=commit
        )
        _, plan = pure_execution_fixture.compile()
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=plan, token_place_suffix=None, identifier="end"
        )
        view: state.RunState = state.RunState(
            run_id=request.run_id,
            marking=marking,
            marking_revision=2,
            task_steps=(step,),
        )
        assert tuple(
            field.name for field in dataclasses.fields(class_or_instance=view)
        ) == (
            "run_id",
            "marking",
            "marking_revision",
            "task_steps",
        )
        assert view.next_task_step_ordinal == 1
        assert view.task_steps[0].request_event.digest == request.digest
        assert view.task_steps[0].commit_event.digest == commit.digest
        later: markings.CpnMarking = pure_execution_fixture.marking(
            plan=plan, token_place_suffix=None, identifier="routed"
        )
        routed: state.RunState = dataclasses.replace(
            view, marking=later, marking_revision=100_000
        )
        assert routed.next_task_step_ordinal == 1
        assert view.marking_revision == 2
        with pytest.raises(
            expected_exception=ValueError, match="current marking differs"
        ):
            dataclasses.replace(view, marking=later)
        with pytest.raises(expected_exception=ValueError, match="ahead"):
            dataclasses.replace(view, marking_revision=1)
        with pytest.raises(expected_exception=ValueError, match="ordinal"):
            dataclasses.replace(view, task_steps=(step, step))
        with pytest.raises(expected_exception=ValueError, match="another run"):
            dataclasses.replace(
                view, run_id=identities.WorkflowRunIdentity(value="other")
            )
        with pytest.raises(
            expected_exception=TypeError, match="committed Tasks"
        ):
            dataclasses.replace(view, task_steps=(request,))  # type: ignore[arg-type]
        with pytest.raises(expected_exception=TypeError, match="tuple"):
            dataclasses.replace(view, task_steps=[step])  # type: ignore[arg-type]
