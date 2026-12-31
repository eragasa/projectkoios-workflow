"""Nominal load and compare-and-append boundary for durable pure runs.

Results describe repository observations, never workflow execution outcomes.
A linked prefix is not proof of scheduling, CPN replay or owner behavior.
"""

from __future__ import annotations

import abc
import dataclasses
import itertools
from typing import Self, final

from projectkoios.petrinet.cpn.marking import identifier
from projectkoios.serialization import enums, records, typed_values
from projectkoios.workflow.execution.pure.durable import (
    _codec,
    _field_reader,
    digests,
    failures,
    firing,
    header,
)
from projectkoios.workflow.execution.pure.durable import (
    events as run_events,
)
from projectkoios.workflow.sdk.workflow import identities

__all__ = (
    "LoadOutcome",
    "AppendOutcome",
    "RunLoadResult",
    "RunAppendResult",
    "RunRepository",
)


class LoadOutcome(enums.StrWireEnum):
    """Distinguish absence, a complete prefix and unsuccessful reads."""

    LOADED = "loaded"
    ABSENT = "absent"
    INCOMPATIBLE = "incompatible"
    CORRUPT = "corrupt"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


class AppendOutcome(enums.StrWireEnum):
    """Distinguish exact acknowledgements from unconfirmed proposals."""

    APPENDED = "appended"
    IDEMPOTENT = "idempotent"
    CONFLICT = "conflict"
    INDETERMINATE = "indeterminate"
    ERROR = "error"

    def validate_event_presence(self, *, has_event: bool) -> None:
        """Enforce the acknowledgement partition before reading event data.

        Parameters
        ----------
        has_event
            Whether the event field is non-null, regardless of its contents.

        Raises
        ------
        ValueError
            A confirmed write lacks an event or another outcome carries one.
        """
        confirmed: bool = self in (
            AppendOutcome.APPENDED,
            AppendOutcome.IDEMPOTENT,
        )
        if confirmed != has_event:
            raise ValueError(
                "confirmed appends require an event; all others require null"
            )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunLoadResult(records.BaseTypedRecord):
    """Return the complete observed prefix or no trusted events at all.

    Parameters
    ----------
    outcome
        Repository observation, including explicit absence or uncertainty.
    events
        Oldest first, from admission through the observed head for LOADED.
        Empty for every other outcome, including a partially readable stream.
    """

    outcome: LoadOutcome
    events: tuple[run_events.RunEvent, ...]

    def __post_init__(self) -> None:
        """Check the result partition and structural continuity, not replay.

        Raises
        ------
        TypeError, ValueError
            The outcome, inventory, stream links or revision counts disagree.
        """
        # Reject oversized tuples before the base walks their members.
        if (
            type(self.events) is tuple
            and len(self.events) > run_events.MAX_EVENTS
        ):
            raise ValueError("load exceeds the absolute event bound")
        super().__post_init__()
        if (self.outcome is LoadOutcome.LOADED) != bool(self.events):
            raise ValueError("only LOADED requires a nonempty event prefix")
        if not self.events:
            return
        if any(type(event) is not run_events.RunEvent for event in self.events):
            raise TypeError("loaded prefix requires exact RunEvent records")
        start: run_events.EventPayload = self.events[0].payload
        if not isinstance(start, header.RunHeader):
            raise ValueError("loaded prefix must begin with run_started")
        if len(self.events) > start.maximum_event_count:
            raise ValueError("load exceeds the admitted event bound")
        self._validate_prefix(start=start)

    def checked_copy(self) -> RunLoadResult:
        """Recheck the returned partition, links and each bounded event.

        Returns
        -------
        RunLoadResult
            An independent observation for replay and exact readback.

        Raises
        ------
        ValueError
            The adapter returned incomplete or inconsistent evidence.
        """
        try:
            # Enforce both count bounds and continuity before copying bodies.
            checked: RunLoadResult = dataclasses.replace(self)
            if not checked.events:
                return checked
            codec: _codec.RunEventCodec = _codec.RunEventCodec()
            return RunLoadResult(
                outcome=checked.outcome,
                events=tuple(
                    codec.checked_copy(event=item) for item in checked.events
                ),
            )
        except Exception as error:
            raise ValueError("invalid run load evidence") from error

    def _validate_prefix(self, *, start: header.RunHeader) -> None:
        """Check the facts available from adjacent records without refiring.

        Parameters
        ----------
        start
            First payload, fixing the stream, initial marking and budget.

        Raises
        ------
        ValueError
            A link, revision, marking or terminal observation is impossible.
        """
        marking: identifier.CpnMarkingIdentifier = (
            start.initial_marking.identifier
        )
        previous: run_events.RunEvent
        current: run_events.RunEvent
        for previous, current in itertools.pairwise(self.events):
            if (
                current.run_id != start.run_id
                or current.run_header_digest != start.digest
                or current.event_ordinal != previous.event_ordinal + 1
                or current.predecessor_event_digest != previous.digest
            ):
                raise ValueError(
                    "load contains a broken run or predecessor link"
                )
            if previous.kind is run_events.EventKind.RUN_SETTLED:
                raise ValueError("settlement must be the final event")
            payload: run_events.EventPayload = current.payload
            task_commit: bool = isinstance(payload, run_events.TaskCommitted)
            commit: bool = task_commit or isinstance(
                payload, run_events.RoutingCommitted
            )
            if (
                current.marking_revision
                != previous.marking_revision + int(commit)
                or current.committed_task_count
                != previous.committed_task_count + int(task_commit)
            ):
                raise ValueError("event advances the wrong revision counters")
            self._validate_request_link(
                previous=previous.payload, current=payload
            )
            exhausted: bool = (
                previous.marking_revision == start.maximum_transition_count
            )
            if isinstance(payload, run_events.RunSettled):
                if payload.final_marking_identifier != marking:
                    raise ValueError("settlement changed the retained marking")
                details: failures.ExecutionFailureDetails | None = (
                    payload.failure_details
                )
                if details is not None:
                    if (
                        details.phase is failures.FailurePhase.LIMIT
                        and not exhausted
                    ):
                        raise ValueError(
                            "transition limit reported before exhaustion"
                        )
                    if exhausted and details.requires_transition_budget:
                        raise ValueError(
                            "failure implies work after the admitted limit"
                        )
            elif exhausted:
                raise ValueError("work attempted after the admitted limit")
            elif isinstance(
                payload, (run_events.RoutingCommitted, run_events.TaskCommitted)
            ):
                marking = payload.successor_marking_identifier

    def _validate_request_link(
        self,
        *,
        previous: run_events.EventPayload,
        current: run_events.EventPayload,
    ) -> None:
        """Bind a task acknowledgement or post-request failure to its request.

        Parameters
        ----------
        previous, current
            Adjacent payloads whose envelope links have already been checked.

        Raises
        ------
        ValueError
            The sole pending request was skipped, invented or substituted.
        """
        if isinstance(current, run_events.TaskCommitted):
            if not isinstance(previous, firing.TaskRequested):
                raise ValueError("task commit requires a pending request")
            current.firing_result.validate_request_correlation(request=previous)
            return
        details: failures.ExecutionFailureDetails | None = (
            current.failure_details
            if isinstance(current, run_events.RunSettled)
            else None
        )
        if details is not None and details.request_event_digest is not None:
            if (
                not isinstance(previous, firing.TaskRequested)
                or details.implementation_binding_id
                != previous.implementation_binding_id
                or details.occurrence_id != previous.context.occurrence_identity
                or details.attempt_id != previous.context.attempt_identity
            ):
                raise ValueError("failure differs from the pending request")
            if details.firing_result is not None:
                details.firing_result.validate_request_correlation(
                    request=previous
                )
        elif isinstance(previous, firing.TaskRequested):
            raise ValueError(
                "pending request requires a commit or correlated failure"
            )

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return the closed load outcome and ordered typed event tuple."""
        return {"outcome": self.outcome.to_wire(), "events": self.events}

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the prefix under absolute and admission-specific bounds.

        Parameters
        ----------
        values
            Closed typed mapping with an explicit event tuple for all outcomes.

        Returns
        -------
        Self
            A structurally checked result, not a replayed workflow.

        Raises
        ------
        TypeError, ValueError
            Invalid fields, outcome, event inventory or correlation.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values, expected={"outcome", "events"}
            )
        )
        outcome: LoadOutcome = LoadOutcome.from_wire(
            wire=fields.read_string(name="outcome")
        )
        items: tuple[typed_values.SerializableValue, ...] = fields.read_tuple(
            name="events", maximum=run_events.MAX_EVENTS
        )
        if outcome is not LoadOutcome.LOADED and items:
            raise ValueError("untrusted load cannot supply events")
        prefix: list[run_events.RunEvent] = []
        item: typed_values.SerializableValue
        for item in items:
            event: run_events.RunEvent = fields.read_record(
                value=item, owner=run_events.RunEvent
            )
            if not prefix:
                # Do not construct a tail already ruled out by admission.
                if not isinstance(event.payload, header.RunHeader):
                    raise ValueError(
                        "loaded prefix must begin with run_started"
                    )
                if len(items) > event.payload.maximum_event_count:
                    raise ValueError("load exceeds the admitted event bound")
            prefix.append(event)
        return cls(outcome=outcome, events=tuple(prefix))


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunAppendResult(records.BaseTypedRecord):
    """Acknowledge one exact event or make no claim about persistence.

    Parameters
    ----------
    outcome
        Repository append outcome, not a workflow settlement.
    event
        Required for APPENDED and IDEMPOTENT; absent even on conflict.
    """

    outcome: AppendOutcome
    event: run_events.RunEvent | None

    def __post_init__(self) -> None:
        """Enforce acknowledgement exclusivity.

        Raises
        ------
        TypeError, ValueError
            The outcome or event violates the acknowledgement contract.
        """
        super().__post_init__()
        if (
            self.event is not None
            and type(self.event) is not run_events.RunEvent
        ):
            raise TypeError("acknowledgement requires an exact RunEvent")
        self.outcome.validate_event_presence(has_event=self.event is not None)

    def checked_copy(self) -> RunAppendResult:
        """Recheck confirmation before inspecting any supplied event.

        Returns
        -------
        RunAppendResult
            A validated, detached response without an additional store call.

        Raises
        ------
        ValueError
            The response no longer satisfies the acknowledgement contract.
        """
        try:
            checked: RunAppendResult = dataclasses.replace(self)
            if checked.event is None:
                return checked
            return RunAppendResult(
                outcome=checked.outcome,
                event=_codec.RunEventCodec().checked_copy(event=checked.event),
            )
        except Exception as error:
            raise ValueError("invalid run append evidence") from error

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return the exact outcome and event or explicit null."""
        return {"outcome": self.outcome.to_wire(), "event": self.event}

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Rebuild a closed acknowledgement from typed state.

        Parameters
        ----------
        values
            Exactly the outcome label and event or explicit null.

        Returns
        -------
        Self
            Validated acknowledgement or unconfirmed outcome.

        Raises
        ------
        TypeError, ValueError
            A field, nested event or status partition is invalid.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values, expected={"outcome", "event"}
            )
        )
        outcome: AppendOutcome = AppendOutcome.from_wire(
            wire=fields.read_string(name="outcome")
        )
        event: typed_values.SerializableValue = values["event"]
        outcome.validate_event_presence(has_event=event is not None)
        return cls(
            outcome=outcome,
            event=None
            if event is None
            else fields.read_record(value=event, owner=run_events.RunEvent),
        )


