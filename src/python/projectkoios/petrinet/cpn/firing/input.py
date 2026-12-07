"""Canonical complete CPN firing input."""

from __future__ import annotations

from dataclasses import dataclass
from ..definitions import CpnDefinition as _CpnDefinition
from ..enablement.result.record import (
    CpnEnablementResult as _CpnEnablementResult,
)
from ..markings import CpnBinding as _CpnBinding, CpnMarking as _CpnMarking
from ..selection.directive.identity import (
    CpnSelectionDirectiveContentIdentity as _CpnSelectionDirectiveContentIdentity,
)
from ..selection.result.record import CpnSelectionResult as _CpnSelectionResult
from ..transition.identifier import (
    CpnTransitionIdentifier as _CpnTransitionIdentifier,
)


@dataclass(frozen=True, slots=True)
class CpnFiringInput:
    """Exact immutable derivation inputs for one pure firing attempt."""

    definition: _CpnDefinition
    transition_identifier: _CpnTransitionIdentifier
    predecessor_marking: _CpnMarking
    enablement_result: _CpnEnablementResult
    selection_result: _CpnSelectionResult
    selected_binding: _CpnBinding
    directive_identity: _CpnSelectionDirectiveContentIdentity | None
    external_output_binding: _CpnBinding

    def __post_init__(self) -> None:
        """Validate exact public nominal argument types only."""
        expected = (
            ("definition", _CpnDefinition),
            ("transition_identifier", _CpnTransitionIdentifier),
            ("predecessor_marking", _CpnMarking),
            ("enablement_result", _CpnEnablementResult),
            ("selection_result", _CpnSelectionResult),
            ("selected_binding", _CpnBinding),
            ("external_output_binding", _CpnBinding),
        )
        for name, nominal_type in expected:
            if type(getattr(self, name)) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        if self.directive_identity is not None and (
            type(self.directive_identity)
            is not _CpnSelectionDirectiveContentIdentity
        ):
            raise TypeError(
                "directive_identity must be CpnSelectionDirectiveContentIdentity "
                "or None"
            )
