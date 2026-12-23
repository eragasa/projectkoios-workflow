"""Complete deterministic enablement for generic colored Petri nets.

Enablement is a pure ActionObject operation over one exact definition and
marking. Private occurrence coordinates enforce multiset capacity; public
bindings contain only definition-declared variable/value assignments. The
operation performs no selection, firing, Task invocation, external effect,
persistence, authority decision, or scientific calculation.
"""

from __future__ import annotations

from itertools import product
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.content.digest import content_digest
from projectkoios.petrinet.cpn.content.state import (
    represented_state as _represented_state,
)
from projectkoios.petrinet.cpn.enablement.failure import (
    CpnEnablementFailure as _CpnEnablementFailure,
    CpnEnablementFailureCode as _CpnEnablementFailureCode,
)
from projectkoios.petrinet.cpn.enablement.result.identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult as _CpnEnablementResult,
)
from projectkoios.petrinet.cpn.expression.evaluator.version import (
    CpnExpressionEvaluatorVersion as _CpnExpressionEvaluatorVersion,
)
from projectkoios.petrinet.cpn.ordering.policy.version import (
    CpnOrderingPolicyVersion as _CpnOrderingPolicyVersion,
)
from projectkoios.petrinet.cpn.semantics.installed import (
    CPN_ENABLEMENT_ORDERING_IDENTITY,
    CPN_EXPRESSION_EVALUATOR_IDENTITY,
    CPN_TRANSITION_ENABLER_IDENTITY,
)
from projectkoios.petrinet.cpn.transition.enabler.version import (
    CpnTransitionEnablerVersion as _CpnTransitionEnablerVersion,
)

from projectkoios.petrinet.cpn.definitions import CpnDefinition as _CpnDefinition
from projectkoios.petrinet.cpn.expression.evaluator.service import (
    CpnExpressionEvaluator as _CpnExpressionEvaluator,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnInputMode as _CpnInputMode,
    CpnTokenPattern as _CpnTokenPattern,
)
from projectkoios.petrinet.cpn.markings import (
    CpnBinding as _CpnBinding,
    CpnBindingVariable as _CpnBindingVariable,
    CpnMarking as _CpnMarking,
)
from projectkoios.petrinet.cpn.validation import (
    CpnDefinitionValidator as _CpnDefinitionValidator,
    CpnMarkingValidator as _CpnMarkingValidator,
    CpnValidationIssue as _CpnValidationIssue,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken as _CpnToken,
    CpnValue as _CpnValue,
    CpnValueKind as _CpnValueKind,
)


_EXPRESSION_EVALUATOR_VERSION: _CpnExpressionEvaluatorVersion = (
    _CpnExpressionEvaluatorVersion(value=CPN_EXPRESSION_EVALUATOR_IDENTITY)
)
_ORDERING_POLICY_VERSION: _CpnOrderingPolicyVersion = _CpnOrderingPolicyVersion(
    value=CPN_ENABLEMENT_ORDERING_IDENTITY
)
_TRANSITION_ENABLER_VERSION: _CpnTransitionEnablerVersion = (
    _CpnTransitionEnablerVersion(value=CPN_TRANSITION_ENABLER_IDENTITY)
)


def _value_key(value: _CpnValue) -> tuple[str, object]:
    """Return the deterministic in-memory ordering key."""
    if value.kind is _CpnValueKind.NONE:
        return (value.kind.value, ())
    return (value.kind.value, value.value)


def _identity_value(value: _CpnValue) -> SerializableValue:
    """Return one value admitted by the typed serializer."""
    return value.value


def _result_identity(
    definition: _CpnDefinition,
    marking: _CpnMarking,
    expression_evaluator_version: _CpnExpressionEvaluatorVersion,
    ordering_policy_version: _CpnOrderingPolicyVersion,
    transition_enabler_version: _CpnTransitionEnablerVersion,
    bindings: tuple[_CpnBinding, ...] | None,
    failure: tuple[SerializableValue, ...] | None,
) -> _CpnEnablementResultContentIdentity:
    """Derive an identity closed over exact represented inputs and outcome."""
    encoded_bindings: tuple[SerializableValue, ...] | None = None
    if bindings is not None:
        encoded_bindings = tuple(
            {
                "transition": binding.transition_name.value,
                "assignments": tuple(
                    {
                        "variable": assignment.name.value,
                        "kind": assignment.value.kind.value,
                        "value": _identity_value(assignment.value),
                    }
                    for assignment in binding.variables
                ),
            }
            for binding in bindings
        )
    payload: dict[str, SerializableValue] = {
        "domain": "projectkoios.petrinet.cpn.enablement-result-identity-v1",
        "definition": _represented_state(definition),
        "selection_policy": definition.selection_policy.value,
        "marking": _represented_state(marking),
        "expression": expression_evaluator_version.value,
        "ordering": ordering_policy_version.value,
        "enabler": transition_enabler_version.value,
        "bindings": encoded_bindings,
        "failure": failure,
    }
    return _CpnEnablementResultContentIdentity(content_digest(payload))


