"""Shared exact CPN semantics-version behavior."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CpnSemanticsVersion(ABC):
    """Nonempty exact version with an explicit semantics domain."""

    value: str

    @classmethod
    @abstractmethod
    def semantics_domain(cls) -> str:
        """Return the exact algorithm or policy semantics domain."""

    def __post_init__(self) -> None:
        """Enforce the shared exact-version lexical invariant."""
        label = self.semantics_domain().replace("_", " ")
        if type(self.value) is not str:
            raise TypeError(f"{label} version value must be a string")
        if not self.value:
            raise ValueError(f"{label} version value must not be empty")

    def semantic_key(self) -> tuple[str, str]:
        """Return the domain-qualified exact semantics-version key."""
        return (self.semantics_domain(), self.value)
