"""Exact CPN transition-firer semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnTransitionFirerVersion(_CpnSemanticsVersion):
    """Version of exact pure-firing semantics."""

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the transition-firing semantics domain."""
        return "transition_firer"
