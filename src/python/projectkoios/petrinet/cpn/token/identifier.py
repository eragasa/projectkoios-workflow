"""Canonical CpnTokenIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


@dataclass(frozen=True, slots=True)
class CpnTokenIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one individually correlated token."""

    value: str

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the correlated-token identifier domain."""
        return "token"

    def __post_init__(self) -> None:
        """Validate the owner-local lexical boundary."""
        if type(self.value) is not str:
            raise TypeError("token identifier value must be a string")
        if not self.value:
            raise ValueError("token identifier value must not be empty")
