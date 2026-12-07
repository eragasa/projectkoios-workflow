"""Canonical CpnColorIdentifier declaration."""

from dataclasses import dataclass

from ..identifier.owner_scoped import (
    CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnColorIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one token color in a CPN definition."""

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the token-color identifier domain."""
        return "color"
