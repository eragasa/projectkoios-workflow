"""Compact SDK commitments and phase-specific pure failure evidence."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.enablement.failure import (
    CpnEnablementFailureCode,
)
from projectkoios.petrinet.cpn.enablement.result.identity import (
    CpnEnablementResultContentIdentity,
)
from projectkoios.petrinet.cpn.firing.failure import CpnFiringFailureCode
from projectkoios.petrinet.cpn.firing.result.identity import (
    CpnFiringResultContentIdentity,
)
from projectkoios.petrinet.cpn.selection.result.identity import (
    CpnSelectionResultContentIdentity,
)
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionFailureCode,
)
from projectkoios.serialization.enums import StrWireEnum
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.workflow.sdk import WORKFLOW_SDK_VERSION
from projectkoios.workflow.sdk._validation import (
    MAX_INLINE_PAYLOAD_BYTES,
    MAX_PAYLOAD_COUNT,
    MAX_REASON_COUNT,
    MAX_TOTAL_PAYLOAD_BYTES,
    semantic_sha256,
    validate_media_type,
    validate_sha256,
    validate_token,
)
from projectkoios.workflow.sdk.firing import (
    WorkflowFiringFailed,
    WorkflowFiringRejected,
    WorkflowFiringRequest,
    WorkflowFiringSucceeded,
    WorkflowOccurrenceContext,
    context_state,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowFirerIdentity,
    WorkflowFiringRequestIdentity,
    WorkflowFiringResultIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTransitionBindingIdentity,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowTaskImplementationBindingIdentity,
)

from ._fields import (
    MAX_TRANSITIONS,
    Fields,
    State,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class EventIdentity:
    """Hold the SHA-256 digest of an event, including its declared position.

    Parameters
    ----------
    value
        Lowercase SHA-256 digest of the event preimage.
    """

    value: str

    def __post_init__(self) -> None:
        """Reject noncanonical or unbounded digest spellings."""
        validate_sha256(value=self.value, label="event identity")


class OwnerOutcome(StrWireEnum):
    """Identify the three nominal SDK pure results, not effect outcomes."""

    SUCCEEDED = "succeeded"
    REJECTED = "rejected"
    FAILED = "failed"


class FailurePhase(StrWireEnum):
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


@dataclass(frozen=True, slots=True, kw_only=True)
class PayloadWitness(BaseTypedRecord):
    """Retain ordered SDK payload metadata without retaining body bytes.

    Parameters
    ----------
    role
        Unique role within one input, output or evidence group.
    owner_identity
        Owner namespace for this representation.
    payload_type_identity
        Owner payload type.
    schema_identity
        Schema required of an admitted reference.
    codec_identity
        Exact owner codec identity, never a callable.
    representation_identity
        Immutable representation identity.
    media_type
        SDK media type without parameters.
    byte_length
        Positive length of the unavailable body in bytes.
    payload_sha256
        Lowercase digest of the unavailable body.
    """

    role: str
    owner_identity: WorkflowPayloadOwnerIdentity
    payload_type_identity: WorkflowPayloadTypeIdentity
    schema_identity: WorkflowPayloadSchemaIdentity
    codec_identity: WorkflowPayloadCodecIdentity
    representation_identity: WorkflowPayloadRepresentationIdentity
    media_type: str
    byte_length: int
    payload_sha256: str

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
        if type(self.owner_identity) is not WorkflowPayloadOwnerIdentity:
            raise TypeError("owner_identity must be exact")
        if type(self.payload_type_identity) is not WorkflowPayloadTypeIdentity:
            raise TypeError("payload_type_identity must be exact")
        if type(self.schema_identity) is not WorkflowPayloadSchemaIdentity:
            raise TypeError("schema_identity must be exact")
        if type(self.codec_identity) is not WorkflowPayloadCodecIdentity:
            raise TypeError("codec_identity must be exact")
        if (
            type(self.representation_identity)
            is not WorkflowPayloadRepresentationIdentity
        ):
            raise TypeError("representation_identity must be exact")
        validate_token(value=self.role, label="role")
        validate_media_type(value=self.media_type)
        validate_sha256(value=self.payload_sha256, label="payload_sha256")
        if not 1 <= self.byte_length <= MAX_INLINE_PAYLOAD_BYTES:
            raise ValueError("witness exceeds inline payload bounds")

    @classmethod
    def from_payload(cls, *, payload: WorkflowInlinePayload) -> Self:
        """Project exactly the metadata used by the SDK semantic preimage.

        Parameters
        ----------
        payload
            Validated inline SDK payload, used only during projection.

        Returns
        -------
        Self
            Body-free witness in the original role.
        """
        if type(payload) is not WorkflowInlinePayload:
            raise TypeError("expected exact SDK payload")
        return cls(
            role=payload.role,
            owner_identity=payload.owner_identity,
            payload_type_identity=payload.payload_type_identity,
            schema_identity=payload.schema_identity,
            codec_identity=payload.codec_identity,
            representation_identity=payload.representation_identity,
            media_type=payload.media_type,
            byte_length=payload.byte_length,
            payload_sha256=payload.payload_sha256,
        )

    def sdk_state(self) -> list[str | int]:
        """Return the SDK payload-state order, which excludes the body."""
        return [
            self.role,
            self.owner_identity.value,
            self.payload_type_identity.value,
            self.schema_identity.value,
            self.codec_identity.value,
            self.representation_identity.value,
            self.media_type,
            self.byte_length,
            self.payload_sha256,
        ]

    @classmethod
    def validate_group(cls, *, witnesses: tuple[PayloadWitness, ...]) -> None:
        """Bound a single SDK role group independently of other groups.

        Parameters
        ----------
        witnesses
            Ordered inputs, outputs or evidence.
        """
        if len(witnesses) > MAX_PAYLOAD_COUNT or len(
            {w.role for w in witnesses}
        ) != len(witnesses):
            raise ValueError("witness count or duplicate role")
        if sum(w.byte_length for w in witnesses) > MAX_TOTAL_PAYLOAD_BYTES:
            raise ValueError("aggregate witness bytes exceed SDK bound")

    def _mapping(self) -> State:
        """Return closed typed state for Mothership serialization."""
        return {
            "role": self.role,
            "owner_identity": self.owner_identity.value,
            "payload_type_identity": self.payload_type_identity.value,
            "schema_identity": self.schema_identity.value,
            "codec_identity": self.codec_identity.value,
            "representation_identity": self.representation_identity.value,
            "media_type": self.media_type,
            "byte_length": self.byte_length,
            "payload_sha256": self.payload_sha256,
        }

    @classmethod
    def from_mapping(cls, values: State) -> Self:
        """Reconstruct the closed PayloadWitness state.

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
        fields: Fields = Fields(
            values=values,
            expected={
                "role",
                "owner_identity",
                "payload_type_identity",
                "schema_identity",
                "codec_identity",
                "representation_identity",
                "media_type",
                "byte_length",
                "payload_sha256",
            },
        )
        return cls(
            role=fields.text(name="role"),
            owner_identity=WorkflowPayloadOwnerIdentity(
                value=fields.text(name="owner_identity")
            ),
            payload_type_identity=WorkflowPayloadTypeIdentity(
                value=fields.text(name="payload_type_identity")
            ),
            schema_identity=WorkflowPayloadSchemaIdentity(
                value=fields.text(name="schema_identity")
            ),
            codec_identity=WorkflowPayloadCodecIdentity(
                value=fields.text(name="codec_identity")
            ),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                value=fields.text(name="representation_identity")
            ),
            media_type=fields.text(name="media_type"),
            byte_length=fields.integer(name="byte_length"),
            payload_sha256=fields.text(name="payload_sha256"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskRequested(BaseTypedRecord):
    """Commit to one pure request before any invocation.

    Parameters
    ----------
    task_step_ordinal
        Zero-based position among committed Task steps.
    implementation_binding_identity
        Exact implementation selected by the compiler.
    context
        SDK occurrence and attempt correlated with the predecessor.
    binding_identity
        SDK transition-to-firer binding.
    firer_identity
        Selected pure firer.
    inputs
        Ordered input metadata for replay-safe rematerialization.
    request_identity
        Original SDK request digest checked against compact state.
    """

    task_step_ordinal: int
    implementation_binding_identity: WorkflowTaskImplementationBindingIdentity
    context: WorkflowOccurrenceContext
    binding_identity: WorkflowTransitionBindingIdentity
    firer_identity: WorkflowFirerIdentity
    inputs: tuple[PayloadWitness, ...]
    request_identity: WorkflowFiringRequestIdentity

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
        if type(self.context) is not WorkflowOccurrenceContext:
            raise TypeError("context must be exact")
        if type(self.binding_identity) is not WorkflowTransitionBindingIdentity:
            raise TypeError("binding_identity must be exact")
        if type(self.firer_identity) is not WorkflowFirerIdentity:
            raise TypeError("firer_identity must be exact")
        if any(type(item) is not PayloadWitness for item in self.inputs):
            raise TypeError("inputs requires exact records")
        if type(self.request_identity) is not WorkflowFiringRequestIdentity:
            raise TypeError("request_identity must be exact")
        if (
            not 0
            <= self.task_step_ordinal
            <= self.context.predecessor_revision
            < MAX_TRANSITIONS
            or self.context.attempt_ordinal != 0
        ):
            raise ValueError("request requires a bounded first attempt")
        PayloadWitness.validate_group(witnesses=self.inputs)
        # SDK identities cover metadata, not inline bytes. Recheck without
        # fabricating missing bodies or invoking a materializer.
        expected: str = semantic_sha256(
            domain="workflow-sdk-firing-request:1",
            value=[
                context_state(value=self.context),
                self.binding_identity.value,
                self.firer_identity.value,
                [w.sdk_state() for w in self.inputs],
                WORKFLOW_SDK_VERSION,
            ],
        )
        if self.request_identity.value != expected:
            raise ValueError("request identity differs from compact evidence")

    @classmethod
    def from_request(
        cls,
        *,
        task_step_ordinal: int,
        implementation_binding_identity: (
            WorkflowTaskImplementationBindingIdentity
        ),
        request: WorkflowFiringRequest,
    ) -> Self:
        """Discard inline inputs after capturing the exact SDK commitment.

        Parameters
        ----------
        task_step_ordinal
            Number of already committed pure Task steps.
        implementation_binding_identity
            Compiler binding for this selected transition.
        request
            Exact correlated pure SDK request, not an invocation.

        Returns
        -------
        Self
            Compact pending-request payload.
        """
        if type(request) is not WorkflowFiringRequest:
            raise TypeError("expected exact SDK request")
        return cls(
            task_step_ordinal=task_step_ordinal,
            implementation_binding_identity=implementation_binding_identity,
            context=request.context,
            binding_identity=request.binding_identity,
            firer_identity=request.firer_identity,
            inputs=tuple(
                PayloadWitness.from_payload(payload=item)
                for item in request.inputs
            ),
            request_identity=request.identity,
        )

    def _mapping(self) -> State:
        """Return closed typed state for Mothership serialization."""
        return {
            "task_step_ordinal": self.task_step_ordinal,
            "implementation_binding_identity": (
                self.implementation_binding_identity.value
            ),
            "context": self.context,
            "binding_identity": self.binding_identity.value,
            "firer_identity": self.firer_identity.value,
            "inputs": self.inputs,
            "request_identity": self.request_identity.value,
        }

    @classmethod
    def from_mapping(cls, values: State) -> Self:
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
        fields: Fields = Fields(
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
        return cls(
            task_step_ordinal=fields.integer(name="task_step_ordinal"),
            implementation_binding_identity=WorkflowTaskImplementationBindingIdentity(
                value=fields.text(name="implementation_binding_identity")
            ),
            context=fields.record(
                value=values["context"], owner=WorkflowOccurrenceContext
            ),
            binding_identity=WorkflowTransitionBindingIdentity(
                value=fields.text(name="binding_identity")
            ),
            firer_identity=WorkflowFirerIdentity(
                value=fields.text(name="firer_identity")
            ),
            inputs=tuple(
                fields.record(value=item, owner=PayloadWitness)
                for item in fields.items(name="inputs")
            ),
            request_identity=WorkflowFiringRequestIdentity(
                value=fields.text(name="request_identity")
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OwnerResult(BaseTypedRecord):
    """Retain a nominal pure SDK outcome as a compact commitment.

    Parameters
    ----------
    outcome
        Exact success, rejection or failure discriminant.
    request_identity
        SDK request answered by the owner.
    occurrence_identity
        Occurrence of the selected transition.
    attempt_identity
        Original pure attempt, not a retry counter.
    firer_identity
        SDK firer bound to the pending request.
    result_identity
        Digest of the original nominal SDK result.
    outputs
        Output metadata for success only.
    evidence
        Ordered evidence metadata for any nominal result.
    codes
        Sorted reason or failure tokens for non-success only.
    """

    outcome: OwnerOutcome
    request_identity: WorkflowFiringRequestIdentity
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    firer_identity: WorkflowFirerIdentity
    result_identity: WorkflowFiringResultIdentity
    outputs: tuple[PayloadWitness, ...]
    evidence: tuple[PayloadWitness, ...]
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
        if type(self.request_identity) is not WorkflowFiringRequestIdentity:
            raise TypeError("request_identity must be exact")
        if type(self.occurrence_identity) is not WorkflowOccurrenceIdentity:
            raise TypeError("occurrence_identity must be exact")
        if type(self.attempt_identity) is not WorkflowAttemptIdentity:
            raise TypeError("attempt_identity must be exact")
        if type(self.firer_identity) is not WorkflowFirerIdentity:
            raise TypeError("firer_identity must be exact")
        if type(self.result_identity) is not WorkflowFiringResultIdentity:
            raise TypeError("result_identity must be exact")
        if any(type(item) is not PayloadWitness for item in self.outputs):
            raise TypeError("outputs requires exact records")
        if any(type(item) is not PayloadWitness for item in self.evidence):
            raise TypeError("evidence requires exact records")
        PayloadWitness.validate_group(witnesses=self.outputs)
        PayloadWitness.validate_group(witnesses=self.evidence)
        # SDK firing bounds give outputs and evidence one shared budget.
        # Checking each group alone would admit an impossible owner result.
        if (
            sum(w.byte_length for w in self.outputs + self.evidence)
            > MAX_TOTAL_PAYLOAD_BYTES
        ):
            raise ValueError("combined result bytes exceed SDK bound")
        success: bool = self.outcome is OwnerOutcome.SUCCEEDED
        if success == bool(self.codes) or (not success and self.outputs):
            raise ValueError("outcome differs from codes or outputs")
        if len(self.codes) > MAX_REASON_COUNT or self.codes != tuple(
            sorted(set(self.codes))
        ):
            raise ValueError("owner codes must be bounded, unique and ordered")
        code: str
        for code in self.codes:
            validate_token(value=code, label="owner code")
        # Preserve the SDK's distinct outcome domains and field order.
        expected: str = semantic_sha256(
            domain=f"workflow-sdk-firing-result-{self.outcome.value}:1",
            value=[
                self.outcome.value,
                self.request_identity.value,
                self.occurrence_identity.value,
                self.attempt_identity.value,
                self.firer_identity.value,
                [w.sdk_state() for w in self.outputs]
                if success
                else list(self.codes),
                [w.sdk_state() for w in self.evidence],
                WORKFLOW_SDK_VERSION,
            ],
        )
        if self.result_identity.value != expected:
            raise ValueError(
                "SDK result identity differs from compact evidence"
            )

    @classmethod
    def from_result(
        cls,
        *,
        result: WorkflowFiringSucceeded
        | WorkflowFiringRejected
        | WorkflowFiringFailed,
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
        outputs: tuple[PayloadWitness, ...] = ()
        outcome: OwnerOutcome
        if type(result) is WorkflowFiringSucceeded:
            outcome = OwnerOutcome.SUCCEEDED
            outputs = tuple(
                PayloadWitness.from_payload(payload=item)
                for item in result.outputs
            )
        elif type(result) is WorkflowFiringRejected:
            outcome = OwnerOutcome.REJECTED
            codes = result.reason_codes
        elif type(result) is WorkflowFiringFailed:
            outcome = OwnerOutcome.FAILED
            codes = result.failure_codes
        else:
            raise TypeError("unsupported SDK result")
        return cls(
            outcome=outcome,
            codes=codes,
            outputs=outputs,
            evidence=tuple(
                PayloadWitness.from_payload(payload=item)
                for item in result.evidence
            ),
            request_identity=result.request_identity,
            result_identity=result.identity,
            occurrence_identity=result.occurrence_identity,
            attempt_identity=result.attempt_identity,
            firer_identity=result.firer_identity,
        )

    def require_request(self, *, request: TaskRequested) -> None:
        """Reject an otherwise valid result for a different request.

        Parameters
        ----------
        request
            The single pending request in the verified prefix.
        """
        if (
            self.request_identity != request.request_identity
            or self.firer_identity != request.firer_identity
            or self.occurrence_identity != request.context.occurrence_identity
            or self.attempt_identity != request.context.attempt_identity
        ):
            raise ValueError("owner result substituted request correlation")

    def _mapping(self) -> State:
        """Return closed typed state for Mothership serialization."""
        return {
            "outcome": self.outcome.to_wire(),
            "request_identity": self.request_identity.value,
            "occurrence_identity": self.occurrence_identity.value,
            "attempt_identity": self.attempt_identity.value,
            "firer_identity": self.firer_identity.value,
            "result_identity": self.result_identity.value,
            "outputs": self.outputs,
            "evidence": self.evidence,
            "codes": self.codes,
        }

    @classmethod
    def from_mapping(cls, values: State) -> Self:
        """Reconstruct the closed OwnerResult state.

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
        fields: Fields = Fields(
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
        return cls(
            outcome=OwnerOutcome.from_wire(wire=fields.text(name="outcome")),
            request_identity=WorkflowFiringRequestIdentity(
                value=fields.text(name="request_identity")
            ),
            occurrence_identity=WorkflowOccurrenceIdentity(
                value=fields.text(name="occurrence_identity")
            ),
            attempt_identity=WorkflowAttemptIdentity(
                value=fields.text(name="attempt_identity")
            ),
            firer_identity=WorkflowFirerIdentity(
                value=fields.text(name="firer_identity")
            ),
            result_identity=WorkflowFiringResultIdentity(
                value=fields.text(name="result_identity")
            ),
            outputs=tuple(
                fields.record(value=item, owner=PayloadWitness)
                for item in fields.items(name="outputs")
            ),
            evidence=tuple(
                fields.record(value=item, owner=PayloadWitness)
                for item in fields.items(name="evidence")
            ),
            codes=fields.strings(name="codes"),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDurablePureAdmittedSuccess(BaseTypedRecord):
    """Retain ordered immutable references and the exact CPN projection.

    Parameters
    ----------
    output_references
        Owner-retained output references in result order.
    evidence_references
        Owner-retained evidence references in evidence order.
    external_output_binding
        Canonical state of the external CPN output binding.
    """

    output_references: tuple[WorkflowDomainPayloadReference, ...]
    evidence_references: tuple[WorkflowDomainPayloadReference, ...]
    external_output_binding: BindingState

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
        if any(
            type(item) is not WorkflowDomainPayloadReference
            for item in self.output_references
        ):
            raise TypeError("output_references requires exact records")
        if any(
            type(item) is not WorkflowDomainPayloadReference
            for item in self.evidence_references
        ):
            raise TypeError("evidence_references requires exact records")
        if type(self.external_output_binding) is not BindingState:
            raise TypeError("external_output_binding must be exact")
        references: tuple[WorkflowDomainPayloadReference, ...]
        for references in (self.output_references, self.evidence_references):
            if len(references) > MAX_PAYLOAD_COUNT or len(
                {r.identity for r in references}
            ) != len(references):
                raise ValueError("reference count or duplicate identity")
        self.external_output_binding.to_binding()

    def require_result(self, *, result: OwnerResult) -> None:
        """Compare ordered schema, media type, byte count and payload digest.

        Parameters
        ----------
        result
            Compact successful result whose bodies the owner retained.

        Raises
        ------
        ValueError
            The outcome, group size or metadata at a position differs.

        Notes
        -----
        SDK witnesses contain no artifact locator. Two references to the
        same bytes with matching metadata pass this check. The event digest
        covers the full references; repeat admission must compare them in
        full, not just rerun this metadata check.
        """
        if result.outcome is not OwnerOutcome.SUCCEEDED:
            raise ValueError("admission requires SDK success")
        witnesses: tuple[PayloadWitness, ...]
        references: tuple[WorkflowDomainPayloadReference, ...]
        witness: PayloadWitness
        reference: WorkflowDomainPayloadReference
        for witnesses, references in (
            (result.outputs, self.output_references),
            (result.evidence, self.evidence_references),
        ):
            for witness, reference in zip(witnesses, references, strict=True):
                if (
                    witness.schema_identity != reference.schema_identity
                    or witness.media_type != reference.media_type
                    or witness.payload_sha256 != reference.sha256
                    or witness.byte_length != reference.byte_size
                ):
                    raise ValueError("admitted reference differs from witness")

    def _mapping(self) -> State:
        """Return closed typed state for Mothership serialization."""
        return {
            "output_references": self.output_references,
            "evidence_references": self.evidence_references,
            "external_output_binding": self.external_output_binding,
        }

    @classmethod
    def from_mapping(cls, values: State) -> Self:
        """Reconstruct the closed WorkflowDurablePureAdmittedSuccess state.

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
        fields: Fields = Fields(
            values=values,
            expected={
                "output_references",
                "evidence_references",
                "external_output_binding",
            },
        )
        return cls(
            output_references=tuple(
                fields.record(value=item, owner=WorkflowDomainPayloadReference)
                for item in fields.items(name="output_references")
            ),
            evidence_references=tuple(
                fields.record(value=item, owner=WorkflowDomainPayloadReference)
                for item in fields.items(name="evidence_references")
            ),
            external_output_binding=fields.record(
                value=values["external_output_binding"], owner=BindingState
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDurablePureFailureWitness(BaseTypedRecord):
    """Separate deterministic failure evidence from owner assertions.

    Parameters
    ----------
    phase
        Stage at which progress stopped.
    code
        Exact public failure code, never exception text.
    request_event_identity
        Pending request for post-request phases only.
    implementation_binding_identity
        Selected Task implementation for Task phases only.
    occurrence_identity
        Task occurrence when applicable.
    attempt_identity
        Task attempt when applicable.
    owner_result
        Compact nominal result if the owner returned one.
    enablement_identity
        Failed enablement evidence.
    selection_identity
        Failed selection or route evidence.
    firing_identity
        Failed routing or Task firing evidence.
    admission
        Successful admission needed to refire a failed Task transition.
    """

    phase: FailurePhase
    code: str
    request_event_identity: EventIdentity | None = None
    implementation_binding_identity: (
        WorkflowTaskImplementationBindingIdentity | None
    ) = None
    occurrence_identity: WorkflowOccurrenceIdentity | None = None
    attempt_identity: WorkflowAttemptIdentity | None = None
    owner_result: OwnerResult | None = None
    enablement_identity: CpnEnablementResultContentIdentity | None = None
    selection_identity: CpnSelectionResultContentIdentity | None = None
    firing_identity: CpnFiringResultContentIdentity | None = None
    admission: WorkflowDurablePureAdmittedSuccess | None = None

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
            self.occurrence_identity is not None
            and type(self.occurrence_identity) is not WorkflowOccurrenceIdentity
        ):
            raise TypeError("occurrence_identity must be exact")
        if (
            self.attempt_identity is not None
            and type(self.attempt_identity) is not WorkflowAttemptIdentity
        ):
            raise TypeError("attempt_identity must be exact")
        if (
            self.owner_result is not None
            and type(self.owner_result) is not OwnerResult
        ):
            raise TypeError("owner_result must be exact")
        if (
            self.admission is not None
            and type(self.admission) is not WorkflowDurablePureAdmittedSuccess
        ):
            raise TypeError("admission must be exact")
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
            pending != (self.request_event_identity is not None)
            or task != (self.implementation_binding_identity is not None)
            or task != (self.occurrence_identity is not None)
            or task != (self.attempt_identity is not None)
            or nominal != (self.owner_result is not None)
            or (phase is FailurePhase.ENABLEMENT)
            != (self.enablement_identity is not None)
            or (phase is FailurePhase.SELECTION)
            != (self.selection_identity is not None)
            or (phase in (FailurePhase.ROUTING, FailurePhase.TASK_FIRING))
            != (self.firing_identity is not None)
            or (phase is FailurePhase.TASK_FIRING)
            != (self.admission is not None)
        ):
            raise ValueError("failure evidence does not match phase")
        if self.owner_result is not None:
            if (
                self.owner_result.occurrence_identity
                != self.occurrence_identity
                or self.owner_result.attempt_identity != self.attempt_identity
            ):
                raise ValueError(
                    "failure correlation differs from owner result"
                )
            if self.admission is not None:
                self.admission.require_result(result=self.owner_result)
            if (
                phase is FailurePhase.OUTPUT
                and self.owner_result.outcome is not OwnerOutcome.SUCCEEDED
            ):
                raise ValueError("output failure requires owner success")
        self._require_code()

    def _require_code(self) -> None:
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
                    self.owner_result is None
                    or self.owner_result.outcome is OwnerOutcome.SUCCEEDED
                ):
                    raise ValueError("expected nominal owner non-success")
                allowed = {f"owner_{self.owner_result.outcome.value}"}
            case FailurePhase.OUTPUT:
                allowed = {
                    "output_admission_error",
                    "output_binding_transition_mismatch",
                }
            case FailurePhase.ENABLEMENT:
                allowed = {
                    f"enablement:{c.value}" for c in CpnEnablementFailureCode
                }
                allowed.add("enablement:missing_failure")
            case FailurePhase.SELECTION:
                allowed = {
                    f"selection:failure:{c.value}"
                    for c in CpnSelectionFailureCode
                }
                allowed.update(
                    {
                        "selection:no_match:unknown",
                        "selection:selected_binding_missing",
                        "route:unclassified_selected_transition",
                        "route:pure_binding_missing",
                        "route:unsupported:effectful_task",
                        "route:unsupported:child_workflow",
                        "unsupported_scheduling_decision",
                    }
                )
            case FailurePhase.ROUTING | FailurePhase.TASK_FIRING:
                prefix: str = (
                    "routing_firing"
                    if self.phase is FailurePhase.ROUTING
                    else "task_firing"
                )
                allowed = {f"{prefix}:{c.value}" for c in CpnFiringFailureCode}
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

    def _mapping(self) -> State:
        """Return closed typed state for Mothership serialization."""
        return {
            "phase": self.phase.to_wire(),
            "code": self.code,
            "request_event_identity": None
            if self.request_event_identity is None
            else self.request_event_identity.value,
            "implementation_binding_identity": None
            if self.implementation_binding_identity is None
            else self.implementation_binding_identity.value,
            "occurrence_identity": None
            if self.occurrence_identity is None
            else self.occurrence_identity.value,
            "attempt_identity": None
            if self.attempt_identity is None
            else self.attempt_identity.value,
            "owner_result": None
            if self.owner_result is None
            else self.owner_result,
            "enablement_identity": None
            if self.enablement_identity is None
            else self.enablement_identity.value,
            "selection_identity": None
            if self.selection_identity is None
            else self.selection_identity.value,
            "firing_identity": None
            if self.firing_identity is None
            else self.firing_identity.value,
            "admission": None if self.admission is None else self.admission,
        }

    @classmethod
    def from_mapping(cls, values: State) -> Self:
        """Reconstruct the closed WorkflowDurablePureFailureWitness state.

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
        fields: Fields = Fields(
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
        return cls(
            phase=FailurePhase.from_wire(wire=fields.text(name="phase")),
            code=fields.text(name="code"),
            request_event_identity=None
            if values["request_event_identity"] is None
            else EventIdentity(
                value=fields.text(name="request_event_identity")
            ),
            implementation_binding_identity=None
            if values["implementation_binding_identity"] is None
            else WorkflowTaskImplementationBindingIdentity(
                value=fields.text(name="implementation_binding_identity")
            ),
            occurrence_identity=None
            if values["occurrence_identity"] is None
            else WorkflowOccurrenceIdentity(
                value=fields.text(name="occurrence_identity")
            ),
            attempt_identity=None
            if values["attempt_identity"] is None
            else WorkflowAttemptIdentity(
                value=fields.text(name="attempt_identity")
            ),
            owner_result=None
            if values["owner_result"] is None
            else fields.record(value=values["owner_result"], owner=OwnerResult),
            enablement_identity=None
            if values["enablement_identity"] is None
            else CpnEnablementResultContentIdentity(
                value=fields.text(name="enablement_identity")
            ),
            selection_identity=None
            if values["selection_identity"] is None
            else CpnSelectionResultContentIdentity(
                value=fields.text(name="selection_identity")
            ),
            firing_identity=None
            if values["firing_identity"] is None
            else CpnFiringResultContentIdentity(
                value=fields.text(name="firing_identity")
            ),
            admission=None
            if values["admission"] is None
            else fields.record(
                value=values["admission"],
                owner=WorkflowDurablePureAdmittedSuccess,
            ),
        )
