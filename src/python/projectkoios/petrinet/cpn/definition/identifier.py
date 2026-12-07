"""Canonical CpnDefinitionIdentifier declaration."""

from dataclasses import dataclass

from ..identifier.owner_scoped import (
    CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnDefinitionIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one exact generic net definition.

    Parameters
    ----------
    value
        Nonempty owner-local lexical identity. Canonical encoding and wire
        derivation remain deferred.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in string.
    ValueError
        ``value`` is empty.
    """

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the net-definition identifier domain."""
        return "definition"
