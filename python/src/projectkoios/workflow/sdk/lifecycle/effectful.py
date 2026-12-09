"""Immutable effectful Task method intent and outcome records."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.enums import StrWireEnum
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
    MAX_PAYLOAD_COUNT,
    MAX_REASON_COUNT,
    MAX_TOTAL_PAYLOAD_BYTES,
    unique,
    validate_identity,
    validate_nonnegative_int,
    validate_sdk_version,
    validate_token,
)
from ..payloads import WorkflowInlinePayload, WorkflowPayloadContract
from ..task._content_identity import content_identity
from ..task.effectful import EffectfulTaskMethodImplementationDescriptor

_INTENT_PREFIX = "projectkoios.workflow.effectful-task-method-intent:1:"
_OUTCOME_PREFIX = "projectkoios.workflow.effectful-task-method-outcome:1:"


class EffectfulTaskMethodOutcomeKind(StrWireEnum):
    """Closed effectful attempt outcomes with explicit uncertainty."""

    REJECTED_BEFORE_EFFECT = "REJECTED_BEFORE_EFFECT"
    KNOWN_NOT_APPLIED = "KNOWN_NOT_APPLIED"
    SUCCEEDED = "SUCCEEDED"
    FAILED_AFTER_APPLY = "FAILED_AFTER_APPLY"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodIntent(BaseTypedRecord):
    """Retain one exact host-independent effectful attempt intent."""

    content_identity: str = field(init=False)
    binding_content_identity: str
    occurrence_identifier: str
    attempt_identifier: str
    attempt_ordinal: int
    inputs: tuple[WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_identity(
            self.binding_content_identity,
            "binding_content_identity",
        )
        validate_identity(self.occurrence_identifier, "occurrence_identifier")
        validate_identity(self.attempt_identifier, "attempt_identifier")
        validate_nonnegative_int(self.attempt_ordinal, "attempt_ordinal")
        if len(self.inputs) > MAX_PAYLOAD_COUNT:
            raise ValueError(f"inputs exceeds {MAX_PAYLOAD_COUNT}")
        unique(tuple(item.role for item in self.inputs), "input roles")
        if sum(item.byte_length for item in self.inputs) > MAX_TOTAL_PAYLOAD_BYTES:
            raise ValueError("input bytes exceed SDK hard limit")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        object.__setattr__(
            self,
            "content_identity",
            content_identity(
                prefix=_INTENT_PREFIX,
                values=self._identity_mapping(),
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "binding_content_identity": self.binding_content_identity,
            "occurrence_identifier": self.occurrence_identifier,
            "attempt_identifier": self.attempt_identifier,
            "attempt_ordinal": self.attempt_ordinal,
            "inputs": self.inputs,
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
                "binding_content_identity",
                "occurrence_identifier",
                "attempt_identifier",
                "attempt_ordinal",
                "inputs",
                "sdk_contract_version",
            },
            label="effectful Task method intent",
        )
        intent = cls(
            binding_content_identity=require_string(
                value=values["binding_content_identity"],
                label="binding_content_identity",
            ),
            occurrence_identifier=require_string(
                value=values["occurrence_identifier"],
                label="occurrence_identifier",
            ),
            attempt_identifier=require_string(
                value=values["attempt_identifier"],
                label="attempt_identifier",
            ),
            attempt_ordinal=require_integer(
                value=values["attempt_ordinal"],
                label="attempt_ordinal",
            ),
            inputs=_payloads(values["inputs"], "inputs"),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )
        _require_content_identity(values=values, value=intent)
        return intent


@dataclass(frozen=True, slots=True)
class EffectfulTaskMethodOutcome(BaseTypedRecord):
    """Retain one exact correlated outcome for an effectful attempt."""

    content_identity: str = field(init=False)
    intent_content_identity: str
    occurrence_identifier: str
    attempt_identifier: str
    kind: EffectfulTaskMethodOutcomeKind
    outputs: tuple[WorkflowInlinePayload, ...]
    error_code: str | None
    error_payload: WorkflowInlinePayload | None
    reason_codes: tuple[str, ...]
    evidence: tuple[WorkflowInlinePayload, ...]
    sdk_contract_version: str = WORKFLOW_SDK_VERSION

    def __post_init__(self) -> None:
        super().__post_init__()
        validate_identity(
            self.intent_content_identity,
            "intent_content_identity",
        )
        validate_identity(self.occurrence_identifier, "occurrence_identifier")
        validate_identity(self.attempt_identifier, "attempt_identifier")
        if len(self.outputs) > MAX_PAYLOAD_COUNT:
            raise ValueError(f"outputs exceeds {MAX_PAYLOAD_COUNT}")
        if len(self.evidence) > MAX_PAYLOAD_COUNT:
            raise ValueError(f"evidence exceeds {MAX_PAYLOAD_COUNT}")
        unique(tuple(item.role for item in self.outputs), "output roles")
        unique(tuple(item.role for item in self.evidence), "evidence roles")
        if len(self.reason_codes) > MAX_REASON_COUNT:
            raise ValueError(f"reason_codes exceeds {MAX_REASON_COUNT}")
        for reason_code in self.reason_codes:
            validate_token(reason_code, "reason_code")
        unique(self.reason_codes, "reason_codes")
        if self.reason_codes != tuple(sorted(self.reason_codes)):
            raise ValueError("reason_codes must use canonical order")
        if self.error_code is not None:
            validate_token(self.error_code, "error_code")
        self._validate_variant()
        total_bytes = sum(item.byte_length for item in self.outputs)
        total_bytes += sum(item.byte_length for item in self.evidence)
        total_bytes += (
            self.error_payload.byte_length if self.error_payload is not None else 0
        )
        if total_bytes > MAX_TOTAL_PAYLOAD_BYTES:
            raise ValueError("outcome bytes exceed SDK hard limit")
        validate_sdk_version(self.sdk_contract_version, WORKFLOW_SDK_VERSION)
        object.__setattr__(
            self,
            "content_identity",
            content_identity(
                prefix=_OUTCOME_PREFIX,
                values=self._identity_mapping(),
            ),
        )

    def _validate_variant(self) -> None:
        if self.kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED:
            if (
                self.error_code is not None
                or self.error_payload is not None
                or self.reason_codes
            ):
                raise ValueError("SUCCEEDED must not contain error or reason values")
            return
        if self.kind is EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY:
            if (
                self.outputs
                or self.error_code is None
                or self.error_payload is None
                or self.reason_codes
            ):
                raise ValueError("FAILED_AFTER_APPLY requires one typed error only")
            return
        if (
            self.outputs
            or self.error_code is not None
            or self.error_payload is not None
        ):
            raise ValueError(
                "non-success effectful outcome must not contain result values"
            )
        if not self.reason_codes:
            raise ValueError("non-success effectful outcome requires a reason code")

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        return {
            "intent_content_identity": self.intent_content_identity,
            "occurrence_identifier": self.occurrence_identifier,
            "attempt_identifier": self.attempt_identifier,
            "kind": self.kind.to_wire(),
            "outputs": self.outputs,
            "error_code": self.error_code,
            "error_payload": self.error_payload,
            "reason_codes": self.reason_codes,
            "evidence": self.evidence,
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
                "intent_content_identity",
                "occurrence_identifier",
                "attempt_identifier",
                "kind",
                "outputs",
                "error_code",
                "error_payload",
                "reason_codes",
                "evidence",
                "sdk_contract_version",
            },
            label="effectful Task method outcome",
        )
        error_code_value = values["error_code"]
        if error_code_value is not None and type(error_code_value) is not str:
            raise TypeError("error_code must be a built-in str or None")
        error_payload_value = values["error_payload"]
        outcome = cls(
            intent_content_identity=require_string(
                value=values["intent_content_identity"],
                label="intent_content_identity",
            ),
            occurrence_identifier=require_string(
                value=values["occurrence_identifier"],
                label="occurrence_identifier",
            ),
            attempt_identifier=require_string(
                value=values["attempt_identifier"],
                label="attempt_identifier",
            ),
            kind=EffectfulTaskMethodOutcomeKind.from_wire(
                require_string(value=values["kind"], label="kind")
            ),
            outputs=_payloads(values["outputs"], "outputs"),
            error_code=error_code_value,
            error_payload=(
                None
                if error_payload_value is None
                else WorkflowInlinePayload.from_dict(
                    require_mapping(
                        value=error_payload_value,
                        label="error_payload",
                    )
                )
            ),
            reason_codes=_strings(values["reason_codes"], "reason_codes"),
            evidence=_payloads(values["evidence"], "evidence"),
            sdk_contract_version=require_string(
                value=values["sdk_contract_version"],
                label="sdk_contract_version",
            ),
        )
        _require_content_identity(values=values, value=outcome)
        return outcome


def construct_effectful_task_method_intent(
    *,
    descriptor: EffectfulTaskMethodImplementationDescriptor,
    binding_content_identity: str,
    occurrence_identifier: str,
    attempt_identifier: str,
    attempt_ordinal: int,
    inputs: tuple[WorkflowInlinePayload, ...],
) -> EffectfulTaskMethodIntent:
    """Construct one intent after exact descriptor-input validation."""
    _validate_payload_tuple(
        payloads=inputs,
        contracts=descriptor.input_contracts,
        label="inputs",
    )
    if len(inputs) > descriptor.bounds.maximum_input_count:
        raise ValueError("inputs exceed descriptor count bound")
    input_bytes = sum(item.byte_length for item in inputs)
    if (
        input_bytes > descriptor.bounds.maximum_input_bytes
        or input_bytes > descriptor.bounds.maximum_total_bytes
    ):
        raise ValueError("inputs exceed descriptor byte bounds")
    return EffectfulTaskMethodIntent(
        binding_content_identity=binding_content_identity,
        occurrence_identifier=occurrence_identifier,
        attempt_identifier=attempt_identifier,
        attempt_ordinal=attempt_ordinal,
        inputs=inputs,
    )


def validate_effectful_task_method_outcome(
    *,
    descriptor: EffectfulTaskMethodImplementationDescriptor,
    intent: EffectfulTaskMethodIntent,
    outcome: EffectfulTaskMethodOutcome,
) -> None:
    """Validate exact intent correlation and descriptor-compatible outcomes."""
    if outcome.intent_content_identity != intent.content_identity:
        raise ValueError("outcome intent correlation differs from intent")
    if outcome.occurrence_identifier != intent.occurrence_identifier:
        raise ValueError("outcome occurrence correlation differs from intent")
    if outcome.attempt_identifier != intent.attempt_identifier:
        raise ValueError("outcome attempt correlation differs from intent")
    _validate_payload_tuple(
        payloads=intent.inputs,
        contracts=descriptor.input_contracts,
        label="inputs",
    )
    _validate_payload_tuple(
        payloads=outcome.evidence,
        contracts=descriptor.evidence_contracts,
        label="evidence",
    )
    if outcome.kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED:
        _validate_payload_tuple(
            payloads=outcome.outputs,
            contracts=descriptor.output_contracts,
            label="outputs",
        )
    elif outcome.kind is EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY:
        error_contract = next(
            (
                item
                for item in descriptor.error_contracts
                if item.error_code == outcome.error_code
            ),
            None,
        )
        if error_contract is None or outcome.error_payload is None:
            raise ValueError("outcome error is not declared by the descriptor")
        _validate_payload(
            payload=outcome.error_payload,
            contract=error_contract.payload_contract,
            label="error_payload",
        )
    output_bytes = sum(item.byte_length for item in outcome.outputs)
    error_bytes = (
        outcome.error_payload.byte_length if outcome.error_payload is not None else 0
    )
    evidence_bytes = sum(item.byte_length for item in outcome.evidence)
    bounds = descriptor.bounds
    if (
        len(outcome.outputs) > bounds.maximum_output_count
        or len(outcome.evidence) > bounds.maximum_evidence_count
        or len(outcome.reason_codes) > bounds.maximum_reason_count
        or output_bytes > bounds.maximum_output_bytes
        or error_bytes > bounds.maximum_error_bytes
        or evidence_bytes > bounds.maximum_evidence_bytes
        or max(
            output_bytes + evidence_bytes,
            error_bytes + evidence_bytes,
        )
        > bounds.maximum_total_bytes
    ):
        raise ValueError("outcome exceeds descriptor bounds")


def effectful_task_method_success_payload(
    *,
    descriptor: EffectfulTaskMethodImplementationDescriptor,
    intent: EffectfulTaskMethodIntent,
    outcome: EffectfulTaskMethodOutcome,
) -> WorkflowInlinePayload | None:
    """Return the validated success payload, or ``None`` for unit success."""
    validate_effectful_task_method_outcome(
        descriptor=descriptor,
        intent=intent,
        outcome=outcome,
    )
    if outcome.kind is not EffectfulTaskMethodOutcomeKind.SUCCEEDED:
        raise ValueError("only SUCCEEDED may supply the declared CPN result")
    return outcome.outputs[0] if outcome.outputs else None


def effectful_task_method_outcome_blocks_automatic_redispatch(
    outcome: EffectfulTaskMethodOutcome,
) -> bool:
    """Return whether this outcome prohibits automatic replacement dispatch."""
    return outcome.kind not in {
        EffectfulTaskMethodOutcomeKind.REJECTED_BEFORE_EFFECT,
        EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
    }


def _validate_payload_tuple(
    *,
    payloads: tuple[WorkflowInlinePayload, ...],
    contracts: tuple[WorkflowPayloadContract, ...],
    label: str,
) -> None:
    if len(payloads) != len(contracts):
        raise ValueError(f"{label} count differs from the descriptor")
    if tuple(item.role for item in payloads) != tuple(item.role for item in contracts):
        raise ValueError(f"{label} role order differs from the descriptor")
    for payload, contract in zip(payloads, contracts, strict=True):
        _validate_payload(payload=payload, contract=contract, label=label)


def _validate_payload(
    *,
    payload: WorkflowInlinePayload,
    contract: WorkflowPayloadContract,
    label: str,
) -> None:
    if (
        payload.role != contract.role
        or payload.owner_identity != contract.owner_identity
        or payload.payload_type_identity != contract.payload_type_identity
        or payload.schema_identity != contract.schema_identity
        or payload.codec_identity != contract.codec_identity
        or payload.representation_identity != contract.representation_identity
        or payload.media_type != contract.media_type
        or payload.byte_length > contract.maximum_byte_length
    ):
        raise ValueError(f"{label} payload differs from the descriptor contract")


def _payloads(
    value: SerializableValue,
    label: str,
) -> tuple[WorkflowInlinePayload, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(
        WorkflowInlinePayload.from_dict(
            require_mapping(value=item, label="inline payload")
        )
        for item in value
    )


def _strings(value: SerializableValue, label: str) -> tuple[str, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(require_string(value=item, label=label) for item in value)


def _require_content_identity(
    *,
    values: Mapping[str, SerializableValue],
    value: EffectfulTaskMethodIntent | EffectfulTaskMethodOutcome,
) -> None:
    supplied = require_string(
        value=values["content_identity"],
        label="content_identity",
    )
    if value.content_identity != supplied:
        raise ValueError("content identity differs from semantic content")


__all__: tuple[str, ...] = ()
