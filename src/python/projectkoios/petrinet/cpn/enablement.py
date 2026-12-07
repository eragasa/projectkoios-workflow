"""Complete deterministic enablement for generic colored Petri nets.

Enablement is a pure ActionObject operation over one exact definition and
marking. Private occurrence coordinates enforce multiset capacity; public
bindings contain only definition-declared variable/value assignments. The
operation performs no selection, firing, Task invocation, external effect,
persistence, authority decision, or scientific calculation.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields, is_dataclass
from enum import StrEnum
from hashlib import sha256
from itertools import product
from string import hexdigits
from typing import Any, final

from .definitions import CpnDefinition, CpnSelectionPolicy
from .expressions import (
    CpnExpressionEvaluator,
    CpnInputMode,
    CpnTokenPattern,
)
from .identity import CpnContentIdentity, CpnSemanticsVersion
from .markings import (
    CpnBinding,
    CpnBindingAssignment,
    CpnDefinitionIdentifier,
    CpnMarking,
    CpnMarkingIdentifier,
)
from .validation import (
    CpnDefinitionValidator,
    CpnMarkingValidator,
    CpnValidationIssue,
)
from .values import CpnToken, CpnValue, CpnValueKind


@dataclass(frozen=True, slots=True)
class CpnEnablementResultContentIdentity(CpnContentIdentity):
    """Content identity of one complete enablement operation result."""

    value: str

    @classmethod
    def content_identity_domain(cls) -> str:
        """Return the enablement-result content-identity domain."""
        return "enablement_result"

    def __post_init__(self) -> None:
        """Require one exact lowercase SHA-256 spelling."""
        if type(self.value) is not str:
            raise TypeError("enablement result identity value must be a string")
        if (
            len(self.value) != 64
            or self.value != self.value.lower()
            or any(character not in hexdigits for character in self.value)
        ):
            raise ValueError(
                "enablement result identity must be a lowercase SHA-256 digest"
            )


@dataclass(frozen=True, slots=True)
class CpnExpressionEvaluatorVersion(CpnSemanticsVersion):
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


@dataclass(frozen=True, slots=True)
class CpnOrderingPolicyVersion(CpnSemanticsVersion):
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


@dataclass(frozen=True, slots=True)
class CpnTransitionEnablerVersion(CpnSemanticsVersion):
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


class CpnEnablementFailureCode(StrEnum):
    """Closed operational failure codes for complete enablement."""

    INVALID_DEFINITION = "invalid_definition"
    INVALID_MARKING = "invalid_marking"
    UNSUPPORTED_EXPRESSION_EVALUATOR = "unsupported_expression_evaluator"
    UNSUPPORTED_ORDERING_POLICY = "unsupported_ordering_policy"
    GUARD_EVALUATION_FAILED = "guard_evaluation_failed"


@dataclass(frozen=True, slots=True)
class CpnEnablementFailure:
    """One structured failure with no enabled-binding payload."""

    identity: CpnEnablementResultContentIdentity
    code: CpnEnablementFailureCode
    operation_phase: str
    expected_condition: str
    observed_condition: str
    diagnostic: str
    validation_issues: tuple[CpnValidationIssue, ...] = ()
    claim_boundary: tuple[str, ...] = (
        "software enablement only",
        "no firing or external effect",
        "no scientific acceptance",
    )

    def __post_init__(self) -> None:
        """Validate immutable closed failure state."""
        if type(self.identity) is not CpnEnablementResultContentIdentity:
            raise TypeError(
                "identity must be CpnEnablementResultContentIdentity"
            )
        if not isinstance(self.code, CpnEnablementFailureCode):
            raise TypeError("code must be CpnEnablementFailureCode")
        for name in (
            "operation_phase",
            "expected_condition",
            "observed_condition",
            "diagnostic",
        ):
            value = getattr(self, name)
            if type(value) is not str:
                raise TypeError(f"{name} must be a string")
            if not value:
                raise ValueError(f"{name} must not be empty")
        if type(self.validation_issues) is not tuple or any(
            type(item) is not CpnValidationIssue
            for item in self.validation_issues
        ):
            raise TypeError(
                "validation_issues must be a tuple of CpnValidationIssue"
            )
        if type(self.claim_boundary) is not tuple or any(
            type(item) is not str for item in self.claim_boundary
        ):
            raise TypeError("claim_boundary must be a tuple of strings")
        if not self.claim_boundary or any(
            not item for item in self.claim_boundary
        ):
            raise ValueError("claim_boundary must contain nonempty strings")


@dataclass(frozen=True, slots=True)
class CpnEnablementResult:
    """Closed complete success or failure for one definition and marking."""

    identity: CpnEnablementResultContentIdentity
    definition_identity: CpnDefinitionIdentifier
    selection_policy: CpnSelectionPolicy
    marking_identity: CpnMarkingIdentifier
    expression_evaluator_identity: CpnExpressionEvaluatorVersion
    ordering_policy_identity: CpnOrderingPolicyVersion
    transition_enabler_identity: CpnTransitionEnablerVersion
    enabled_bindings: tuple[CpnBinding, ...] | None = None
    failure: CpnEnablementFailure | None = None

    def __post_init__(self) -> None:
        """Enforce exact nominal identities and one closed outcome variant."""
        expected = (
            ("identity", CpnEnablementResultContentIdentity),
            ("definition_identity", CpnDefinitionIdentifier),
            ("selection_policy", CpnSelectionPolicy),
            ("marking_identity", CpnMarkingIdentifier),
            (
                "expression_evaluator_identity",
                CpnExpressionEvaluatorVersion,
            ),
            ("ordering_policy_identity", CpnOrderingPolicyVersion),
            ("transition_enabler_identity", CpnTransitionEnablerVersion),
        )
        for name, nominal_type in expected:
            if type(getattr(self, name)) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        if self.enabled_bindings is not None and (
            type(self.enabled_bindings) is not tuple
            or any(
                type(item) is not CpnBinding for item in self.enabled_bindings
            )
        ):
            raise TypeError(
                "enabled_bindings must be a tuple of CpnBinding or None"
            )
        if self.failure is not None and (
            type(self.failure) is not CpnEnablementFailure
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
        if self.failure is not None and self.failure.identity != self.identity:
            raise ValueError("failure identity must bind this result identity")

    @property
    def is_success(self) -> bool:
        """Return whether this closed result contains enabled bindings."""
        return self.enabled_bindings is not None


_EXPRESSION_EVALUATOR_IDENTITY = CpnExpressionEvaluatorVersion(
    "colored-petri-net-expression-evaluator-v1"
)
_ORDERING_POLICY_IDENTITY = CpnOrderingPolicyVersion(
    "colored-petri-net-enablement-order-v1"
)
_TRANSITION_ENABLER_IDENTITY = CpnTransitionEnablerVersion(
    "colored-petri-net-transition-enabler-v1"
)


def _value_key(value: CpnValue) -> tuple[str, Any]:
    """Return the deterministic in-memory ordering key."""
    if value.kind is CpnValueKind.NONE:
        return (value.kind.value, ())
    return (value.kind.value, value.value)


def _identity_value(value: CpnValue) -> object:
    """Return the JSON-safe canonical active-value identity representation."""
    if value.kind is CpnValueKind.REAL:
        assert type(value.value) is float
        return value.value.hex()
    if value.kind is CpnValueKind.INTEGER:
        return str(value.value)
    if value.kind is CpnValueKind.STRING_SEQUENCE:
        assert type(value.value) is tuple
        return list(value.value)
    return value.value


_HISTORICAL_CPN_TYPE_NAMES = {
    "CpnDefinitionIdentifier": "ColoredPetriNetDefinitionIdentity",
    "CpnMarkingIdentifier": "ColoredPetriNetMarkingIdentity",
    "CpnArcIdentifier": "ColoredPetriNetArcIdentity",
    "CpnColorIdentifier": "ColoredPetriNetColorIdentity",
    "CpnPlaceIdentifier": "ColoredPetriNetPlaceIdentity",
    "CpnTransitionIdentifier": "ColoredPetriNetTransitionIdentity",
    "CpnTokenIdentifier": "ColoredPetriNetTokenIdentity",
    "CpnBindingVariableName": "ColoredPetriNetBindingVariableIdentity",
    "CpnEnablementResultContentIdentity": (
        "ColoredPetriNetEnablementResultIdentity"
    ),
    "CpnSelectionDirectiveContentIdentity": (
        "ColoredPetriNetSelectionDirectiveIdentity"
    ),
    "CpnSelectionResultContentIdentity": (
        "ColoredPetriNetSelectionResultIdentity"
    ),
    "CpnFiringResultContentIdentity": "ColoredPetriNetFiringResultIdentity",
    "CpnExpressionEvaluatorVersion": (
        "ColoredPetriNetExpressionEvaluatorIdentity"
    ),
    "CpnOrderingPolicyVersion": "ColoredPetriNetOrderingPolicyIdentity",
    "CpnTransitionEnablerVersion": ("ColoredPetriNetTransitionEnablerIdentity"),
    "CpnBindingSelectorVersion": "ColoredPetriNetBindingSelectorIdentity",
    "CpnTransitionFirerVersion": "ColoredPetriNetTransitionFirerIdentity",
}


def _stable_type_name(value: object) -> str:
    """Return the retained identity label across the CPN Python renames."""
    name = type(value).__name__
    historical = _HISTORICAL_CPN_TYPE_NAMES.get(name)
    if historical is not None:
        return historical
    if name.startswith("Cpn"):
        return f"ColoredPetriNet{name.removeprefix('Cpn')}"
    return name


def _represented_state(value: object) -> object:
    """Return canonical state for exact in-memory represented-input identity."""
    if value is None or type(value) in (bool, str):
        return value
    if type(value) is int:
        return str(value)
    if type(value) is float:
        return value.hex()
    if isinstance(value, StrEnum):
        return {"enum": _stable_type_name(value), "value": value.value}
    if type(value) is tuple:
        return [_represented_state(item) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "type": _stable_type_name(value),
            "fields": [
                [item.name, _represented_state(getattr(value, item.name))]
                for item in fields(value)
            ],
        }
    raise TypeError(
        f"unsupported represented state type: {type(value).__name__}"
    )


def _result_identity(
    definition: CpnDefinition,
    marking: CpnMarking,
    expression_identity: CpnExpressionEvaluatorVersion,
    ordering_identity: CpnOrderingPolicyVersion,
    enabler_identity: CpnTransitionEnablerVersion,
    bindings: tuple[CpnBinding, ...] | None,
    failure: tuple[object, ...] | None,
) -> CpnEnablementResultContentIdentity:
    """Derive an identity closed over exact represented inputs and outcome."""
    encoded_bindings = None
    if bindings is not None:
        encoded_bindings = [
            {
                "transition": binding.transition_identity.value,
                "assignments": [
                    {
                        "variable": assignment.variable_identity.value,
                        "kind": assignment.value.kind.value,
                        "value": _identity_value(assignment.value),
                    }
                    for assignment in binding.assignments
                ],
            }
            for binding in bindings
        ]
    payload = {
        "domain": "ksdft2effmass.petrinet.colored.enablement-result-identity-v1",
        "definition": _represented_state(definition),
        "selection_policy": definition.selection_policy.value,
        "marking": _represented_state(marking),
        "expression": expression_identity.value,
        "ordering": ordering_identity.value,
        "enabler": enabler_identity.value,
        "bindings": encoded_bindings,
        "failure": failure,
    }
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return CpnEnablementResultContentIdentity(sha256(encoded).hexdigest())


@final
class CpnTransitionEnabler:
    """ActionObject enumerating the complete enabled transition/binding set."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected enablement policy."""
        raise TypeError("CpnTransitionEnabler does not support subclasses")

    def execute(
        self,
        definition: CpnDefinition,
        marking: CpnMarking,
        expression_evaluator_identity: CpnExpressionEvaluatorVersion = (
            _EXPRESSION_EVALUATOR_IDENTITY
        ),
        ordering_policy_identity: CpnOrderingPolicyVersion = (
            _ORDERING_POLICY_IDENTITY
        ),
    ) -> CpnEnablementResult:
        """Return complete deterministic enablement or one structured failure.

        Wrong public argument types raise ``TypeError``. Cross-object defects,
        unsupported semantic versions, and guard failures are represented by the
        returned closed failure variant.
        """
        expected = (
            (definition, CpnDefinition, "definition"),
            (marking, CpnMarking, "marking"),
            (
                expression_evaluator_identity,
                CpnExpressionEvaluatorVersion,
                "expression_evaluator_identity",
            ),
            (
                ordering_policy_identity,
                CpnOrderingPolicyVersion,
                "ordering_policy_identity",
            ),
        )
        for value, nominal_type, name in expected:
            if type(value) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        common = (
            definition,
            marking,
            expression_evaluator_identity,
            ordering_policy_identity,
            _TRANSITION_ENABLER_IDENTITY,
        )
        definition_validation = CpnDefinitionValidator().execute(definition)
        if not definition_validation.is_valid:
            return self._failure_result(
                common,
                CpnEnablementFailureCode.INVALID_DEFINITION,
                "definition_validation",
                "a structurally valid colored Petri-net definition",
                "definition validation returned findings",
                "enablement was not evaluated",
                definition_validation.issues,
            )
        marking_validation = CpnMarkingValidator().execute(definition, marking)
        if not marking_validation.is_valid:
            return self._failure_result(
                common,
                CpnEnablementFailureCode.INVALID_MARKING,
                "marking_validation",
                "a complete marking compatible with the exact definition",
                "marking validation returned findings",
                "enablement was not evaluated",
                marking_validation.issues,
            )
        if expression_evaluator_identity != _EXPRESSION_EVALUATOR_IDENTITY:
            return self._unsupported(
                common,
                CpnEnablementFailureCode.UNSUPPORTED_EXPRESSION_EVALUATOR,
                "expression_evaluator_resolution",
                _EXPRESSION_EVALUATOR_IDENTITY.value,
                expression_evaluator_identity.value,
            )
        if ordering_policy_identity != _ORDERING_POLICY_IDENTITY:
            return self._unsupported(
                common,
                CpnEnablementFailureCode.UNSUPPORTED_ORDERING_POLICY,
                "ordering_policy_resolution",
                _ORDERING_POLICY_IDENTITY.value,
                ordering_policy_identity.value,
            )

        priority = {
            identity: position
            for position, identity in enumerate(definition.transition_priority)
        }
        enabled: set[CpnBinding] = set()
        by_place = {
            place.place_identity: place.tokens for place in marking.places
        }
        evaluator = CpnExpressionEvaluator()
        for transition in definition.transitions:
            arcs = tuple(
                arc
                for arc in definition.arcs
                if arc.transition_identity == transition.identity
                and arc.input_inscription is not None
            )
            inhibited = False
            demands: list[tuple[object, CpnInputMode, CpnTokenPattern]] = []
            candidates: list[tuple[tuple[int, CpnToken], ...]] = []
            for arc in arcs:
                inscription = arc.input_inscription
                assert inscription is not None
                tokens = by_place[arc.place_identity]
                if inscription.mode is CpnInputMode.INHIBIT:
                    for pattern in inscription.patterns:
                        if any(
                            token.color_identity
                            in pattern.allowed_color_identities
                            for token in tokens
                        ):
                            inhibited = True
                            break
                    if inhibited:
                        break
                    continue
                for pattern in inscription.patterns:
                    assert type(pattern) is CpnTokenPattern
                    demands.append(
                        (arc.place_identity, inscription.mode, pattern)
                    )
                    candidates.append(
                        tuple(
                            (index, token)
                            for index, token in enumerate(tokens)
                            if token.color_identity
                            in pattern.allowed_color_identities
                        )
                    )
            if inhibited or any(not items for items in candidates):
                continue
            choices = product(*candidates) if candidates else [()]
            for selected in choices:
                reserved: set[tuple[object, CpnInputMode, int]] = set()
                feasible = True
                values: dict[object, CpnValue] = {}
                for (place, mode, pattern), (index, token) in zip(
                    demands, selected, strict=True
                ):
                    key = (place, mode, index)
                    if key in reserved:
                        feasible = False
                        break
                    reserved.add(key)
                    values[pattern.variable_identity] = token.value
                if not feasible:
                    continue
                binding = CpnBinding(
                    transition.identity,
                    tuple(
                        CpnBindingAssignment(variable, values[variable])
                        for variable in transition.input_variable_identities
                    ),
                )
                try:
                    guard_value = evaluator.evaluate_guard(
                        transition.guard, binding
                    ).value
                except TypeError as exc:
                    return self._failure_result(
                        common,
                        CpnEnablementFailureCode.GUARD_EVALUATION_FAILED,
                        "guard_evaluation",
                        "a total well-typed guard for every feasible binding",
                        f"guard failed for transition {transition.identity.value}",
                        f"{type(exc).__name__}: {exc}",
                    )
                if guard_value:
                    enabled.add(binding)
        ordered = tuple(
            sorted(
                enabled,
                key=lambda binding: (
                    priority[binding.transition_identity],
                    tuple(
                        _value_key(item.value) for item in binding.assignments
                    ),
                ),
            )
        )
        identity = _result_identity(*common, ordered, None)
        return CpnEnablementResult(
            identity,
            definition.identity,
            definition.selection_policy,
            marking.identity,
            expression_evaluator_identity,
            ordering_policy_identity,
            _TRANSITION_ENABLER_IDENTITY,
            enabled_bindings=ordered,
        )

    @staticmethod
    def _failure_result(
        common: tuple[
            CpnDefinition,
            CpnMarking,
            CpnExpressionEvaluatorVersion,
            CpnOrderingPolicyVersion,
            CpnTransitionEnablerVersion,
        ],
        code: CpnEnablementFailureCode,
        phase: str,
        expected: str,
        observed: str,
        diagnostic: str,
        issues: tuple[CpnValidationIssue, ...] = (),
    ) -> CpnEnablementResult:
        """Build one identity-bound closed failure result."""
        issue_state = tuple(
            (
                issue.path,
                issue.code.value,
                issue.related_identities,
                issue.message,
            )
            for issue in issues
        )
        failure_state: tuple[object, ...] = (
            code.value,
            phase,
            expected,
            observed,
            diagnostic,
            issue_state,
        )
        result_identity = _result_identity(*common, None, failure_state)
        failure = CpnEnablementFailure(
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
            expression_identity,
            ordering_identity,
            enabler_identity,
        ) = common
        return CpnEnablementResult(
            result_identity,
            definition.identity,
            definition.selection_policy,
            marking.identity,
            expression_identity,
            ordering_identity,
            enabler_identity,
            failure=failure,
        )

    @classmethod
    def _unsupported(
        cls,
        common: tuple[
            CpnDefinition,
            CpnMarking,
            CpnExpressionEvaluatorVersion,
            CpnOrderingPolicyVersion,
            CpnTransitionEnablerVersion,
        ],
        code: CpnEnablementFailureCode,
        phase: str,
        expected: str,
        observed: str,
    ) -> CpnEnablementResult:
        """Return one unsupported-semantic-version failure."""
        return cls._failure_result(
            common,
            code,
            phase,
            expected,
            observed,
            "enablement was not evaluated under an unsupported semantic version",
        )
