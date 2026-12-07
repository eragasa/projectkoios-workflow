"""Canonical CpnTransitionIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


@dataclass(frozen=True, slots=True)
class CpnTransitionIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one transition in a generic net definition.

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

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the transition identifier domain."""
        return "transition"

    def __post_init__(self) -> None:
        """Validate the exact built-in nonempty string boundary."""
        if type(self.value) is not str:
            raise TypeError("transition identifier value must be a string")
        if not self.value:
            raise ValueError("transition identifier value must not be empty")
