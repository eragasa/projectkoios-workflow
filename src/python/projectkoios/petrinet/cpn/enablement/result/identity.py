"""Canonical enablement-result content identity."""

from __future__ import annotations

from dataclasses import dataclass
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnEnablementResultContentIdentity(_CpnContentIdentity):
    """Content identity of one complete enablement operation result."""

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the enablement-result content-identity domain."""
        return "enablement_result"
