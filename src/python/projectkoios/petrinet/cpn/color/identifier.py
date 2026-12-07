"""Canonical CpnColorIdentifier declaration."""

from dataclasses import dataclass

from ..identifier import CpnOwnerScopedIdentifier as _CpnOwnerScopedIdentifier


@dataclass(frozen=True, slots=True)
class CpnColorIdentifier(_CpnOwnerScopedIdentifier):
    """Owner-scoped identifier of one token color in a CPN definition."""

    value: str

    @classmethod
    def identifier_domain(cls) -> str:
        """Return the token-color identifier domain."""
        return "color"

    def __post_init__(self) -> None:
        """Validate the owner-local lexical boundary."""
        if type(self.value) is not str:
            raise TypeError("color identifier value must be a string")
        if not self.value:
            raise ValueError("color identifier value must not be empty")
