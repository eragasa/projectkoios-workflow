"""Runtime-enforced pure firing records and nominal integration ABC."""

from __future__ import annotations

import annotationlib
import dataclasses
import inspect
import types
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from . import WORKFLOW_SDK_VERSION, firing_metadata

# Payloads use firing_metadata, whose annotations name this module. Look
# up payload classes only after all three modules have finished loading.
from . import payloads as payload_records
from ._typed_record_values import (
    require_fields,
    require_integer,
    require_mapping,
    require_string,
)
from ._validation import (
    MAX_CONTRACTS,
    MAX_PAYLOAD_COUNT,
    MAX_REASON_COUNT,
    MAX_TOTAL_PAYLOAD_BYTES,
    semantic_sha256,
    unique,
    validate_nonnegative_int,
    validate_sdk_version,
    validate_sha256,
    validate_token,
)
from .identities import (
    WorkflowAttemptIdentity,
    WorkflowDefinitionIdentity,
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowFiringRequestIdentity,
    WorkflowFiringResultIdentity,
    WorkflowMarkingIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowTransitionBindingIdentity,
    WorkflowTransitionIdentity,
)


@dataclass(frozen=True, slots=True)
class WorkflowFiringBounds(BaseTypedRecord):
    """Bound one pure firer's requests, results, evidence, and reasons."""

    maximum_input_count: int
    maximum_output_count: int
    maximum_evidence_count: int
    maximum_input_bytes: int
    maximum_output_bytes: int
    maximum_total_bytes: int
    maximum_reason_count: int

    def __post_init__(self) -> None:
        super().__post_init__()
        for name, maximum in (
            ("maximum_input_count", MAX_PAYLOAD_COUNT),
            ("maximum_output_count", MAX_PAYLOAD_COUNT),
            ("maximum_evidence_count", MAX_PAYLOAD_COUNT),
            ("maximum_input_bytes", MAX_TOTAL_PAYLOAD_BYTES),
            ("maximum_output_bytes", MAX_TOTAL_PAYLOAD_BYTES),
            ("maximum_total_bytes", MAX_TOTAL_PAYLOAD_BYTES),
            ("maximum_reason_count", MAX_REASON_COUNT),
        ):
            value = getattr(self, name)
            validate_nonnegative_int(value, name)
            if value > maximum:
                raise ValueError(f"{name} exceeds SDK hard limit {maximum}")
        if self.maximum_total_bytes < max(
            self.maximum_input_bytes,
            self.maximum_output_bytes,
        ):
            raise ValueError(
                "maximum_total_bytes must admit input and output byte bounds"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "maximum_input_count": self.maximum_input_count,
            "maximum_output_count": self.maximum_output_count,
            "maximum_evidence_count": self.maximum_evidence_count,
            "maximum_input_bytes": self.maximum_input_bytes,
            "maximum_output_bytes": self.maximum_output_bytes,
            "maximum_total_bytes": self.maximum_total_bytes,
            "maximum_reason_count": self.maximum_reason_count,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        fields = {
            "maximum_input_count",
            "maximum_output_count",
            "maximum_evidence_count",
            "maximum_input_bytes",
            "maximum_output_bytes",
            "maximum_total_bytes",
            "maximum_reason_count",
        }
        require_fields(values=values, expected=fields, label="firing bounds")
        return cls(
            **{name: require_integer(value=values[name], label=name) for name in fields}
        )


@dataclass(frozen=True, slots=True)
class WorkflowFirerDescriptor(BaseTypedRecord):
    """Describe one exact pure owner integration operation."""

    identity: WorkflowFirerIdentity
    implementation_identity: WorkflowFirerImplementationIdentity
    input_contracts: tuple[payload_records.WorkflowPayloadContract, ...]
    output_contracts: tuple[payload_records.WorkflowPayloadContract, ...]
    evidence_contracts: tuple[payload_records.WorkflowPayloadContract, ...]
    bounds: WorkflowFiringBounds
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self.identity) is not WorkflowFirerIdentity:
            raise TypeError("identity must be WorkflowFirerIdentity")
        if type(self.implementation_identity) is not (
            WorkflowFirerImplementationIdentity
        ):
            raise TypeError(
                "implementation_identity must be WorkflowFirerImplementationIdentity"
            )
        for name in (
            "input_contracts",
            "output_contracts",
            "evidence_contracts",
        ):
            contracts = getattr(self, name)
            _require_exact_tuple(
                contracts,
                payload_records.WorkflowPayloadContract,
                name,
                MAX_CONTRACTS,
            )
            roles = tuple(contract.role for contract in contracts)
            unique(roles, f"{name} roles")
        if type(self.bounds) is not WorkflowFiringBounds:
            raise TypeError("bounds must be WorkflowFiringBounds")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        if len(self.input_contracts) > self.bounds.maximum_input_count:
            raise ValueError("input contracts exceed descriptor bounds")
        if len(self.output_contracts) > self.bounds.maximum_output_count:
            raise ValueError("output contracts exceed descriptor bounds")
        if len(self.evidence_contracts) > self.bounds.maximum_evidence_count:
            raise ValueError("evidence contracts exceed descriptor bounds")
        input_bytes = sum(c.maximum_byte_length for c in self.input_contracts)
        output_bytes = sum(c.maximum_byte_length for c in self.output_contracts)
        evidence_bytes = sum(c.maximum_byte_length for c in self.evidence_contracts)
        if input_bytes > self.bounds.maximum_input_bytes:
            raise ValueError("input contract bytes exceed descriptor bounds")
        if output_bytes > self.bounds.maximum_output_bytes:
            raise ValueError("output contract bytes exceed descriptor bounds")
        if max(input_bytes, output_bytes + evidence_bytes) > (
            self.bounds.maximum_total_bytes
        ):
            raise ValueError("contract bytes exceed descriptor total bound")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "identity": self.identity.value,
            "implementation_identity": self.implementation_identity.value,
            "input_contracts": self.input_contracts,
            "output_contracts": self.output_contracts,
            "evidence_contracts": self.evidence_contracts,
            "bounds": self.bounds,
            "sdk_contract_version": self.sdk_contract_version,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "identity",
                "implementation_identity",
                "input_contracts",
                "output_contracts",
                "evidence_contracts",
                "bounds",
                "sdk_contract_version",
            },
            label="firer descriptor",
        )
        return cls(
            identity=WorkflowFirerIdentity(
                require_string(value=values["identity"], label="identity")
            ),
            implementation_identity=WorkflowFirerImplementationIdentity(
                require_string(
                    value=values["implementation_identity"],
                    label="implementation_identity",
                )
            ),
            input_contracts=_payload_contracts_from_value(
                value=values["input_contracts"], label="input_contracts"
            ),
            output_contracts=_payload_contracts_from_value(
                value=values["output_contracts"], label="output_contracts"
            ),
            evidence_contracts=_payload_contracts_from_value(
                value=values["evidence_contracts"], label="evidence_contracts"
            ),
            bounds=WorkflowFiringBounds.from_dict(
                require_mapping(value=values["bounds"], label="bounds")
            ),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )


