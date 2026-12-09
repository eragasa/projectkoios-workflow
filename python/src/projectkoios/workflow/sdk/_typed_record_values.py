"""Exact typed-value reconstruction helpers for SDK records."""

from __future__ import annotations

from collections.abc import Mapping

from projectkoios.serialization.typed_values import SerializableValue


def require_fields(
    *,
    values: Mapping[str, SerializableValue],
    expected: set[str],
    label: str,
) -> None:
    """Require one exact record field inventory."""
    if set(values) != expected:
        raise ValueError(f"{label} fields differ from the contract")


def require_string(*, value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a built-in str")
    return value


def require_integer(*, value: SerializableValue, label: str) -> int:
    """Require one exact built-in integer."""
    if type(value) is not int:
        raise TypeError(f"{label} must be a built-in int")
    return value


def require_mapping(
    *,
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one string-keyed typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    if not all(type(key) is str for key in value):
        raise TypeError(f"{label} keys must be built-in strings")
    return value
