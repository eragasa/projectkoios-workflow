"""Deterministic and explicitly permitted directed binding selection.

Selection consumes one complete identity-bound enablement result. It performs no
firing, marking mutation, Task invocation, external effect, authority decision,
persistence, fairness scheduling, or scientific calculation.
"""

from __future__ import annotations

from ...ordering.policy.version import (
    CpnOrderingPolicyVersion as _CpnOrderingPolicyVersion,
)
from ...selection.directive.record import (
    CpnSelectionDirective as _CpnSelectionDirective,
)
from ...selection.result.record import (
    CpnSelectionFailureCode as _CpnSelectionFailureCode,
    CpnSelectionOutcomeKind as _CpnSelectionOutcomeKind,
    CpnSelectionResult as _CpnSelectionResult,
)
from .version import CpnBindingSelectorVersion as _CpnBindingSelectorVersion

from ...definitions import (
    CpnDefinition as _CpnDefinition,
    CpnSelectionPolicy as _CpnSelectionPolicy,
)
from ...enablement.result.identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)
from ...enablement.result.record import (
    CpnEnablementResult as _CpnEnablementResult,
)


_SELECTOR_VERSION = _CpnBindingSelectorVersion(
    "colored-petri-net-binding-selector-v1"
)


class CpnBindingSelector:
    """ActionObject selecting canonically or by one permitted directive."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected selection policy."""
        raise TypeError("CpnBindingSelector does not support subclasses")

    def execute(
        self,
        definition: _CpnDefinition,
        enablement: _CpnEnablementResult,
        directive: _CpnSelectionDirective | None = None,
    ) -> _CpnSelectionResult:
        """Return one closed deterministic selection outcome."""
        if type(definition) is not _CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        if type(enablement) is not _CpnEnablementResult:
            raise TypeError("enablement must be CpnEnablementResult")
        if (
            directive is not None
            and type(directive) is not _CpnSelectionDirective
        ):
            raise TypeError("directive must be CpnSelectionDirective or None")
        common: tuple[
            _CpnEnablementResultContentIdentity,
            _CpnBindingSelectorVersion,
            _CpnOrderingPolicyVersion,
        ] = (
            enablement.identity,
            _SELECTOR_VERSION,
            enablement.ordering_policy_version,
        )
        if (
            definition.identifier != enablement.definition_identifier
            or definition.selection_policy is not enablement.selection_policy
        ):
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.FAILURE,
                directive=directive,
                failure_code=_CpnSelectionFailureCode.DEFINITION_MISMATCH,
            )
        if not enablement.is_success:
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.FAILURE,
                directive=directive,
                failure_code=_CpnSelectionFailureCode.ENABLEMENT_FAILED,
            )
        assert enablement.enabled_bindings is not None
        if directive is None:
            if not enablement.enabled_bindings:
                return _CpnSelectionResult(
                    *common, _CpnSelectionOutcomeKind.EMPTY
                )
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.SELECTED,
                selected_binding=enablement.enabled_bindings[0],
            )
        if definition.selection_policy is not (
            _CpnSelectionPolicy.DIRECTED_ALLOWED
        ):
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.FAILURE,
                directive=directive,
                failure_code=(
                    _CpnSelectionFailureCode.DIRECTED_SELECTION_PROHIBITED
                ),
            )
        if directive.enablement_result_identity != enablement.identity:
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.FAILURE,
                directive=directive,
                failure_code=(
                    _CpnSelectionFailureCode.DIRECTIVE_ENABLEMENT_MISMATCH
                ),
            )
        if directive.binding not in enablement.enabled_bindings:
            return _CpnSelectionResult(
                *common,
                _CpnSelectionOutcomeKind.NO_MATCH,
                directive=directive,
            )
        return _CpnSelectionResult(
            *common,
            _CpnSelectionOutcomeKind.SELECTED,
            selected_binding=directive.binding,
            directive=directive,
        )
