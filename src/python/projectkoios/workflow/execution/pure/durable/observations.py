"""Closed action results, distinct from stored events and repository receipts.

Decoding an observation checks its local shape. It does not authenticate a
stream or authorize continuation. Only replay of the complete loaded prefix
can check omitted routes, compiler decisions and actual marking contents.
"""

from __future__ import annotations

import dataclasses
import itertools
from typing import ClassVar, Self, final

from projectkoios.petrinet.cpn.marking import state as marking_state
from projectkoios.serialization import enums, records, typed_values
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    events,
    failures,
    firing,
    header,
    state,
)
from projectkoios.workflow.sdk.workflow import identities

__all__ = (
    "RunErrorReason",
    "RunObservation",
    "ConflictObservation",
    "ErrorObservation",
    "InProgressObservation",
    "IndeterminateObservation",
    "SettledObservation",
)


class RunErrorReason(enums.StrWireEnum):
    """Explain why the action establishes no workflow outcome."""

    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    STORAGE = "storage"
    ADMISSION = "admission"
    DEPLOYMENT = "deployment"
    RECOVERY = "recovery"


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class _Progress(records.BaseTypedRecord):
    """Represent compact progress without making RunState a wire record.

    Parameters
    ----------
    start, head
        Exact admission and last envelope, possibly the same event.
    state
        Predecessor reconstructed by replay. Only committed pairs enter it.
    """

    start: events.RunEvent
    head: events.RunEvent
    state: state.RunState
    outcome: ClassVar[str]

    def __post_init__(self) -> None:
        """Check all locally available admission, counter and head links.

        Raises
        ------
        TypeError, ValueError
            The represented compact history contradicts its observed head.
        """
        super().__post_init__()
        start: events.RunEvent = self.start
        head: events.RunEvent = self.head
        view: state.RunState = self.state
        if (
            type(start) is not events.RunEvent
            or type(head) is not events.RunEvent
        ):
            raise TypeError("progress requires exact envelopes")
        admission: events.EventPayload = start.payload
        if type(admission) is not header.RunHeader:
            raise ValueError("progress requires a run start")
        if (
            start.run_id != view.run_id
            or head.run_id != view.run_id
            or head.run_header_digest != admission.digest
            or head.marking_revision != view.marking_revision
            or head.committed_task_count != view.next_task_step_ordinal
            or view.marking_revision > admission.maximum_transition_count
            or view.marking.definition_name
            != admission.initial_marking.definition_name
            or (
                not view.marking_revision
                and view.marking != admission.initial_marking
            )
        ):
            raise ValueError("progress differs from admission or head")
        previous: events.RunEvent = start
        if view.task_steps:
            first: events.RunEvent = view.task_steps[0].request_event
            if first.run_header_digest != admission.digest or (
                first.marking_revision == 0
            ) != (first.predecessor_event_digest == start.digest):
                raise ValueError("first Task differs from admission")
            previous = view.task_steps[-1].commit_event
        if head.event_ordinal == previous.event_ordinal:
            if head != previous:
                raise ValueError("head differs from retained event")
        elif (head.event_ordinal == previous.event_ordinal + 1) != (
            head.predecessor_event_digest == previous.digest
        ):
            raise ValueError("head link disagrees with retained progress")
        payload: events.EventPayload = head.payload
        exhausted: bool = (
            view.marking_revision == admission.maximum_transition_count
        )
        if (type(self) is SettledObservation) != (
            type(payload) is events.RunSettled
        ):
            raise ValueError("action outcome differs from head")
        if type(payload) is events.RunSettled:
            details: failures.ExecutionFailureDetails | None = (
                payload.failure_details
            )
            if payload.final_marking_identifier != view.marking.identifier:
                raise ValueError("settlement changes the marking")
            if details is not None and (
                (details.phase is failures.FailurePhase.LIMIT and not exhausted)
                or (exhausted and details.requires_transition_budget)
            ):
                raise ValueError("failure contradicts the transition budget")
        elif type(payload) is firing.TaskRequested and exhausted:
            raise ValueError("pending request exceeds the transition budget")
        elif type(payload) is events.RoutingCommitted:
            if (
                payload.successor_marking_identifier != view.marking.identifier
                or head.marking_revision <= previous.marking_revision
            ):
                raise ValueError("route differs from current marking")
        elif type(payload) is events.TaskCommitted and head != previous:
            raise ValueError("head is not the retained Task commit")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Represent ordered pairs using only existing event and CPN records."""
        return {
            "outcome": self.outcome,
            "start": self.start,
            "head": self.head,
            "marking": marking_state.CpnMarkingState(
                marking=self.state.marking
            ),
            "task_events": tuple(
                event
                for step in self.state.task_steps
                for event in (step.request_event, step.commit_event)
            ),
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct compact pairs without loading or scheduling a run.

        Parameters
        ----------
        values
            Exact action mapping. Head counters are the sole represented counts.

        Returns
        -------
        Self
            A locally consistent observation, not a replay certificate.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "outcome",
                    "start",
                    "head",
                    "marking",
                    "task_events",
                },
            )
        )
        if fields.read_string(name="outcome") != cls.outcome:
            raise ValueError("wrong action outcome")
        head: events.RunEvent = fields.read_record(
            value=values["head"], owner=events.RunEvent
        )
        items: tuple[typed_values.SerializableValue, ...] = fields.read_tuple(
            name="task_events", maximum=2 * head.committed_task_count
        )
        if len(items) != 2 * head.committed_task_count:
            raise ValueError("expected exactly one pair per committed Task")
        return cls(
            start=fields.read_record(
                value=values["start"], owner=events.RunEvent
            ),
            head=head,
            state=state.RunState(
                run_id=head.run_id,
                marking_revision=head.marking_revision,
                marking=fields.read_record(
                    value=values["marking"], owner=marking_state.CpnMarkingState
                ).marking,
                task_steps=tuple(
                    state.CommittedTaskStep(
                        request_event=fields.read_record(
                            value=request, owner=events.RunEvent
                        ),
                        commit_event=fields.read_record(
                            value=commit, owner=events.RunEvent
                        ),
                    )
                    for request, commit in itertools.batched(
                        iterable=items, n=2, strict=True
                    )
                ),
            ),
        )


@final
class InProgressObservation(_Progress):
    """Observe a prefix with no settlement, even at a terminal marking."""

    __slots__ = ()
    outcome = "in_progress"

    @property
    def pending_request(self) -> events.RunEvent | None:
        """Return the unanswered head envelope, if any, including its digest."""
        return (
            self.head
            if type(self.head.payload) is firing.TaskRequested
            else None
        )


@final
class SettledObservation(_Progress):
    """Observe only a retained settlement, including a verified failure."""

    __slots__ = ()
    outcome = "settled"

    @property
    def settlement(self) -> events.RunSettled:
        """Return the exact terminal kind, code, marking ID and evidence."""
        assert type(self.head.payload) is events.RunSettled
        return self.head.payload


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class _Unresolved(records.BaseTypedRecord):
    """Name the affected run without exposing any progress.

    Parameters
    ----------
    run_id
        Caller-supplied run key; no assertion of presence or absence.
    """

    run_id: identities.WorkflowRunIdentity
    outcome: ClassVar[str]

    def __post_init__(self) -> None:
        """Require the nominal caller key."""
        super().__post_init__()
        if type(self.run_id) is not identities.WorkflowRunIdentity:
            raise TypeError("expected an exact run identifier")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Emit the action tag and caller key, never a workflow result."""
        return {"outcome": self.outcome, "run_identity": self.run_id.value}

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct a conflict or indeterminate action.

        Parameters
        ----------
        values
            Only a run identifier and action tag are permitted.

        Returns
        -------
        Self
            An observation without progress.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values, expected={"outcome", "run_identity"}
            )
        )
        if fields.read_string(name="outcome") != cls.outcome:
            raise ValueError("wrong action outcome")
        return cls(
            run_id=identities.WorkflowRunIdentity(
                value=fields.read_string(name="run_identity")
            )
        )


