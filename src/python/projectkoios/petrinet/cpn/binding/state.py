"""Typed content-identity state for one canonical CPN binding."""

from projectkoios.serialization.typed_values import SerializableValue

from ..markings import CpnBinding as _CpnBinding
from ..value.state import value_state


def binding_state(binding: _CpnBinding) -> dict[str, SerializableValue]:
    """Return deterministic typed state for one binding."""
    return {
        "transition": binding.transition_identity.value,
        "assignments": tuple(
            {
                "variable": assignment.variable_identity.value,
                **value_state(assignment.value),
            }
            for assignment in binding.assignments
        ),
    }
