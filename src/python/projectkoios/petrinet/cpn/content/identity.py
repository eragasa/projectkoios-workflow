"""Nominal canonical content-identity boundary."""

from abc import ABC, abstractmethod


class CpnContentIdentity(ABC):
    """Nominal base for identities derived from canonical content."""

    @classmethod
    @abstractmethod
    def content_identity_domain(cls) -> str:
        """Return the exact content-identity domain."""
