"""Validate and encode child Workflow run records."""

from __future__ import annotations

import json

MAX_IDENTITY_CHARACTERS = 4_096
MAX_DIAGNOSTICS = 32
MAX_DIAGNOSTIC_CHARACTERS = 1_024
MAX_PAYLOAD_BYTES = 1_048_576
HEX_CHARACTERS = frozenset("0123456789abcdef")


def opaque_identity(value: object, label: str) -> None:
    """Validate one bounded opaque identity value."""
    if type(value) is not str:
        raise TypeError(f"{label} value must be a built-in str")
    if not value or len(value) > MAX_IDENTITY_CHARACTERS:
        raise ValueError(f"{label} value must be nonempty and bounded")


def digest_identity(value: object, label: str) -> None:
    """Validate one lowercase SHA-256-shaped identity value."""
    if (
        type(value) is not str
        or len(value) != 64
        or value != value.lower()
        or any(character not in HEX_CHARACTERS for character in value)
    ):
        raise ValueError(f"{label} value must be 64 lowercase hex")


def bounded_name(value: object, label: str, maximum: int) -> None:
    """Validate one nonempty bounded built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a built-in str")
    if not value or len(value) > maximum:
        raise ValueError(f"{label} must be nonempty and bounded")


def exact_type(value: object, nominal_type: type[object], label: str) -> None:
    """Require an exact nominal runtime type."""
    if type(value) is not nominal_type:
        raise TypeError(f"{label} must be {nominal_type.__name__}")


def diagnostics(values: object) -> tuple[str, ...]:
    """Validate bounded ephemeral diagnostic codes."""
    if type(values) is not tuple:
        raise TypeError("diagnostics must be a tuple")
    if len(values) > MAX_DIAGNOSTICS:
        raise ValueError("diagnostics exceed their bound")
    for value in values:
        if type(value) is not str:
            raise TypeError("diagnostics must contain built-in strings")
        if not value or len(value) > MAX_DIAGNOSTIC_CHARACTERS:
            raise ValueError("diagnostics must be nonempty and bounded")
    return values


def canonical_bytes(item: dict[str, object], *, overflow: str) -> bytes:
    """Encode one validated record state to canonical UTF-8 JSON."""
    try:
        payload = json.dumps(
            item,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError(
            "record contains invalid Unicode scalar text"
        ) from error
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError(overflow)
    return payload


def decode_object(payload: bytes, label: str) -> dict[str, object]:
    """Decode bounded UTF-8 JSON while rejecting duplicate object members."""
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError("payload must be nonempty and bounded")
    try:
        decoded = json.loads(
            payload.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("payload is not valid UTF-8 JSON") from error
    return object_value(decoded, label)


def object_value(value: object, label: str) -> dict[str, object]:
    """Require one decoded JSON object."""
    if type(value) is not dict:
        raise TypeError(f"{label} must be an object")
    return value


def exact_keys(item: dict[str, object], expected: set[str], label: str) -> None:
    """Require one closed JSON object schema."""
    if set(item) != expected:
        raise ValueError(f"{label} has unknown or missing members")


def string_value(item: dict[str, object], name: str) -> str:
    """Load one exact built-in string member."""
    value = item[name]
    if type(value) is not str:
        raise TypeError(f"{name} must be a built-in str")
    return value


def integer_value(item: dict[str, object], name: str) -> int:
    """Load one exact built-in integer member, excluding booleans."""
    value = item[name]
    if type(value) is not int:
        raise TypeError(f"{name} must be a built-in int")
    return value


def optional_string_value(item: dict[str, object], name: str) -> str | None:
    """Load one built-in string-or-null member."""
    value = item[name]
    if value is None:
        return None
    if type(value) is not str:
        raise TypeError(f"{name} must be a built-in str or None")
    return value


def string_list_value(
    item: dict[str, object], name: str, maximum: int
) -> list[str]:
    """Load one bounded list of exact built-in strings."""
    value = item[name]
    if type(value) is not list:
        raise TypeError(f"{name} must be a list")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds its bound")
    if any(type(element) is not str for element in value):
        raise TypeError(f"{name} must contain built-in strings")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object member")
        result[key] = value
    return result


def _reject_constant(value: str) -> object:
    raise ValueError(f"unsupported JSON constant: {value}")
