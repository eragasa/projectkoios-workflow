"""Bounded adapters over Project Koios typed-record serialization."""

from __future__ import annotations

from collections.abc import Mapping

from projectkoios.serialization.mapping_json import TypedJsonMappingDeserializer
from projectkoios.serialization.typed_values import SerializableValue

from ._typed_record_values import require_fields, require_string
from ._validation import MAX_DOCUMENT_BYTES
from .firing import (
    WorkflowFirerDescriptor,
    WorkflowFiringFailed,
    WorkflowFiringRejected,
    WorkflowFiringRequest,
    WorkflowFiringResult,
    WorkflowFiringSucceeded,
    WorkflowTransitionFirerBinding,
)
from .integration import WorkflowIntegrationManifest


class WorkflowFirerDescriptorJsonCodec:
    """Adapt a firer descriptor to its standard typed-record JSON methods."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowFirerDescriptorJsonCodec is not subclassable")

    def encode(self, value: WorkflowFirerDescriptor) -> bytes:
        if type(value) is not WorkflowFirerDescriptor:
            raise TypeError("value must be WorkflowFirerDescriptor")
        return value.to_json()

    def decode(self, payload: bytes) -> WorkflowFirerDescriptor:
        _require_bounded_payload(payload)
        return WorkflowFirerDescriptor.from_json(payload)


class WorkflowTransitionFirerBindingJsonCodec:
    """Adapt a transition binding to standard typed-record JSON methods."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowTransitionFirerBindingJsonCodec is not subclassable")

    def encode(self, value: WorkflowTransitionFirerBinding) -> bytes:
        if type(value) is not WorkflowTransitionFirerBinding:
            raise TypeError("value must be WorkflowTransitionFirerBinding")
        return value.to_json()

    def decode(self, payload: bytes) -> WorkflowTransitionFirerBinding:
        _require_bounded_payload(payload)
        return WorkflowTransitionFirerBinding.from_json(payload)


class WorkflowFiringRequestJsonCodec:
    """Adapt a firing request to standard typed-record JSON methods."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowFiringRequestJsonCodec is not subclassable")

    def encode(self, value: WorkflowFiringRequest) -> bytes:
        if type(value) is not WorkflowFiringRequest:
            raise TypeError("value must be WorkflowFiringRequest")
        return value.to_json()

    def decode(self, payload: bytes) -> WorkflowFiringRequest:
        _require_bounded_payload(payload)
        return WorkflowFiringRequest.from_json(payload)


class WorkflowFiringResultJsonCodec:
    """Decode the closed firing-result union from standard typed JSON."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowFiringResultJsonCodec is not subclassable")

    def encode(self, value: WorkflowFiringResult) -> bytes:
        if type(value) not in (
            WorkflowFiringSucceeded,
            WorkflowFiringRejected,
            WorkflowFiringFailed,
        ):
            raise TypeError("value must be an exact Workflow firing result")
        return value.to_json()

    def decode(self, payload: bytes) -> WorkflowFiringResult:
        _require_bounded_payload(payload)
        values = TypedJsonMappingDeserializer().deserialize(payload)
        require_fields(
            values=values,
            expected={
                "identity",
                "request_identity",
                "occurrence_identity",
                "attempt_identity",
                "firer_identity",
                "evidence",
                "sdk_contract_version",
                "outcome",
                *_variant_fields(values),
            },
            label="firing result",
        )
        outcome = require_string(value=values["outcome"], label="outcome")
        result_type: type[WorkflowFiringResult]
        if outcome == "succeeded":
            result_type = WorkflowFiringSucceeded
        elif outcome == "rejected":
            result_type = WorkflowFiringRejected
        elif outcome == "failed":
            result_type = WorkflowFiringFailed
        else:
            raise ValueError("unsupported firing result outcome")
        return result_type.from_dict(values)


class WorkflowIntegrationManifestJsonCodec:
    """Adapt an integration manifest to standard typed-record JSON methods."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowIntegrationManifestJsonCodec is not subclassable")

    def encode(self, value: WorkflowIntegrationManifest) -> bytes:
        if type(value) is not WorkflowIntegrationManifest:
            raise TypeError("value must be WorkflowIntegrationManifest")
        return value.to_json()

    def decode(self, payload: bytes) -> WorkflowIntegrationManifest:
        _require_bounded_payload(payload)
        return WorkflowIntegrationManifest.from_json(payload)


def _variant_fields(values: Mapping[str, SerializableValue]) -> set[str]:
    outcome = require_string(value=values.get("outcome"), label="outcome")
    if outcome == "succeeded":
        return {"outputs"}
    if outcome == "rejected":
        return {"reason_codes"}
    if outcome == "failed":
        return {"failure_codes"}
    raise ValueError("unsupported firing result outcome")


def _require_bounded_payload(payload: bytes) -> None:
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_DOCUMENT_BYTES:
        raise ValueError(f"payload must contain 1..{MAX_DOCUMENT_BYTES} bytes")


__all__ = [
    "WorkflowFirerDescriptorJsonCodec",
    "WorkflowFiringRequestJsonCodec",
    "WorkflowFiringResultJsonCodec",
    "WorkflowIntegrationManifestJsonCodec",
    "WorkflowTransitionFirerBindingJsonCodec",
]
