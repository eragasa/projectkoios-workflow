"""Private canonical state codecs for the Task/Workflow contract candidate."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

from ._task_contract_validation import MAX_TASK_CONTRACT_DOCUMENT_BYTES
from .identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)

if TYPE_CHECKING:
    from .payloads import WorkflowDomainPayloadReference, WorkflowTaskPayloadContract

_TASK_PAYLOAD_CONTRACT_PREFIX = "projectkoios.workflow.task-payload-contract:1:"
_DOMAIN_PAYLOAD_REFERENCE_PREFIX = "projectkoios.workflow.payload-reference:1:"
_TASK_PAYLOAD_CONTRACT_KEYS = {
    "codec_identity",
    "contract_version",
    "maximum_owner_byte_length",
    "media_type",
    "owner_identity",
    "payload_type_identity",
    "representation_identity",
    "schema_identity",
}
_DOMAIN_PAYLOAD_REFERENCE_KEYS = {
    "artifact_identity",
    "byte_size",
    "media_type",
    "payload_identity",
    "schema_identity",
    "sha256",
}


def task_payload_contract_semantic_bytes(
    *,
    owner_identity: str,
    payload_type_identity: str,
    schema_identity: str,
    codec_identity: str,
    representation_identity: str,
    media_type: str,
    maximum_owner_byte_length: int,
    contract_version: str,
) -> bytes:
    """Encode exact identity-bearing Task payload-contract semantic state."""
    return _dump(
        {
            "codec_identity": codec_identity,
            "contract_version": contract_version,
            "maximum_owner_byte_length": maximum_owner_byte_length,
            "media_type": media_type,
            "owner_identity": owner_identity,
            "payload_type_identity": payload_type_identity,
            "representation_identity": representation_identity,
            "schema_identity": schema_identity,
        },
        ensure_ascii=True,
    )


def task_payload_contract_identity_value(semantic_bytes: bytes) -> str:
    """Derive the exact domain-prefixed Task payload-contract identity."""
    _require_canonical_input_bytes(semantic_bytes, "semantic_bytes")
    return _TASK_PAYLOAD_CONTRACT_PREFIX + hashlib.sha256(semantic_bytes).hexdigest()


def domain_payload_reference_bytes(
    *,
    payload_identity: str,
    schema_identity: str,
    media_type: str,
    sha256: str,
    byte_size: int,
    artifact_identity: str,
) -> bytes:
    """Encode the exact accepted six-field payload-reference profile."""
    return _dump(
        {
            "artifact_identity": artifact_identity,
            "byte_size": byte_size,
            "media_type": media_type,
            "payload_identity": payload_identity,
            "schema_identity": schema_identity,
            "sha256": sha256,
        },
        ensure_ascii=False,
    )


def domain_payload_reference_identity_value(reference_bytes: bytes) -> str:
    """Derive the exact domain-prefixed six-field reference identity."""
    _require_canonical_input_bytes(reference_bytes, "reference_bytes")
    return (
        _DOMAIN_PAYLOAD_REFERENCE_PREFIX + hashlib.sha256(reference_bytes).hexdigest()
    )


def encode_task_payload_contract_semantic(
    value: WorkflowTaskPayloadContract,
) -> bytes:
    """Encode one validated Task payload contract without its derived identity."""
    return task_payload_contract_semantic_bytes(
        owner_identity=value.owner_identity.value,
        payload_type_identity=value.payload_type_identity.value,
        schema_identity=value.schema_identity.value,
        codec_identity=value.codec_identity.value,
        representation_identity=value.representation_identity.value,
        media_type=value.media_type,
        maximum_owner_byte_length=value.maximum_owner_byte_length,
        contract_version=value.contract_version,
    )


def decode_task_payload_contract_semantic(
    payload: bytes,
) -> WorkflowTaskPayloadContract:
    """Strictly decode private Task payload-contract semantic bytes."""
    item = _load_closed(payload, _TASK_PAYLOAD_CONTRACT_KEYS, "payload contract")
    from .payloads import WorkflowTaskPayloadContract

    value = WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity(
            _string_field(item, "owner_identity")
        ),
        payload_type_identity=WorkflowPayloadTypeIdentity(
            _string_field(item, "payload_type_identity")
        ),
        schema_identity=WorkflowPayloadSchemaIdentity(
            _string_field(item, "schema_identity")
        ),
        codec_identity=WorkflowPayloadCodecIdentity(
            _string_field(item, "codec_identity")
        ),
        representation_identity=WorkflowPayloadRepresentationIdentity(
            _string_field(item, "representation_identity")
        ),
        media_type=_string_field(item, "media_type"),
        maximum_owner_byte_length=_integer_field(item, "maximum_owner_byte_length"),
        contract_version=_string_field(item, "contract_version"),
    )
    _require_canonical(encode_task_payload_contract_semantic(value), payload)
    return value


def encode_domain_payload_reference(value: WorkflowDomainPayloadReference) -> bytes:
    """Encode one validated six-field domain payload reference."""
    return domain_payload_reference_bytes(
        payload_identity=value.payload_identity,
        schema_identity=value.schema_identity.value,
        media_type=value.media_type,
        sha256=value.sha256,
        byte_size=value.byte_size,
        artifact_identity=value.artifact_identity,
    )


def decode_domain_payload_reference(payload: bytes) -> WorkflowDomainPayloadReference:
    """Strictly decode exact six-field domain payload-reference bytes."""
    item = _load_closed(payload, _DOMAIN_PAYLOAD_REFERENCE_KEYS, "payload reference")
    from .payloads import WorkflowDomainPayloadReference

    value = WorkflowDomainPayloadReference(
        payload_identity=_string_field(item, "payload_identity"),
        schema_identity=WorkflowPayloadSchemaIdentity(
            _string_field(item, "schema_identity")
        ),
        media_type=_string_field(item, "media_type"),
        sha256=_string_field(item, "sha256"),
        byte_size=_integer_field(item, "byte_size"),
        artifact_identity=_string_field(item, "artifact_identity"),
    )
    _require_canonical(encode_domain_payload_reference(value), payload)
    return value


def _dump(value: dict[str, object], *, ensure_ascii: bool) -> bytes:
    payload = json.dumps(
        value,
        ensure_ascii=ensure_ascii,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    if len(payload) > MAX_TASK_CONTRACT_DOCUMENT_BYTES:
        raise ValueError(
            f"canonical document exceeds {MAX_TASK_CONTRACT_DOCUMENT_BYTES} bytes"
        )
    return payload


def _load_closed(
    payload: bytes,
    expected_keys: set[str],
    label: str,
) -> dict[str, object]:
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_TASK_CONTRACT_DOCUMENT_BYTES:
        raise ValueError(
            f"payload must contain 1..{MAX_TASK_CONTRACT_DOCUMENT_BYTES} bytes"
        )
    if payload.startswith(b"\xef\xbb\xbf"):
        raise ValueError("payload must not contain a UTF-8 BOM")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("payload must be valid UTF-8") from error
    value = json.loads(
        text,
        object_pairs_hook=_object_pairs,
        parse_constant=_reject_json_constant,
    )
    if type(value) is not dict:
        raise TypeError(f"{label} must be an object")
    actual = set(value)
    if actual != expected_keys:
        missing = sorted(expected_keys - actual)
        extra = sorted(actual - expected_keys)
        raise ValueError(f"{label} keys differ; missing={missing}, extra={extra}")
    return value


def _object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _reject_json_constant(value: str) -> object:
    raise ValueError(f"unsupported JSON constant: {value}")


def _string_field(value: dict[str, object], field: str) -> str:
    item = value[field]
    if type(item) is not str:
        raise TypeError(f"{field} must be a string")
    return item


def _integer_field(value: dict[str, object], field: str) -> int:
    item = value[field]
    if type(item) is not int:
        raise TypeError(f"{field} must be an integer")
    return item


def _require_canonical(encoded: bytes, supplied: bytes) -> None:
    if encoded != supplied:
        raise ValueError("payload is not the exact canonical encoding")


def _require_canonical_input_bytes(value: object, label: str) -> bytes:
    if type(value) is not bytes:
        raise TypeError(f"{label} must be built-in bytes")
    if not value or len(value) > MAX_TASK_CONTRACT_DOCUMENT_BYTES:
        raise ValueError(
            f"{label} must contain 1..{MAX_TASK_CONTRACT_DOCUMENT_BYTES} bytes"
        )
    return value
