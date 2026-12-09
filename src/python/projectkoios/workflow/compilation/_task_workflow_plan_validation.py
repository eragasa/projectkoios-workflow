"""Private validation for Task/Workflow plan candidates."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence

from projectkoios.workflow.sdk._validation import (
    MAX_ROLE_BYTES,
    validate_identity,
    validate_nonnegative_int,
    validate_sha256,
    validate_token,
)
from projectkoios.workflow.sdk.task._task_contract_validation import (
    validate_candidate_contract_version,
)

MAX_PLAN_ITEMS = 4096
MAX_CPN_PLACES = 4096
MAX_CPN_TRANSITIONS = 4096
MAX_CPN_ARCS_PER_KIND = 4096
MAX_WORKFLOW_BACKED_OUTPUT_COUNT = 64
MAX_PLAN_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_PLAN_DOCUMENT_DEPTH = 16
MAX_VERSION_BYTES = 128
MAX_SIGNED_64 = (1 << 63) - 1


def validate_contract_version(value: object) -> str:
    return validate_candidate_contract_version(value)


def validate_version(value: object, label: str) -> str:
    return validate_token(value, label, MAX_VERSION_BYTES)


def validate_plan_identity(value: object, label: str) -> str:
    return validate_identity(value, label)


def validate_plan_role(value: object, label: str) -> str:
    return validate_token(value, label, MAX_ROLE_BYTES)


def validate_plan_ordinal(value: object, label: str) -> int:
    validated = validate_nonnegative_int(value, label)
    if validated > MAX_SIGNED_64:
        raise ValueError(f"{label} exceeds signed-64 range")
    return validated


def validate_plan_sha256(value: object, label: str) -> str:
    return validate_sha256(value, label)


def validate_document_depth(value: object, depth: int = 1) -> None:
    if depth > MAX_PLAN_DOCUMENT_DEPTH:
        raise ValueError("document exceeds maximum JSON depth")
    if type(value) is dict:
        for nested in value.values():
            validate_document_depth(nested, depth + 1)
    elif type(value) is list:
        for nested in value:
            validate_document_depth(nested, depth + 1)


def require_exact_type(
    value: object, expected: type[object], label: str
) -> None:
    if type(value) is not expected:
        raise TypeError(f"{label} must be {expected.__name__}")


def require_exact_tuple[T](
    value: object,
    *,
    item_type: type[T],
    label: str,
    maximum: int = MAX_PLAN_ITEMS,
) -> tuple[T, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(value) > maximum:
        raise ValueError(f"{label} exceeds {maximum} entries")
    if any(type(item) is not item_type for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    return value


def require_unique[T, K: Hashable](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], K],
) -> None:
    keys = [key(value) for value in values]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{label} must be unique")


def require_sorted[T](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], bytes],
) -> None:
    keys = [key(value) for value in values]
    if keys != sorted(keys):
        raise ValueError(f"{label} must be canonically ordered")


def require_same_length(label: str, *values: Sequence[object]) -> None:
    lengths = {len(value) for value in values}
    if len(lengths) > 1:
        raise ValueError(f"{label} tuples must have equal length")


__all__: tuple[str, ...] = ()
