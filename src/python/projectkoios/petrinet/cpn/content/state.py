"""Typed domain-state construction for immutable CPN values."""

from dataclasses import fields, is_dataclass
from enum import StrEnum

from projectkoios.serialization.typed_values import SerializableValue


def represented_state(value: object) -> SerializableValue:
    """Return typed state for one immutable CPN value."""
    if value is None:
        return None
    if isinstance(value, StrEnum):
        return {"enum": type(value).__name__, "value": value.value}
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        return value
    if type(value) is tuple:
        return tuple(represented_state(item) for item in value)
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "type": type(value).__name__,
            "fields": tuple(
                {
                    "name": item.name,
                    "value": represented_state(getattr(value, item.name)),
                }
                for item in fields(value)
            ),
        }
    raise TypeError(
        f"unsupported represented state type: {type(value).__name__}"
    )
