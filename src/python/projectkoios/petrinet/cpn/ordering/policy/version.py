"""Exact CPN ordering-policy semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnOrderingPolicyVersion(_CpnSemanticsVersion):
    """Version of exact enablement-ordering semantics."""

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the enablement-ordering semantics domain."""
        return "ordering_policy"