@dataclass(frozen=True, slots=True)
class WorkflowOccurrenceContext(BaseTypedRecord):
    """Correlate one pure integration attempt to one selected CPN binding."""

    definition_identity: WorkflowDefinitionIdentity
    net_instance_identity: WorkflowNetInstanceIdentity
    transition_identity: WorkflowTransitionIdentity
    predecessor_marking_identity: WorkflowMarkingIdentity
    predecessor_revision: int
    selected_binding_sha256: str
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    attempt_ordinal: int

    def __post_init__(self) -> None:
        super().__post_init__()
        for name, expected in (
            ("definition_identity", WorkflowDefinitionIdentity),
            ("net_instance_identity", WorkflowNetInstanceIdentity),
            ("transition_identity", WorkflowTransitionIdentity),
            ("predecessor_marking_identity", WorkflowMarkingIdentity),
            ("occurrence_identity", WorkflowOccurrenceIdentity),
            ("attempt_identity", WorkflowAttemptIdentity),
        ):
            if type(getattr(self, name)) is not expected:
                raise TypeError(f"{name} must be {expected.__name__}")
        validate_nonnegative_int(self.predecessor_revision, "predecessor_revision")
        validate_sha256(self.selected_binding_sha256, "selected_binding_sha256")
        validate_nonnegative_int(self.attempt_ordinal, "attempt_ordinal")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "definition_identity": self.definition_identity.value,
            "net_instance_identity": self.net_instance_identity.value,
            "transition_identity": self.transition_identity.value,
            "predecessor_marking_identity": self.predecessor_marking_identity.value,
            "predecessor_revision": self.predecessor_revision,
            "selected_binding_sha256": self.selected_binding_sha256,
            "occurrence_identity": self.occurrence_identity.value,
            "attempt_identity": self.attempt_identity.value,
            "attempt_ordinal": self.attempt_ordinal,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "definition_identity",
                "net_instance_identity",
                "transition_identity",
                "predecessor_marking_identity",
                "predecessor_revision",
                "selected_binding_sha256",
                "occurrence_identity",
                "attempt_identity",
                "attempt_ordinal",
            },
            label="occurrence context",
        )
        return cls(
            definition_identity=WorkflowDefinitionIdentity(
                require_string(
                    value=values["definition_identity"], label="definition_identity"
                )
            ),
            net_instance_identity=WorkflowNetInstanceIdentity(
                require_string(
                    value=values["net_instance_identity"],
                    label="net_instance_identity",
                )
            ),
            transition_identity=WorkflowTransitionIdentity(
                require_string(
                    value=values["transition_identity"], label="transition_identity"
                )
            ),
            predecessor_marking_identity=WorkflowMarkingIdentity(
                require_string(
                    value=values["predecessor_marking_identity"],
                    label="predecessor_marking_identity",
                )
            ),
            predecessor_revision=require_integer(
                value=values["predecessor_revision"], label="predecessor_revision"
            ),
            selected_binding_sha256=require_string(
                value=values["selected_binding_sha256"],
                label="selected_binding_sha256",
            ),
            occurrence_identity=WorkflowOccurrenceIdentity(
                require_string(
                    value=values["occurrence_identity"], label="occurrence_identity"
                )
            ),
            attempt_identity=WorkflowAttemptIdentity(
                require_string(
                    value=values["attempt_identity"], label="attempt_identity"
                )
            ),
            attempt_ordinal=require_integer(
                value=values["attempt_ordinal"], label="attempt_ordinal"
            ),
        )


