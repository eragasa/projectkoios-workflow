"""Exact CPN transition-enabler semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnTransitionEnablerVersion(_CpnSemanticsVersion):
    """Version of exact transition-enablement semantics."""

    value: str

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the transition-enablement semantics domain."""
        return "transition_enabler"

    def __post_init__(self) -> None:
        """Require one exact nonempty built-in string."""
        if type(self.value) is not str:
            raise TypeError("transition enabler version value must be a string")
        if not self.value:
            raise ValueError(
                "transition enabler version value must not be empty"
            )
