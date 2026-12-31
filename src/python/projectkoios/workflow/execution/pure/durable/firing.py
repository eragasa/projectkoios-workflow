"""Compact firing requests and results checked against SDK digests."""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.serialization import enums, records
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    header,
    payloads,
)
from projectkoios.workflow.sdk import firing as sdk_firing
from projectkoios.workflow.sdk import firing_metadata, identities
from projectkoios.workflow.sdk.workflow import identities as workflow_ids

__all__ = ("FiringOutcome", "TaskRequested", "FiringResultSummary")


class FiringOutcome(enums.StrWireEnum):
    """Identify the three nominal SDK pure results, not effect outcomes."""

    SUCCEEDED = "succeeded"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class TaskRequested(records.BaseTypedRecord):
    """Commit to one pure request before any invocation.

    Parameters
    ----------
    task_step_ordinal
        Zero-based position among committed Task steps.
    implementation_binding_id
        Exact implementation selected by the compiler.
    context
        SDK occurrence and attempt correlated with the predecessor.
    binding_digest
        SDK transition-to-firer binding.
    firer_id
        Selected pure firer.
    inputs
        Ordered input metadata for replay-safe rematerialization.
    request_digest
        Original SDK request digest checked against compact state.
    """

    task_step_ordinal: int
    implementation_binding_id: (
        workflow_ids.WorkflowTaskImplementationBindingIdentity
    )
    context: sdk_firing.WorkflowOccurrenceContext
    binding_digest: identities.WorkflowTransitionBindingIdentity
    firer_id: identities.WorkflowFirerIdentity
    inputs: tuple[payloads.PayloadMetadata, ...]
    request_digest: identities.WorkflowFiringRequestIdentity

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
        if type(self.context) is not sdk_firing.WorkflowOccurrenceContext:
            raise TypeError("context must be exact")
        if (
            type(self.binding_digest)
            is not identities.WorkflowTransitionBindingIdentity
        ):
            raise TypeError("binding_digest must be exact")
        if type(self.firer_id) is not identities.WorkflowFirerIdentity:
            raise TypeError("firer_id must be exact")
        if (
            type(self.request_digest)
            is not identities.WorkflowFiringRequestIdentity
        ):
            raise TypeError("request_digest must be exact")
        if (
            not 0
            <= self.task_step_ordinal
            <= self.context.predecessor_revision
            < header.MAX_TRANSITIONS
            or self.context.attempt_ordinal != 0
        ):
            raise ValueError("request requires a bounded first attempt")
        payloads.PayloadMetadata.validate_payload_limits_and_roles(
            metadata=self.inputs
        )
        # SDK digests cover metadata, not inline bytes. Recheck without
        # fabricating missing bodies or invoking a materializer.
        expected: str = firing_metadata.FiringMetadataHasher().request_digest(
            context=self.context,
            binding=self.binding_digest,
            firer=self.firer_id,
            inputs=tuple(item.to_sdk_digest_fields() for item in self.inputs),
        )
        if self.request_digest.value != expected:
            raise ValueError("request digest differs from input metadata")

    @classmethod
    def from_request(
        cls,
        *,
        task_step_ordinal: int,
        implementation_binding_id: (
            workflow_ids.WorkflowTaskImplementationBindingIdentity
        ),
        request: sdk_firing.WorkflowFiringRequest,
    ) -> Self:
        """Discard inline inputs after capturing the exact SDK commitment.

        Parameters
        ----------
        task_step_ordinal
            Number of already committed pure Task steps.
        implementation_binding_id
            Compiler binding for this selected transition.
        request
            Exact correlated pure SDK request, not an invocation.

        Returns
        -------
        Self
            Compact pending-request payload.
        """
        if type(request) is not sdk_firing.WorkflowFiringRequest:
            raise TypeError("expected exact SDK request")
        return cls(
            task_step_ordinal=task_step_ordinal,
            implementation_binding_id=implementation_binding_id,
            context=request.context,
            binding_digest=request.binding_identity,
            firer_id=request.firer_identity,
            inputs=tuple(
                payloads.PayloadMetadata.from_payload(payload=item)
                for item in request.inputs
            ),
            request_digest=request.identity,
        )

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return closed typed state for Mothership serialization."""
        return {
            "task_step_ordinal": self.task_step_ordinal,
            "implementation_binding_identity": (
                self.implementation_binding_id.value
            ),
            "context": self.context,
            "binding_identity": self.binding_digest.value,
            "firer_identity": self.firer_id.value,
            "inputs": self.inputs,
            "request_identity": self.request_digest.value,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the closed TaskRequested state.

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
                    "task_step_ordinal",
                    "implementation_binding_identity",
                    "context",
                    "binding_identity",
                    "firer_identity",
                    "inputs",
                    "request_identity",
                },
            )
        )
        return cls(
            task_step_ordinal=fields.read_integer(name="task_step_ordinal"),
            implementation_binding_id=workflow_ids.WorkflowTaskImplementationBindingIdentity(
                value=fields.read_string(name="implementation_binding_identity")
            ),
            context=fields.read_record(
                value=values["context"],
                owner=sdk_firing.WorkflowOccurrenceContext,
            ),
            binding_digest=identities.WorkflowTransitionBindingIdentity(
                value=fields.read_string(name="binding_identity")
            ),
            firer_id=identities.WorkflowFirerIdentity(
                value=fields.read_string(name="firer_identity")
            ),
            inputs=tuple(
                fields.read_record(value=item, owner=payloads.PayloadMetadata)
                for item in fields.read_tuple(
                    name="inputs", maximum=firing_metadata.MAX_PAYLOAD_COUNT
                )
            ),
            request_digest=identities.WorkflowFiringRequestIdentity(
                value=fields.read_string(name="request_identity")
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class FiringResultSummary(records.BaseTypedRecord):
    """Retain a nominal pure SDK outcome as a compact commitment.

    Parameters
    ----------
    outcome
        Exact success, rejection or failure discriminant.
    request_digest
        SDK request answered by the owner.
    occurrence_id
        Occurrence of the selected transition.
    attempt_id
        Original pure attempt, not a retry counter.
    firer_id
        SDK firer bound to the pending request.
    result_digest
        Digest of the original nominal SDK result.
    outputs
        Output metadata for success only.
    evidence
        Ordered evidence metadata for any nominal result.
    codes
        Sorted reason or failure tokens for non-success only.
    """

    outcome: FiringOutcome
    request_digest: identities.WorkflowFiringRequestIdentity
    occurrence_id: identities.WorkflowOccurrenceIdentity
    attempt_id: identities.WorkflowAttemptIdentity
    firer_id: identities.WorkflowFirerIdentity
    result_digest: identities.WorkflowFiringResultIdentity
    outputs: tuple[payloads.PayloadMetadata, ...]
    evidence: tuple[payloads.PayloadMetadata, ...]
    codes: tuple[str, ...]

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
            type(self.request_digest)
            is not identities.WorkflowFiringRequestIdentity
        ):
            raise TypeError("request_digest must be exact")
        if (
            type(self.occurrence_id)
            is not identities.WorkflowOccurrenceIdentity
        ):
            raise TypeError("occurrence_id must be exact")
        if type(self.attempt_id) is not identities.WorkflowAttemptIdentity:
            raise TypeError("attempt_id must be exact")
        if type(self.firer_id) is not identities.WorkflowFirerIdentity:
            raise TypeError("firer_id must be exact")
        if (
            type(self.result_digest)
            is not identities.WorkflowFiringResultIdentity
        ):
            raise TypeError("result_digest must be exact")
        payloads.PayloadMetadata.validate_payload_limits_and_roles(
            metadata=self.outputs
        )
        payloads.PayloadMetadata.validate_payload_limits_and_roles(
            metadata=self.evidence
        )
        # SDK firing bounds give outputs and evidence one shared budget.
        # Checking each group alone would admit an impossible owner result.
        if (
            sum(item.byte_length for item in self.outputs + self.evidence)
            > firing_metadata.MAX_TOTAL_PAYLOAD_BYTES
        ):
            raise ValueError("combined result bytes exceed SDK bound")
        success: bool = self.outcome is FiringOutcome.SUCCEEDED
        if success == bool(self.codes) or (not success and self.outputs):
            raise ValueError("outcome differs from codes or outputs")
        if not success:
            firing_metadata.FiringMetadataValidator().validate_result_codes(
                codes=self.codes, label="owner codes"
            )
        expected: str = firing_metadata.FiringMetadataHasher().result_digest(
            outcome=self.outcome.value,
            request=self.request_digest,
            occurrence=self.occurrence_id,
            attempt=self.attempt_id,
            firer=self.firer_id,
            outputs=tuple(item.to_sdk_digest_fields() for item in self.outputs),
            evidence=tuple(
                item.to_sdk_digest_fields() for item in self.evidence
            ),
            codes=self.codes,
        )
        if self.result_digest.value != expected:
            raise ValueError(
                "SDK result digest differs from the firing summary"
            )

    @classmethod
    def from_result(
        cls,
        *,
        result: sdk_firing.WorkflowFiringSucceeded
        | sdk_firing.WorkflowFiringRejected
        | sdk_firing.WorkflowFiringFailed,
    ) -> Self:
        """Capture the exact outcome without keeping inline evidence.

        Parameters
        ----------
        result
            One of the three nominal pure SDK variants.

        Returns
        -------
        Self
            Compact outcome with separately verifiable correlations.
        """
        codes: tuple[str, ...] = ()
        outputs: tuple[payloads.PayloadMetadata, ...] = ()
        outcome: FiringOutcome
        if type(result) is sdk_firing.WorkflowFiringSucceeded:
            outcome = FiringOutcome.SUCCEEDED
            outputs = tuple(
                payloads.PayloadMetadata.from_payload(payload=item)
                for item in result.outputs
            )
        elif type(result) is sdk_firing.WorkflowFiringRejected:
            outcome = FiringOutcome.REJECTED
            codes = result.reason_codes
        elif type(result) is sdk_firing.WorkflowFiringFailed:
            outcome = FiringOutcome.FAILED
            codes = result.failure_codes
        else:
            raise TypeError("unsupported SDK result")
        return cls(
            outcome=outcome,
            codes=codes,
            outputs=outputs,
            evidence=tuple(
                payloads.PayloadMetadata.from_payload(payload=item)
                for item in result.evidence
            ),
            request_digest=result.request_identity,
            result_digest=result.identity,
            occurrence_id=result.occurrence_identity,
            attempt_id=result.attempt_identity,
            firer_id=result.firer_identity,
        )

    def validate_request_correlation(self, *, request: TaskRequested) -> None:
        """Reject an otherwise valid result for a different request.

        Parameters
        ----------
        request
            The single pending request in the verified prefix.
        """
        if (
            self.request_digest != request.request_digest
            or self.firer_id != request.firer_id
            or self.occurrence_id != request.context.occurrence_identity
            or self.attempt_id != request.context.attempt_identity
        ):
            raise ValueError("owner result substituted request correlation")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return closed typed state for Mothership serialization."""
        return {
            "outcome": self.outcome.to_wire(),
            "request_identity": self.request_digest.value,
            "occurrence_identity": self.occurrence_id.value,
            "attempt_identity": self.attempt_id.value,
            "firer_identity": self.firer_id.value,
            "result_identity": self.result_digest.value,
            "outputs": self.outputs,
            "evidence": self.evidence,
            "codes": self.codes,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the closed FiringResultSummary state.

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
                    "outcome",
                    "request_identity",
                    "occurrence_identity",
                    "attempt_identity",
                    "firer_identity",
                    "result_identity",
                    "outputs",
                    "evidence",
                    "codes",
                },
            )
        )
        return cls(
            outcome=FiringOutcome.from_wire(
                wire=fields.read_string(name="outcome")
            ),
            request_digest=identities.WorkflowFiringRequestIdentity(
                value=fields.read_string(name="request_identity")
            ),
            occurrence_id=identities.WorkflowOccurrenceIdentity(
                value=fields.read_string(name="occurrence_identity")
            ),
            attempt_id=identities.WorkflowAttemptIdentity(
                value=fields.read_string(name="attempt_identity")
            ),
            firer_id=identities.WorkflowFirerIdentity(
                value=fields.read_string(name="firer_identity")
            ),
            result_digest=identities.WorkflowFiringResultIdentity(
                value=fields.read_string(name="result_identity")
            ),
            outputs=tuple(
                fields.read_record(value=item, owner=payloads.PayloadMetadata)
                for item in fields.read_tuple(
                    name="outputs", maximum=firing_metadata.MAX_PAYLOAD_COUNT
                )
            ),
            evidence=tuple(
                fields.read_record(value=item, owner=payloads.PayloadMetadata)
                for item in fields.read_tuple(
                    name="evidence", maximum=firing_metadata.MAX_PAYLOAD_COUNT
                )
            ),
            codes=fields.read_strings(
                name="codes", maximum=firing_metadata.MAX_REASON_COUNT
            ),
        )
