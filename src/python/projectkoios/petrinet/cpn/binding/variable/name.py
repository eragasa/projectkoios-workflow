"""Canonical CpnBindingVariableName declaration."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CpnBindingVariableName:
    """Transition-local name of one variable in a transition binding.

    Parameters
    ----------
    value
        Nonempty owner-local lexical identity.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in string.
    ValueError
        ``value`` is empty.
    """

    value: str

    def __post_init__(self) -> None:
        """Validate the exact built-in nonempty string boundary."""
        if type(self.value) is not str:
            raise TypeError("binding variable name value must be a string")
        if not self.value:
            raise ValueError("binding variable name value must not be empty")
