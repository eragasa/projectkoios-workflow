"""Software verification of compact and inline pure execution agreement.

Two anonymous tokens pass through one priority route and one pure method.
This is a cross-object compatibility test, not a durable replay implementation,
owner integration test or claim about recovery after storage faults.
"""

from __future__ import annotations

import dataclasses
import hashlib
from typing import TYPE_CHECKING

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.execution.pure import (
    correlation,
    executor,
    firing,
    records,
    replay,
    scheduler,
)
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    header,
    references,
    state,
)
from projectkoios.workflow.execution.pure.durable import firing as summaries
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestCompactExecutionParity:
    """Check a second Task without handing inline history to the shared path."""

    def _compact_step(
        self,
        *,
        admission: header.RunHeader,
        predecessor: digests.EventDigest,
        step: records.WorkflowPureTaskStep,
    ) -> state.CommittedTaskStep:
        """Project an inline fixture step to its two body-free envelopes.

        Parameters
        ----------
        admission, predecessor
            Fixture header and the preceding route or Task digest.
        step
            Synthetic success with empty output and evidence contracts.

        Returns
        -------
        CommittedTaskStep
            Compact pair decoded without retaining the original SDK bodies.
            This conversion supplies test input, not an oracle for firing.
        """
        predecessor_revision: int = step.request.context.predecessor_revision
        request: events.RunEvent = events.RunEvent(
            run_id=admission.run_id,
            run_header_digest=admission.digest,
            event_ordinal=predecessor_revision + step.ordinal + 1,
            predecessor_event_digest=predecessor,
            marking_revision=predecessor_revision,
            committed_task_count=step.ordinal,
            kind=events.EventKind.TASK_REQUESTED,
            payload=summaries.TaskRequested.from_request(
                task_step_ordinal=step.ordinal,
                implementation_binding_id=step.implementation_binding_identity,
                request=step.request,
            ),
        )
        result: record.CpnFiringResult = step.cpn_firing_result
        assert result.successor_marking is not None
        commit: events.RunEvent = dataclasses.replace(
            request,
            event_ordinal=request.event_ordinal + 1,
            predecessor_event_digest=request.digest,
            marking_revision=predecessor_revision + 1,
            committed_task_count=step.ordinal + 1,
            kind=events.EventKind.TASK_COMMITTED,
            payload=events.TaskCommitted(
                request_event_digest=request.digest,
                firing_result=summaries.FiringResultSummary.from_result(
                    result=step.result
                ),
                admitted_outputs=references.AdmittedTaskOutputs(
                    output_references=(),
                    evidence_references=(),
                    external_output_binding=bindings.BindingState.from_binding(
                        binding=step.admitted_outputs.external_output_binding
                    ),
                ),
                firing_digest=result.identity,
                successor_marking_identifier=result.successor_marking.identifier,
            ),
        )
        return state.CommittedTaskStep(
            request_event=events.RunEvent.from_json(wire=request.to_json()),
            commit_event=events.RunEvent.from_json(wire=commit.to_json()),
        )

    def test__compact_execution__second_task__preserves_inline_semantics(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Reschedule and refire from the first compact Task's successor.

        Parameters
        ----------
        pure_execution_fixture
            Compiler-backed route with higher priority than its Task. Two
            request tokens independently imply route, route, Task, Task.

        Notes
        -----
        Literal marking, request-wire and firing commitments were captured
        from the unchanged in-memory executor at b20e994 before extraction.
        They guard against the two paths agreeing on a new digest by mistake.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile(workflow=fixture.routing_workflow())
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        run_id: identities.WorkflowRunIdentity = identities.WorkflowRunIdentity(
            value="compact-parity"
        )
        single: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/request", identifier="two-requests"
        )
        initial: markings.CpnMarking = dataclasses.replace(
            single,
            places=tuple(
                dataclasses.replace(place, tokens=place.tokens * 2)
                for place in single.places
            ),
        )
        admission: header.RunHeader = header.RunHeader.from_plan(
            plan=plan,
            run_id=run_id,
            initial_marking=initial,
            maximum_transition_count=4,
        )
        runtimes: tuple[_support.PureExecutionFixtureRuntime, ...] = (
            fixture.runtimes(plan=root)
        )
        inline: records.WorkflowPureExecutionResult = (
            executor.WorkflowPureExecutor(
                task_runtimes=runtimes, maximum_transition_count=4
            ).execute(plan=plan, run_identity=run_id, initial_marking=initial)
        )
        assert inline.kind is records.WorkflowPureResultKind.COMPLETED
        first, second = inline.final_state.task_steps
        assert (first.ordinal, second.ordinal) == (0, 1)
        assert inline.final_state.marking_revision == 4
        assert (
            replay.WorkflowPureReplay(maximum_transition_count=4).execute(
                plan=plan,
                run_identity=run_id,
                initial_marking=initial,
                retained_task_steps=(first, second),
                expected_result=inline,
            )
            == inline
        )

        policy: scheduler.SequentialCpnScheduler = (
            scheduler.SequentialCpnScheduler()
        )
        firer: firing.PureTransitionFirer = firing.PureTransitionFirer()
        marking: markings.CpnMarking = initial
        prior: events.RunEvent = events.RunEvent(
            run_id=run_id,
            run_header_digest=admission.digest,
            event_ordinal=0,
            predecessor_event_digest=None,
            marking_revision=0,
            committed_task_count=0,
            kind=events.EventKind.RUN_STARTED,
            payload=admission,
        )
        for revision, expected in enumerate(
            (
                "f1dcc92f443391a9c32f685eba2280413fd133bc7bd1c3d9f55022b83f2563ba",
                "6a07832152ecbb32825677e9c3e9d1bf9099bbd301bccba3cf46a712e02eb278",
            ),
            start=1,
        ):
            route: records.WorkflowPureSchedulingDecision = (
                policy.decide_for_marking(plan=plan, marking=marking)
            )
            assert type(route) is records.WorkflowPureRoutingDecision
            routed: record.CpnFiringResult = firer.fire_selected(
                plan=plan, marking=marking, decision=route
            )
            assert routed.successor_marking is not None
            marking = routed.successor_marking
            assert marking.identifier.value == expected
            prior = dataclasses.replace(
                prior,
                event_ordinal=revision,
                marking_revision=revision,
                predecessor_event_digest=prior.digest,
                kind=events.EventKind.ROUTING_COMMITTED,
                payload=events.RoutingCommitted(
                    selected_binding=bindings.BindingState.from_binding(
                        binding=route.selected_binding
                    ),
                    selection_digest=route.selection_result.identity,
                    firing_digest=routed.identity,
                    successor_marking_identifier=marking.identifier,
                ),
            )
        assert (
            marking == first.cpn_firing_result.firing_input.predecessor_marking
        )
        compact: state.CommittedTaskStep = self._compact_step(
            admission=admission, predecessor=prior.digest, step=first
        )
        first_commit: events.EventPayload = compact.commit_event.payload
        assert type(first_commit) is events.TaskCommitted
        first_binding: bindings.BindingState = (
            first_commit.admitted_outputs.external_output_binding
        )
        selected: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=marking)
        )
        assert type(selected) is records.WorkflowPureTaskDecision
        fired: record.CpnFiringResult = firer.fire_selected(
            plan=plan,
            marking=marking,
            decision=selected,
            external_output_binding=first_binding.to_binding(),
        )
        assert fired == first.cpn_firing_result
        assert fired.successor_marking is not None
        predecessor: state.RunState = state.RunState(
            run_id=run_id,
            marking=fired.successor_marking,
            marking_revision=3,
            task_steps=(compact,),
        )
        assert predecessor.next_task_step_ordinal == 1
        assert predecessor.marking.identifier.value == (
            "476c68c62e70e241aabf65cba0b1d948a7b8ceb8b5e7aa87440d53b897dc378d"
        )
        task: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=predecessor.marking)
        )
        assert type(task) is records.WorkflowPureTaskDecision
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        binding: sdk.WorkflowTransitionFirerBinding = (
            correlator.transition_binding(plan=plan, decision=task)
        )
        context: sdk.WorkflowOccurrenceContext = correlator.occurrence_context(
            plan=plan,
            run_id=predecessor.run_id,
            marking=predecessor.marking,
            marking_revision=predecessor.marking_revision,
            next_task_step_ordinal=predecessor.next_task_step_ordinal,
            decision=task,
        )
        request: sdk.WorkflowFiringRequest = sdk.WorkflowFiringRequest(
            context=context,
            binding_identity=binding.identity,
            firer_identity=binding.firer_identity,
            inputs=(),
        )
        assert context.predecessor_revision == 3
        assert context.attempt_ordinal == 0
        assert (
            context.occurrence_identity
            != first.request.context.occurrence_identity
        )
        assert request == second.request
        assert hashlib.sha256(data=request.to_json()).hexdigest() == (
            "ca2a38076d89f9c5b30a013434c5393777aeed2a434e72f80623edc5dc66e826"
        )
        last: state.CommittedTaskStep = self._compact_step(
            admission=admission,
            predecessor=compact.commit_event.digest,
            step=second,
        )
        last_commit: events.EventPayload = last.commit_event.payload
        assert type(last_commit) is events.TaskCommitted
        last_binding: bindings.BindingState = (
            last_commit.admitted_outputs.external_output_binding
        )
        final: record.CpnFiringResult = firer.fire_selected(
            plan=plan,
            marking=predecessor.marking,
            decision=task,
            external_output_binding=last_binding.to_binding(),
        )
        assert final.identity.value == (
            "745f3c6c9a115d219ab47b191ab4780eba857554bcbf14563dd75827253692a0"
        )
        assert final == second.cpn_firing_result
        assert final.successor_marking is not None
        completed: state.RunState = state.RunState(
            run_id=run_id,
            marking=final.successor_marking,
            marking_revision=4,
            task_steps=(compact, last),
        )
        assert completed.next_task_step_ordinal == 2
        assert completed.marking == inline.final_state.marking
        assert (
            type(
                policy.decide_for_marking(plan=plan, marking=completed.marking)
            )
            is records.WorkflowPureSettledDecision
        )
        assert (
            plan.classify_settled_marking(marking=completed.marking)
            is inline.kind
        )
        assert sum(len(runtime.observed_requests) for runtime in runtimes) == 2
