"""Bounded inline owner payload contracts for the Workflow SDK alpha."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from ._candidate_no_pickle import CandidateNoPickle
from ._task_contract_serialization import (
    domain_payload_reference_bytes,
    domain_payload_reference_identity_value,
    task_payload_contract_identity_value,
    task_payload_contract_semantic_bytes,
)
from ._task_contract_validation import (
    validate_candidate_contract_version,
    validate_json_media_type,
    validate_opaque_identity,
    validate_positive_signed_64,
)
from ._task_contract_validation import (
    validate_sha256 as validate_candidate_sha256,
)
from ._validation import (
    MAX_INLINE_PAYLOAD_BYTES,
    validate_media_type,
    validate_positive_int,
    validate_sha256,
    validate_token,
)
from .identities import (
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTaskPayloadContractIdentity,
)


@dataclass(frozen=True, slots=True)
class WorkflowPayloadContract:
    """Declare one exact bounded owner payload role and representation."""

    role: str
    owner_identity: WorkflowPayloadOwnerIdentity
    payload_type_identity: WorkflowPayloadTypeIdentity
    schema_identity: WorkflowPayloadSchemaIdentity
    codec_identity: WorkflowPayloadCodecIdentity
    representation_identity: WorkflowPayloadRepresentationIdentity
    media_type: str
    maximum_byte_length: int

    def __post_init__(self) -> None:
        validate_token(self.role, "role")
        _require_payload_identity_types(self)
        validate_media_type(self.media_type)
        validate_positive_int(
            self.maximum_byte_length,
            "maximum_byte_length",
            MAX_INLINE_PAYLOAD_BYTES,
        )


@dataclass(frozen=True, slots=True)
class WorkflowInlinePayload:
    """Carry one bounded canonical owner payload as exact inline bytes."""

    role: str
    owner_identity: WorkflowPayloadOwnerIdentity
    payload_type_identity: WorkflowPayloadTypeIdentity
    schema_identity: WorkflowPayloadSchemaIdentity
    codec_identity: WorkflowPayloadCodecIdentity
    representation_identity: WorkflowPayloadRepresentationIdentity
    media_type: str
    payload: bytes
    byte_length: int
    payload_sha256: str

    def __post_init__(self) -> None:
        validate_token(self.role, "role")
        _require_payload_identity_types(self)
        validate_media_type(self.media_type)
        if type(self.payload) is not bytes:
            raise TypeError("payload must be built-in bytes")
        if not self.payload or len(self.payload) > MAX_INLINE_PAYLOAD_BYTES:
            raise ValueError(
                f"payload must contain 1..{MAX_INLINE_PAYLOAD_BYTES} bytes"
            )
        if type(self.byte_length) is not int:
            raise TypeError("byte_length must be a built-in int")
        if self.byte_length != len(self.payload):
            raise ValueError("byte_length differs from payload")
        validate_sha256(self.payload_sha256, "payload_sha256")
        if self.payload_sha256 != hashlib.sha256(self.payload).hexdigest():
            raise ValueError("payload_sha256 differs from payload")


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskPayloadContract(CandidateNoPickle):
    """Declare one role-free transport-neutral Task payload candidate."""

    identity: WorkflowTaskPayloadContractIdentity = field(init=False)
    owner_identity: WorkflowPayloadOwnerIdentity
    payload_type_identity: WorkflowPayloadTypeIdentity
    schema_identity: WorkflowPayloadSchemaIdentity
    codec_identity: WorkflowPayloadCodecIdentity
    representation_identity: WorkflowPayloadRepresentationIdentity
    media_type: str
    maximum_owner_byte_length: int
    contract_version: str

    def __post_init__(self) -> None:
        _require_task_payload_identity_types(self)
        validate_media_type(self.media_type)
        validate_positive_signed_64(
            self.maximum_owner_byte_length,
            "maximum_owner_byte_length",
        )
        validate_candidate_contract_version(self.contract_version)
        semantic_bytes = task_payload_contract_semantic_bytes(
            owner_identity=self.owner_identity.value,
            payload_type_identity=self.payload_type_identity.value,
            schema_identity=self.schema_identity.value,
            codec_identity=self.codec_identity.value,
            representation_identity=self.representation_identity.value,
            media_type=self.media_type,
            maximum_owner_byte_length=self.maximum_owner_byte_length,
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskPayloadContractIdentity(
                task_payload_contract_identity_value(semantic_bytes)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDomainPayloadReference(CandidateNoPickle):
    """Retain one exact six-field immutable owner payload reference."""

    payload_identity: str
    schema_identity: WorkflowPayloadSchemaIdentity
    media_type: str
    sha256: str
    byte_size: int
    artifact_identity: str

    def __post_init__(self) -> None:
        validate_opaque_identity(self.payload_identity, "payload_identity")
        if type(self.schema_identity) is not WorkflowPayloadSchemaIdentity:
            raise TypeError("schema_identity must be WorkflowPayloadSchemaIdentity")
        validate_json_media_type(self.media_type)
        validate_candidate_sha256(self.sha256, "sha256")
        validate_positive_signed_64(self.byte_size, "byte_size")
        validate_opaque_identity(self.artifact_identity, "artifact_identity")
        self._canonical_bytes()

    @property
    def identity(self) -> WorkflowDomainPayloadReferenceIdentity:
        """Return the identity of the exact six retained fields."""
        return WorkflowDomainPayloadReferenceIdentity(
            domain_payload_reference_identity_value(self._canonical_bytes())
        )

    def _canonical_bytes(self) -> bytes:
        return domain_payload_reference_bytes(
            payload_identity=self.payload_identity,
            schema_identity=self.schema_identity.value,
            media_type=self.media_type,
            sha256=self.sha256,
            byte_size=self.byte_size,
            artifact_identity=self.artifact_identity,
        )


def _require_payload_identity_types(
    value: WorkflowPayloadContract | WorkflowInlinePayload,
) -> None:
    expected = (
        ("owner_identity", WorkflowPayloadOwnerIdentity),
        ("payload_type_identity", WorkflowPayloadTypeIdentity),
        ("schema_identity", WorkflowPayloadSchemaIdentity),
        ("codec_identity", WorkflowPayloadCodecIdentity),
        ("representation_identity", WorkflowPayloadRepresentationIdentity),
    )
    for field_name, field_type in expected:
        if type(getattr(value, field_name)) is not field_type:
            raise TypeError(f"{field_name} must be {field_type.__name__}")


def _require_task_payload_identity_types(
    value: WorkflowTaskPayloadContract,
) -> None:
    expected = (
        ("owner_identity", WorkflowPayloadOwnerIdentity),
        ("payload_type_identity", WorkflowPayloadTypeIdentity),
        ("schema_identity", WorkflowPayloadSchemaIdentity),
        ("codec_identity", WorkflowPayloadCodecIdentity),
        ("representation_identity", WorkflowPayloadRepresentationIdentity),
    )
    for field_name, field_type in expected:
        if type(getattr(value, field_name)) is not field_type:
            raise TypeError(f"{field_name} must be {field_type.__name__}")


def payload_contract_state(value: WorkflowPayloadContract) -> list[object]:
    """Return private canonical semantic state for one payload contract."""
    return [
        value.role,
        value.owner_identity.value,
        value.payload_type_identity.value,
        value.schema_identity.value,
        value.codec_identity.value,
        value.representation_identity.value,
        value.media_type,
        value.maximum_byte_length,
    ]


def payload_state(value: WorkflowInlinePayload) -> list[object]:
    """Return private canonical semantic state excluding inline byte duplication."""
    return [
        value.role,
        value.owner_identity.value,
        value.payload_type_identity.value,
        value.schema_identity.value,
        value.codec_identity.value,
        value.representation_identity.value,
        value.media_type,
        value.byte_length,
        value.payload_sha256,
    ]


__all__ = ["WorkflowInlinePayload", "WorkflowPayloadContract"]
