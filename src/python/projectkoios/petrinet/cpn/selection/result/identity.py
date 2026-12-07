"""Canonical selection-result content identity."""

from __future__ import annotations

from dataclasses import dataclass
from string import hexdigits
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnSelectionResultContentIdentity(_CpnContentIdentity):
    """Content identity of one closed selection result."""

    value: str

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the selection-result content-identity domain."""
        return "selection_result"

    def __post_init__(self) -> None:
        """Require one exact lowercase SHA-256 spelling."""
        if type(self.value) is not str:
            raise TypeError("selection result identity value must be a string")
        if (
            len(self.value) != 64
            or self.value != self.value.lower()
            or any(character not in hexdigits for character in self.value)
        ):
            raise ValueError(
                "selection result identity must be a lowercase SHA-256 digest"
            )
