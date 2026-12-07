"""Exact CPN binding-selector semantics version."""

from __future__ import annotations

from dataclasses import dataclass
from ...semantics.version import CpnSemanticsVersion as _CpnSemanticsVersion


@dataclass(frozen=True, slots=True)
class CpnBindingSelectorVersion(_CpnSemanticsVersion):
    """Version of exact binding-selection semantics."""

    value: str

    @classmethod
    def semantics_domain(cls) -> str:
        """Return the binding-selection semantics domain."""
        return "binding_selector"

    def __post_init__(self) -> None:
        """Require one exact nonempty built-in string."""
        if type(self.value) is not str:
            raise TypeError("binding selector version value must be a string")
        if not self.value:
            raise ValueError("binding selector version value must not be empty")
