"""Nominal owner-scoped CPN identifier boundary."""

from abc import ABC, abstractmethod


class CpnOwnerScopedIdentifier(ABC):
    """Nominal base for lexical identifiers whose uniqueness is owner-scoped."""

    @classmethod
    @abstractmethod
    def identifier_domain(cls) -> str:
        """Return the exact owner-scoped identifier domain."""
