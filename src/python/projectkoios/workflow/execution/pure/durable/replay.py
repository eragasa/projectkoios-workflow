"""Replay one complete durable pure run prefix without owner or write access.

The repository establishes envelope continuity. This fold checks the retained
claims against the compiler plan, actual markings and canonical CPN firings.
External failures are correlated assertions, not independently reproduced.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.compilation import (
    execution_plan_bindings as plan_bindings,
)
from projectkoios.workflow.execution.pure import correlation, records, scheduler
from projectkoios.workflow.execution.pure import firing as transitions
from projectkoios.workflow.execution.pure.durable import (
    descriptor,
    errors,
    events,
    failures,
    firing,
    header,
    observations,
    references,
    state,
)
from projectkoios.workflow.execution.pure.durable import repository as storage
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk.workflow import identities

__all__ = ("RunReplay", "RunHistorySnapshot")


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunHistorySnapshot:
    """Capture one checked read for replay and exact prefix comparison.

    Parameters
    ----------
    repository, run_id
        Source and requested stream. The result is never caller-supplied.
        This in-process observation is not a lease or a continuation token.
    """

    repository: storage.RunRepository
    run_id: identities.WorkflowRunIdentity
    result: storage.RunLoadResult = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        """Read once through the nominal repository's checked load method."""
        if storage.RunRepository not in type(self.repository).__mro__:
            raise TypeError("expected a RunRepository")
        # Keep the checked template even if an adapter instance shadows load.
        result: storage.RunLoadResult = storage.RunRepository.load(
            self=self.repository, run_id=self.run_id
        )
        object.__setattr__(self, "result", result)


