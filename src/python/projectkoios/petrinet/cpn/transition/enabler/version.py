"""Exact CPN transition-enabler semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnTransitionEnablerVersion(_CpnSemanticsVersion):
    """Version of exact transition-enablement semantics."""

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the transition-enablement semantics domain."""
        return "transition_enabler"