@final
class ConflictObservation(_Unresolved):
    """The run key was used with a different admission."""

    __slots__ = ()
    outcome = "conflict"


@final
class IndeterminateObservation(_Unresolved):
    """The action could not establish a definite observation."""

    __slots__ = ()
    outcome = "indeterminate"


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ErrorObservation(_Unresolved):
    """Report an action error without inventing a failed workflow.

    Parameters
    ----------
    run_id, reason
        Requested run and closed error category. No exception text.
    """

    reason: RunErrorReason
    outcome = "error"

    def _mapping(self) -> _field_reader.RecordMapping:
        """Include the bounded reason instead of a state or failure code."""
        return {
            "outcome": self.outcome,
            "run_identity": self.run_id.value,
            "reason": self.reason.to_wire(),
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Decode a bounded action error.

        Parameters
        ----------
        values
            Run key, error tag and reason, without progress.

        Returns
        -------
        Self
            The exact error variant.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values, expected={"outcome", "run_identity", "reason"}
            )
        )
        if fields.read_string(name="outcome") != cls.outcome:
            raise ValueError("wrong action outcome")
        return cls(
            run_id=identities.WorkflowRunIdentity(
                value=fields.read_string(name="run_identity")
            ),
            reason=RunErrorReason.from_wire(
                wire=fields.read_string(name="reason")
            ),
        )


type RunObservation = (
    SettledObservation
    | InProgressObservation
    | ConflictObservation
    | IndeterminateObservation
    | ErrorObservation
)
