"""Canonical selection-directive content identity."""

from __future__ import annotations

from dataclasses import dataclass
from ...content.identity import CpnContentIdentity as _CpnContentIdentity


@dataclass(frozen=True, slots=True)
class CpnSelectionDirectiveContentIdentity(_CpnContentIdentity):
    """Content identity of one explicit selection directive."""

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the selection-directive content-identity domain."""
        return "selection_directive"
