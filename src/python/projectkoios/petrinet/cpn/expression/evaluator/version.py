"""Exact CPN expression-evaluator semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnExpressionEvaluatorVersion(_CpnSemanticsVersion):
    """Version of exact expression-evaluation semantics."""

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the expression-evaluation semantics domain."""
        return "expression_evaluator"
