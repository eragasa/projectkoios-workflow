"""Bounded inline owner payload contracts for the Workflow SDK alpha."""

from __future__ import annotations

import base64
import binascii
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from . import firing_metadata
from ._typed_record_values import (
    require_fields,
    require_integer,
    require_string,
)
from ._validation import (
    MAX_INLINE_PAYLOAD_BYTES,
    validate_media_type,
    validate_positive_int,
    validate_sha256,
    validate_token,
)
from .identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)


@dataclass(frozen=True, slots=True)
class WorkflowPayloadContract(BaseTypedRecord):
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
        super().__post_init__()
        validate_token(self.role, "role")
        _require_payload_identity_types(self)
        validate_media_type(self.media_type)
        validate_positive_int(
            self.maximum_byte_length,
            "maximum_byte_length",
            MAX_INLINE_PAYLOAD_BYTES,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "role": self.role,
            "owner_identity": self.owner_identity.value,
            "payload_type_identity": self.payload_type_identity.value,
            "schema_identity": self.schema_identity.value,
            "codec_identity": self.codec_identity.value,
            "representation_identity": self.representation_identity.value,
            "media_type": self.media_type,
            "maximum_byte_length": self.maximum_byte_length,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "role",
                "owner_identity",
                "payload_type_identity",
                "schema_identity",
                "codec_identity",
                "representation_identity",
                "media_type",
                "maximum_byte_length",
            },
            label="payload contract",
        )
        return cls(
            role=require_string(value=values["role"], label="role"),
            owner_identity=WorkflowPayloadOwnerIdentity(
                require_string(value=values["owner_identity"], label="owner_identity")
            ),
            payload_type_identity=WorkflowPayloadTypeIdentity(
                require_string(
                    value=values["payload_type_identity"],
                    label="payload_type_identity",
                )
            ),
            schema_identity=WorkflowPayloadSchemaIdentity(
                require_string(value=values["schema_identity"], label="schema_identity")
            ),
            codec_identity=WorkflowPayloadCodecIdentity(
                require_string(value=values["codec_identity"], label="codec_identity")
            ),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                require_string(
                    value=values["representation_identity"],
                    label="representation_identity",
                )
            ),
            media_type=require_string(value=values["media_type"], label="media_type"),
            maximum_byte_length=require_integer(
                value=values["maximum_byte_length"],
                label="maximum_byte_length",
            ),
        )


@dataclass(frozen=True, slots=True)
class WorkflowInlinePayload(BaseTypedRecord):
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
        super().__post_init__()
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

    def to_sdk_digest_fields(self) -> firing_metadata.PayloadDigestFields:
        """Project validated inline content to its ordered SDK hash inputs.

        Returns
        -------
        PayloadDigestFields
            Role, format and content metadata, never the inline bytes.
        """
        return firing_metadata.PayloadDigestFields(
            role=self.role,
            owner=self.owner_identity.value,
            payload_type=self.payload_type_identity.value,
            schema=self.schema_identity.value,
            codec=self.codec_identity.value,
            representation=self.representation_identity.value,
            media_type=self.media_type,
            byte_length=self.byte_length,
            payload_sha256=self.payload_sha256,
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "role": self.role,
            "owner_identity": self.owner_identity.value,
            "payload_type_identity": self.payload_type_identity.value,
            "schema_identity": self.schema_identity.value,
            "codec_identity": self.codec_identity.value,
            "representation_identity": self.representation_identity.value,
            "media_type": self.media_type,
            "payload_base64": base64.b64encode(self.payload).decode("ascii"),
            "byte_length": self.byte_length,
            "payload_sha256": self.payload_sha256,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "role",
                "owner_identity",
                "payload_type_identity",
                "schema_identity",
                "codec_identity",
                "representation_identity",
                "media_type",
                "payload_base64",
                "byte_length",
                "payload_sha256",
            },
            label="inline payload",
        )
        encoded = require_string(value=values["payload_base64"], label="payload_base64")
        try:
            payload = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError("payload_base64 must be strict Base64") from error
        if base64.b64encode(payload).decode("ascii") != encoded:
            raise ValueError("payload_base64 must be canonical Base64")
        return cls(
            role=require_string(value=values["role"], label="role"),
            owner_identity=WorkflowPayloadOwnerIdentity(
                require_string(value=values["owner_identity"], label="owner_identity")
            ),
            payload_type_identity=WorkflowPayloadTypeIdentity(
                require_string(
                    value=values["payload_type_identity"],
                    label="payload_type_identity",
                )
            ),
            schema_identity=WorkflowPayloadSchemaIdentity(
                require_string(value=values["schema_identity"], label="schema_identity")
            ),
            codec_identity=WorkflowPayloadCodecIdentity(
                require_string(value=values["codec_identity"], label="codec_identity")
            ),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                require_string(
                    value=values["representation_identity"],
                    label="representation_identity",
                )
            ),
            media_type=require_string(value=values["media_type"], label="media_type"),
            payload=payload,
            byte_length=require_integer(
                value=values["byte_length"], label="byte_length"
            ),
            payload_sha256=require_string(
                value=values["payload_sha256"], label="payload_sha256"
            ),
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


__all__ = ["WorkflowInlinePayload", "WorkflowPayloadContract"]
