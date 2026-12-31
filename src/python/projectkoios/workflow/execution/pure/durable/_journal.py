"""One action's confirmed prefix and compare-and-append decisions.

No runtime or retry policy lives here. A non-fresh acknowledgement ends the
current action even if a single readback finds the exact pending request.
"""

from __future__ import annotations

from typing import final

from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    failures,
    firing,
    header,
    observations,
    replay,
    repository,
    state,
)
from projectkoios.workflow.sdk.workflow import identities

__all__ = ()


@final
class RunJournal:
    """Track only confirmed events during one start or resume call.

    Parameters
    ----------
    snapshot, plan
        An absent stream or the exact snapshot already verified against this
        plan. The private list permits linear accumulation of predecessor events
        for one possible readback; it is never a scheduling index.
    """

    __slots__ = ("_plan", "_prefix", "_repository", "_run_id")

    def __init__(
        self, *, snapshot: replay.RunSnapshot, plan: records.WorkflowPurePlan
    ) -> None:
        """Keep the verified prefix local to this call.

        Parameters
        ----------
        snapshot, plan
            Checked source read and compiler plan for readback.
        """
        if snapshot.result.outcome not in (
            repository.LoadOutcome.ABSENT,
            repository.LoadOutcome.LOADED,
        ):
            raise ValueError("cannot propose against an unavailable prefix")
        self._plan: records.WorkflowPurePlan = plan
        self._repository: repository.RunRepository = snapshot.repository
        self._run_id: identities.WorkflowRunIdentity = snapshot.run_id
        self._prefix: list[events.RunEvent] = list(snapshot.result.events)

    @property
    def head(self) -> events.RunEvent:
        """Return the confirmed head after admission."""
        return self._prefix[-1]

    def propose(
        self, *, payload: events.EventPayload
    ) -> observations.RunObservation | None:
        """Submit one event and advance only on an exact fresh receipt.

        Parameters
        ----------
        payload
            Checked variant. The journal supplies the stream coordinates.

        Returns
        -------
        RunObservation or None
            None exclusively on APPENDED. Every returned action result stops
            the caller, including a verified in-progress readback.
        """
        proposal: events.RunEvent = self._event(payload=payload)
        try:
            # An instance attribute must not bypass acknowledgement checks.
            receipt: repository.RunAppendResult
            receipt = repository.RunRepository.append(
                self=self._repository,
                event=proposal,
                expected_predecessor_digest=proposal.predecessor_event_digest,
            )
        except TypeError, ValueError:
            # The checked repository rejects malformed/substituted receipts.
            return observations.WorkflowDurablePureError(
                run_id=self._run_id, reason=observations.RunErrorReason.STORAGE
            )
        if receipt.outcome is repository.AppendOutcome.APPENDED:
            self._prefix.append(proposal)
            return None
        if receipt.outcome is repository.AppendOutcome.ERROR:
            return observations.WorkflowDurablePureError(
                run_id=self._run_id, reason=observations.RunErrorReason.STORAGE
            )
        return self._readback(proposal=proposal, outcome=receipt.outcome)

    def settle(
        self,
        *,
        view: state.RunState,
        kind: records.WorkflowPureResultKind,
        details: failures.ExecutionFailureDetails | None = None,
    ) -> observations.RunObservation:
        """Propose an unchanged-marking settlement and require confirmation.

        Parameters
        ----------
        view, kind, details
            Committed predecessor, classification and applicable evidence.

        Returns
        -------
        RunObservation
            Confirmed settlement or the terminal append/readback decision.
        """
        stop: observations.RunObservation | None = self.propose(
            payload=events.RunSettled(
                result_kind=kind,
                final_marking_identifier=view.marking.identifier,
                failure_code=None if details is None else details.code,
                failure_details=details,
            )
        )
        if stop is not None:
            return stop
        return observations.WorkflowDurablePureSettled(
            start=self._prefix[0], head=self.head, state=view
        )

    def _event(self, *, payload: events.EventPayload) -> events.RunEvent:
        """Derive the next coordinates from confirmed history only.

        Parameters
        ----------
        payload
            A single proposed variant, not a caller-supplied envelope.

        Returns
        -------
        RunEvent
            Canonical proposal with exactly the applicable counter increments.
        """
        if isinstance(payload, header.RunHeader):
            if self._prefix:
                raise ValueError("cannot admit an existing run")
            return events.RunEvent(
                run_id=self._run_id,
                run_header_digest=payload.digest,
                event_ordinal=0,
                predecessor_event_digest=None,
                marking_revision=0,
                committed_task_count=0,
                kind=events.EventKind.RUN_STARTED,
                payload=payload,
            )
        prior: events.RunEvent = self.head
        kind: events.EventKind
        if isinstance(payload, events.RoutingCommitted):
            kind = events.EventKind.ROUTING_COMMITTED
        elif isinstance(payload, firing.TaskRequested):
            kind = events.EventKind.TASK_REQUESTED
        elif isinstance(payload, events.TaskCommitted):
            kind = events.EventKind.TASK_COMMITTED
        else:
            kind = events.EventKind.RUN_SETTLED
        task: bool = kind is events.EventKind.TASK_COMMITTED
        advance: bool = task or kind is events.EventKind.ROUTING_COMMITTED
        return events.RunEvent(
            run_id=self._run_id,
            run_header_digest=prior.run_header_digest,
            event_ordinal=len(self._prefix),
            predecessor_event_digest=prior.digest,
            marking_revision=prior.marking_revision + int(advance),
            committed_task_count=prior.committed_task_count + int(task),
            kind=kind,
            payload=payload,
        )

    def _readback(
        self, *, proposal: events.RunEvent, outcome: repository.AppendOutcome
    ) -> observations.RunObservation:
        """Verify one readback, never continue work under a historical receipt.

        Parameters
        ----------
        proposal, outcome
            Exact submitted event and non-fresh repository outcome.

        Returns
        -------
        RunObservation
            Actual head only on proven retention. Missing confirmed history or
            a contradicted idempotency receipt is corruption, not contention.
        """
        corrupt: observations.WorkflowDurablePureError = (
            observations.WorkflowDurablePureError(
                run_id=self._run_id, reason=observations.RunErrorReason.CORRUPT
            )
        )
        conflict: observations.WorkflowDurablePureConflict = (
            observations.WorkflowDurablePureConflict(run_id=self._run_id)
        )
        uncertain: observations.WorkflowDurablePureIndeterminate = (
            observations.WorkflowDurablePureIndeterminate(run_id=self._run_id)
        )
        try:
            snapshot: replay.RunSnapshot = replay.RunSnapshot(
                repository=self._repository, run_id=self._run_id
            )
        except TypeError, ValueError:
            return corrupt
        loaded: repository.RunLoadResult = snapshot.result
        historical: bool = outcome is repository.AppendOutcome.IDEMPOTENT
        if loaded.outcome is repository.LoadOutcome.ABSENT:
            if self._prefix or historical:
                return corrupt
            return (
                conflict
                if outcome is repository.AppendOutcome.CONFLICT
                else uncertain
            )
        if loaded.outcome is repository.LoadOutcome.LOADED:
            if len(loaded.events) < len(self._prefix) or any(
                loaded.events[i] != event
                for i, event in enumerate(iterable=self._prefix)
            ):
                return corrupt
            if not self._prefix and loaded.events[0] != proposal:
                return corrupt if historical else conflict
        observed: observations.RunObservation = replay.RunReplay(
            repository=self._repository
        ).replay(plan=self._plan, run_id=self._run_id, snapshot=snapshot)
        if not isinstance(
            observed,
            (
                observations.WorkflowDurablePureInProgress,
                observations.WorkflowDurablePureSettled,
            ),
        ):
            return observed
        if outcome is repository.AppendOutcome.CONFLICT:
            return conflict
        if len(loaded.events) == proposal.event_ordinal:
            return corrupt if historical else uncertain
        if loaded.events[proposal.event_ordinal] != proposal:
            return corrupt if historical else conflict
        return observed
