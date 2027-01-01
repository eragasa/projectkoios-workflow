"""Private validation for Task/Workflow plan candidates."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence

from projectkoios.workflow.sdk._validation import (
    validate_sha256,
    validate_token,
)
from projectkoios.workflow.sdk.task._task_contract_validation import (
    validate_candidate_contract_version,
)

MAX_PLAN_ITEMS = 4096
MAX_VERSION_BYTES = 128


def validate_contract_version(value: object) -> str:
    return validate_candidate_contract_version(value)


def validate_version(value: object, label: str) -> str:
    return validate_token(value, label, MAX_VERSION_BYTES)


def validate_plan_sha256(value: object, label: str) -> str:
    return validate_sha256(value, label)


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


__all__: tuple[str, ...] = ()
