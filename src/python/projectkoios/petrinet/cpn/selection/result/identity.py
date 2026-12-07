"""Canonical selection-result content identity."""

from __future__ import annotations

from dataclasses import dataclass
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnSelectionResultContentIdentity(_CpnContentIdentity):
    """Content identity of one closed selection result."""

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the selection-result content-identity domain."""
        return "selection_result"
