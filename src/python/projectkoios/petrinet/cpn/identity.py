"""Nominal categories for canonical CPN identifiers and semantic versions."""

from abc import ABC, abstractmethod


class CpnOwnerScopedIdentifier(ABC):
    """Nominal base for lexical identifiers whose uniqueness is owner-scoped."""

    @classmethod
    @abstractmethod
    def identifier_domain(cls) -> str:
        """Return the exact owner-scoped identifier domain."""


class CpnContentIdentity(ABC):
    """Nominal base for identities derived from canonical content."""

    @classmethod
    @abstractmethod
    def content_identity_domain(cls) -> str:
        """Return the exact content-identity domain."""


class CpnSemanticsVersion(ABC):
    """Nominal base for exact algorithm or policy semantics versions."""

    @classmethod
    @abstractmethod
    def semantics_domain(cls) -> str:
        """Return the exact algorithm or policy semantics domain."""
