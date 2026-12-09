"""Canonical CpnDefinitionName declaration."""

from dataclasses import dataclass

from ..name.owner_scoped import (
    CpnOwnerScopedName as _CpnOwnerScopedName,
)


@dataclass(frozen=True, slots=True)
class CpnDefinitionName(_CpnOwnerScopedName):
    """Owner-scoped name of one exact generic net definition.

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
        """Return the net-definition name domain."""
        return "definition"
