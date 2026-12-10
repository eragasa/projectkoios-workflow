"""Exact CPN binding-selector semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnBindingSelectorVersion(_CpnSemanticsVersion):
    """Version of exact binding-selection semantics."""

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the binding-selection semantics domain."""
        return "binding_selector"
