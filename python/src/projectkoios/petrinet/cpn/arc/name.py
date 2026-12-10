"""Canonical CpnArcName declaration."""

from dataclasses import dataclass

from ..name.owner_scoped import (
    CpnOwnerScopedName as _CpnOwnerScopedName,
)


@dataclass(frozen=True, slots=True)
class CpnArcName(_CpnOwnerScopedName):
    """Owner-scoped name of one generic directed arc.

    Parameters
    ----------
    value
        Nonempty owner-local lexical name.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in string.
    ValueError
        ``value`` is empty.
    """

    @classmethod
    def name_domain(cls) -> str:
        """Return the directed-arc name domain."""
        return "arc"
