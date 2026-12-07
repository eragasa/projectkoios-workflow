"""Typed content-identity state for one canonical CPN value."""

from projectkoios.serialization.typed_values import SerializableValue

from ..values import CpnValue as _CpnValue


def value_state(value: _CpnValue) -> dict[str, SerializableValue]:
    """Return deterministic typed state for one canonical value."""
    return {
        "kind": value.kind.value,
        "value": value.value,
    }
