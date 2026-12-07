"""Canonical CpnDefinitionIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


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

    value: str

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the net-definition identifier domain."""
        return "definition"

    def __post_init__(self) -> None:
        """Validate the exact built-in nonempty string boundary."""
        if type(self.value) is not str:
            raise TypeError("definition identifier value must be a string")
        if not self.value:
            raise ValueError("definition identifier value must not be empty")
