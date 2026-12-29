"""Compact commit and settlement payloads for pure Workflow events.

These records check their own evidence. Scheduling, predecessor lookup and
refiring require the complete run prefix and do not occur here.
"""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.petrinet.cpn.binding import state
from projectkoios.petrinet.cpn.firing.result import identity as firing
from projectkoios.petrinet.cpn.marking import identifier
from projectkoios.petrinet.cpn.selection.result import identity as selection
from projectkoios.serialization import records
from projectkoios.workflow.execution.pure import records as pure
from projectkoios.workflow.execution.pure.durable import _fields, evidence


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RoutingCommitted(records.BaseTypedRecord):
    """Retain a deterministic routing transition without advancing Task order.

    Parameters
    ----------
    selected_binding
        Ordered assignments for the selected transition.
    selection_identity, firing_identity
        Independent CPN commitments to selection and successful firing.
    successor_marking_identifier
        Exact marking reached by this firing.
    """

    selected_binding: state.BindingState
    selection_identity: selection.CpnSelectionResultContentIdentity
    firing_identity: firing.CpnFiringResultContentIdentity
    successor_marking_identifier: identifier.CpnMarkingIdentifier

    def __post_init__(self) -> None:
        """Reject substituted binding records and malformed CPN assignments."""
        super().__post_init__()
        if type(self.selected_binding) is not state.BindingState:
            raise TypeError("routing requires an exact binding state")
        self.selected_binding.to_binding()

    def _mapping(self) -> _fields.State:
        """Return the binding, CPN digests and successor marking identifier."""
        return {
            "selected_binding": self.selected_binding,
            "selection_identity": self.selection_identity.value,
            "firing_identity": self.firing_identity.value,
            "successor_marking_identifier": (
                self.successor_marking_identifier.value
            ),
        }

    @classmethod
    def from_mapping(cls, values: _fields.State) -> Self:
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
        fields: _fields.Fields = _fields.Fields(
            values=values,
            expected={
                "selected_binding",
                "selection_identity",
                "firing_identity",
                "successor_marking_identifier",
            },
        )
        return cls(
            selected_binding=fields.record(
                value=values["selected_binding"], owner=state.BindingState
            ),
            selection_identity=selection.CpnSelectionResultContentIdentity(
                value=fields.text(name="selection_identity")
            ),
            firing_identity=firing.CpnFiringResultContentIdentity(
                value=fields.text(name="firing_identity")
            ),
            successor_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.text(name="successor_marking_identifier")
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class TaskCommitted(records.BaseTypedRecord):
    """Correlate one compact SDK success with its admitted references.

    Parameters
    ----------
    request_event_identity
        Immediate pending request answered by this event.
    owner_result
        Body-free SDK success commitment, including ordered witnesses.
    admission
        Corresponding references and external output binding.
    firing_identity, successor_marking_identifier
        CPN firing commitment and the resulting marking.
    """

    request_event_identity: evidence.EventIdentity
    owner_result: evidence.OwnerResult
    admission: evidence.WorkflowDurablePureAdmittedSuccess
    firing_identity: firing.CpnFiringResultContentIdentity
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
            type(self.owner_result) is not evidence.OwnerResult
            or type(self.admission)
            is not evidence.WorkflowDurablePureAdmittedSuccess
        ):
            raise TypeError("expected exact result and admission records")
        self.admission.require_result(result=self.owner_result)

    def _mapping(self) -> _fields.State:
        """Return compact Task evidence without inline output bodies."""
        return {
            "request_event_identity": self.request_event_identity.value,
            "owner_result": self.owner_result,
            "admission": self.admission,
            "firing_identity": self.firing_identity.value,
            "successor_marking_identifier": (
                self.successor_marking_identifier.value
            ),
        }

    @classmethod
    def from_mapping(cls, values: _fields.State) -> Self:
        """Recheck both compact witnesses and their admitted references.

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
        fields: _fields.Fields = _fields.Fields(
            values=values,
            expected={
                "request_event_identity",
                "owner_result",
                "admission",
                "firing_identity",
                "successor_marking_identifier",
            },
        )
        return cls(
            request_event_identity=evidence.EventIdentity(
                value=fields.text(name="request_event_identity")
            ),
            owner_result=fields.record(
                value=values["owner_result"], owner=evidence.OwnerResult
            ),
            admission=fields.record(
                value=values["admission"],
                owner=evidence.WorkflowDurablePureAdmittedSuccess,
            ),
            firing_identity=firing.CpnFiringResultContentIdentity(
                value=fields.text(name="firing_identity")
            ),
            successor_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.text(name="successor_marking_identifier")
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunSettled(records.BaseTypedRecord):
    """Preserve the pure executor's terminal classification without payloads.

    Parameters
    ----------
    result_kind
        Exact in-memory terminal result, including transition exhaustion.
    final_marking_identifier
        Marking retained at settlement, not a new revision.
    failure_code, failure_witness
        Matching public code and evidence only for failure or exhaustion.
    """

    result_kind: pure.WorkflowPureResultKind
    final_marking_identifier: identifier.CpnMarkingIdentifier
    failure_code: str | None
    failure_witness: evidence.WorkflowDurablePureFailureWitness | None

    def __post_init__(self) -> None:
        """Reject missing, extraneous or contradictory failure evidence.

        Raises
        ------
        TypeError, ValueError
            The witness is not exact or disagrees with the result and code.
        """
        super().__post_init__()
        failed: bool = self.result_kind in (
            pure.WorkflowPureResultKind.FAILED,
            pure.WorkflowPureResultKind.STEP_LIMIT_REACHED,
        )
        if not failed:
            if (
                self.failure_code is not None
                or self.failure_witness is not None
            ):
                raise ValueError("nonfailure prohibits failure evidence")
            return
        if self.failure_witness is None:
            raise ValueError("failure requires a witness")
        if (
            type(self.failure_witness)
            is not evidence.WorkflowDurablePureFailureWitness
        ):
            raise TypeError("expected exact failure witness")
        limited: bool = (
            self.result_kind is pure.WorkflowPureResultKind.STEP_LIMIT_REACHED
        )
        if self.failure_code != self.failure_witness.code or limited != (
            self.failure_witness.phase is evidence.FailurePhase.LIMIT
        ):
            raise ValueError("terminal result differs from failure witness")

    def _mapping(self) -> _fields.State:
        """Return the terminal observation with explicit absence of failure."""
        return {
            "result_kind": self.result_kind.value,
            "final_marking_identifier": self.final_marking_identifier.value,
            "failure_code": self.failure_code,
            "failure_witness": self.failure_witness,
        }

    @classmethod
    def from_mapping(cls, values: _fields.State) -> Self:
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
        fields: _fields.Fields = _fields.Fields(
            values=values,
            expected={
                "result_kind",
                "final_marking_identifier",
                "failure_code",
                "failure_witness",
            },
        )
        return cls(
            result_kind=pure.WorkflowPureResultKind(
                fields.text(name="result_kind")
            ),
            final_marking_identifier=identifier.CpnMarkingIdentifier(
                value=fields.text(name="final_marking_identifier")
            ),
            failure_code=None
            if values["failure_code"] is None
            else fields.text(name="failure_code"),
            failure_witness=None
            if values["failure_witness"] is None
            else fields.record(
                value=values["failure_witness"],
                owner=evidence.WorkflowDurablePureFailureWitness,
            ),
        )
