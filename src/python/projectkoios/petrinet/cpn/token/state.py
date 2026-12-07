"""Typed content-identity state for one canonical CPN token."""

from projectkoios.serialization.typed_values import SerializableValue

from ..value.state import value_state
from ..values import CpnToken as _CpnToken


def token_state(token: _CpnToken) -> dict[str, SerializableValue]:
    """Return deterministic typed state for one token."""
    return {
        "color": token.color_identifier.value,
        **value_state(token.value),
        "identity": (
            None
            if token.token_identifier is None
            else token.token_identifier.value
        ),
    }
