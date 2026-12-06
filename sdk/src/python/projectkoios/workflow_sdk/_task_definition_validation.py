"""Private validation for Task/Workflow definition candidates."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence

from ._task_contract_validation import validate_candidate_contract_version
from ._validation import validate_nonnegative_int, validate_token

MAX_PORTS_OR_ROLES = 64
MAX_COMPOSITION_ITEMS = 4096
MAX_DEFINITION_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_DEFINITION_DOCUMENT_DEPTH = 16


def validate_contract_version(value: object) -> str:
    """Require the exact Task/Workflow candidate contract version."""
    return validate_candidate_contract_version(value)


def validate_role(value: object, label: str) -> str:
    """Require one exact frozen-profile role token."""
    return validate_token(value, label)


def validate_ordinal(value: object, label: str) -> int:
    """Require one exact nonnegative signed-64 ordinal."""
    return validate_nonnegative_int(value, label)


def validate_count(value: object, label: str) -> int:
    """Require one exact nonnegative signed-64 count."""
    return validate_nonnegative_int(value, label)


def validate_exact_bool(value: object, label: str) -> bool:
    """Require one exact built-in Boolean."""
    if type(value) is not bool:
        raise TypeError(f"{label} must be a built-in bool")
    return value


def require_exact_tuple[T](
    value: object,
    *,
    item_type: type[T],
    label: str,
    maximum: int,
) -> tuple[T, ...]:
    """Require one bounded tuple whose items have one exact nominal type."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(value) > maximum:
        raise ValueError(f"{label} exceeds {maximum} entries")
    if any(type(item) is not item_type for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    return value


def validate_role_tuple(value: object, label: str) -> tuple[str, ...]:
    """Require one bounded unique ASCII-sorted role tuple."""
    roles = require_exact_tuple(
        value,
        item_type=str,
        label=label,
        maximum=MAX_PORTS_OR_ROLES,
    )
    for index, role in enumerate(roles):
        validate_role(role, f"{label}[{index}]")
    require_unique(roles, label)
    require_sorted(roles, key=lambda item: item.encode("ascii"), label=label)
    return roles


def require_unique[T, K: Hashable](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], K] | None = None,
) -> None:
    """Require exact uniqueness under an optional semantic key."""
    keys: list[Hashable] = []
    for value in values:
        candidate: object = value if key is None else key(value)
        if not isinstance(candidate, Hashable):
            raise TypeError(f"{label} contains an unhashable uniqueness key")
        keys.append(candidate)
    if len(keys) != len(set(keys)):
        raise ValueError(f"{label} must be unique")


def require_sorted[T](
    values: Sequence[T],
    *,
    key: Callable[[T], bytes],
    label: str,
) -> None:
    """Require an already canonical ascending sequence."""
    keys = [key(value) for value in values]
    if keys != sorted(keys):
        raise ValueError(f"{label} must be canonically ordered")


def validate_document_depth(value: object, depth: int = 1) -> None:
    """Reject semantic JSON structures deeper than the candidate bound."""
    if depth > MAX_DEFINITION_DOCUMENT_DEPTH:
        raise ValueError("document exceeds maximum JSON depth")
    if type(value) is dict:
        for nested in value.values():
            validate_document_depth(nested, depth + 1)
    elif type(value) is list:
        for nested in value:
            validate_document_depth(nested, depth + 1)


__all__: tuple[str, ...] = ()