@final
class RunReplay:
    """Reconstruct a compact observation from one checked repository load.

    Parameters
    ----------
    repository
        Nominal run repository. Replay uses only its checked load operation.
    """

    __slots__ = ("_repository",)

    def __init__(self, *, repository: storage.RunRepository) -> None:
        """Require a nominal repository rather than a load-shaped object.

        Parameters
        ----------
        repository
            The source of complete structural prefixes.
        """
        # A virtual ABC registration or a reported __class__ does not inherit
        # the checked load operation that establishes structural continuity.
        if storage.RunRepository not in type(repository).__mro__:
            raise TypeError("expected a RunRepository")
        self._repository: storage.RunRepository = repository

    def replay(
        self,
        *,
        plan: records.WorkflowPurePlan,
        run_id: identities.WorkflowRunIdentity,
        snapshot: RunHistorySnapshot | None = None,
    ) -> observations.RunObservation:
        """Verify from admission through the observed head, without retry.

        Parameters
        ----------
        plan, run_id
            Caller-supplied immutable compiler admission and stream key.
            The initial marking and transition limit come from the stream.
        snapshot
            A checked read of this repository and run for the current action.
            Verify that exact observation without a second read. When omitted,
            load once. Neither case authorizes work at a later head.

        Returns
        -------
        RunObservation
            Only a completely verified prefix carries progress. An unanswered
            request and a final marking without settlement are both in progress.

        Raises
        ------
        TypeError
            A caller argument has the wrong nominal type.
        ValueError
            The supplied snapshot belongs to another repository or run.
        """
        if type(plan) is not records.WorkflowPurePlan:
            raise TypeError("expected an exact pure plan")
        if type(run_id) is not identities.WorkflowRunIdentity:
            raise TypeError("expected an exact run identifier")
        if snapshot is None:
            try:
                snapshot = RunHistorySnapshot(
                    repository=self._repository, run_id=run_id
                )
            except TypeError, ValueError:
                return observations.ErrorObservation(
                    run_id=run_id, reason=observations.RunErrorReason.CORRUPT
                )
        elif type(snapshot) is not RunHistorySnapshot:
            raise TypeError("expected an exact run snapshot")
        elif (
            snapshot.repository is not self._repository
            or snapshot.run_id != run_id
        ):
            raise ValueError("snapshot belongs to another repository or run")
        loaded: storage.RunLoadResult = snapshot.result
        if loaded.outcome is storage.LoadOutcome.INDETERMINATE:
            return observations.IndeterminateObservation(run_id=run_id)
        if loaded.outcome is not storage.LoadOutcome.LOADED:
            reason: observations.RunErrorReason = {
                storage.LoadOutcome.ABSENT: observations.RunErrorReason.ABSENT,
                storage.LoadOutcome.INCOMPATIBLE: (
                    observations.RunErrorReason.INCOMPATIBLE
                ),
                storage.LoadOutcome.CORRUPT: (
                    observations.RunErrorReason.CORRUPT
                ),
                storage.LoadOutcome.ERROR: observations.RunErrorReason.STORAGE,
            }[loaded.outcome]
            return observations.ErrorObservation(run_id=run_id, reason=reason)

        remaining: Iterator[events.RunEvent] = iter(loaded.events)
        start: events.RunEvent = next(remaining)
        admission: events.EventPayload = start.payload
        assert type(admission) is header.RunHeader
        if (
            admission.closure_id != plan.execution_plan_closure.identity
            or admission.terminal_place_names != plan.terminal_place_names
        ):
            return observations.ConflictObservation(run_id=run_id)
        marking: markings.CpnMarking = admission.initial_marking
        limit: int = admission.maximum_transition_count
        revision: int = 0
        steps: list[state.CommittedTaskStep] = []
        policy: scheduler.SequentialCpnScheduler = (
            scheduler.SequentialCpnScheduler()
        )
        try:
            expected: header.RunHeader = header.RunHeader.from_plan(
                plan=plan,
                run_id=run_id,
                initial_marking=marking,
                maximum_transition_count=limit,
            )
            if (
                admission != expected
                or start.run_header_digest != expected.digest
            ):
                raise ValueError("inconsistent compiler admission")
            for event in remaining:
                decision: records.WorkflowPureSchedulingDecision = (
                    policy.decide_for_marking(plan=plan, marking=marking)
                )
                payload: events.EventPayload = event.payload
                if type(decision) is records.WorkflowPureSchedulingFailed:
                    self._verify_scheduler_failure(
                        payload=payload, decision=decision
                    )
                elif type(decision) is records.WorkflowPureSettledDecision:
                    if (
                        type(payload) is not events.RunSettled
                        or payload.result_kind
                        is not plan.classify_settled_marking(marking=marking)
                    ):
                        raise ValueError("false terminal classification")
                elif revision == limit:
                    if (
                        type(payload) is not events.RunSettled
                        or payload.result_kind
                        is not records.WorkflowPureResultKind.STEP_LIMIT_REACHED
                    ):
                        raise ValueError("expected transition limit settlement")
                elif type(decision) is records.WorkflowPureRoutingDecision:
                    successor: markings.CpnMarking | None = self._verify_route(
                        plan=plan,
                        marking=marking,
                        decision=decision,
                        payload=payload,
                    )
                    if successor is not None:
                        marking = successor
                        revision += 1
                elif type(decision) is records.WorkflowPureTaskDecision:
                    self._verify_task_start(
                        plan=plan,
                        marking=marking,
                        revision=revision,
                        ordinal=len(steps),
                        decision=decision,
                        event=event,
                    )
                    if type(payload) is firing.TaskRequested:
                        # Consume the answer under this decision. The request
                        # neither advances the marking nor spends budget.
                        answer: events.RunEvent | None = next(remaining, None)
                        if answer is None:
                            break
                        successor = self._verify_task_answer(
                            plan=plan,
                            marking=marking,
                            decision=decision,
                            request=payload,
                            payload=answer.payload,
                        )
                        if successor is not None:
                            steps.append(
                                state.CommittedTaskStep(
                                    request_event=event,
                                    commit_event=answer,
                                )
                            )
                            marking = successor
                            revision += 1
                else:
                    raise ValueError("unsupported scheduling decision")
            # Freeze the ordered pairs once, not after every transition. The
            # repository guarantees that a settlement can only be the head.
            head: events.RunEvent = loaded.events[-1]
            view: state.RunState = state.RunState(
                run_id=run_id,
                marking=marking,
                marking_revision=revision,
                task_steps=tuple(steps),
            )
            if type(head.payload) is events.RunSettled:
                return observations.SettledObservation(
                    start=start, head=head, state=view
                )
            return observations.InProgressObservation(
                start=start, head=head, state=view
            )
        except errors.IncompatibleProfile:
            return observations.ErrorObservation(
                run_id=run_id,
                reason=observations.RunErrorReason.INCOMPATIBLE,
            )
        except TypeError, ValueError:
            # A contradictory suffix invalidates the entire observation.
            return observations.ErrorObservation(
                run_id=run_id,
                reason=observations.RunErrorReason.CORRUPT,
            )

    def _verify_scheduler_failure(
        self,
        *,
        payload: events.EventPayload,
        decision: records.WorkflowPureSchedulingFailed,
    ) -> None:
        """Compare the failure before considering the transition limit.

        Parameters
        ----------
        payload, decision
            Actual claim and reproduced scheduler evidence. Only selection
            failures have a selection result.
        """
        if decision.selection_result is None:
            expected: failures.ExecutionFailureDetails = (
                failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.ENABLEMENT,
                    code=decision.code,
                    enablement_digest=decision.enablement_result.identity,
                )
            )
        else:
            expected = failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.SELECTION,
                code=decision.code,
                selection_digest=decision.selection_result.identity,
            )
        if (
            type(payload) is not events.RunSettled
            or payload.failure_details != expected
        ):
            raise ValueError("scheduler failure differs from settlement")

    def _verify_route(
        self,
        *,
        plan: records.WorkflowPurePlan,
        marking: markings.CpnMarking,
        decision: records.WorkflowPureRoutingDecision,
        payload: events.EventPayload,
    ) -> markings.CpnMarking | None:
        """Refire one route and compare all available CPN evidence.

        Parameters
        ----------
        plan, marking, decision
            Compiler root and selection on the reconstructed predecessor.
        payload
            Claimed route commit or routing failure.

        Returns
        -------
        CpnMarking or None
            The actual successor, or no advance on a verified failure.
        """
        if type(payload) is events.RoutingCommitted:
            if (
                payload.selected_binding
                != bindings.BindingState.from_binding(
                    binding=decision.selected_binding
                )
                or payload.selection_digest
                != decision.selection_result.identity
            ):
                raise ValueError("route differs from selection")
        elif type(payload) is not events.RunSettled:
            raise ValueError("expected route evidence")
        result: record.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=plan,
                marking=marking,
                decision=decision,
            )
        )
        return self._verify_firing(
            payload=payload, result=result, phase=failures.FailurePhase.ROUTING
        )

    def _verify_task_start(
        self,
        *,
        plan: records.WorkflowPurePlan,
        marking: markings.CpnMarking,
        revision: int,
        ordinal: int,
        decision: records.WorkflowPureTaskDecision,
        event: events.RunEvent,
    ) -> None:
        """Verify a request even when the stream stops immediately after it.

        Parameters
        ----------
        plan, marking, revision, ordinal
            Independently reconstructed predecessor and progress counters.
        decision, event
            Selected Task and its request or pre-request input failure.
        """
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        context: sdk.WorkflowOccurrenceContext = correlator.occurrence_context(
            plan=plan,
            run_id=event.run_id,
            marking=marking,
            marking_revision=revision,
            next_task_step_ordinal=ordinal,
            decision=decision,
        )
        implementation: plan_bindings.WorkflowTaskImplementationBinding = (
            decision.implementation_binding
        )
        payload: events.EventPayload = event.payload
        if type(payload) is events.RunSettled:
            if payload.failure_details != failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.INPUT,
                code="input_materialization_error",
                implementation_binding_id=implementation.identity,
                occurrence_id=context.occurrence_identity,
                attempt_id=context.attempt_identity,
            ):
                raise ValueError("unexpected pre-request settlement")
            return
        if type(payload) is not firing.TaskRequested:
            raise ValueError("expected a Task request")
        binding: sdk.WorkflowTransitionFirerBinding = (
            correlator.transition_binding(plan=plan, decision=decision)
        )
        # TaskRequested recomputes the SDK commitment from compact metadata.
        expected: firing.TaskRequested = firing.TaskRequested(
            task_step_ordinal=ordinal,
            implementation_binding_id=implementation.identity,
            context=context,
            binding_digest=binding.identity,
            firer_id=binding.firer_identity,
            inputs=payload.inputs,
            request_digest=payload.request_digest,
        )
        if payload != expected:
            raise ValueError("request differs from compiler selection")
        descriptor.FiringContractValidator(
            descriptor=implementation.firer_descriptor,
        ).validate_request(request=payload)

    def _verify_task_answer(
        self,
        *,
        plan: records.WorkflowPurePlan,
        marking: markings.CpnMarking,
        decision: records.WorkflowPureTaskDecision,
        request: firing.TaskRequested,
        payload: events.EventPayload,
    ) -> markings.CpnMarking | None:
        """Check the sole structurally linked answer to a verified request.

        Parameters
        ----------
        plan, marking, decision
            Unchanged compiler selection and predecessor.
        request, payload
            Request and immediately following commit or linked failure.
            RunLoadResult has already checked the event link, implementation,
            occurrence and attempt, including for failures without a result.

        Returns
        -------
        CpnMarking or None
            Only a successful refiring can advance the Task ordinal.
        """
        check: descriptor.FiringContractValidator = (
            descriptor.FiringContractValidator(
                descriptor=decision.implementation_binding.firer_descriptor,
            )
        )
        admitted: references.AdmittedTaskOutputs
        if type(payload) is events.TaskCommitted:
            check.validate_result(request=request, result=payload.firing_result)
            admitted = payload.admitted_outputs
        elif type(payload) is events.RunSettled:
            details: failures.ExecutionFailureDetails | None = (
                payload.failure_details
            )
            if details is None or details.request_event_digest is None:
                raise ValueError("expected a linked failure")
            if details.phase is failures.FailurePhase.INVOCATION:
                if details.code != "owner_invocation_error":
                    raise ValueError("unsupported durable invocation failure")
                return None
            if details.firing_result is None:
                raise ValueError("missing nominal response")
            check.validate_result(request=request, result=details.firing_result)
            if details.phase in (
                failures.FailurePhase.OWNER,
                failures.FailurePhase.OUTPUT,
            ):
                # The record enforces phase-specific codes and result outcomes.
                # There is no retained binding to refire for these assertions.
                return None
            if (
                details.phase is not failures.FailurePhase.TASK_FIRING
                or details.admitted_outputs is None
            ):
                raise ValueError("expected an admitted Task firing")
            admitted = details.admitted_outputs
        else:
            raise ValueError("unexpected Task answer")
        # Both TaskCommitted and TASK_FIRING already check ordered references
        # against the correlated success before admitting the binding.
        external: markings.CpnBinding = (
            admitted.external_output_binding.to_binding()
        )
        if (
            external.transition_name
            != decision.selected_binding.transition_name
        ):
            raise ValueError("admission belongs to another transition")
        result: record.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=plan,
                marking=marking,
                decision=decision,
                external_output_binding=external,
            )
        )
        return self._verify_firing(
            payload=payload,
            result=result,
            phase=failures.FailurePhase.TASK_FIRING,
        )

    def _verify_firing(
        self,
        *,
        payload: events.RoutingCommitted
        | events.TaskCommitted
        | events.RunSettled,
        result: record.CpnFiringResult,
        phase: failures.FailurePhase,
    ) -> markings.CpnMarking | None:
        """Compare an actual CPN result with the claimed success or failure.

        Parameters
        ----------
        payload, result, phase
            Retained evidence, canonical refiring, and selected route kind.

        Returns
        -------
        CpnMarking or None
            Reconstructed successor on success; no advancement on failure.
        """
        if isinstance(payload, events.RunSettled):
            details: failures.ExecutionFailureDetails | None = (
                payload.failure_details
            )
            prefix: str = (
                "routing_firing"
                if phase is failures.FailurePhase.ROUTING
                else "task_firing"
            )
            if (
                result.failure is None
                or details is None
                or details.phase is not phase
                or details.code != f"{prefix}:{result.failure.code.value}"
                or details.firing_digest != result.identity
            ):
                raise ValueError("false firing failure")
            return None
        successor: markings.CpnMarking | None = result.successor_marking
        if (
            successor is None
            or payload.firing_digest != result.identity
            or payload.successor_marking_identifier != successor.identifier
        ):
            raise ValueError("commit differs from canonical firing")
        return successor
