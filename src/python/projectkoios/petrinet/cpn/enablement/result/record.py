"""Closed CPN enablement result record."""

from __future__ import annotations

from dataclasses import dataclass
from ...definitions import CpnSelectionPolicy as _CpnSelectionPolicy
from ...expression.evaluator.version import (
    CpnExpressionEvaluatorVersion as _CpnExpressionEvaluatorVersion,
)
from ...markings import CpnBinding as _CpnBinding
from ...definition.identifier import (
    CpnDefinitionIdentifier as _CpnDefinitionIdentifier,
)
from ...marking.identifier import CpnMarkingIdentifier as _CpnMarkingIdentifier
from ...ordering.policy.version import (
    CpnOrderingPolicyVersion as _CpnOrderingPolicyVersion,
)
from ...transition.enabler.version import (
    CpnTransitionEnablerVersion as _CpnTransitionEnablerVersion,
)
from ..failure import CpnEnablementFailure as _CpnEnablementFailure
from .identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)


@dataclass(frozen=True, slots=True)
class CpnEnablementResult:
    """Closed complete success or failure for one definition and marking."""

    identity: _CpnEnablementResultContentIdentity
    definition_identifier: _CpnDefinitionIdentifier
    selection_policy: _CpnSelectionPolicy
    marking_identifier: _CpnMarkingIdentifier
    expression_evaluator_version: _CpnExpressionEvaluatorVersion
    ordering_policy_version: _CpnOrderingPolicyVersion
    transition_enabler_version: _CpnTransitionEnablerVersion
    enabled_bindings: tuple[_CpnBinding, ...] | None = None
    failure: _CpnEnablementFailure | None = None

    def __post_init__(self) -> None:
        """Enforce exact nominal identities and one closed outcome variant."""
        expected = (
            ("identity", _CpnEnablementResultContentIdentity),
            ("definition_identifier", _CpnDefinitionIdentifier),
            ("selection_policy", _CpnSelectionPolicy),
            ("marking_identifier", _CpnMarkingIdentifier),
            (
                "expression_evaluator_version",
                _CpnExpressionEvaluatorVersion,
            ),
            ("ordering_policy_version", _CpnOrderingPolicyVersion),
            ("transition_enabler_version", _CpnTransitionEnablerVersion),
        )
        for name, nominal_type in expected:
            if type(getattr(self, name)) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        if self.enabled_bindings is not None and (
            type(self.enabled_bindings) is not tuple
            or any(
                type(item) is not _CpnBinding for item in self.enabled_bindings
            )
        ):
            raise TypeError(
                "enabled_bindings must be a tuple of CpnBinding or None"
            )
        if self.failure is not None and (
            type(self.failure) is not _CpnEnablementFailure
        ):
            raise TypeError("failure must be CpnEnablementFailure or None")
        if (self.enabled_bindings is None) == (self.failure is None):
            raise ValueError(
                "exactly one of enabled_bindings and failure must be present"
            )
        if self.enabled_bindings is not None and len(
            set(self.enabled_bindings)
        ) != len(self.enabled_bindings):
            raise ValueError("enabled_bindings must be unique")
        if (
            self.failure is not None
            and self.failure.result_identity != self.identity
        ):
            raise ValueError(
                "failure result_identity must bind this result identity"
            )

    @property
    def is_success(self) -> bool:
        """Return whether this closed result contains enabled bindings."""
        return self.enabled_bindings is not None
