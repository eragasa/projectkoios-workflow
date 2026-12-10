"""Private bounded canonical JSON primitives for child Workflow run records."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from projectkoios.serialization.mapping_json import (
    TypedJsonMappingDeserializer,
    TypedJsonMappingSerializer,
)
from projectkoios.serialization.typed_values import SerializableValue

MAX_CHILD_RUN_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_CHILD_RUN_DOCUMENT_DEPTH = 16

type JsonValue = (
    None
    | bool
    | int
    | float
    | str
    | list[JsonValue]
    | tuple[JsonValue, ...]
    | dict[str, JsonValue]
)
type JsonObject = dict[str, JsonValue]

_TYPED_JSON_SERIALIZER = TypedJsonMappingSerializer()
_TYPED_JSON_DESERIALIZER = TypedJsonMappingDeserializer()


def dump_json(value: JsonObject) -> bytes:
    """Encode one exact bounded canonical JSON object."""
    validate_json_depth(value)
    payload = _TYPED_JSON_SERIALIZER.serialize(
        cast(Mapping[str, SerializableValue], value)
    )
    if not payload or len(payload) > MAX_CHILD_RUN_DOCUMENT_BYTES:
        raise ValueError("canonical document violates child-run byte bound")
    return payload


def load_json(payload: bytes) -> JsonObject:
    """Load one exact bounded JSON object without coercion."""
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_CHILD_RUN_DOCUMENT_BYTES:
        raise ValueError("payload violates child-run document byte bound")
    try:
        value = cast(JsonObject, dict(_TYPED_JSON_DESERIALIZER.deserialize(payload)))
    except UnicodeDecodeError as error:
        raise ValueError("payload must be valid UTF-8") from error
    validate_json_depth(value)
    _reject_floats(value)
    return value


def validate_json_depth(value: JsonValue, depth: int = 1) -> None:
    """Reject JSON-compatible state beyond the child-run depth bound."""
    if depth > MAX_CHILD_RUN_DOCUMENT_DEPTH:
        raise ValueError("document exceeds maximum JSON depth")
    if type(value) is dict:
        for nested in value.values():
            validate_json_depth(nested, depth + 1)
    elif type(value) is list or type(value) is tuple:
        for nested in value:
            validate_json_depth(nested, depth + 1)


def _reject_floats(value: JsonValue) -> None:
    if type(value) is float:
        raise TypeError("floating-point JSON values are not supported")
    if type(value) is dict:
        for nested in value.values():
            _reject_floats(nested)
    elif type(value) is list or type(value) is tuple:
        for nested in value:
            _reject_floats(nested)


__all__: tuple[str, ...] = ()
