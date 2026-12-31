"""Immutable predecessor views for durable pure Task decisions.

These in-process views retain existing compact events, not another wire format.
They check local consistency, not repository membership or semantic replay.
"""

from __future__ import annotations

import dataclasses
from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure.durable import events, firing, header
from projectkoios.workflow.sdk.workflow import identities

__all__ = ("CommittedTaskStep", "RunState")


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class CommittedTaskStep:
    """Keep a compact request and its successful commit with both digests.

    Parameters
    ----------
    request_event, commit_event
        Consecutive events from one verified run. Retaining their envelopes
        avoids a second set of independently supplied digest fields.
    """

    request_event: events.RunEvent
    commit_event: events.RunEvent

    def __post_init__(self) -> None:
        """Check the event pair without reconstructing any inline payloads.

        Raises
        ------
        TypeError, ValueError
            Incorrect events, adjacency, run, position or SDK correlation.
        """
        request: events.RunEvent = self.request_event
        commit: events.RunEvent = self.commit_event
        if (
            type(request) is not events.RunEvent
            or type(commit) is not events.RunEvent
        ):
            raise TypeError("a committed Task requires exact run events")
        if (
            type(request.payload) is not firing.TaskRequested
            or type(commit.payload) is not events.TaskCommitted
        ):
            raise ValueError("expected a Task request and a Task commit")
        if (
            commit.run_id != request.run_id
            or commit.run_header_digest != request.run_header_digest
            or commit.predecessor_event_digest != request.digest
            or commit.event_ordinal != request.event_ordinal + 1
            or commit.marking_revision != request.marking_revision + 1
            or commit.committed_task_count != request.committed_task_count + 1
        ):
            raise ValueError("Task commit does not advance this request")
        commit.payload.firing_result.validate_request_correlation(
            request=request.payload
        )


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunState:
    """Supply the same immutable predecessor before and after a request.

    Parameters
    ----------
    run_id
        Caller-issued identifier of the run being reconstructed.
    marking, marking_revision
        Current CPN marking and number of successful firings, including routes.
    task_steps
        Ordered compact request/commit pairs. Pending requests and settlement
        never enter this view. The caller verifies routing gaps and the
        admitted transition budget against the complete prefix.
    """

    run_id: identities.WorkflowRunIdentity
    marking: markings.CpnMarking
    marking_revision: int
    task_steps: tuple[CommittedTaskStep, ...]

    def __post_init__(self) -> None:
        """Check progress that can be established without a plan or routes.

        Raises
        ------
        TypeError, ValueError
            Invalid nominal fields, inconsistent history or impossible counters.
        """
        if type(self.run_id) is not identities.WorkflowRunIdentity:
            raise TypeError("expected an exact run identifier")
        if type(self.marking) is not markings.CpnMarking:
            raise TypeError("expected an exact CPN marking")
        if type(self.marking_revision) is not int:
            raise TypeError("marking revision must be an integer")
        if type(self.task_steps) is not tuple:
            raise TypeError("task_steps must be a tuple")
        if (
            not len(self.task_steps)
            <= self.marking_revision
            <= header.MAX_TRANSITIONS
        ):
            raise ValueError("invalid marking revision for committed Tasks")
        previous: events.RunEvent | None = None
        for ordinal, step in enumerate(self.task_steps):
            if type(step) is not CommittedTaskStep:
                raise TypeError("task_steps must contain only committed Tasks")
            request: events.RunEvent = step.request_event
            commit: events.RunEvent = step.commit_event
            if (
                request.run_id != self.run_id
                or request.committed_task_count != ordinal
            ):
                raise ValueError("Task belongs to another run or ordinal")
            if previous is not None:
                if (
                    request.run_header_digest != previous.run_header_digest
                    or request.marking_revision < previous.marking_revision
                ):
                    raise ValueError(
                        "Task history changed admission or regressed"
                    )
                # A route advances the marking and replaces the predecessor.
                adjacent: bool = (
                    request.marking_revision == previous.marking_revision
                )
                linked: bool = (
                    request.predecessor_event_digest == previous.digest
                )
                if linked != adjacent:
                    raise ValueError("Task link disagrees with routing gap")
            previous = commit
        if previous is not None:
            assert type(previous.payload) is events.TaskCommitted
            if previous.marking_revision > self.marking_revision:
                raise ValueError("Task commit is ahead of the current marking")
            if (
                previous.marking_revision == self.marking_revision
                and previous.payload.successor_marking_identifier
                != self.marking.identifier
            ):
                raise ValueError(
                    "current marking differs from the last Task commit"
                )

    @property
    def next_task_step_ordinal(self) -> int:
        """Return the next zero-based ordinal without a second counter.

        Returns
        -------
        int
            Number of committed Tasks, excluding every routing transition.
        """
        return len(self.task_steps)
