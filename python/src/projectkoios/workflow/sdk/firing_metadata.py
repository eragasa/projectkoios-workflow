"""Compute the SDK's firing digests from metadata without owner payload bytes.

The inline SDK and Workflow's durable records use the same ordered fields and
hash domains. Digest equality does not prove availability of the original bytes.
"""

from __future__ import annotations

from typing import NamedTuple

from projectkoios.workflow import sdk
from projectkoios.workflow.sdk import _validation, firing, identities

__all__ = [
    "FiringMetadataHasher",
    "PayloadDigestFields",
    "MAX_PAYLOAD_COUNT",
    "MAX_REASON_COUNT",
    "MAX_TOTAL_PAYLOAD_BYTES",
    "FiringMetadataValidator",
]

MAX_PAYLOAD_COUNT: int = _validation.MAX_PAYLOAD_COUNT
MAX_REASON_COUNT: int = _validation.MAX_REASON_COUNT
MAX_TOTAL_PAYLOAD_BYTES: int = _validation.MAX_TOTAL_PAYLOAD_BYTES


class PayloadDigestFields(NamedTuple):
    """Order already validated payload fields for SDK digest computation.

    This tuple is a positional hash input, not a standalone record or a body.
    Construct with keyword arguments so only this declaration sets the order.
    """

    role: str
    owner: str
    payload_type: str
    schema: str
    codec: str
    representation: str
    media_type: str
    byte_length: int
    payload_sha256: str


class FiringMetadataValidator:
    """Check SDK metadata independently of payload storage and deployment."""

    __slots__ = ()

    def validate_payload_metadata(
        self, *, role: str, media_type: str, byte_length: int, payload_sha256: str
    ) -> None:
        """Check the SDK fields that can be validated without a payload body.

        Parameters
        ----------
        role, media_type
            Role token and canonical media type without parameters.
        byte_length, payload_sha256
            Declared inline byte count and lowercase SHA-256 spelling.

        Raises
        ------
        TypeError, ValueError
            Field types, grammar or byte bound violate the SDK profile.
        """
        _validation.validate_token(value=role, label="role")
        _validation.validate_media_type(value=media_type)
        _validation.validate_positive_int(
            value=byte_length,
            label="byte_length",
            maximum=_validation.MAX_INLINE_PAYLOAD_BYTES,
        )
        _validation.validate_sha256(value=payload_sha256, label="payload_sha256")

    def validate_result_codes(self, *, codes: tuple[str, ...], label: str) -> None:
        """Require the canonical nonempty reason or failure sequence.

        Parameters
        ----------
        codes
            Ordered SDK tokens for a failed or rejected firing.
        label
            Field name used in validation errors.

        Raises
        ------
        TypeError, ValueError
            Codes are malformed, duplicated, unordered or outside the bound.
        """
        if type(codes) is not tuple:
            raise TypeError(f"{label} must be a tuple")
        if not codes or len(codes) > _validation.MAX_REASON_COUNT:
            raise ValueError(
                f"{label} must contain 1..{_validation.MAX_REASON_COUNT} values"
            )
        code: str
        for code in codes:
            _validation.validate_token(value=code, label=label)
        if codes != tuple(sorted(set(codes))):
            raise ValueError(f"{label} must be unique and canonically sorted")


class FiringMetadataHasher:
    """Hash validated SDK fields in the fixed firing protocol order.

    These operations do not authorize a firing or validate a descriptor.
    """

    __slots__ = ()

    def request_digest(
        self,
        *,
        context: firing.WorkflowOccurrenceContext,
        binding: identities.WorkflowTransitionBindingIdentity,
        firer: identities.WorkflowFirerIdentity,
        inputs: tuple[PayloadDigestFields, ...],
    ) -> str:
        """Compute the SDK request SHA-256 without duplicating inline bodies.

        Parameters
        ----------
        context
            Validated SDK occurrence and attempt.
        binding, firer
            Transition binding and selected operation.
        inputs
            Input metadata in request order.

        Returns
        -------
        str
            Lowercase digest of the versioned request fields.
        """
        return _validation.semantic_sha256(
            domain="workflow-sdk-firing-request:1",
            value=[
                [
                    context.definition_identity.value,
                    context.net_instance_identity.value,
                    context.transition_identity.value,
                    context.predecessor_marking_identity.value,
                    context.predecessor_revision,
                    context.selected_binding_sha256,
                    context.occurrence_identity.value,
                    context.attempt_identity.value,
                    context.attempt_ordinal,
                ],
                binding.value,
                firer.value,
                inputs,
                sdk.WORKFLOW_SDK_VERSION,
            ],
        )

    def result_digest(
        self,
        *,
        outcome: str,
        request: identities.WorkflowFiringRequestIdentity,
        occurrence: identities.WorkflowOccurrenceIdentity,
        attempt: identities.WorkflowAttemptIdentity,
        firer: identities.WorkflowFirerIdentity,
        outputs: tuple[PayloadDigestFields, ...],
        evidence: tuple[PayloadDigestFields, ...],
        codes: tuple[str, ...],
    ) -> str:
        """Compute a digest in the exact SDK outcome domain.

        Parameters
        ----------
        outcome
            SDK wire label for success, rejection or failure.
        request, occurrence, attempt, firer
            Correlation fields from the original firing response.
        outputs, evidence
            Ordered metadata groups; outputs are success-only.
        codes
            Non-success tokens occupying the outputs position on the wire.

        Returns
        -------
        str
            Lowercase digest of the correlated result fields.

        Raises
        ------
        ValueError
            The outcome would omit supplied outputs or diagnostics.
        """
        if outcome == "succeeded":
            if codes:
                raise ValueError("success prohibits codes")
        elif outcome in ("failed", "rejected"):
            if outputs or not codes:
                raise ValueError("non-success requires codes and prohibits outputs")
        else:
            raise ValueError("unknown SDK firing outcome")
        return _validation.semantic_sha256(
            domain=f"workflow-sdk-firing-result-{outcome}:1",
            value=[
                outcome,
                request.value,
                occurrence.value,
                attempt.value,
                firer.value,
                outputs if outcome == "succeeded" else codes,
                evidence,
                sdk.WORKFLOW_SDK_VERSION,
            ],
        )
