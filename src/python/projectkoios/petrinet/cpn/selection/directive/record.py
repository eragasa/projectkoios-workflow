"""Canonical directed-selection record."""

from __future__ import annotations

from dataclasses import dataclass, field
from ...enablement.result.identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)
from ...markings import CpnBinding as _CpnBinding
from .identity import (
    CpnSelectionDirectiveContentIdentity as _CpnSelectionDirectiveContentIdentity,
)
from ...content.digest import content_digest
from ...binding.state import binding_state as _binding_state


@dataclass(frozen=True, slots=True)
class CpnSelectionDirective:
    """Explicit request for one binding from one exact enablement result."""

    enablement_result_identity: _CpnEnablementResultContentIdentity
    binding: _CpnBinding
    identity: _CpnSelectionDirectiveContentIdentity = field(init=False)

    def __post_init__(self) -> None:
        """Validate exact fields and derive the content identity."""
        if type(self.enablement_result_identity) is not (
            _CpnEnablementResultContentIdentity
        ):
            raise TypeError(
                "enablement_result_identity must be "
                "CpnEnablementResultContentIdentity"
            )
        if type(self.binding) is not _CpnBinding:
            raise TypeError("binding must be CpnBinding")
        identity = _CpnSelectionDirectiveContentIdentity(
            content_digest(
                {
                    "domain": (
                        "projectkoios.petrinet.cpn.selection-directive-identity-v1"
                    ),
                    "enablement_result": self.enablement_result_identity.value,
                    "binding": _binding_state(self.binding),
                }
            )
        )
        object.__setattr__(self, "identity", identity)
