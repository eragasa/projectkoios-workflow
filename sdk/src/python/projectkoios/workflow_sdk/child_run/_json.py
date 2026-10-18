"""Private bounded canonical JSON primitives for child Workflow run records."""

from __future__ import annotations

import json
from typing import NoReturn, cast

MAX_CHILD_RUN_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_CHILD_RUN_DOCUMENT_DEPTH = 16

type JsonValue = (
    None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]
)
type JsonObject = dict[str, JsonValue]


def dump_json(value: JsonObject) -> bytes:
    """Encode one exact bounded canonical JSON object."""
    validate_json_depth(value)
    payload = json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    if not payload or len(payload) > MAX_CHILD_RUN_DOCUMENT_BYTES:
        raise ValueError("canonical document violates child-run byte bound")
    return payload


def load_json(payload: bytes) -> JsonObject:
    """Load one exact bounded JSON object without coercion."""
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_CHILD_RUN_DOCUMENT_BYTES:
        raise ValueError("payload violates child-run document byte bound")
    if payload.startswith(b"\xef\xbb\xbf"):
        raise ValueError("payload must not contain a UTF-8 BOM")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("payload must be valid UTF-8") from error
    value = cast(
        JsonValue,
        json.loads(
            text,
            object_pairs_hook=_object_pairs,
            parse_constant=_reject_json_constant,
        ),
    )
    validate_json_depth(value)
    _reject_floats(value)
    if type(value) is not dict:
        raise TypeError("child-run record must be an object")
    return value


def validate_json_depth(value: JsonValue, depth: int = 1) -> None:
    """Reject JSON-compatible state beyond the child-run depth bound."""
    if depth > MAX_CHILD_RUN_DOCUMENT_DEPTH:
        raise ValueError("document exceeds maximum JSON depth")
    if type(value) is dict:
        for nested in value.values():
            validate_json_depth(nested, depth + 1)
    elif type(value) is list:
        for nested in value:
            validate_json_depth(nested, depth + 1)


def _object_pairs(pairs: list[tuple[str, JsonValue]]) -> JsonObject:
    value: JsonObject = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _reject_json_constant(value: str) -> NoReturn:
    raise ValueError(f"unsupported JSON constant: {value}")


def _reject_floats(value: JsonValue) -> None:
    if type(value) is float:
        raise TypeError("floating-point JSON values are not supported")
    if type(value) is dict:
        for nested in value.values():
            _reject_floats(nested)
    elif type(value) is list:
        for nested in value:
            _reject_floats(nested)


__all__: tuple[str, ...] = ()
