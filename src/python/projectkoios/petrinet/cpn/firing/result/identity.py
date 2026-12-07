"""Canonical firing-result content identity."""

from __future__ import annotations

from dataclasses import dataclass
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnFiringResultContentIdentity(_CpnContentIdentity):
    """Content identity of one closed firing result."""

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the firing-result content-identity domain."""
        return "firing_result"
