"""Body-free SDK payload metadata for pure Workflow records."""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.serialization import records
from projectkoios.workflow.execution.pure.durable import _field_reader
from projectkoios.workflow.sdk import firing_metadata, identities
from projectkoios.workflow.sdk import payloads as sdk_payloads

__all__ = ("PayloadMetadata",)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class PayloadMetadata(records.BaseTypedRecord):
    """Retain ordered SDK payload metadata without retaining body bytes.

    Parameters
    ----------
    role
        Unique role within one input, output or evidence group.
    owner_id
        Owner namespace for this representation.
    payload_type_id
        Owner payload type.
    schema_id
        Schema required of an admitted reference.
    codec_id
        Owner codec identifier, never a callable.
    representation_id
        Immutable representation identifier.
    media_type
        SDK media type without parameters.
    byte_length
        Positive length of the unavailable body in bytes.
    payload_sha256
        Lowercase digest of the unavailable body.
    """

    role: str
    owner_id: identities.WorkflowPayloadOwnerIdentity
    payload_type_id: identities.WorkflowPayloadTypeIdentity
    schema_id: identities.WorkflowPayloadSchemaIdentity
    codec_id: identities.WorkflowPayloadCodecIdentity
    representation_id: identities.WorkflowPayloadRepresentationIdentity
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
        if type(self.owner_id) is not identities.WorkflowPayloadOwnerIdentity:
            raise TypeError("owner_id must be exact")
        if (
            type(self.payload_type_id)
            is not identities.WorkflowPayloadTypeIdentity
        ):
            raise TypeError("payload_type_id must be exact")
        if type(self.schema_id) is not identities.WorkflowPayloadSchemaIdentity:
            raise TypeError("schema_id must be exact")
        if type(self.codec_id) is not identities.WorkflowPayloadCodecIdentity:
            raise TypeError("codec_id must be exact")
        if (
            type(self.representation_id)
            is not identities.WorkflowPayloadRepresentationIdentity
        ):
            raise TypeError("representation_id must be exact")
        firing_metadata.FiringMetadataValidator().validate_payload_metadata(
            role=self.role,
            media_type=self.media_type,
            byte_length=self.byte_length,
            payload_sha256=self.payload_sha256,
        )

    @classmethod
    def from_payload(
        cls, *, payload: sdk_payloads.WorkflowInlinePayload
    ) -> Self:
        """Project exactly the metadata used by the SDK semantic preimage.

        Parameters
        ----------
        payload
            Validated inline SDK payload, used only during projection.

        Returns
        -------
        Self
            Payload metadata in the original role.
        """
        if type(payload) is not sdk_payloads.WorkflowInlinePayload:
            raise TypeError("expected exact SDK payload")
        return cls(
            role=payload.role,
            owner_id=payload.owner_identity,
            payload_type_id=payload.payload_type_identity,
            schema_id=payload.schema_identity,
            codec_id=payload.codec_identity,
            representation_id=payload.representation_identity,
            media_type=payload.media_type,
            byte_length=payload.byte_length,
            payload_sha256=payload.payload_sha256,
        )

    def to_sdk_digest_fields(self) -> firing_metadata.PayloadDigestFields:
        """Project retained metadata to exactly the SDK hashing order.

        Returns
        -------
        PayloadDigestFields
            The same ordered fields as an inline payload, without its body.
        """
        return firing_metadata.PayloadDigestFields(
            role=self.role,
            owner=self.owner_id.value,
            payload_type=self.payload_type_id.value,
            schema=self.schema_id.value,
            codec=self.codec_id.value,
            representation=self.representation_id.value,
            media_type=self.media_type,
            byte_length=self.byte_length,
            payload_sha256=self.payload_sha256,
        )

    @classmethod
    def validate_payload_limits_and_roles(
        cls, *, metadata: tuple[PayloadMetadata, ...]
    ) -> None:
        """Bound a single SDK role group independently of other groups.

        Parameters
        ----------
        metadata
            Ordered inputs, outputs or evidence.

        Raises
        ------
        TypeError, ValueError
            A record has the wrong type, roles repeat or a bound is exceeded.
        """
        if len(metadata) > firing_metadata.MAX_PAYLOAD_COUNT:
            raise ValueError("payload count exceeds SDK bound")
        if any(type(item) is not cls for item in metadata):
            raise TypeError("expected exact payload metadata")
        if len({item.role for item in metadata}) != len(metadata):
            raise ValueError("duplicate role")
        if (
            sum(item.byte_length for item in metadata)
            > firing_metadata.MAX_TOTAL_PAYLOAD_BYTES
        ):
            raise ValueError("aggregate payload bytes exceed SDK bound")

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return closed typed state for Mothership serialization."""
        return {
            "role": self.role,
            "owner_identity": self.owner_id.value,
            "payload_type_identity": self.payload_type_id.value,
            "schema_identity": self.schema_id.value,
            "codec_identity": self.codec_id.value,
            "representation_identity": self.representation_id.value,
            "media_type": self.media_type,
            "byte_length": self.byte_length,
            "payload_sha256": self.payload_sha256,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the closed PayloadMetadata state.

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
        )
        return cls(
            role=fields.read_string(name="role"),
            owner_id=identities.WorkflowPayloadOwnerIdentity(
                value=fields.read_string(name="owner_identity")
            ),
            payload_type_id=identities.WorkflowPayloadTypeIdentity(
                value=fields.read_string(name="payload_type_identity")
            ),
            schema_id=identities.WorkflowPayloadSchemaIdentity(
                value=fields.read_string(name="schema_identity")
            ),
            codec_id=identities.WorkflowPayloadCodecIdentity(
                value=fields.read_string(name="codec_identity")
            ),
            representation_id=identities.WorkflowPayloadRepresentationIdentity(
                value=fields.read_string(name="representation_identity")
            ),
            media_type=fields.read_string(name="media_type"),
            byte_length=fields.read_integer(name="byte_length"),
            payload_sha256=fields.read_string(name="payload_sha256"),
        )