@dataclass(frozen=True, slots=True)
class WorkflowTransitionFirerBinding(BaseTypedRecord):
    """Bind one immutable Workflow transition to one advertised firer."""

    identity: WorkflowTransitionBindingIdentity = field(init=False)
    definition_identity: WorkflowDefinitionIdentity
    transition_identity: WorkflowTransitionIdentity
    firer_identity: WorkflowFirerIdentity
    input_roles: tuple[str, ...]
    output_roles: tuple[str, ...]
    binding_version: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self.definition_identity) is not WorkflowDefinitionIdentity:
            raise TypeError("definition_identity must be WorkflowDefinitionIdentity")
        if type(self.transition_identity) is not WorkflowTransitionIdentity:
            raise TypeError("transition_identity must be WorkflowTransitionIdentity")
        if type(self.firer_identity) is not WorkflowFirerIdentity:
            raise TypeError("firer_identity must be WorkflowFirerIdentity")
        for name in ("input_roles", "output_roles"):
            roles = getattr(self, name)
            if type(roles) is not tuple:
                raise TypeError(f"{name} must be a tuple")
            if len(roles) > MAX_PAYLOAD_COUNT:
                raise ValueError(f"{name} exceeds {MAX_PAYLOAD_COUNT} entries")
            for role in roles:
                validate_token(role, f"{name} role")
            unique(roles, name)
        validate_token(self.binding_version, "binding_version")
        object.__setattr__(
            self,
            "identity",
            WorkflowTransitionBindingIdentity(
                semantic_sha256(
                    "workflow-sdk-transition-firer-binding:1",
                    binding_state(self),
                )
            ),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "identity": self.identity.value,
            "definition_identity": self.definition_identity.value,
            "transition_identity": self.transition_identity.value,
            "firer_identity": self.firer_identity.value,
            "input_roles": self.input_roles,
            "output_roles": self.output_roles,
            "binding_version": self.binding_version,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "identity",
                "definition_identity",
                "transition_identity",
                "firer_identity",
                "input_roles",
                "output_roles",
                "binding_version",
            },
            label="transition firer binding",
        )
        value = cls(
            definition_identity=WorkflowDefinitionIdentity(
                require_string(
                    value=values["definition_identity"], label="definition_identity"
                )
            ),
            transition_identity=WorkflowTransitionIdentity(
                require_string(
                    value=values["transition_identity"], label="transition_identity"
                )
            ),
            firer_identity=WorkflowFirerIdentity(
                require_string(value=values["firer_identity"], label="firer_identity")
            ),
            input_roles=_strings_from_value(
                value=values["input_roles"], label="input_roles"
            ),
            output_roles=_strings_from_value(
                value=values["output_roles"], label="output_roles"
            ),
            binding_version=require_string(
                value=values["binding_version"], label="binding_version"
            ),
        )
        supplied = WorkflowTransitionBindingIdentity(
            require_string(value=values["identity"], label="identity")
        )
        if value.identity != supplied:
            raise ValueError("binding identity differs from semantic content")
        return value


