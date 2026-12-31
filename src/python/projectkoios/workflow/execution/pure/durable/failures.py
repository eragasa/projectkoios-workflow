"""Phase-specific failure details retained by a settled pure run."""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.petrinet.cpn.enablement import failure as enablement
from projectkoios.petrinet.cpn.enablement.result import (
    identity as enablement_ids,
)
from projectkoios.petrinet.cpn.firing import failure as cpn_firing
from projectkoios.petrinet.cpn.firing.result import identity as firing_ids
from projectkoios.petrinet.cpn.selection.result import identity as selection_ids
from projectkoios.petrinet.cpn.selection.result import record as selection
from projectkoios.serialization import enums, records
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    digests,
    firing,
    references,
)
from projectkoios.workflow.sdk import identities
from projectkoios.workflow.sdk.workflow import identities as workflow_ids

__all__ = ("FailurePhase", "ExecutionFailureDetails")

_UNSUPPORTED_DECISION: str = "unsupported_scheduling_decision"


class FailurePhase(enums.StrWireEnum):
    """Distinguish reproducible CPN failures from external assertions."""

    ENABLEMENT = "enablement"
    SELECTION = "selection"
    LIMIT = "limit"
    ROUTING = "routing"
    INPUT = "input"
    INVOCATION = "invocation"
    OWNER = "owner"
    OUTPUT = "output"
    TASK_FIRING = "task_firing"


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionFailureDetails(records.BaseTypedRecord):
    """Separate deterministic failure evidence from owner assertions.

    Parameters
    ----------
    phase
        Stage at which progress stopped.
    code
        Exact public failure code, never exception text.
    request_event_digest
        Pending request for post-request phases only.
    implementation_binding_id
        Selected Task implementation for Task phases only.
    occurrence_id
        Task occurrence when applicable.
    attempt_id
        Task attempt when applicable.
    firing_result
        Compact nominal result if the owner returned one.
    enablement_digest
        Failed enablement evidence.
    selection_digest
        Failed selection or route evidence.
    firing_digest
        Failed routing or Task firing evidence.
    admitted_outputs
        Successful admission needed to refire a failed Task transition.
    """

    phase: FailurePhase
    code: str
    request_event_digest: digests.EventDigest | None = None
    implementation_binding_id: (
        workflow_ids.WorkflowTaskImplementationBindingIdentity | None
    ) = None
    occurrence_id: identities.WorkflowOccurrenceIdentity | None = None
    attempt_id: identities.WorkflowAttemptIdentity | None = None
    firing_result: firing.FiringResultSummary | None = None
    enablement_digest: (
        enablement_ids.CpnEnablementResultContentIdentity | None
    ) = None
    selection_digest: selection_ids.CpnSelectionResultContentIdentity | None = (
        None
    )
    firing_digest: firing_ids.CpnFiringResultContentIdentity | None = None
    admitted_outputs: references.AdmittedTaskOutputs | None = None

    def __post_init__(self) -> None:
        """Enforce nominal types and the correlated record invariants.

        Raises
        ------
        TypeError
            A field has the wrong nominal or primitive type.
        ValueError
            The supplied evidence violates the durable contract.
        """
        super().__post_init__()
        if (
            self.occurrence_id is not None
            and type(self.occurrence_id)
            is not identities.WorkflowOccurrenceIdentity
        ):
            raise TypeError("occurrence_id must be exact")
        if (
            self.attempt_id is not None
            and type(self.attempt_id) is not identities.WorkflowAttemptIdentity
        ):
            raise TypeError("attempt_id must be exact")
        if (
            self.firing_result is not None
            and type(self.firing_result) is not firing.FiringResultSummary
        ):
            raise TypeError("firing_result must be exact")
        if (
            self.admitted_outputs is not None
            and type(self.admitted_outputs)
            is not references.AdmittedTaskOutputs
        ):
            raise TypeError("admitted_outputs must be exact")
        phase: FailurePhase = self.phase
        pending: bool = phase in (
            FailurePhase.INVOCATION,
            FailurePhase.OWNER,
            FailurePhase.OUTPUT,
            FailurePhase.TASK_FIRING,
        )
        task: bool = pending or phase is FailurePhase.INPUT
        nominal: bool = phase in (
            FailurePhase.OWNER,
            FailurePhase.OUTPUT,
            FailurePhase.TASK_FIRING,
        )
        if (
            pending != (self.request_event_digest is not None)
            or task != (self.implementation_binding_id is not None)
            or task != (self.occurrence_id is not None)
            or task != (self.attempt_id is not None)
            or nominal != (self.firing_result is not None)
            or (phase is FailurePhase.ENABLEMENT)
            != (self.enablement_digest is not None)
            or (phase is FailurePhase.SELECTION)
            != (self.selection_digest is not None)
            or (phase in (FailurePhase.ROUTING, FailurePhase.TASK_FIRING))
            != (self.firing_digest is not None)
            or (phase is FailurePhase.TASK_FIRING)
            != (self.admitted_outputs is not None)
        ):
            raise ValueError("failure evidence does not match phase")
        if self.firing_result is not None:
            if (
                self.firing_result.occurrence_id != self.occurrence_id
                or self.firing_result.attempt_id != self.attempt_id
            ):
                raise ValueError(
                    "failure correlation differs from owner result"
                )
            if self.admitted_outputs is not None:
                self.admitted_outputs.validate_payload_metadata(
                    result=self.firing_result
                )
            if (
                phase is FailurePhase.OUTPUT
                and self.firing_result.outcome
                is not firing.FiringOutcome.SUCCEEDED
            ):
                raise ValueError("output failure requires owner success")
        self._validate_failure_code()

    @property
    def requires_transition_budget(self) -> bool:
        """Return whether the executor must pass its limit check first.

        Returns
        -------
        bool
            False for scheduler failures and limit classification. The
            executor handles an unsupported decision only after checking
            the budget, although it retains selection evidence too.
        """
        if self.phase is FailurePhase.SELECTION:
            return self.code == _UNSUPPORTED_DECISION
        return self.phase not in (FailurePhase.ENABLEMENT, FailurePhase.LIMIT)

    def _validate_failure_code(self) -> None:
        """Allow only public executor codes for the retained phase."""
        allowed: set[str]
        match self.phase:
            case FailurePhase.LIMIT:
                allowed = {"transition_limit_reached"}
            case FailurePhase.INPUT:
                allowed = {
                    "input_materialization_error",
                    "task_runtime_missing",
                }
            case FailurePhase.INVOCATION:
                allowed = {"owner_invocation_error", "owner_result_unsupported"}
            case FailurePhase.OWNER:
                if (
                    self.firing_result is None
                    or self.firing_result.outcome
                    is firing.FiringOutcome.SUCCEEDED
                ):
                    raise ValueError("expected nominal owner non-success")
                allowed = {f"owner_{self.firing_result.outcome.value}"}
            case FailurePhase.OUTPUT:
                allowed = {
                    "output_admission_error",
                    "output_binding_transition_mismatch",
                }
            case FailurePhase.ENABLEMENT:
                allowed = {
                    f"enablement:{c.value}"
                    for c in enablement.CpnEnablementFailureCode
                }
                allowed.add("enablement:missing_failure")
            case FailurePhase.SELECTION:
                allowed = {
                    f"selection:failure:{c.value}"
                    for c in selection.CpnSelectionFailureCode
                }
                allowed.update(
                    {
                        "selection:no_match:unknown",
                        "selection:selected_binding_missing",
                        "route:unclassified_selected_transition",
                        "route:pure_binding_missing",
                        "route:unsupported:effectful_task",
                        "route:unsupported:child_workflow",
                        _UNSUPPORTED_DECISION,
                    }
                )
            case FailurePhase.ROUTING | FailurePhase.TASK_FIRING:
                prefix: str = (
                    "routing_firing"
                    if self.phase is FailurePhase.ROUTING
                    else "task_firing"
                )
                allowed = {
                    f"{prefix}:{c.value}"
                    for c in cpn_firing.CpnFiringFailureCode
                }
                allowed.add(f"{prefix}:missing_failure")
                if self.phase is FailurePhase.TASK_FIRING:
                    allowed.update(
                        {
                            "task_step_validation_error",
                            "task_firing:missing_successor",
                        }
                    )
        if self.code not in allowed:
            raise ValueError("failure code does not match phase")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return closed typed state for Mothership serialization."""
        return {
            "phase": self.phase.to_wire(),
            "code": self.code,
            "request_event_identity": None
            if self.request_event_digest is None
            else self.request_event_digest.value,
            "implementation_binding_identity": None
            if self.implementation_binding_id is None
            else self.implementation_binding_id.value,
            "occurrence_identity": None
            if self.occurrence_id is None
            else self.occurrence_id.value,
            "attempt_identity": None
            if self.attempt_id is None
            else self.attempt_id.value,
            "owner_result": None
            if self.firing_result is None
            else self.firing_result,
            "enablement_identity": None
            if self.enablement_digest is None
            else self.enablement_digest.value,
            "selection_identity": None
            if self.selection_digest is None
            else self.selection_digest.value,
            "firing_identity": None
            if self.firing_digest is None
            else self.firing_digest.value,
            "admission": None
            if self.admitted_outputs is None
            else self.admitted_outputs,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the closed ExecutionFailureDetails state.

        Parameters
        ----------
        values
            Exact typed state; absence is explicit, never defaulted.

        Returns
        -------
        Self
            Validated immutable record.

        Raises
        ------
        TypeError
            A field has the wrong representation.
        ValueError
            Field inventory or domain evidence is inconsistent.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "phase",
                    "code",
                    "request_event_identity",
                    "implementation_binding_identity",
                    "occurrence_identity",
                    "attempt_identity",
                    "owner_result",
                    "enablement_identity",
                    "selection_identity",
                    "firing_identity",
                    "admission",
                },
            )
        )
        return cls(
            phase=FailurePhase.from_wire(wire=fields.read_string(name="phase")),
            code=fields.read_string(name="code"),
            request_event_digest=None
            if values["request_event_identity"] is None
            else digests.EventDigest(
                value=fields.read_string(name="request_event_identity")
            ),
            implementation_binding_id=None
            if values["implementation_binding_identity"] is None
            else workflow_ids.WorkflowTaskImplementationBindingIdentity(
                value=fields.read_string(name="implementation_binding_identity")
            ),
            occurrence_id=None
            if values["occurrence_identity"] is None
            else identities.WorkflowOccurrenceIdentity(
                value=fields.read_string(name="occurrence_identity")
            ),
            attempt_id=None
            if values["attempt_identity"] is None
            else identities.WorkflowAttemptIdentity(
                value=fields.read_string(name="attempt_identity")
            ),
            firing_result=None
            if values["owner_result"] is None
            else fields.read_record(
                value=values["owner_result"], owner=firing.FiringResultSummary
            ),
            enablement_digest=None
            if values["enablement_identity"] is None
            else enablement_ids.CpnEnablementResultContentIdentity(
                value=fields.read_string(name="enablement_identity")
            ),
            selection_digest=None
            if values["selection_identity"] is None
            else selection_ids.CpnSelectionResultContentIdentity(
                value=fields.read_string(name="selection_identity")
            ),
            firing_digest=None
            if values["firing_identity"] is None
            else firing_ids.CpnFiringResultContentIdentity(
                value=fields.read_string(name="firing_identity")
            ),
            admitted_outputs=None
            if values["admission"] is None
            else fields.read_record(
                value=values["admission"],
                owner=references.AdmittedTaskOutputs,
            ),
        )
