"""Canonical firing-result content identity."""

from __future__ import annotations

from dataclasses import dataclass
from string import hexdigits
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnFiringResultContentIdentity(_CpnContentIdentity):
    """Content identity of one closed firing result."""

    value: str

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the firing-result content-identity domain."""
        return "firing_result"

    def __post_init__(self) -> None:
        """Require one exact lowercase SHA-256 spelling."""
        if type(self.value) is not str:
            raise TypeError("firing result identity value must be a string")
        if (
            len(self.value) != 64
            or self.value != self.value.lower()
            or any(character not in hexdigits for character in self.value)
        ):
            raise ValueError(
                "firing result identity must be a lowercase SHA-256 digest"
            )
