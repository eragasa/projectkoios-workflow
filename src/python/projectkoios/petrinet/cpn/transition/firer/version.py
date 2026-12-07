"""Exact CPN transition-firer semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnTransitionFirerVersion(_CpnSemanticsVersion):
    """Version of exact pure-firing semantics."""

    value: str

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the transition-firing semantics domain."""
        return "transition_firer"

    def __post_init__(self) -> None:
        """Require one exact nonempty built-in string."""
        if type(self.value) is not str:
            raise TypeError("transition firer version value must be a string")
        if not self.value:
            raise ValueError("transition firer version value must not be empty")
