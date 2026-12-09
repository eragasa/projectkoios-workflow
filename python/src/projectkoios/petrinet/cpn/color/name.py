"""Canonical CpnColorName declaration."""

from dataclasses import dataclass

from ..name.owner_scoped import (
    CpnOwnerScopedName as _CpnOwnerScopedName,
)


@dataclass(frozen=True, slots=True)
class CpnColorName(_CpnOwnerScopedName):
    """Owner-scoped name of one token color in a CPN definition."""

    @classmethod
    def name_domain(cls) -> str:
        """Return the token-color name domain."""
        return "color"
