"""Canonical CpnPlaceIdentifier declaration."""

from dataclasses import dataclass

from ..identifier.owner_scoped import (
    CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnPlaceIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one place in a generic net definition.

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

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the place identifier domain."""
        return "place"