@dataclass(frozen=True, slots=True)
class WorkflowFiringRequest(BaseTypedRecord):
    """Carry one exact bounded pure invocation to a registered firer."""

    identity: WorkflowFiringRequestIdentity = field(init=False)
    context: WorkflowOccurrenceContext
    binding_identity: WorkflowTransitionBindingIdentity
    firer_identity: WorkflowFirerIdentity
    inputs: tuple[payload_records.WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self.context) is not WorkflowOccurrenceContext:
            raise TypeError("context must be WorkflowOccurrenceContext")
        if type(self.binding_identity) is not WorkflowTransitionBindingIdentity:
            raise TypeError(
                "binding_identity must be WorkflowTransitionBindingIdentity"
            )
        if type(self.firer_identity) is not WorkflowFirerIdentity:
            raise TypeError("firer_identity must be WorkflowFirerIdentity")
        _require_exact_tuple(
            self.inputs,
            payload_records.WorkflowInlinePayload,
            "inputs",
            MAX_PAYLOAD_COUNT,
        )
        unique(tuple(value.role for value in self.inputs), "input roles")
        if sum(value.byte_length for value in self.inputs) > MAX_TOTAL_PAYLOAD_BYTES:
            raise ValueError("input bytes exceed SDK hard limit")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        object.__setattr__(
            self,
            "identity",
            WorkflowFiringRequestIdentity(
                value=firing_metadata.FiringMetadataHasher().request_digest(
                    context=self.context,
                    binding=self.binding_identity,
                    firer=self.firer_identity,
                    inputs=tuple(item.to_sdk_digest_fields() for item in self.inputs),
                )
            ),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "identity": self.identity.value,
            "context": self.context,
            "binding_identity": self.binding_identity.value,
            "firer_identity": self.firer_identity.value,
            "inputs": self.inputs,
            "sdk_contract_version": self.sdk_contract_version,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={
                "identity",
                "context",
                "binding_identity",
                "firer_identity",
                "inputs",
                "sdk_contract_version",
            },
            label="firing request",
        )
        value = cls(
            context=WorkflowOccurrenceContext.from_dict(
                require_mapping(value=values["context"], label="context")
            ),
            binding_identity=WorkflowTransitionBindingIdentity(
                require_string(
                    value=values["binding_identity"], label="binding_identity"
                )
            ),
            firer_identity=WorkflowFirerIdentity(
                require_string(value=values["firer_identity"], label="firer_identity")
            ),
            inputs=_payloads_from_value(value=values["inputs"], label="inputs"),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )
        supplied = WorkflowFiringRequestIdentity(
            require_string(value=values["identity"], label="identity")
        )
        if value.identity != supplied:
            raise ValueError("request identity differs from semantic content")
        return value


class WorkflowFiringResult(BaseTypedRecord, ABC):
    """Nominal base for the closed pure-firing result variants."""

    __slots__ = ()

    identity: WorkflowFiringResultIdentity
    request_identity: WorkflowFiringRequestIdentity
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    firer_identity: WorkflowFirerIdentity
    evidence: tuple[payload_records.WorkflowInlinePayload, ...]
    sdk_contract_version: str

    def _mapping(self) -> Mapping[str, SerializableValue]:
        raise TypeError("unsupported firing result type")

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        raise TypeError("unsupported firing result type")

    @classmethod
    @abstractmethod
    def _outcome(cls) -> str:
        """Return the private closed-variant discriminator."""


@dataclass(frozen=True, slots=True)
class WorkflowFiringSucceeded(WorkflowFiringResult):
    """Return correlated candidate outputs and evidence without firing the CPN."""

    identity: WorkflowFiringResultIdentity = field(init=False)
    request_identity: WorkflowFiringRequestIdentity
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    firer_identity: WorkflowFirerIdentity
    outputs: tuple[payload_records.WorkflowInlinePayload, ...]
    evidence: tuple[payload_records.WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        _validate_result_common(self)
        _require_payload_tuple(self.outputs, "outputs")
        _require_payload_tuple(self.evidence, "evidence")
        object.__setattr__(self, "identity", _result_identity("succeeded", self))

    @classmethod
    def _outcome(cls) -> str:
        return "succeeded"

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            **_result_common_mapping(self),
            "outcome": self._outcome(),
            "outputs": self.outputs,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={*_RESULT_COMMON_FIELDS, "outcome", "outputs"},
            label="firing succeeded",
        )
        _require_outcome(values=values, expected=cls._outcome())
        (
            request_identity,
            occurrence_identity,
            attempt_identity,
            firer_identity,
            evidence,
            sdk_contract_version,
        ) = _result_common_from_mapping(values)
        value = cls(
            request_identity=request_identity,
            occurrence_identity=occurrence_identity,
            attempt_identity=attempt_identity,
            firer_identity=firer_identity,
            outputs=_payloads_from_value(value=values["outputs"], label="outputs"),
            evidence=evidence,
            sdk_contract_version=sdk_contract_version,
        )
        _require_supplied_result_identity(values=values, result=value)
        return value


