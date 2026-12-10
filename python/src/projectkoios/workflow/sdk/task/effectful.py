"""Immutable effectful Task method implementation declarations."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .. import WORKFLOW_SDK_VERSION
from .._typed_record_values import (
    require_fields,
    require_integer,
    require_mapping,
    require_string,
)
from .._validation import (
    MAX_CONTRACTS,
    MAX_PAYLOAD_COUNT,
    MAX_REASON_COUNT,
    MAX_TEXT_BYTES,
    MAX_TOTAL_PAYLOAD_BYTES,
    unique,
    validate_ascii_text,
    validate_identity,
    validate_nonnegative_int,
    validate_sdk_version,
    validate_sha256,
    validate_token,
)
from ..payloads import WorkflowPayloadContract
from ._content_identity import content_identity

_DESCRIPTOR_PREFIX = (
    "projectkoios.workflow.effectful-task-method-implementation-descriptor:1:"
)
_MANIFEST_PREFIX = (
    "projectkoios.workflow.effectful-task-method-implementation-manifest:1:"
)


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodErrorContract(BaseTypedRecord):
    """Declare one closed typed failure from an effectful implementation."""

    error_code: str
    payload_contract: WorkflowPayloadContract

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_token(self.error_code, "error_code")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "error_code": self.error_code,
            "payload_contract": self.payload_contract,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={"error_code", "payload_contract"},
            label="effectful Task method error contract",
        )
        return cls(
            error_code=require_string(value=values["error_code"], label="error_code"),
            payload_contract=WorkflowPayloadContract.from_dict(
                require_mapping(
                    value=values["payload_contract"],
                    label="payload_contract",
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodImplementationBounds(BaseTypedRecord):
    """Bound one effectful implementation declaration and its outcomes."""

    maximum_input_count: int
    maximum_output_count: int
    maximum_error_count: int
    maximum_evidence_count: int
    maximum_input_bytes: int
    maximum_output_bytes: int
    maximum_error_bytes: int
    maximum_evidence_bytes: int
    maximum_total_bytes: int
    maximum_reason_count: int

    def __post_init__(self) -> None:
        super().__post_init__()
        for name in (
            "maximum_input_count",
            "maximum_output_count",
            "maximum_error_count",
            "maximum_evidence_count",
        ):
            value = getattr(self, name)
            validate_nonnegative_int(value, name)
            if value > MAX_PAYLOAD_COUNT:
                raise ValueError(f"{name} exceeds {MAX_PAYLOAD_COUNT}")
        for name in (
            "maximum_input_bytes",
            "maximum_output_bytes",
            "maximum_error_bytes",
            "maximum_evidence_bytes",
            "maximum_total_bytes",
        ):
            value = getattr(self, name)
            validate_nonnegative_int(value, name)
            if value > MAX_TOTAL_PAYLOAD_BYTES:
                raise ValueError(f"{name} exceeds {MAX_TOTAL_PAYLOAD_BYTES}")
        validate_nonnegative_int(self.maximum_reason_count, "maximum_reason_count")
        if self.maximum_reason_count > MAX_REASON_COUNT:
            raise ValueError(f"maximum_reason_count exceeds {MAX_REASON_COUNT}")
        if self.maximum_total_bytes < max(
            self.maximum_input_bytes,
            self.maximum_output_bytes + self.maximum_evidence_bytes,
            self.maximum_error_bytes + self.maximum_evidence_bytes,
        ):
            raise ValueError("maximum_total_bytes does not admit bounded outcomes")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "maximum_input_count": self.maximum_input_count,
            "maximum_output_count": self.maximum_output_count,
            "maximum_error_count": self.maximum_error_count,
            "maximum_evidence_count": self.maximum_evidence_count,
            "maximum_input_bytes": self.maximum_input_bytes,
            "maximum_output_bytes": self.maximum_output_bytes,
            "maximum_error_bytes": self.maximum_error_bytes,
            "maximum_evidence_bytes": self.maximum_evidence_bytes,
            "maximum_total_bytes": self.maximum_total_bytes,
            "maximum_reason_count": self.maximum_reason_count,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        names = {
            "maximum_input_count",
            "maximum_output_count",
            "maximum_error_count",
            "maximum_evidence_count",
            "maximum_input_bytes",
            "maximum_output_bytes",
            "maximum_error_bytes",
            "maximum_evidence_bytes",
            "maximum_total_bytes",
            "maximum_reason_count",
        }
        require_fields(
            values=values,
            expected=names,
            label="effectful Task method implementation bounds",
        )
        return cls(
            **{name: require_integer(value=values[name], label=name) for name in names}
        )


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodImplementationDescriptor(BaseTypedRecord):
    """Describe exact effectful semantics without an executable object."""

    content_identity: str = field(init=False)
    operation_name: str
    implementation_revision: str
    input_contracts: tuple[WorkflowPayloadContract, ...]
    output_contracts: tuple[WorkflowPayloadContract, ...]
    error_contracts: tuple[EffectfulTaskMethodErrorContract, ...]
    evidence_contracts: tuple[WorkflowPayloadContract, ...]
    bounds: EffectfulTaskMethodImplementationBounds
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_identity(self.operation_name, "operation_name")
        validate_identity(self.implementation_revision, "implementation_revision")
        for name in (
            "input_contracts",
            "output_contracts",
            "evidence_contracts",
        ):
            contracts = getattr(self, name)
            if len(contracts) > MAX_CONTRACTS:
                raise ValueError(f"{name} exceeds {MAX_CONTRACTS}")
            unique(tuple(item.role for item in contracts), f"{name} roles")
        if len(self.output_contracts) > 1:
            raise ValueError("output_contracts supports at most one Task result")
        if len(self.error_contracts) > MAX_CONTRACTS:
            raise ValueError(f"error_contracts exceeds {MAX_CONTRACTS}")
        error_codes = tuple(item.error_code for item in self.error_contracts)
        unique(error_codes, "error contract codes")
        if error_codes != tuple(sorted(error_codes)):
            raise ValueError("error contracts must use canonical code order")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        self._validate_bounds()
        object.__setattr__(
            self,
            "content_identity",
            content_identity(
                prefix=_DESCRIPTOR_PREFIX,
                values=self._identity_mapping(),
            ),
        )

    def _validate_bounds(self) -> None:
        bounds = self.bounds
        if len(self.input_contracts) > bounds.maximum_input_count:
            raise ValueError("input contracts exceed descriptor bounds")
        if len(self.output_contracts) > bounds.maximum_output_count:
            raise ValueError("output contracts exceed descriptor bounds")
        if len(self.error_contracts) > bounds.maximum_error_count:
            raise ValueError("error contracts exceed descriptor bounds")
        if len(self.evidence_contracts) > bounds.maximum_evidence_count:
            raise ValueError("evidence contracts exceed descriptor bounds")
        input_bytes = sum(item.maximum_byte_length for item in self.input_contracts)
        output_bytes = sum(item.maximum_byte_length for item in self.output_contracts)
        error_bytes = max(
            (
                item.payload_contract.maximum_byte_length
                for item in self.error_contracts
            ),
            default=0,
        )
        evidence_bytes = sum(
            item.maximum_byte_length for item in self.evidence_contracts
        )
        if input_bytes > bounds.maximum_input_bytes:
            raise ValueError("input contract bytes exceed descriptor bounds")
        if output_bytes > bounds.maximum_output_bytes:
            raise ValueError("output contract bytes exceed descriptor bounds")
        if error_bytes > bounds.maximum_error_bytes:
            raise ValueError("error contract bytes exceed descriptor bounds")
        if evidence_bytes > bounds.maximum_evidence_bytes:
            raise ValueError("evidence contract bytes exceed descriptor bounds")
        if (
            max(
                input_bytes,
                output_bytes + evidence_bytes,
                error_bytes + evidence_bytes,
            )
            > bounds.maximum_total_bytes
        ):
            raise ValueError("contract bytes exceed descriptor total bound")

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "operation_name": self.operation_name,
            "implementation_revision": self.implementation_revision,
            "input_contracts": self.input_contracts,
            "output_contracts": self.output_contracts,
            "error_contracts": self.error_contracts,
            "evidence_contracts": self.evidence_contracts,
            "bounds": self.bounds,
            "sdk_contract_version": self.sdk_contract_version,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "content_identity": self.content_identity,
            **self._identity_mapping(),
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "content_identity",
                "operation_name",
                "implementation_revision",
                "input_contracts",
                "output_contracts",
                "error_contracts",
                "evidence_contracts",
                "bounds",
                "sdk_contract_version",
            },
            label="effectful Task method implementation descriptor",
        )
        descriptor = cls(
            operation_name=require_string(
                value=values["operation_name"], label="operation_name"
            ),
            implementation_revision=require_string(
                value=values["implementation_revision"],
                label="implementation_revision",
            ),
            input_contracts=_payload_contracts(
                values["input_contracts"], "input_contracts"
            ),
            output_contracts=_payload_contracts(
                values["output_contracts"], "output_contracts"
            ),
            error_contracts=_error_contracts(values["error_contracts"]),
            evidence_contracts=_payload_contracts(
                values["evidence_contracts"], "evidence_contracts"
            ),
            bounds=EffectfulTaskMethodImplementationBounds.from_dict(
                require_mapping(value=values["bounds"], label="bounds")
            ),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )
        supplied = require_string(
            value=values["content_identity"], label="content_identity"
        )
        if descriptor.content_identity != supplied:
            raise ValueError("descriptor content identity differs from content")
        return descriptor


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodImplementationManifest(BaseTypedRecord):
    """Advertise immutable descriptors without executable implementations."""

    content_identity: str = field(init=False)
    package_name: str
    package_version: str
    distribution_sha256: str
    descriptors: tuple[EffectfulTaskMethodImplementationDescriptor, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_ascii_text(self.package_name, "package_name", MAX_TEXT_BYTES)
        validate_ascii_text(self.package_version, "package_version", MAX_TEXT_BYTES)
        validate_sha256(self.distribution_sha256, "distribution_sha256")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        if len(self.descriptors) > MAX_CONTRACTS:
            raise ValueError(f"descriptors exceeds {MAX_CONTRACTS}")
        identities = tuple(item.content_identity for item in self.descriptors)
        unique(identities, "descriptor content identities")
        if identities != tuple(sorted(identities)):
            raise ValueError("descriptors must be canonically ordered")
        object.__setattr__(
            self,
            "content_identity",
            content_identity(
                prefix=_MANIFEST_PREFIX,
                values=self._identity_mapping(),
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "package_name": self.package_name,
            "package_version": self.package_version,
            "distribution_sha256": self.distribution_sha256,
            "descriptors": self.descriptors,
            "sdk_contract_version": self.sdk_contract_version,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "content_identity": self.content_identity,
            **self._identity_mapping(),
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "content_identity",
                "package_name",
                "package_version",
                "distribution_sha256",
                "descriptors",
                "sdk_contract_version",
            },
            label="effectful Task method implementation manifest",
        )
        raw_descriptors = values["descriptors"]
        if type(raw_descriptors) is not tuple:
            raise TypeError("descriptors must be a tuple")
        manifest = cls(
            package_name=require_string(
                value=values["package_name"], label="package_name"
            ),
            package_version=require_string(
                value=values["package_version"], label="package_version"
            ),
            distribution_sha256=require_string(
                value=values["distribution_sha256"],
                label="distribution_sha256",
            ),
            descriptors=tuple(
                EffectfulTaskMethodImplementationDescriptor.from_dict(
                    require_mapping(value=item, label="descriptor")
                )
                for item in raw_descriptors
            ),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )
        supplied = require_string(
            value=values["content_identity"], label="content_identity"
        )
        if manifest.content_identity != supplied:
            raise ValueError("manifest content identity differs from content")
        return manifest


def _payload_contracts(
    value: SerializableValue,
    label: str,
) -> tuple[WorkflowPayloadContract, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(
        WorkflowPayloadContract.from_dict(
            require_mapping(value=item, label="payload contract")
        )
        for item in value
    )


def _error_contracts(
    value: SerializableValue,
) -> tuple[EffectfulTaskMethodErrorContract, ...]:
    if type(value) is not tuple:
        raise TypeError("error_contracts must be a tuple")
    return tuple(
        EffectfulTaskMethodErrorContract.from_dict(
            require_mapping(value=item, label="error contract")
        )
        for item in value
    )


__all__: tuple[str, ...] = ()
