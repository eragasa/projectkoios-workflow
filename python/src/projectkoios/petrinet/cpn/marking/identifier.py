"""Canonical CpnMarkingIdentifier declaration."""

from dataclasses import dataclass

from ..identifier.owner_scoped import (
    CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnMarkingIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one exact semantic generic marking.

    Parameters
    ----------
    value
        Nonempty owner-local runtime identifier. This in-memory contract does not
        select a digest, canonical wire, or revision scheme.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in string.
    ValueError
        ``value`` is empty.
    """

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the marking identifier domain."""
        return "marking"
