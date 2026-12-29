"""Closed, position-bound events for a sequential durable pure Workflow.

Only invariants visible in one event are checked here. A valid digest is not
proof of a contiguous prefix, a correct firing or a trusted plan admission.
"""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.serialization import enums, records
from projectkoios.workflow.execution.pure.durable import (
    _fields,
    evidence,
    header,
    payloads,
)
from projectkoios.workflow.sdk.workflow import identities

type EventPayload = (
    header.WorkflowDurablePureRunHeader
    | payloads.RoutingCommitted
    | evidence.TaskRequested
    | payloads.TaskCommitted
    | payloads.RunSettled
)


class EventKind(enums.StrWireEnum):
    """Select exactly one payload type before nested reconstruction."""

    RUN_STARTED = "run_started"
    ROUTING_COMMITTED = "routing_committed"
    TASK_REQUESTED = "task_requested"
    TASK_COMMITTED = "task_committed"
    RUN_SETTLED = "run_settled"

    @property
    def payload_type(self) -> type[EventPayload]:
        """Return the sole nominal record admitted by this wire label."""
        match self:
            case EventKind.RUN_STARTED:
                return header.WorkflowDurablePureRunHeader
            case EventKind.ROUTING_COMMITTED:
                return payloads.RoutingCommitted
            case EventKind.TASK_REQUESTED:
                return evidence.TaskRequested
            case EventKind.TASK_COMMITTED:
                return payloads.TaskCommitted
            case EventKind.RUN_SETTLED:
                return payloads.RunSettled


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDurablePureEvent(records.BaseTypedRecord):
    """Bind one exact variant to a run, predecessor and revision position.

    Parameters
    ----------
    run_identity, run_header_identity
        Caller key and exact immutable admission commitment.
    event_ordinal
        Zero-based position counting every event including requests.
    predecessor_event_identity
        Digest of the previous envelope, absent only at start.
    marking_revision
        Successful firings through this event, including routing.
    committed_task_count
        Successful Task firings through this event, excluding routing.
    kind, payload
        Closed discriminant and its exact nominal representation.
    """

    run_identity: identities.WorkflowRunIdentity
    run_header_identity: header.RunHeaderIdentity
    event_ordinal: int
    predecessor_event_identity: evidence.EventIdentity | None
    marking_revision: int
    committed_task_count: int
    kind: EventKind
    payload: EventPayload
    identity: evidence.EventIdentity = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        """Validate local correlations before hashing the semantic mapping.

        Raises
        ------
        TypeError
            A field has the wrong primitive, wrapper or payload type.
        ValueError
            Counters, predecessor or embedded admission cannot agree.
        """
        super().__post_init__()
        if type(self.payload) is not self.kind.payload_type:
            raise TypeError("event kind requires its exact payload")
        if not (
            0
            <= self.committed_task_count
            <= self.marking_revision
            <= _fields.MAX_TRANSITIONS
            and 0 <= self.event_ordinal < _fields.MAX_EVENTS
        ):
            raise ValueError("event position outside durable bounds")
        self._require_position()
        object.__setattr__(
            self,
            "identity",
            evidence.EventIdentity(
                value=_fields.DurableIdentity().derive(
                    domain="event", state=self._semantic_mapping()
                )
            ),
        )

    def _require_position(self) -> None:
        """Check the ordinal implied by successful firings and pending work.

        Raises
        ------
        ValueError
            No valid prefix could place the supplied payload here.
        """
        payload: EventPayload = self.payload
        predecessor: evidence.EventIdentity | None = (
            self.predecessor_event_identity
        )
        if isinstance(payload, header.WorkflowDurablePureRunHeader):
            if (
                self.run_identity != payload.run_identity
                or self.run_header_identity != payload.identity
                or predecessor is not None
                or self.event_ordinal != 0
                or self.marking_revision != 0
            ):
                raise ValueError("invalid run start or admission correlation")
            return
        if predecessor is None:
            raise ValueError("non-start event requires a predecessor")
        # Each firing accounts for one commit. Each Task commit also accounts
        # for one earlier request. Only a pending request and settlement add
        # positions not represented by these two counters.
        ordinal: int = self.marking_revision + self.committed_task_count
        if isinstance(payload, payloads.RoutingCommitted):
            if self.marking_revision == self.committed_task_count:
                raise ValueError("routing must advance only the marking")
        elif isinstance(payload, evidence.TaskRequested):
            ordinal += 1
            if (
                payload.task_step_ordinal != self.committed_task_count
                or payload.context.predecessor_revision != self.marking_revision
            ):
                raise ValueError("request differs from envelope position")
        elif isinstance(payload, payloads.TaskCommitted):
            if (
                self.committed_task_count == 0
                or payload.request_event_identity != predecessor
            ):
                raise ValueError("Task commit must follow its request")
        else:
            ordinal += 1
            witness: evidence.WorkflowDurablePureFailureWitness | None = (
                payload.failure_witness
            )
            # The executor still schedules and classifies at the limit, but
            # cannot begin another routing firing or Task (even its inputs).
            if (
                witness is not None
                and self.marking_revision == _fields.MAX_TRANSITIONS
                and witness.phase
                not in (
                    evidence.FailurePhase.ENABLEMENT,
                    evidence.FailurePhase.SELECTION,
                    evidence.FailurePhase.LIMIT,
                )
            ):
                raise ValueError("work attempted after the transition limit")
            if (
                witness is not None
                and witness.request_event_identity is not None
            ):
                ordinal += 1
                if witness.request_event_identity != predecessor:
                    raise ValueError("settlement cannot follow this request")
            if (
                witness is not None
                and witness.phase is evidence.FailurePhase.LIMIT
                and not self.marking_revision
            ):
                raise ValueError(
                    "positive transition limit cannot be exhausted at start"
                )
        if self.event_ordinal != ordinal:
            raise ValueError("event ordinal differs from revision domains")

    def _semantic_mapping(self) -> _fields.State:
        """Return the fields hashed for this event, excluding its own digest."""
        return {
            "contract_version": header.CONTRACT_VERSION,
            "run_identity": self.run_identity.value,
            "run_header_identity": self.run_header_identity.value,
            "event_ordinal": self.event_ordinal,
            "predecessor_event_identity": None
            if self.predecessor_event_identity is None
            else self.predecessor_event_identity.value,
            "marking_revision": self.marking_revision,
            "committed_task_count": self.committed_task_count,
            "kind": self.kind.to_wire(),
            "payload": self.payload,
        }

    def _mapping(self) -> _fields.State:
        """Return the complete typed envelope including its derived digest."""
        return {"identity": self.identity.value, **self._semantic_mapping()}

    @classmethod
    def from_mapping(cls, values: _fields.State) -> Self:
        """Reconstruct an event and compare the supplied digest to its content.

        Parameters
        ----------
        values
            Closed typed mapping after transport decoding.

        Returns
        -------
        Self
            One locally verified envelope, not an authenticated history.

        Raises
        ------
        TypeError, ValueError
            State has an invalid shape, variant, position or digest.
        _fields.IncompatibleProfile
            The supplied durable contract or profile is unsupported.
        """
        fields: _fields.Fields = _fields.Fields(
            values=values,
            expected={
                "identity",
                "contract_version",
                "run_identity",
                "run_header_identity",
                "event_ordinal",
                "predecessor_event_identity",
                "marking_revision",
                "committed_task_count",
                "kind",
                "payload",
            },
        )
        if fields.integer(name="contract_version") != header.CONTRACT_VERSION:
            raise _fields.IncompatibleProfile("unsupported durable contract")
        kind: EventKind = EventKind.from_wire(wire=fields.text(name="kind"))
        event: Self = cls(
            run_identity=identities.WorkflowRunIdentity(
                value=fields.text(name="run_identity")
            ),
            run_header_identity=header.RunHeaderIdentity(
                value=fields.text(name="run_header_identity")
            ),
            event_ordinal=fields.integer(name="event_ordinal"),
            predecessor_event_identity=None
            if values["predecessor_event_identity"] is None
            else evidence.EventIdentity(
                value=fields.text(name="predecessor_event_identity")
            ),
            marking_revision=fields.integer(name="marking_revision"),
            committed_task_count=fields.integer(name="committed_task_count"),
            kind=kind,
            payload=fields.record(
                value=values["payload"], owner=kind.payload_type
            ),
        )
        if fields.text(name="identity") != event.identity.value:
            raise ValueError("event identity differs from semantic content")
        return event
