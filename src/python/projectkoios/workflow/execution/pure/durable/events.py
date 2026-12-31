"""Closed, position-bound events for a sequential durable pure Workflow.

Only invariants visible in one event are checked here. A valid digest is not
proof of a contiguous prefix, a correct firing or a trusted plan admission.
"""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.petrinet.cpn.binding import state
from projectkoios.petrinet.cpn.firing.result import identity as firing_ids
from projectkoios.petrinet.cpn.marking import identifier
from projectkoios.petrinet.cpn.selection.result import identity as selection
from projectkoios.serialization import enums, records
from projectkoios.workflow.execution.pure import records as pure
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    _hashing,
    digests,
    errors,
    failures,
    firing,
    header,
    references,
)
from projectkoios.workflow.sdk.workflow import identities

__all__ = (
    "EventKind",
    "EventPayload",
    "MAX_EVENTS",
    "RoutingCommitted",
    "TaskCommitted",
    "RunSettled",
    "RunEvent",
)

# At most one request and one commit per firing, plus start and settlement.
MAX_EVENTS: int = 2 * header.MAX_TRANSITIONS + 2


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RoutingCommitted(records.BaseTypedRecord):
    """Retain a deterministic routing transition without advancing Task order.

    Parameters
    ----------
    selected_binding
        Ordered assignments for the selected transition.
    selection_digest, firing_digest
        Independent CPN commitments to selection and successful firing.
    successor_marking_identifier
        Exact marking reached by this firing.
    """

    selected_binding: state.BindingState
    selection_digest: selection.CpnSelectionResultContentIdentity
    firing_digest: firing_ids.CpnFiringResultContentIdentity
    successor_marking_identifier: identifier.CpnMarkingIdentifier

    def __post_init__(self) -> None:
        """Reject substituted binding records and malformed CPN assignments."""
        super().__post_init__()
        if type(self.selected_binding) is not state.BindingState:
            raise TypeError("routing requires an exact binding state")
        # Readback always rebuilds the base assignment, never a subclass.
        if any(
            type(item) is not state.BindingVariableState
            for item in self.selected_binding.variables
        ):
            raise TypeError("routing requires exact binding assignments")
        self.selected_binding.to_binding()

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return the binding, CPN digests and successor marking identifier."""
        return {
            "selected_binding": self.selected_binding,
            "selection_identity": self.selection_digest.value,
            "firing_identity": self.firing_digest.value,
            "successor_marking_identifier": (
                self.successor_marking_identifier.value
            ),
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Recover the binding, selection and firing digests, and marking key.

        Parameters
        ----------
        values
            Closed route evidence without the envelope.

        Returns
        -------
        Self
            Structurally checked route, not a replay claim.

        Raises
        ------
        TypeError, ValueError
            Invalid fields, assignments, digest spellings or marking key.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "selected_binding",
                    "selection_identity",
                    "firing_identity",
                    "successor_marking_identifier",
                },
            )
        )
        return cls(
            selected_binding=fields.read_record(
                value=values["selected_binding"], owner=state.BindingState
            ),
            selection_digest=selection.CpnSelectionResultContentIdentity(
                value=fields.read_string(name="selection_identity")
            ),
            firing_digest=firing_ids.CpnFiringResultContentIdentity(
                value=fields.read_string(name="firing_identity")
            ),
            successor_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.read_string(name="successor_marking_identifier")
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class TaskCommitted(records.BaseTypedRecord):
    """Correlate one compact SDK success with its admitted references.

    Parameters
    ----------
    request_event_digest
        Immediate pending request answered by this event.
    firing_result
        SDK success summary with ordered output and evidence metadata.
    admitted_outputs
        Corresponding references and external output binding.
    firing_digest, successor_marking_identifier
        CPN firing commitment and the resulting marking.
    """

    request_event_digest: digests.EventDigest
    firing_result: firing.FiringResultSummary
    admitted_outputs: references.AdmittedTaskOutputs
    firing_digest: firing_ids.CpnFiringResultContentIdentity
    successor_marking_identifier: identifier.CpnMarkingIdentifier

    def __post_init__(self) -> None:
        """Require nominal success and positional metadata agreement.

        Raises
        ------
        TypeError, ValueError
            Evidence is substituted, unsuccessful or inconsistent.
        """
        super().__post_init__()
        if (
            type(self.firing_result) is not firing.FiringResultSummary
            or type(self.admitted_outputs) is not references.AdmittedTaskOutputs
        ):
            raise TypeError("expected exact result and admission records")
        self.admitted_outputs.validate_payload_metadata(
            result=self.firing_result
        )

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return compact Task evidence without inline output bodies."""
        return {
            "request_event_identity": self.request_event_digest.value,
            "owner_result": self.firing_result,
            "admission": self.admitted_outputs,
            "firing_identity": self.firing_digest.value,
            "successor_marking_identifier": (
                self.successor_marking_identifier.value
            ),
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Recheck the success metadata against the admitted references.

        Parameters
        ----------
        values
            Typed Task commit payload with explicit reference groups.

        Returns
        -------
        Self
            Locally correlated evidence, not proof of owner execution.

        Raises
        ------
        TypeError, ValueError
            A field, commitment or correlation is invalid.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "request_event_identity",
                    "owner_result",
                    "admission",
                    "firing_identity",
                    "successor_marking_identifier",
                },
            )
        )
        return cls(
            request_event_digest=digests.EventDigest(
                value=fields.read_string(name="request_event_identity")
            ),
            firing_result=fields.read_record(
                value=values["owner_result"], owner=firing.FiringResultSummary
            ),
            admitted_outputs=fields.read_record(
                value=values["admission"],
                owner=references.AdmittedTaskOutputs,
            ),
            firing_digest=firing_ids.CpnFiringResultContentIdentity(
                value=fields.read_string(name="firing_identity")
            ),
            successor_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.read_string(name="successor_marking_identifier")
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunSettled(records.BaseTypedRecord):
    """Retain the terminal classification without advancing the marking.

    Parameters
    ----------
    result_kind
        Exact in-memory terminal result, including transition exhaustion.
    final_marking_identifier
        Marking retained at settlement, not a new revision.
    failure_code, failure_details
        Matching public code and evidence only for failure or exhaustion.
    """

    result_kind: pure.WorkflowPureResultKind
    final_marking_identifier: identifier.CpnMarkingIdentifier
    failure_code: str | None
    failure_details: failures.ExecutionFailureDetails | None

    def __post_init__(self) -> None:
        """Reject missing, extraneous or contradictory failure evidence.

        Raises
        ------
        TypeError, ValueError
            The failure details have the wrong type or contradict the result.
        """
        super().__post_init__()
        failed: bool = self.result_kind in (
            pure.WorkflowPureResultKind.FAILED,
            pure.WorkflowPureResultKind.STEP_LIMIT_REACHED,
        )
        if not failed:
            if (
                self.failure_code is not None
                or self.failure_details is not None
            ):
                raise ValueError("nonfailure prohibits failure evidence")
            return
        if self.failure_details is None:
            raise ValueError("failure requires failure details")
        if type(self.failure_details) is not failures.ExecutionFailureDetails:
            raise TypeError("expected exact failure details")
        limited: bool = (
            self.result_kind is pure.WorkflowPureResultKind.STEP_LIMIT_REACHED
        )
        if self.failure_code != self.failure_details.code or limited != (
            self.failure_details.phase is failures.FailurePhase.LIMIT
        ):
            raise ValueError("terminal result differs from failure details")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return the terminal observation with explicit absence of failure."""
        return {
            "result_kind": self.result_kind.value,
            "final_marking_identifier": self.final_marking_identifier.value,
            "failure_code": self.failure_code,
            "failure_witness": self.failure_details,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct one closed outcome without inferring omitted evidence.

        Parameters
        ----------
        values
            Typed terminal fields, including explicit nullable diagnostics.

        Returns
        -------
        Self
            Valid terminal shape, not independent marking classification.

        Raises
        ------
        TypeError, ValueError
            An outcome or field is unknown or inconsistent.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "result_kind",
                    "final_marking_identifier",
                    "failure_code",
                    "failure_witness",
                },
            )
        )
        return cls(
            result_kind=pure.WorkflowPureResultKind(
                fields.read_string(name="result_kind")
            ),
            final_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.read_string(name="final_marking_identifier")
            ),
            failure_code=None
            if values["failure_code"] is None
            else fields.read_string(name="failure_code"),
            failure_details=None
            if values["failure_witness"] is None
            else fields.read_record(
                value=values["failure_witness"],
                owner=failures.ExecutionFailureDetails,
            ),
        )


type EventPayload = (
    header.RunHeader
    | RoutingCommitted
    | firing.TaskRequested
    | TaskCommitted
    | RunSettled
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
                return header.RunHeader
            case EventKind.ROUTING_COMMITTED:
                return RoutingCommitted
            case EventKind.TASK_REQUESTED:
                return firing.TaskRequested
            case EventKind.TASK_COMMITTED:
                return TaskCommitted
            case EventKind.RUN_SETTLED:
                return RunSettled


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunEvent(records.BaseTypedRecord):
    """Bind one exact variant to a run, predecessor and revision position.

    Parameters
    ----------
    run_id, run_header_digest
        Caller key and exact immutable admission commitment.
    event_ordinal
        Zero-based position counting every event including requests.
    predecessor_event_digest
        Digest of the previous envelope, absent only at start.
    marking_revision
        Successful firings through this event, including routing.
    committed_task_count
        Successful Task firings through this event, excluding routing.
    kind, payload
        Closed discriminant and its exact nominal representation.
    """

    run_id: identities.WorkflowRunIdentity
    run_header_digest: digests.RunHeaderDigest
    event_ordinal: int
    predecessor_event_digest: digests.EventDigest | None
    marking_revision: int
    committed_task_count: int
    kind: EventKind
    payload: EventPayload
    digest: digests.EventDigest = dataclasses.field(init=False)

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
            <= header.MAX_TRANSITIONS
            and 0 <= self.event_ordinal < MAX_EVENTS
        ):
            raise ValueError("event position outside durable bounds")
        self._validate_event_position()
        object.__setattr__(
            self,
            "digest",
            digests.EventDigest(
                value=_hashing.DurableRecordHasher().compute_digest(
                    domain="event", fields=self._digest_fields()
                )
            ),
        )

    def _validate_event_position(self) -> None:
        """Check the ordinal implied by successful firings and pending work.

        Raises
        ------
        ValueError
            No valid prefix could place the supplied payload here.
        """
        payload: EventPayload = self.payload
        predecessor: digests.EventDigest | None = self.predecessor_event_digest
        if isinstance(payload, header.RunHeader):
            if (
                self.run_id != payload.run_id
                or self.run_header_digest != payload.digest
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
        if isinstance(payload, RoutingCommitted):
            if self.marking_revision == self.committed_task_count:
                raise ValueError("routing must advance only the marking")
        elif isinstance(payload, firing.TaskRequested):
            ordinal += 1
            if (
                payload.task_step_ordinal != self.committed_task_count
                or payload.context.predecessor_revision != self.marking_revision
            ):
                raise ValueError("request differs from envelope position")
        elif isinstance(payload, TaskCommitted):
            if (
                self.committed_task_count == 0
                or payload.request_event_digest != predecessor
            ):
                raise ValueError("Task commit must follow its request")
        else:
            ordinal += 1
            details: failures.ExecutionFailureDetails | None = (
                payload.failure_details
            )
            # The executor still schedules and classifies at the limit, but
            # cannot begin another routing firing or Task (even its inputs).
            if (
                details is not None
                and self.marking_revision == header.MAX_TRANSITIONS
                and details.requires_transition_budget
            ):
                raise ValueError("work attempted after the transition limit")
            if details is not None and details.request_event_digest is not None:
                ordinal += 1
                if details.request_event_digest != predecessor:
                    raise ValueError("settlement cannot follow this request")
            if (
                details is not None
                and details.phase is failures.FailurePhase.LIMIT
                and not self.marking_revision
            ):
                raise ValueError(
                    "positive transition limit cannot be exhausted at start"
                )
        if self.event_ordinal != ordinal:
            raise ValueError("event ordinal differs from revision domains")

    def _digest_fields(self) -> _field_reader.RecordMapping:
        """Return the fields hashed for this event, excluding its own digest."""
        return {
            "contract_version": header.CONTRACT_VERSION,
            "run_identity": self.run_id.value,
            "run_header_identity": self.run_header_digest.value,
            "event_ordinal": self.event_ordinal,
            "predecessor_event_identity": None
            if self.predecessor_event_digest is None
            else self.predecessor_event_digest.value,
            "marking_revision": self.marking_revision,
            "committed_task_count": self.committed_task_count,
            "kind": self.kind.to_wire(),
            "payload": self.payload,
        }

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return the complete typed envelope including its derived digest."""
        return {"identity": self.digest.value, **self._digest_fields()}

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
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
        errors.IncompatibleProfile
            The supplied durable contract or profile is unsupported.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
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
        )
        if (
            fields.read_integer(name="contract_version")
            != header.CONTRACT_VERSION
        ):
            raise errors.IncompatibleProfile("unsupported durable contract")
        kind: EventKind = EventKind.from_wire(
            wire=fields.read_string(name="kind")
        )
        event: Self = cls(
            run_id=identities.WorkflowRunIdentity(
                value=fields.read_string(name="run_identity")
            ),
            run_header_digest=digests.RunHeaderDigest(
                value=fields.read_string(name="run_header_identity")
            ),
            event_ordinal=fields.read_integer(name="event_ordinal"),
            predecessor_event_digest=None
            if values["predecessor_event_identity"] is None
            else digests.EventDigest(
                value=fields.read_string(name="predecessor_event_identity")
            ),
            marking_revision=fields.read_integer(name="marking_revision"),
            committed_task_count=fields.read_integer(
                name="committed_task_count"
            ),
            kind=kind,
            payload=fields.read_record(
                value=values["payload"], owner=kind.payload_type
            ),
        )
        if fields.read_string(name="identity") != event.digest.value:
            raise ValueError("event digest differs from semantic content")
        return event
