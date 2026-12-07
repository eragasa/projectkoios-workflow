"""Canonical CpnTokenIdentifier declaration."""

from dataclasses import dataclass

from ..identifier.owner_scoped import (
    CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnTokenIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one individually correlated token."""

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the correlated-token identifier domain."""
        return "token"
