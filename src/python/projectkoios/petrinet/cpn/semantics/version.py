"""Nominal exact CPN semantics-version boundary."""

from abc import ABC, abstractmethod


class CpnSemanticsVersion(ABC):
    """Nominal base for exact algorithm or policy semantics versions."""

    @classmethod
    @abstractmethod
    def semantics_domain(cls) -> str:
        """Return the exact algorithm or policy semantics domain."""
