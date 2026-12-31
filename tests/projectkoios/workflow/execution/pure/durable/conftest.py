"""Compiler-backed, owner-free examples for durable replay and observations.

The builder supplies re-digested inputs, not a replay oracle. Tests separately
specify the expected order, decisions, commitments and rejection conditions.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Self

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.petrinet.cpn.firing.result import record as firing_result
from projectkoios.workflow.execution.pure import correlation, records, scheduler
from projectkoios.workflow.execution.pure import firing as transitions
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    failures,
    firing,
    header,
    observations,
    references,
    replay,
    repository,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from projectkoios.workflow.sdk.task import source as task_source

    from tests.projectkoios.workflow.execution.pure import _support


class SingleRead(repository.RunRepository):
    """Expose exactly one scripted load; reject writes and repeated reads."""

    def __init__(self, *, result: repository.RunLoadResult) -> None:
        """Prepare the checked observation.

        Parameters
        ----------
        result
            Complete synthetic prefix or closed non-load outcome.
        """
        self.result = result
        self.loads: list[identities.WorkflowRunIdentity] = []
        self.writes = 0

    def _load(
        self, *, run_id: identities.WorkflowRunIdentity
    ) -> repository.RunLoadResult:
        """Record one requested run key and return the scripted result.

        Parameters
        ----------
        run_id
            Exact SDK key supplied by replay.

        Returns
        -------
        RunLoadResult
            Unchanged repository observation.
        """
        self.loads.append(run_id)
        assert len(self.loads) == 1
        return self.result

    def _append(
        self,
        *,
        event: events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> repository.RunAppendResult:
        """Fail on any write attempt.

        Parameters
        ----------
        event, expected_predecessor_digest
            Prohibited proposal and compare coordinate.
        """
        self.writes += 1
        raise AssertionError((event.kind, expected_predecessor_digest))


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ReplayExample:
    """Construct one immutable history without any deployment or SDK firing.

    Parameters
    ----------
    plan, marking, prefix
        Compiler root, current marking and contiguous envelopes.
    """

    plan: records.WorkflowPurePlan
    marking: markings.CpnMarking
    prefix: tuple[events.RunEvent, ...]

    @property
    def head(self) -> events.RunEvent:
        """Return the final retained envelope."""
        return self.prefix[-1]

    def extend(
        self,
        *,
        kind: events.EventKind,
        payload: events.EventPayload,
        successor: markings.CpnMarking | None = None,
    ) -> Self:
        """Attach one payload using the fixture's explicit progress.

        Parameters
        ----------
        kind, payload
            Event to link, possibly an intentional semantic contradiction.
        successor
            Actual successor only when the example includes a commit.

        Returns
        -------
        Self
            Extended example with new predecessor and digest.
        """
        event: events.RunEvent = dataclasses.replace(
            self.head,
            kind=kind,
            payload=payload,
            event_ordinal=len(self.prefix),
            predecessor_event_digest=self.head.digest,
            marking_revision=self.head.marking_revision
            + int(successor is not None),
            committed_task_count=self.head.committed_task_count
            + int(kind is events.EventKind.TASK_COMMITTED),
        )
        return dataclasses.replace(
            self,
            prefix=(*self.prefix, event),
            marking=self.marking if successor is None else successor,
        )

    def route(self) -> Self:
        """Build one route from a real compiler selection and CPN success.

        Returns
        -------
        Self
            Example with the selected routing transition committed.
        """
        route: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=self.plan, marking=self.marking
            )
        )
        assert type(route) is records.WorkflowPureRoutingDecision
        fired: firing_result.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=self.plan, marking=self.marking, decision=route
            )
        )
        assert fired.successor_marking is not None
        return self.extend(
            kind=events.EventKind.ROUTING_COMMITTED,
            successor=fired.successor_marking,
            payload=events.RoutingCommitted(
                selected_binding=bindings.BindingState.from_binding(
                    binding=route.selected_binding
                ),
                selection_digest=route.selection_result.identity,
                firing_digest=fired.identity,
                successor_marking_identifier=fired.successor_marking.identifier,
            ),
        )

    def request(
        self, *, inputs: tuple[payloads.WorkflowInlinePayload, ...] = ()
    ) -> Self:
        """Project one SDK request, not an owner call.

        Parameters
        ----------
        inputs
            Synthetic inputs, including deliberately undeclared roles.

        Returns
        -------
        Self
            Example with a pending request.
        """
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=self.plan, marking=self.marking
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        binding: sdk.WorkflowTransitionFirerBinding = (
            correlator.transition_binding(plan=self.plan, decision=task)
        )
        request: sdk.WorkflowFiringRequest = sdk.WorkflowFiringRequest(
            context=correlator.occurrence_context(
                plan=self.plan,
                run_id=self.head.run_id,
                marking=self.marking,
                marking_revision=self.head.marking_revision,
                next_task_step_ordinal=self.head.committed_task_count,
                decision=task,
            ),
            binding_identity=binding.identity,
            firer_identity=binding.firer_identity,
            inputs=inputs,
        )
        return self.extend(
            kind=events.EventKind.TASK_REQUESTED,
            payload=firing.TaskRequested.from_request(
                request=request,
                task_step_ordinal=self.head.committed_task_count,
                implementation_binding_id=task.implementation_binding.identity,
            ),
        )

    def commit(
        self,
        *,
        outputs: tuple[payloads.WorkflowInlinePayload, ...] = (),
        retained: tuple[task_payloads.WorkflowDomainPayloadReference, ...] = (),
    ) -> Self:
        """Construct a correlated SDK success and refire the control transition.

        Parameters
        ----------
        outputs, retained
            Ordered fixture outputs and their immutable references.

        Returns
        -------
        Self
            Example with one more successful Task firing.
        """
        request: events.EventPayload = self.head.payload
        assert type(request) is firing.TaskRequested
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=self.plan, marking=self.marking
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        external: markings.CpnBinding = markings.CpnBinding(
            transition_name=task.selected_binding.transition_name, variables=()
        )
        fired: firing_result.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=self.plan,
                marking=self.marking,
                decision=task,
                external_output_binding=external,
            )
        )
        assert fired.successor_marking is not None
        result: sdk.WorkflowFiringSucceeded = sdk.WorkflowFiringSucceeded(
            request_identity=request.request_digest,
            occurrence_identity=request.context.occurrence_identity,
            attempt_identity=request.context.attempt_identity,
            firer_identity=request.firer_id,
            outputs=outputs,
            evidence=(),
        )
        return self.extend(
            kind=events.EventKind.TASK_COMMITTED,
            successor=fired.successor_marking,
            payload=events.TaskCommitted(
                request_event_digest=self.head.digest,
                firing_result=firing.FiringResultSummary.from_result(
                    result=result
                ),
                admitted_outputs=references.AdmittedTaskOutputs(
                    output_references=retained,
                    evidence_references=(),
                    external_output_binding=bindings.BindingState.from_binding(
                        binding=external
                    ),
                ),
                firing_digest=fired.identity,
                successor_marking_identifier=fired.successor_marking.identifier,
            ),
        )

    def settle(
        self,
        *,
        kind: records.WorkflowPureResultKind,
        details: failures.ExecutionFailureDetails | None = None,
    ) -> Self:
        """Attach a settlement chosen by the test, never by replay.

        Parameters
        ----------
        kind, details
            Authored classification and optional phase-specific evidence.

        Returns
        -------
        Self
            Settled example at the unchanged marking.
        """
        return self.extend(
            kind=events.EventKind.RUN_SETTLED,
            payload=events.RunSettled(
                result_kind=kind,
                final_marking_identifier=self.marking.identifier,
                failure_code=None if details is None else details.code,
                failure_details=details,
            ),
        )

    def observe(
        self, *, outcome: repository.LoadOutcome = repository.LoadOutcome.LOADED
    ) -> observations.RunObservation:
        """Require structural acceptance before testing semantic rejection.

        Parameters
        ----------
        outcome
            Scripted repository result; only LOADED receives any events.

        Returns
        -------
        RunObservation
            Result of exactly one load and no writes or retries.
        """
        probe: SingleRead = SingleRead(
            result=repository.RunLoadResult(
                outcome=outcome,
                events=self.prefix
                if outcome is repository.LoadOutcome.LOADED
                else (),
            )
        )
        result: observations.RunObservation = replay.RunReplay(
            repository=probe
        ).replay(plan=self.plan, run_id=self.head.run_id)
        assert probe.loads == [self.head.run_id]
        assert probe.writes == 0
        return result


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ReplayExamples:
    """Supply admitted compiler inputs shared across replay partitions."""

    fixture: _support.PureExecutionFixture

    def start(
        self,
        *,
        routing: bool = False,
        source: task_source.Workflow | None = None,
        token_place: str = "/request",
        copies: int = 1,
        limit: int = 4,
        payload_result: bool = False,
        codes: bool = False,
    ) -> ReplayExample:
        """Start one synthetic run with a fixed key and marking label.

        Parameters
        ----------
        routing, copies, limit
            Optional priority route, anonymous token multiplicity and budget.
        source, token_place
            Optional authored net and place suffix for scheduler edge cases.
        payload_result, codes
            Compile an exact output role or allow one nominal owner code.

        Returns
        -------
        ReplayExample
            Admission only, retaining a complete initial marking.
        """
        fixture: _support.PureExecutionFixture = self.fixture
        output: payloads.WorkflowInlinePayload = fixture.output_payload()
        workflow: task_source.Workflow | None = (
            fixture.routing_workflow() if routing else source
        )
        if payload_result:
            workflow = fixture.payload_output_workflow(output=output)
        closure, root = fixture.compile(
            workflow=workflow,
            allow_reason_codes=codes,
            output_contract=fixture.output_contract(output=output)
            if payload_result
            else None,
        )
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        initial: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix=token_place, identifier="two-requests"
        )
        marking: markings.CpnMarking = dataclasses.replace(
            initial,
            places=tuple(
                dataclasses.replace(place, tokens=place.tokens * copies)
                for place in initial.places
            ),
        )
        admission: header.RunHeader = header.RunHeader.from_plan(
            plan=plan,
            run_id=identities.WorkflowRunIdentity(value="compact-parity"),
            initial_marking=marking,
            maximum_transition_count=limit,
        )
        start: events.RunEvent = events.RunEvent(
            run_id=admission.run_id,
            run_header_digest=admission.digest,
            event_ordinal=0,
            predecessor_event_digest=None,
            marking_revision=0,
            committed_task_count=0,
            kind=events.EventKind.RUN_STARTED,
            payload=admission,
        )
        return ReplayExample(plan=plan, marking=marking, prefix=(start,))


@pytest.fixture
def replay_examples(
    *, pure_execution_fixture: _support.PureExecutionFixture
) -> ReplayExamples:
    """Share synthetic compiler support, not deployment objects.

    Parameters
    ----------
    pure_execution_fixture
        Existing authored Workflow and compiler selections.

    Returns
    -------
    ReplayExamples
        Isolated history builder, with no mutable stream or registry.
    """
    return ReplayExamples(fixture=pure_execution_fixture)