class RunRepository(abc.ABC):
    """Check nominal arguments and adapter responses at the run boundary.

    Adapters implement the protected storage hooks. The two public operations
    enforce correlation even for an idempotent acknowledgement. They neither
    retry an indeterminate operation nor turn it into an execution failure.
    """

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Keep the public correlation checks in front of adapter hooks.

        Parameters
        ----------
        **kwargs
            Cooperative class construction arguments.

        Raises
        ------
        TypeError
            A subclass or mixin shadows either checked operation.
        """
        super().__init_subclass__(**kwargs)
        if (
            cls.load is not RunRepository.load
            or cls.append is not RunRepository.append
        ):
            raise TypeError("repository load and append cannot be overridden")

    @final
    def load(self, *, run_id: identities.WorkflowRunIdentity) -> RunLoadResult:
        """Load one complete observed prefix for the requested run.

        Parameters
        ----------
        run_id
            Exact caller-issued SDK run identifier.

        Returns
        -------
        RunLoadResult
            A correlated prefix or a closed outcome without events.

        Raises
        ------
        TypeError, ValueError
            An argument or adapter result violates the repository contract.
        """
        if type(run_id) is not identities.WorkflowRunIdentity:
            raise TypeError("expected an exact WorkflowRunIdentity")
        result: RunLoadResult = self._load(
            run_id=identities.WorkflowRunIdentity(value=run_id.value)
        )
        if type(result) is not RunLoadResult:
            raise TypeError("expected an exact RunLoadResult")
        checked: RunLoadResult = result.checked_copy()
        if checked.events and checked.events[0].run_id != run_id:
            raise ValueError("loaded prefix belongs to another run")
        return checked

    @final
    def append(
        self,
        *,
        event: run_events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> RunAppendResult:
        """Compare the expected head and propose one exact successor.

        Parameters
        ----------
        event
            Proposed event, which determines the target run.
        expected_predecessor_digest
            Predecessor digest, explicitly None only for initial admission.

        Returns
        -------
        RunAppendResult
            Exact acknowledgement or a closed non-success outcome.

        Raises
        ------
        TypeError, ValueError
            A malformed proposal or substituted acknowledgement. A stale
            storage head is instead an adapter-reported CONFLICT.
        """
        if type(event) is not run_events.RunEvent:
            raise TypeError("expected an exact RunEvent")
        if (
            expected_predecessor_digest is not None
            and type(expected_predecessor_digest) is not digests.EventDigest
        ):
            raise TypeError("expected an EventDigest or None")
        if event.predecessor_event_digest != expected_predecessor_digest:
            raise ValueError("proposal differs from the expected predecessor")
        # An adapter may echo its argument in a receipt. Never expose the
        # journal's comparison target or any part of the previous head.
        try:
            proposal: run_events.RunEvent = _codec.RunEventCodec().checked_copy(
                event=event
            )
        except Exception:
            # No storage call was made; the proposal could not be encoded.
            return RunAppendResult(outcome=AppendOutcome.ERROR, event=None)
        result: RunAppendResult = self._append(
            event=proposal,
            expected_predecessor_digest=proposal.predecessor_event_digest,
        )
        if type(result) is not RunAppendResult:
            raise TypeError("expected an exact RunAppendResult")
        checked: RunAppendResult = result.checked_copy()
        if checked.event is not None and checked.event != event:
            raise ValueError("acknowledgement names another event")
        return checked

    @abc.abstractmethod
    def _load(self, *, run_id: identities.WorkflowRunIdentity) -> RunLoadResult:
        """Read a single run without returning a partially trusted history.

        Parameters
        ----------
        run_id
            Validated run identifier.

        Returns
        -------
        RunLoadResult
            Complete prefix or explicit non-success observation.
        """

    @abc.abstractmethod
    def _append(
        self,
        *,
        event: run_events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> RunAppendResult:
        """Atomically compare and append, or report the observed outcome.

        Parameters
        ----------
        event, expected_predecessor_digest
            Correlated proposal and predecessor digest, absent at admission.

        Returns
        -------
        RunAppendResult
            Acknowledgement only for the exact stored proposal.
        """