class CpnTransitionEnabler:
    """ActionObject enumerating the complete enabled transition/binding set."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected enablement policy."""
        raise TypeError("CpnTransitionEnabler does not support subclasses")

    def execute(
        self,
        definition: _CpnDefinition,
        marking: _CpnMarking,
        expression_evaluator_version: _CpnExpressionEvaluatorVersion = (
            _EXPRESSION_EVALUATOR_VERSION
        ),
        ordering_policy_version: _CpnOrderingPolicyVersion = (_ORDERING_POLICY_VERSION),
    ) -> _CpnEnablementResult:
        """Return complete deterministic enablement or one structured failure.

        Wrong public argument types raise ``TypeError``. Cross-object defects,
        unsupported semantic versions, and guard failures are represented by the
        returned closed failure variant.
        """
        expected = (
            (definition, _CpnDefinition, "definition"),
            (marking, _CpnMarking, "marking"),
            (
                expression_evaluator_version,
                _CpnExpressionEvaluatorVersion,
                "expression_evaluator_version",
            ),
            (
                ordering_policy_version,
                _CpnOrderingPolicyVersion,
                "ordering_policy_version",
            ),
        )
        for value, nominal_type, name in expected:
            if type(value) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        common = (
            definition,
            marking,
            expression_evaluator_version,
            ordering_policy_version,
            _TRANSITION_ENABLER_VERSION,
        )
        definition_validation = _CpnDefinitionValidator().execute(definition)
        if not definition_validation.is_valid:
            return self._failure_result(
                common,
                _CpnEnablementFailureCode.INVALID_DEFINITION,
                "definition_validation",
                "a structurally valid colored Petri-net definition",
                "definition validation returned findings",
                "enablement was not evaluated",
                definition_validation.issues,
            )
        marking_validation = _CpnMarkingValidator().execute(definition, marking)
        if not marking_validation.is_valid:
            return self._failure_result(
                common,
                _CpnEnablementFailureCode.INVALID_MARKING,
                "marking_validation",
                "a complete marking compatible with the exact definition",
                "marking validation returned findings",
                "enablement was not evaluated",
                marking_validation.issues,
            )
        if expression_evaluator_version != _EXPRESSION_EVALUATOR_VERSION:
            return self._unsupported(
                common,
                _CpnEnablementFailureCode.UNSUPPORTED_EXPRESSION_EVALUATOR,
                "expression_evaluator_resolution",
                _EXPRESSION_EVALUATOR_VERSION.value,
                expression_evaluator_version.value,
            )
        if ordering_policy_version != _ORDERING_POLICY_VERSION:
            return self._unsupported(
                common,
                _CpnEnablementFailureCode.UNSUPPORTED_ORDERING_POLICY,
                "ordering_policy_resolution",
                _ORDERING_POLICY_VERSION.value,
                ordering_policy_version.value,
            )

        priority = {
            identity: position
            for position, identity in enumerate(definition.transition_priority)
        }
        enabled: set[_CpnBinding] = set()
        by_place = {place.place_name: place.tokens for place in marking.places}
        evaluator = _CpnExpressionEvaluator()
        for transition in definition.transitions:
            arcs = tuple(
                arc
                for arc in definition.arcs
                if arc.transition_name == transition.name
                and arc.input_inscription is not None
            )
            inhibited = False
            demands: list[tuple[object, _CpnInputMode, _CpnTokenPattern]] = []
            candidates: list[tuple[tuple[int, _CpnToken], ...]] = []
            for arc in arcs:
                inscription = arc.input_inscription
                assert inscription is not None
                tokens = by_place[arc.place_name]
                if inscription.mode is _CpnInputMode.INHIBIT:
                    for pattern in inscription.patterns:
                        if any(
                            token.color_name in pattern.allowed_color_names
                            for token in tokens
                        ):
                            inhibited = True
                            break
                    if inhibited:
                        break
                    continue
                for pattern in inscription.patterns:
                    assert type(pattern) is _CpnTokenPattern
                    demands.append((arc.place_name, inscription.mode, pattern))
                    candidates.append(
                        tuple(
                            (index, token)
                            for index, token in enumerate(tokens)
                            if token.color_name in pattern.allowed_color_names
                        )
                    )
            if inhibited or any(not items for items in candidates):
                continue
            choices = product(*candidates) if candidates else [()]
            for selected in choices:
                reserved: set[tuple[object, _CpnInputMode, int]] = set()
                feasible = True
                values: dict[object, _CpnValue] = {}
                for (place, mode, pattern), (index, token) in zip(
                    demands, selected, strict=True
                ):
                    key = (place, mode, index)
                    if key in reserved:
                        feasible = False
                        break
                    reserved.add(key)
                    values[pattern.variable_name] = token.value
                if not feasible:
                    continue
                binding = _CpnBinding(
                    transition.name,
                    tuple(
                        _CpnBindingVariable(variable, values[variable])
                        for variable in transition.input_variable_names
                    ),
                )
                try:
                    guard_value = evaluator.evaluate_guard(
                        transition.guard, binding
                    ).value
                except TypeError as exc:
                    return self._failure_result(
                        common,
                        _CpnEnablementFailureCode.GUARD_EVALUATION_FAILED,
                        "guard_evaluation",
                        "a total well-typed guard for every feasible binding",
                        f"guard failed for transition {transition.name.value}",
                        f"{type(exc).__name__}: {exc}",
                    )
                if guard_value:
                    enabled.add(binding)
        ordered = tuple(
            sorted(
                enabled,
                key=lambda binding: (
                    priority[binding.transition_name],
                    tuple(_value_key(item.value) for item in binding.variables),
                ),
            )
        )
        identity = _result_identity(*common, ordered, None)
        return _CpnEnablementResult(
            identity,
            definition.name,
            definition.selection_policy,
            marking.identifier,
            expression_evaluator_version,
            ordering_policy_version,
            _TRANSITION_ENABLER_VERSION,
            enabled_bindings=ordered,
        )

    @staticmethod
    def _failure_result(
        common: tuple[
            _CpnDefinition,
            _CpnMarking,
            _CpnExpressionEvaluatorVersion,
            _CpnOrderingPolicyVersion,
            _CpnTransitionEnablerVersion,
        ],
        code: _CpnEnablementFailureCode,
        phase: str,
        expected: str,
        observed: str,
        diagnostic: str,
        issues: tuple[_CpnValidationIssue, ...] = (),
    ) -> _CpnEnablementResult:
        """Build one identity-bound closed failure result."""
        issue_state = tuple(
            (
                issue.path,
                issue.code.value,
                issue.related_names,
                issue.message,
            )
            for issue in issues
        )
        failure_state: tuple[SerializableValue, ...] = (
            code.value,
            phase,
            expected,
            observed,
            diagnostic,
            issue_state,
        )
        result_identity = _result_identity(*common, None, failure_state)
        failure = _CpnEnablementFailure(
            result_identity,
            code,
            phase,
            expected,
            observed,
            diagnostic,
            issues,
        )
        (
            definition,
            marking,
            expression_evaluator_version,
            ordering_policy_version,
            transition_enabler_version,
        ) = common
        return _CpnEnablementResult(
            result_identity,
            definition.name,
            definition.selection_policy,
            marking.identifier,
            expression_evaluator_version,
            ordering_policy_version,
            transition_enabler_version,
            failure=failure,
        )

    @classmethod
    def _unsupported(
        cls,
        common: tuple[
            _CpnDefinition,
            _CpnMarking,
            _CpnExpressionEvaluatorVersion,
            _CpnOrderingPolicyVersion,
            _CpnTransitionEnablerVersion,
        ],
        code: _CpnEnablementFailureCode,
        phase: str,
        expected: str,
        observed: str,
    ) -> _CpnEnablementResult:
        """Return one unsupported-semantic-version failure."""
        return cls._failure_result(
            common,
            code,
            phase,
            expected,
            observed,
            "enablement was not evaluated under an unsupported semantic version",
        )
