"""Payload contracts and references for the unreleased Task/Workflow candidate."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .._validation import validate_media_type
from ..identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from ._content_identity import content_identity
from ._task_contract_validation import (
    validate_candidate_contract_version,
    validate_json_media_type,
    validate_opaque_identity,
    validate_positive_signed_64,
)
from ._task_contract_validation import validate_sha256 as validate_candidate_sha256
from .identities import (
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowTaskPayloadContractIdentity,
)

_TASK_PAYLOAD_CONTRACT_PREFIX = "projectkoios.workflow.task-payload-contract:1:"
_DOMAIN_PAYLOAD_REFERENCE_PREFIX = "projectkoios.workflow.payload-reference:1:"


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskPayloadContract(BaseTypedRecord):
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
        super().__post_init__()
        _require_task_payload_identity_types(self)
        validate_media_type(self.media_type)
        validate_positive_signed_64(
            self.maximum_owner_byte_length,
            "maximum_owner_byte_length",
        )
        validate_candidate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskPayloadContractIdentity(
                content_identity(
                    prefix=_TASK_PAYLOAD_CONTRACT_PREFIX,
                    values=self._identity_mapping(),
                )
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "codec_identity": self.codec_identity.value,
            "contract_version": self.contract_version,
            "maximum_owner_byte_length": self.maximum_owner_byte_length,
            "media_type": self.media_type,
            "owner_identity": self.owner_identity.value,
            "payload_type_identity": self.payload_type_identity.value,
            "representation_identity": self.representation_identity.value,
            "schema_identity": self.schema_identity.value,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {"identity": self.identity.value, **self._identity_mapping()}

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        expected = {
            "identity",
            "codec_identity",
            "contract_version",
            "maximum_owner_byte_length",
            "media_type",
            "owner_identity",
            "payload_type_identity",
            "representation_identity",
            "schema_identity",
        }
        if set(values) != expected:
            raise ValueError("Task payload contract fields differ from the contract")
        identity = values["identity"]
        owner_identity = values["owner_identity"]
        payload_type_identity = values["payload_type_identity"]
        schema_identity = values["schema_identity"]
        codec_identity = values["codec_identity"]
        representation_identity = values["representation_identity"]
        media_type = values["media_type"]
        maximum = values["maximum_owner_byte_length"]
        contract_version = values["contract_version"]
        for name, item in (
            ("identity", identity),
            ("owner_identity", owner_identity),
            ("payload_type_identity", payload_type_identity),
            ("schema_identity", schema_identity),
            ("codec_identity", codec_identity),
            ("representation_identity", representation_identity),
            ("media_type", media_type),
            ("contract_version", contract_version),
        ):
            if type(item) is not str:
                raise TypeError(f"{name} must be a built-in str")
        if type(maximum) is not int:
            raise TypeError("maximum_owner_byte_length must be a built-in int")
        assert type(identity) is str
        assert type(owner_identity) is str
        assert type(payload_type_identity) is str
        assert type(schema_identity) is str
        assert type(codec_identity) is str
        assert type(representation_identity) is str
        assert type(media_type) is str
        assert type(contract_version) is str
        value = cls(
            owner_identity=WorkflowPayloadOwnerIdentity(owner_identity),
            payload_type_identity=WorkflowPayloadTypeIdentity(payload_type_identity),
            schema_identity=WorkflowPayloadSchemaIdentity(schema_identity),
            codec_identity=WorkflowPayloadCodecIdentity(codec_identity),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                representation_identity
            ),
            media_type=media_type,
            maximum_owner_byte_length=maximum,
            contract_version=contract_version,
        )
        if value.identity.value != identity:
            raise ValueError("Task payload contract identity differs from its content")
        return value


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDomainPayloadReference(BaseTypedRecord):
    """Retain one exact six-field immutable owner payload reference."""

    identity: WorkflowDomainPayloadReferenceIdentity = field(init=False)
    payload_identity: str
    schema_identity: WorkflowPayloadSchemaIdentity
    media_type: str
    sha256: str
    byte_size: int
    artifact_identity: str

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_opaque_identity(self.payload_identity, "payload_identity")
        if type(self.schema_identity) is not WorkflowPayloadSchemaIdentity:
            raise TypeError("schema_identity must be WorkflowPayloadSchemaIdentity")
        validate_json_media_type(self.media_type)
        validate_candidate_sha256(self.sha256, "sha256")
        validate_positive_signed_64(self.byte_size, "byte_size")
        validate_opaque_identity(self.artifact_identity, "artifact_identity")
        object.__setattr__(
            self,
            "identity",
            WorkflowDomainPayloadReferenceIdentity(
                content_identity(
                    prefix=_DOMAIN_PAYLOAD_REFERENCE_PREFIX,
                    values=self._identity_mapping(),
                )
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "artifact_identity": self.artifact_identity,
            "byte_size": self.byte_size,
            "media_type": self.media_type,
            "payload_identity": self.payload_identity,
            "schema_identity": self.schema_identity.value,
            "sha256": self.sha256,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {"identity": self.identity.value, **self._identity_mapping()}

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        expected = {
            "identity",
            "artifact_identity",
            "byte_size",
            "media_type",
            "payload_identity",
            "schema_identity",
            "sha256",
        }
        if set(values) != expected:
            raise ValueError("domain payload reference fields differ from the contract")
        identity = values["identity"]
        payload_identity = values["payload_identity"]
        schema_identity = values["schema_identity"]
        media_type = values["media_type"]
        sha256 = values["sha256"]
        byte_size = values["byte_size"]
        artifact_identity = values["artifact_identity"]
        for name, item in (
            ("identity", identity),
            ("payload_identity", payload_identity),
            ("schema_identity", schema_identity),
            ("media_type", media_type),
            ("sha256", sha256),
            ("artifact_identity", artifact_identity),
        ):
            if type(item) is not str:
                raise TypeError(f"{name} must be a built-in str")
        if type(byte_size) is not int:
            raise TypeError("byte_size must be a built-in int")
        assert type(identity) is str
        assert type(payload_identity) is str
        assert type(schema_identity) is str
        assert type(media_type) is str
        assert type(sha256) is str
        assert type(artifact_identity) is str
        value = cls(
            payload_identity=payload_identity,
            schema_identity=WorkflowPayloadSchemaIdentity(schema_identity),
            media_type=media_type,
            sha256=sha256,
            byte_size=byte_size,
            artifact_identity=artifact_identity,
        )
        if value.identity.value != identity:
            raise ValueError(
                "domain payload reference identity differs from its content"
            )
        return value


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


__all__: tuple[str, ...] = ()
