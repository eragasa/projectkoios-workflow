"""Canonical CpnArcIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


@dataclass(frozen=True, slots=True)
class CpnArcIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one generic directed arc.

    Parameters
    ----------
    value
        Nonempty owner-local lexical identity; canonical wire encoding remains
        deferred.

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
        """Return the directed-arc identifier domain."""
        return "arc"

    def __post_init__(self) -> None:
        """Validate the minimal owner-local lexical boundary."""
        if type(self.value) is not str:
            raise TypeError("arc identifier value must be a string")
        if not self.value:
            raise ValueError("arc identifier value must not be empty")