@dataclass(frozen=True, slots=True)
class WorkflowFiringRejected(WorkflowFiringResult):
    """Reject one pure request without producing candidate outputs."""

    identity: WorkflowFiringResultIdentity = field(init=False)
    request_identity: WorkflowFiringRequestIdentity
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    firer_identity: WorkflowFirerIdentity
    reason_codes: tuple[str, ...]
    evidence: tuple[payload_records.WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        _validate_result_common(self)
        firing_metadata.FiringMetadataValidator().validate_result_codes(
            codes=self.reason_codes, label="reason_codes"
        )
        _require_payload_tuple(self.evidence, "evidence")
        object.__setattr__(self, "identity", _result_identity("rejected", self))

    @classmethod
    def _outcome(cls) -> str:
        return "rejected"

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            **_result_common_mapping(self),
            "outcome": self._outcome(),
            "reason_codes": self.reason_codes,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={*_RESULT_COMMON_FIELDS, "outcome", "reason_codes"},
            label="firing rejected",
        )
        _require_outcome(values=values, expected=cls._outcome())
        (
            request_identity,
            occurrence_identity,
            attempt_identity,
            firer_identity,
            evidence,
            sdk_contract_version,
        ) = _result_common_from_mapping(values)
        value = cls(
            request_identity=request_identity,
            occurrence_identity=occurrence_identity,
            attempt_identity=attempt_identity,
            firer_identity=firer_identity,
            reason_codes=_strings_from_value(
                value=values["reason_codes"], label="reason_codes"
            ),
            evidence=evidence,
            sdk_contract_version=sdk_contract_version,
        )
        _require_supplied_result_identity(values=values, result=value)
        return value


