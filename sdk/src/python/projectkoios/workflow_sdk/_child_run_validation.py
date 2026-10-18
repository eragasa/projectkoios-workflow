"""Private validation for bounded child Workflow run SDK records."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence

from ._task_contract_validation import validate_candidate_contract_version
from ._validation import validate_nonnegative_int, validate_token

MAX_CHILD_INPUT_ADMISSIONS = 4096
MAX_CHILD_EXPORT_DECLARATIONS = 64
MAX_CHILD_CONFLICTS = 64
MAX_CHILD_CODES = 64
MAX_CHILD_RUN_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_CHILD_RUN_DOCUMENT_DEPTH = 16

type JsonValue = (
    None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]
)
type JsonObject = dict[str, JsonValue]
type SortKey = bytes | tuple[bytes | int, ...]


def validate_contract_version(value: str) -> str:
    """Require the exact unreleased Task/Workflow contract version."""
    return validate_candidate_contract_version(value)


def require_exact_type[T](value: T, expected: type[T], label: str) -> T:
    """Require one exact nominal type, rejecting subclasses."""
    if type(value) is not expected:
        raise TypeError(f"{label} must be {expected.__name__}")
    return value


def require_optional_exact_type[T](
    value: T | None, expected: type[T], label: str
) -> T | None:
    """Require None or one exact nominal type."""
    if value is None:
        return None
    return require_exact_type(value, expected, label)


def require_exact_tuple[T](
    value: tuple[T, ...],
    *,
    item_type: type[T],
    label: str,
    maximum: int,
    minimum: int = 0,
) -> tuple[T, ...]:
    """Require one bounded tuple containing one exact nominal item type."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if not minimum <= len(value) <= maximum:
        raise ValueError(f"{label} must contain {minimum}..{maximum} entries")
    if any(type(item) is not item_type for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    return value


def require_unique[T, K: Hashable](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], K],
) -> None:
    """Require uniqueness under one exact semantic key."""
    keys = [key(value) for value in values]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{label} must be unique")


def require_sorted[T](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], SortKey],
) -> None:
    """Require an already canonical ascending sequence."""
    keys = [key(value) for value in values]
    if keys != sorted(keys):
        raise ValueError(f"{label} must be canonically ordered")


def validate_role(value: str, label: str = "role") -> str:
    """Require one bounded role token."""
    return validate_token(value, label)


def validate_ordinal(value: int, label: str = "ordinal") -> int:
    """Require one exact nonnegative signed-64 ordinal."""
    return validate_nonnegative_int(value, label)


def validate_codes(value: tuple[str, ...], label: str) -> tuple[str, ...]:
    """Require 1..64 unique ASCII-byte-sorted diagnostic codes."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if not 1 <= len(value) <= MAX_CHILD_CODES:
        raise ValueError(f"{label} must contain 1..{MAX_CHILD_CODES} entries")
    if any(type(item) is not str for item in value):
        raise TypeError(f"{label} must contain built-in str values")
    for index, item in enumerate(value):
        validate_token(item, f"{label}[{index}]")
    if len(set(value)) != len(value):
        raise ValueError(f"{label} must be unique")
    if list(value) != sorted(value, key=lambda item: item.encode("ascii")):
        raise ValueError(f"{label} must be canonically ordered")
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


__all__: tuple[str, ...] = ()
