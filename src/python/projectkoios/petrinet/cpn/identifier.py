"""Shared owner-scoped CPN identifier semantics."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CpnOwnerScopedIdentifier(ABC):
    """Lexical identifier with an explicit owner-scoped domain."""

    value: str

    @classmethod
    @abstractmethod
    def identifier_domain(cls) -> str:
        """Return the exact owner-scoped identifier domain."""

    def __post_init__(self) -> None:
        """Enforce the shared owner-scoped lexical invariant."""
        label = self.identifier_domain().replace("_", " ")
        if type(self.value) is not str:
            raise TypeError(f"{label} identifier value must be a string")
        if not self.value:
            raise ValueError(f"{label} identifier value must not be empty")

    def semantic_key(self) -> tuple[str, str]:
        """Return the domain-qualified lexical identifier key."""
        return (self.identifier_domain(), self.value)
