"""Exact CPN expression-evaluator semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnExpressionEvaluatorVersion(_CpnSemanticsVersion):
    """Version of exact expression-evaluation semantics."""

    value: str

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the expression-evaluation semantics domain."""
        return "expression_evaluator"

    def __post_init__(self) -> None:
        """Require one exact nonempty built-in string."""
        if type(self.value) is not str:
            raise TypeError(
                "expression evaluator version value must be a string"
            )
        if not self.value:
            raise ValueError(
                "expression evaluator version value must not be empty"
            )