@dataclass(frozen=True, slots=True)
class WorkflowFiringFailed(WorkflowFiringResult):
    """Report one known effect-free invocation failure."""

    identity: WorkflowFiringResultIdentity = field(init=False)
    request_identity: WorkflowFiringRequestIdentity
    occurrence_identity: WorkflowOccurrenceIdentity
    attempt_identity: WorkflowAttemptIdentity
    firer_identity: WorkflowFirerIdentity
    failure_codes: tuple[str, ...]
    evidence: tuple[payload_records.WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        _validate_result_common(self)
        firing_metadata.FiringMetadataValidator().validate_result_codes(
            codes=self.failure_codes, label="failure_codes"
        )
        _require_payload_tuple(self.evidence, "evidence")
        object.__setattr__(self, "identity", _result_identity("failed", self))

    @classmethod
    def _outcome(cls) -> str:
        return "failed"

    def _mapping(self) -> Mapping[str, SerializableValue]:
        return {
            **_result_common_mapping(self),
            "outcome": self._outcome(),
            "failure_codes": self.failure_codes,
        }

    @classmethod
    def from_mapping(cls, values: Mapping[str, SerializableValue]) -> Self:
        require_fields(
            values=values,
            expected={*_RESULT_COMMON_FIELDS, "outcome", "failure_codes"},
            label="firing failed",
        )
        _require_outcome(values=values, expected=cls._outcome())
        (
            request_identity,
            occurrence_identity,
            attempt_identity,
            firer_identity,
            evidence,
            sdk_contract_version,
        ) = _result_common_from_mapping(values)
        value = cls(
            request_identity=request_identity,
            occurrence_identity=occurrence_identity,
            attempt_identity=attempt_identity,
            firer_identity=firer_identity,
            failure_codes=_strings_from_value(
                value=values["failure_codes"], label="failure_codes"
            ),
            evidence=evidence,
            sdk_contract_version=sdk_contract_version,
        )
        _require_supplied_result_identity(values=values, result=value)
        return value


_ALLOWED_RESULT_TYPES = (
    WorkflowFiringSucceeded,
    WorkflowFiringRejected,
    WorkflowFiringFailed,
)
_RESULT_COMMON_FIELDS = {
    "identity",
    "request_identity",
    "occurrence_identity",
    "attempt_identity",
    "firer_identity",
    "evidence",
    "sdk_contract_version",
}


def _result_common_mapping(
    value: WorkflowFiringResult,
) -> dict[str, SerializableValue]:
    return {
        "identity": value.identity.value,
        "request_identity": value.request_identity.value,
        "occurrence_identity": value.occurrence_identity.value,
        "attempt_identity": value.attempt_identity.value,
        "firer_identity": value.firer_identity.value,
        "evidence": value.evidence,
        "sdk_contract_version": value.sdk_contract_version,
    }


def _result_common_from_mapping(
    values: Mapping[str, SerializableValue],
) -> tuple[
    WorkflowFiringRequestIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowAttemptIdentity,
    WorkflowFirerIdentity,
    tuple[payload_records.WorkflowInlinePayload, ...],
    str,
]:
    return (
        WorkflowFiringRequestIdentity(
            require_string(value=values["request_identity"], label="request_identity")
        ),
        WorkflowOccurrenceIdentity(
            require_string(
                value=values["occurrence_identity"], label="occurrence_identity"
            )
        ),
        WorkflowAttemptIdentity(
            require_string(value=values["attempt_identity"], label="attempt_identity")
        ),
        WorkflowFirerIdentity(
            require_string(value=values["firer_identity"], label="firer_identity")
        ),
        _payloads_from_value(value=values["evidence"], label="evidence"),
        require_string(
            value=values["sdk_contract_version"], label="sdk_contract_version"
        ),
    )


def _require_outcome(*, values: Mapping[str, SerializableValue], expected: str) -> None:
    outcome = require_string(value=values["outcome"], label="outcome")
    if outcome != expected:
        raise ValueError(f"outcome must be {expected}")


def _require_supplied_result_identity(
    *,
    values: Mapping[str, SerializableValue],
    result: WorkflowFiringResult,
) -> None:
    supplied = WorkflowFiringResultIdentity(
        require_string(value=values["identity"], label="identity")
    )
    if result.identity != supplied:
        raise ValueError("result identity differs from semantic content")


class Firer(ABC):
    """Runtime-enforced entry point for one registered pure integration."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "fire" in cls.__dict__:
            raise TypeError("Firer.fire is a non-overridable template method")

    @property
    @abstractmethod
    def descriptor(self) -> WorkflowFirerDescriptor:
        """Return the exact immutable descriptor for this firer."""

    class DeploymentError(Exception):
        """Bound dispatch could not prepare a verified owner call."""

    class InvocationError(Exception):
        """The prepared owner hook raised during bound dispatch."""

    class InvalidResultError(Exception):
        """The hook returned a result that failed bound SDK validation."""

    def fire(
        self,
        *,
        request: WorkflowFiringRequest,
        expected_descriptor: WorkflowFirerDescriptor,
    ) -> WorkflowFiringResult:
        """Validate and dispatch once against a single descriptor observation.

        Parameters
        ----------
        request
            Exact request for this pure integration.
        expected_descriptor
            Complete declaration selected by the caller independently of the
            live firer. Neither omission nor None enables unchecked dispatch.

        Returns
        -------
        WorkflowFiringResult
            Exact supported response correlated to this request.

        Raises
        ------
        Firer.DeploymentError
            Descriptor, input validation or hook preparation failed.
        Firer.InvocationError
            The prepared hook raised an ordinary exception.
        Firer.InvalidResultError
            The returned response violated the selected contract.
        """
        try:
            if type(request) is not WorkflowFiringRequest:
                raise TypeError("request must be WorkflowFiringRequest")
            if type(expected_descriptor) is not WorkflowFirerDescriptor:
                raise TypeError("expected an exact firer descriptor")
            descriptor: WorkflowFirerDescriptor = self.descriptor
            if type(descriptor) is not WorkflowFirerDescriptor:
                raise TypeError("descriptor must be WorkflowFirerDescriptor")
            if descriptor != expected_descriptor:
                raise ValueError("selected descriptor differs from deployment")
            if request.firer_identity != descriptor.identity:
                raise ValueError("request firer identity differs from descriptor")
            _validate_payload_sequence(
                payloads=request.inputs,
                contracts=descriptor.input_contracts,
                exact=True,
                label="inputs",
            )
            if len(request.inputs) > descriptor.bounds.maximum_input_count:
                raise ValueError("request input count exceeds descriptor bounds")
            input_bytes: int = sum(value.byte_length for value in request.inputs)
            if input_bytes > descriptor.bounds.maximum_input_bytes:
                raise ValueError("request input bytes exceed descriptor bounds")
            if input_bytes > descriptor.bounds.maximum_total_bytes:
                raise ValueError("request bytes exceed descriptor total bound")
            hook: Callable[..., WorkflowFiringResult] = self._fire
            Firer._check_bound_hook(self=self, hook=hook, request=request)
        except Exception:
            raise Firer.DeploymentError("could not prepare firing") from None

        # Only the call belongs here. A getter or result validator can raise
        # the same exception class without the owner having raised it.
        try:
            result: WorkflowFiringResult = hook(request=request)
        except Exception:
            raise Firer.InvocationError("owner invocation failed") from None

        try:
            if type(result) not in _ALLOWED_RESULT_TYPES:
                raise TypeError("firer returned an unsupported result type")
            _validate_result_correlation(
                descriptor=descriptor, request=request, result=result
            )
        except Exception:
            raise Firer.InvalidResultError("invalid firing result") from None
        return result

    def _check_bound_hook(
        self,
        *,
        hook: Callable[..., WorkflowFiringResult],
        request: WorkflowFiringRequest,
    ) -> None:
        """Check the actual synchronous call target without entering owner code.

        Parameters
        ----------
        hook, request
            Captured implementation method and the exact intended argument.

        Raises
        ------
        TypeError, ValueError
            The implementation cannot be verified for this call shape.
        """
        if (
            Firer not in type(self).__mro__
            or type(hook) is not types.MethodType
            or hook.__self__ is not self
            or type(hook.__func__) is not types.FunctionType
            or hasattr(hook.__func__, "__signature__")
            or hasattr(hook.__func__, "__text_signature__")
            or inspect.iscoroutinefunction(obj=hook)
            or inspect.isgeneratorfunction(obj=hook)
            or inspect.isasyncgenfunction(obj=hook)
        ):
            raise TypeError("expected a synchronous bound firing hook")
        inspect.signature(
            obj=hook.__func__,
            follow_wrapped=False,
            annotation_format=annotationlib.Format.STRING,
        ).bind(self, request=request)

    @abstractmethod
    def _fire(self, *, request: WorkflowFiringRequest) -> WorkflowFiringResult:
        """Implement one consumer-owned pure integration operation."""


def descriptor_state(value: WorkflowFirerDescriptor) -> list[object]:
    """Return private canonical descriptor semantic state."""
    return [
        value.identity.value,
        value.implementation_identity.value,
        [
            payload_records.payload_contract_state(value=item)
            for item in value.input_contracts
        ],
        [
            payload_records.payload_contract_state(value=item)
            for item in value.output_contracts
        ],
        [
            payload_records.payload_contract_state(value=item)
            for item in value.evidence_contracts
        ],
        bounds_state(value.bounds),
        value.sdk_contract_version,
    ]


def bounds_state(value: WorkflowFiringBounds) -> list[int]:
    """Return private canonical bounds state."""
    return [
        value.maximum_input_count,
        value.maximum_output_count,
        value.maximum_evidence_count,
        value.maximum_input_bytes,
        value.maximum_output_bytes,
        value.maximum_total_bytes,
        value.maximum_reason_count,
    ]


def binding_state(value: WorkflowTransitionFirerBinding) -> list[object]:
    """Return binding state excluding its derived identity."""
    return [
        value.definition_identity.value,
        value.transition_identity.value,
        value.firer_identity.value,
        list(value.input_roles),
        list(value.output_roles),
        value.binding_version,
    ]


def _result_identity(
    outcome: str,
    value: WorkflowFiringSucceeded | WorkflowFiringRejected | WorkflowFiringFailed,
) -> WorkflowFiringResultIdentity:
    """Project inline result bodies to the same SDK fields used by replay."""
    outputs: tuple[firing_metadata.PayloadDigestFields, ...] = ()
    codes: tuple[str, ...] = ()
    if type(value) is WorkflowFiringSucceeded:
        outputs = tuple(item.to_sdk_digest_fields() for item in value.outputs)
    elif type(value) is WorkflowFiringRejected:
        codes = value.reason_codes
    else:
        assert type(value) is WorkflowFiringFailed
        codes = value.failure_codes
    return WorkflowFiringResultIdentity(
        value=firing_metadata.FiringMetadataHasher().result_digest(
            outcome=outcome,
            request=value.request_identity,
            occurrence=value.occurrence_identity,
            attempt=value.attempt_identity,
            firer=value.firer_identity,
            outputs=outputs,
            evidence=tuple(item.to_sdk_digest_fields() for item in value.evidence),
            codes=codes,
        )
    )


def _payload_contracts_from_value(
    *, value: SerializableValue, label: str
) -> tuple[payload_records.WorkflowPayloadContract, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(
        payload_records.WorkflowPayloadContract.from_dict(
            require_mapping(value=item, label=f"{label} item")
        )
        for item in value
    )


def _payloads_from_value(
    *, value: SerializableValue, label: str
) -> tuple[payload_records.WorkflowInlinePayload, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(
        payload_records.WorkflowInlinePayload.from_dict(
            require_mapping(value=item, label=f"{label} item")
        )
        for item in value
    )


def _strings_from_value(*, value: SerializableValue, label: str) -> tuple[str, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(require_string(value=item, label=f"{label} item") for item in value)


def _validate_result_common(
    value: WorkflowFiringSucceeded | WorkflowFiringRejected | WorkflowFiringFailed,
) -> None:
    for name, expected in (
        ("request_identity", WorkflowFiringRequestIdentity),
        ("occurrence_identity", WorkflowOccurrenceIdentity),
        ("attempt_identity", WorkflowAttemptIdentity),
        ("firer_identity", WorkflowFirerIdentity),
    ):
        if type(getattr(value, name)) is not expected:
            raise TypeError(f"{name} must be {expected.__name__}")
    validate_sdk_version(value.sdk_contract_version, WORKFLOW_SDK_VERSION)


def _require_payload_tuple(values: object, label: str) -> None:
    _require_exact_tuple(
        values, payload_records.WorkflowInlinePayload, label, MAX_PAYLOAD_COUNT
    )
    assert type(values) is tuple
    unique(tuple(value.role for value in values), f"{label} roles")
    if sum(value.byte_length for value in values) > MAX_TOTAL_PAYLOAD_BYTES:
        raise ValueError(f"{label} bytes exceed SDK hard limit")


def _require_exact_tuple(
    values: object,
    item_type: type[object],
    label: str,
    maximum: int,
) -> None:
    if type(values) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(values) > maximum:
        raise ValueError(f"{label} exceeds {maximum} entries")
    if any(type(value) is not item_type for value in values):
        raise TypeError(f"{label} contains an invalid item type")


def _validate_payload_sequence(
    payloads: tuple[payload_records.WorkflowInlinePayload, ...],
    contracts: tuple[payload_records.WorkflowPayloadContract, ...],
    *,
    exact: bool,
    label: str,
) -> None:
    contract_by_role = {value.role: value for value in contracts}
    contract_positions = {value.role: index for index, value in enumerate(contracts)}
    positions: list[int] = []
    for payload in payloads:
        contract = contract_by_role.get(payload.role)
        if contract is None:
            raise ValueError(f"{label} contains unregistered role {payload.role}")
        if (
            payload.owner_identity != contract.owner_identity
            or payload.payload_type_identity != contract.payload_type_identity
            or payload.schema_identity != contract.schema_identity
            or payload.codec_identity != contract.codec_identity
            or payload.representation_identity != contract.representation_identity
            or payload.media_type != contract.media_type
        ):
            raise ValueError(f"{label} payload metadata differs from contract")
        if payload.byte_length > contract.maximum_byte_length:
            raise ValueError(f"{label} payload exceeds role byte bound")
        positions.append(contract_positions[payload.role])
    if positions != sorted(positions):
        raise ValueError(f"{label} roles differ from descriptor order")
    if exact and len(payloads) != len(contracts):
        raise ValueError(f"{label} must satisfy every declared contract")


def _validate_result_correlation(
    descriptor: WorkflowFirerDescriptor,
    request: WorkflowFiringRequest,
    result: WorkflowFiringResult,
) -> None:
    assert isinstance(result, _ALLOWED_RESULT_TYPES)
    if (
        result.request_identity != request.identity
        or result.occurrence_identity != request.context.occurrence_identity
        or result.attempt_identity != request.context.attempt_identity
        or result.firer_identity != descriptor.identity
        or result.sdk_contract_version != WORKFLOW_SDK_VERSION
    ):
        raise ValueError("firing result correlation differs from request")
    evidence = result.evidence
    _validate_payload_sequence(
        evidence,
        descriptor.evidence_contracts,
        exact=False,
        label="evidence",
    )
    if len(evidence) > descriptor.bounds.maximum_evidence_count:
        raise ValueError("result evidence count exceeds descriptor bounds")
    if type(result) is WorkflowFiringSucceeded:
        _validate_payload_sequence(
            result.outputs,
            descriptor.output_contracts,
            exact=True,
            label="outputs",
        )
        if len(result.outputs) > descriptor.bounds.maximum_output_count:
            raise ValueError("result output count exceeds descriptor bounds")
        output_bytes = sum(item.byte_length for item in result.outputs)
        if output_bytes > descriptor.bounds.maximum_output_bytes:
            raise ValueError("result output bytes exceed descriptor bounds")
    else:
        output_bytes = 0
        if type(result) is WorkflowFiringRejected:
            codes = result.reason_codes
        else:
            assert type(result) is WorkflowFiringFailed
            codes = result.failure_codes
        if len(codes) > descriptor.bounds.maximum_reason_count:
            raise ValueError("result codes exceed descriptor bounds")
    evidence_bytes = sum(item.byte_length for item in evidence)
    if output_bytes + evidence_bytes > descriptor.bounds.maximum_total_bytes:
        raise ValueError("result bytes exceed descriptor total bound")
    # The template already required an exact supported variant. Reconstruct
    # it to derive its init=False digest from the returned fields. Never
    # repair a damaged response or publish the reconstruction instead.
    if (
        type(result.identity) is not WorkflowFiringResultIdentity
        or type(result.identity.value) is not str
        or result.identity != dataclasses.replace(result).identity
    ):
        raise ValueError("result identity differs from semantic content")


__all__ = [
    "Firer",
    "WorkflowFirerDescriptor",
    "WorkflowFiringBounds",
    "WorkflowFiringFailed",
    "WorkflowFiringRejected",
    "WorkflowFiringRequest",
    "WorkflowFiringResult",
    "WorkflowFiringSucceeded",
    "WorkflowOccurrenceContext",
    "WorkflowTransitionFirerBinding",
]
