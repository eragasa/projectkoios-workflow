"""Canonical CpnMarkingIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


@dataclass(frozen=True, slots=True)
class CpnMarkingIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one exact semantic generic marking.

    Parameters
    ----------
    value
        Nonempty owner-local lexical identity. This in-memory contract does not
        select a digest, canonical wire, or revision scheme.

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
        """Return the marking identifier domain."""
        return "marking"

    def __post_init__(self) -> None:
        """Validate the exact built-in nonempty string boundary."""
        if type(self.value) is not str:
            raise TypeError("marking identifier value must be a string")
        if not self.value:
            raise ValueError("marking identifier value must not be empty")
