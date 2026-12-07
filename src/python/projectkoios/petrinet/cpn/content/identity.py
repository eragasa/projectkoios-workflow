"""Shared canonical content-identity semantics."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from string import hexdigits


@dataclass(frozen=True, slots=True)
class CpnContentIdentity(ABC):
    """Lowercase SHA-256 identity with an explicit content domain."""

    value: str

    @classmethod
    @abstractmethod
    def content_identity_domain(cls) -> str:
        """Return the exact content-identity domain."""

    def __post_init__(self) -> None:
        """Enforce the shared lowercase SHA-256 invariant."""
        label = self.content_identity_domain().replace("_", " ")
        if type(self.value) is not str:
            raise TypeError(f"{label} identity value must be a string")
        if (
            len(self.value) != 64
            or self.value != self.value.lower()
            or any(character not in hexdigits for character in self.value)
        ):
            raise ValueError(
                f"{label} identity must be a lowercase SHA-256 digest"
            )

    def semantic_key(self) -> tuple[str, str]:
        """Return the domain-qualified content identity key."""
        return (self.content_identity_domain(), self.value)
