"""Exact CPN ordering-policy semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnOrderingPolicyVersion(_CpnSemanticsVersion):
    """Version of exact enablement-ordering semantics."""

    value: str

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the enablement-ordering semantics domain."""
        return "ordering_policy"

    def __post_init__(self) -> None:
        """Require one exact nonempty built-in string."""
        if type(self.value) is not str:
            raise TypeError("ordering policy version value must be a string")
        if not self.value:
            raise ValueError("ordering policy version value must not be empty")
