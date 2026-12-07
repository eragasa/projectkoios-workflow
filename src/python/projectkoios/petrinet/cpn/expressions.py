"""Closed declarative expressions, inscriptions, and pure evaluation.

The generic expression language admits literals and definition-owned bound
variables only. It has no source text, callable, attribute traversal, import,
``eval``, filesystem, network, Workflow, Task, or scientific-policy surface.
Transitions compose input patterns, an optional guard, and output templates;
the public evaluator evaluates only values and guards and grants no firing or
execution authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, cast, final

from .markings import (
    CpnBinding,
    CpnBindingVariableName,
)
from .values import (
    CpnColorIdentifier,
    CpnValue,
    CpnValueKind,
)


class CpnValueExpressionKind(StrEnum):
    """Closed alternatives for obtaining one generic value.

    Attributes
    ----------
    LITERAL
        Return the expression's exact tagged literal.
    VARIABLE
        Resolve one nominal variable from the supplied transition binding.
    """

    LITERAL = "literal"
    VARIABLE = "variable"


class CpnGuardOperator(StrEnum):
    """Closed Boolean and exact-comparison guard operators."""

    TRUE = "true"
    FALSE = "false"
    ALL = "all"
    ANY = "any"
    NOT = "not"
    EQUAL = "equal"
    NOT_EQUAL = "not_equal"
    LESS_THAN = "less_than"
    LESS_THAN_OR_EQUAL = "less_than_or_equal"
    GREATER_THAN = "greater_than"
    GREATER_THAN_OR_EQUAL = "greater_than_or_equal"


class CpnInputMode(StrEnum):
    """Generic input-inscription token behavior.

    Attributes
    ----------
    CONSUME
        Matching tokens are consumed by successful firing.
    READ
        Matching tokens enable firing but remain in the successor.
    INHIBIT
        Firing is enabled only when no matching token is present.
    """

    CONSUME = "consume"
    READ = "read"
    INHIBIT = "inhibit"


@dataclass(frozen=True, slots=True)
class CpnValueExpression:
    """One closed declarative generic value expression.

    Parameters
    ----------
    kind
        Exact expression discriminant.
    literal
        Tagged literal required only for ``LITERAL``.
    variable_identity
        Nominal binding variable required only for ``VARIABLE``.

    Raises
    ------
    TypeError
        A field has the wrong semantic or nominal type.
    ValueError
        Fields do not match exactly one expression variant.
    """

    kind: CpnValueExpressionKind
    literal: CpnValue | None = None
    variable_identity: CpnBindingVariableName | None = None

    def __post_init__(self) -> None:
        """Enforce one exact closed expression variant."""
        if not isinstance(self.kind, CpnValueExpressionKind):
            raise TypeError("kind must be CpnValueExpressionKind")
        if self.literal is not None and type(self.literal) is not CpnValue:
            raise TypeError("literal must be CpnValue or None")
        if self.variable_identity is not None and (
            type(self.variable_identity) is not CpnBindingVariableName
        ):
            raise TypeError(
                "variable_identity must be CpnBindingVariableName or None"
            )
        valid = (
            self.kind is CpnValueExpressionKind.LITERAL
            and self.literal is not None
            and self.variable_identity is None
        ) or (
            self.kind is CpnValueExpressionKind.VARIABLE
            and self.literal is None
            and self.variable_identity is not None
        )
        if not valid:
            raise ValueError("expression fields do not match its kind")


@dataclass(frozen=True, slots=True)
class CpnGuardExpression:
    """One pure Boolean expression with operator-specific arity.

    Parameters
    ----------
    operator
        Closed Boolean or comparison operator.
    operands
        Ordered nested guards for ``ALL``, ``ANY``, or ``NOT``.
    left, right
        Value expressions required by comparison operators.

    Raises
    ------
    TypeError
        A field has the wrong semantic type.
    ValueError
        Fields violate the selected operator's exact arity.
    """

    operator: CpnGuardOperator
    operands: tuple[CpnGuardExpression, ...] = ()
    left: CpnValueExpression | None = None
    right: CpnValueExpression | None = None

    def __post_init__(self) -> None:
        """Validate closed guard structure and arity."""
        if not isinstance(self.operator, CpnGuardOperator):
            raise TypeError("operator must be CpnGuardOperator")
        if type(self.operands) is not tuple or any(
            type(item) is not CpnGuardExpression for item in self.operands
        ):
            raise TypeError("operands must be a tuple of CpnGuardExpression")
        for name in ("left", "right"):
            value = getattr(self, name)
            if value is not None and type(value) is not CpnValueExpression:
                raise TypeError(f"{name} must be CpnValueExpression or None")
        constants = {
            CpnGuardOperator.TRUE,
            CpnGuardOperator.FALSE,
        }
        composites = {
            CpnGuardOperator.ALL,
            CpnGuardOperator.ANY,
        }
        comparisons = (
            set(CpnGuardOperator)
            - constants
            - composites
            - {CpnGuardOperator.NOT}
        )
        if self.operator in constants:
            valid = (
                not self.operands and self.left is None and self.right is None
            )
        elif self.operator in composites:
            valid = (
                bool(self.operands) and self.left is None and self.right is None
            )
        elif self.operator is CpnGuardOperator.NOT:
            valid = (
                len(self.operands) == 1
                and self.left is None
                and self.right is None
            )
        else:
            valid = (
                self.operator in comparisons
                and not self.operands
                and self.left is not None
                and self.right is not None
            )
        if not valid:
            raise ValueError("guard fields do not match operator arity")


@dataclass(frozen=True, slots=True)
class CpnTokenPattern:
    """One input variable and its nonempty admitted color set.

    Parameters
    ----------
    variable_identity
        Nominal variable receiving a matched token's value.
    allowed_color_identities
        Nonempty unique color set stored in canonical identity order.

    Raises
    ------
    TypeError
        A field has the wrong nominal type.
    ValueError
        The admitted color set is empty or contains duplicates.
    """

    variable_identity: CpnBindingVariableName
    allowed_color_identities: tuple[CpnColorIdentifier, ...]

    def __post_init__(self) -> None:
        """Validate nominal fields and canonicalize the admitted color set."""
        if type(self.variable_identity) is not CpnBindingVariableName:
            raise TypeError("variable_identity must be CpnBindingVariableName")
        if type(self.allowed_color_identities) is not tuple or any(
            type(item) is not CpnColorIdentifier
            for item in self.allowed_color_identities
        ):
            raise TypeError(
                "allowed_color_identities must be a tuple of CpnColorIdentifier"
            )
        if not self.allowed_color_identities:
            raise ValueError("allowed_color_identities must not be empty")
        if len(set(self.allowed_color_identities)) != len(
            self.allowed_color_identities
        ):
            raise ValueError("allowed_color_identities must be unique")
        object.__setattr__(
            self,
            "allowed_color_identities",
            tuple(
                sorted(
                    self.allowed_color_identities, key=lambda item: item.value
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnInhibitorPattern:
    """One nonbinding color predicate for an inhibitor input arc.

    Parameters
    ----------
    allowed_color_identities
        Nonempty unique color set stored in canonical identity order.

    Raises
    ------
    TypeError
        The admitted colors are not an immutable nominal color tuple.
    ValueError
        The admitted color set is empty or contains duplicates.

    Notes
    -----
    Successful inhibition means no matching token exists, so this pattern cannot
    introduce a bound variable.
    """

    allowed_color_identities: tuple[CpnColorIdentifier, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the nonbinding admitted color set."""
        if type(self.allowed_color_identities) is not tuple or any(
            type(item) is not CpnColorIdentifier
            for item in self.allowed_color_identities
        ):
            raise TypeError(
                "allowed_color_identities must be a tuple of CpnColorIdentifier"
            )
        if not self.allowed_color_identities:
            raise ValueError("allowed_color_identities must not be empty")
        if len(set(self.allowed_color_identities)) != len(
            self.allowed_color_identities
        ):
            raise ValueError("allowed_color_identities must be unique")
        object.__setattr__(
            self,
            "allowed_color_identities",
            tuple(
                sorted(
                    self.allowed_color_identities, key=lambda item: item.value
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnInputInscription:
    """Ordered multiset demand for one generic input arc.

    Parameters
    ----------
    mode
        Consume, read, or inhibitor behavior.
    patterns
        Nonempty ordered pattern demand. Consume/read modes require binding
        ``CpnTokenPattern`` members. Inhibitor mode requires nonbinding
        ``CpnInhibitorPattern`` members because successful absence
        cannot produce a variable value. Order and duplicates are meaningful.

    Raises
    ------
    TypeError
        The mode, tuple, or pattern variant has the wrong semantic type.
    ValueError
        The pattern tuple is empty.
    """

    mode: CpnInputMode
    patterns: tuple[CpnTokenPattern | CpnInhibitorPattern, ...]

    def __post_init__(self) -> None:
        """Validate exact mode and immutable nonempty pattern demand."""
        if not isinstance(self.mode, CpnInputMode):
            raise TypeError("mode must be CpnInputMode")
        if type(self.patterns) is not tuple:
            raise TypeError("patterns must be a tuple")
        if not self.patterns:
            raise ValueError("patterns must not be empty")
        expected_type = (
            CpnInhibitorPattern
            if self.mode is CpnInputMode.INHIBIT
            else CpnTokenPattern
        )
        if any(type(item) is not expected_type for item in self.patterns):
            raise TypeError(
                f"{self.mode.value} patterns must be {expected_type.__name__}"
            )


@dataclass(frozen=True, slots=True)
class CpnTokenTemplate:
    """Declarative template for one produced generic token.

    Parameters
    ----------
    color_identity
        Nominal color of the produced token.
    value_expression
        Expression producing its tagged value.
    token_identity_expression
        Optional expression that must evaluate to a string when firing requires an
        individually correlated output token. Validation occurs during firing.

    Raises
    ------
    TypeError
        A field has the wrong nominal expression or identity type.
    """

    color_identity: CpnColorIdentifier
    value_expression: CpnValueExpression
    token_identity_expression: CpnValueExpression | None = None

    def __post_init__(self) -> None:
        """Validate exact nominal template components."""
        if type(self.color_identity) is not CpnColorIdentifier:
            raise TypeError("color_identity must be CpnColorIdentifier")
        if type(self.value_expression) is not CpnValueExpression:
            raise TypeError("value_expression must be CpnValueExpression")
        if self.token_identity_expression is not None and (
            type(self.token_identity_expression) is not CpnValueExpression
        ):
            raise TypeError(
                "token_identity_expression must be CpnValueExpression or None"
            )


@dataclass(frozen=True, slots=True)
class CpnOutputInscription:
    """Nonempty ordered token templates for one generic output arc.

    Parameters
    ----------
    templates
        Immutable nonempty ordered token templates.

    Raises
    ------
    TypeError
        ``templates`` is mutable or contains a wrong semantic type.
    ValueError
        ``templates`` is empty.
    """

    templates: tuple[CpnTokenTemplate, ...]

    def __post_init__(self) -> None:
        """Require an immutable nonempty ordered template tuple."""
        if type(self.templates) is not tuple or any(
            type(item) is not CpnTokenTemplate for item in self.templates
        ):
            raise TypeError("templates must be a tuple of CpnTokenTemplate")
        if not self.templates:
            raise ValueError("templates must not be empty")


@dataclass(frozen=True, slots=True)
class CpnGuardEvaluationResult:
    """Immutable result of one successful pure guard evaluation.

    Parameters
    ----------
    value
        Exact built-in Boolean result.

    Raises
    ------
    TypeError
        ``value`` is not an exact built-in Boolean.
    """

    value: bool

    def __post_init__(self) -> None:
        """Require an exact built-in Boolean."""
        if type(self.value) is not bool:
            raise TypeError("value must be bool")


@final
class CpnExpressionEvaluator:
    """ActionObject for deterministic generic value and guard evaluation.

    The evaluator is public so enablement, firing, replay, and independent
    inspection can bind the exact operation explicitly. It is stateless, closed,
    non-subclass-policy-bearing, and grants no transition, Task, or effect authority.
    """

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected expression or domain policy."""
        raise TypeError("CpnExpressionEvaluator does not support subclasses")

    def evaluate_value(
        self,
        expression: CpnValueExpression,
        binding: CpnBinding,
    ) -> CpnValue:
        """Evaluate one literal or bound-variable expression.

        Raises
        ------
        TypeError
            An argument has the wrong nominal type.
        KeyError
            The requested variable is absent from ``binding``.
        """
        if type(expression) is not CpnValueExpression:
            raise TypeError("expression must be CpnValueExpression")
        if type(binding) is not CpnBinding:
            raise TypeError("binding must be CpnBinding")
        if expression.kind is CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            return expression.literal
        assert expression.variable_identity is not None
        assignments = {
            item.variable_identity: item.value for item in binding.assignments
        }
        return assignments[expression.variable_identity]

    def evaluate_guard(
        self,
        guard: CpnGuardExpression,
        binding: CpnBinding,
    ) -> CpnGuardEvaluationResult:
        """Evaluate one pure guard with strict equal-kind comparison semantics.

        Raises
        ------
        TypeError
            An argument has the wrong type, comparison kinds differ, or ordering is
            requested for a non-orderable value kind.
        KeyError
            A requested variable is absent from ``binding``.
        """
        if type(guard) is not CpnGuardExpression:
            raise TypeError("guard must be CpnGuardExpression")
        if type(binding) is not CpnBinding:
            raise TypeError("binding must be CpnBinding")
        operator = guard.operator
        if operator is CpnGuardOperator.TRUE:
            return CpnGuardEvaluationResult(True)
        if operator is CpnGuardOperator.FALSE:
            return CpnGuardEvaluationResult(False)
        if operator is CpnGuardOperator.ALL:
            return CpnGuardEvaluationResult(
                all(
                    self.evaluate_guard(item, binding).value
                    for item in guard.operands
                )
            )
        if operator is CpnGuardOperator.ANY:
            return CpnGuardEvaluationResult(
                any(
                    self.evaluate_guard(item, binding).value
                    for item in guard.operands
                )
            )
        if operator is CpnGuardOperator.NOT:
            return CpnGuardEvaluationResult(
                not self.evaluate_guard(guard.operands[0], binding).value
            )
        assert guard.left is not None and guard.right is not None
        left = self.evaluate_value(guard.left, binding)
        right = self.evaluate_value(guard.right, binding)
        if left.kind is not right.kind:
            raise TypeError("guard comparison requires equal value kinds")
        if operator is CpnGuardOperator.EQUAL:
            return CpnGuardEvaluationResult(left.value == right.value)
        if operator is CpnGuardOperator.NOT_EQUAL:
            return CpnGuardEvaluationResult(left.value != right.value)
        if left.kind not in {
            CpnValueKind.INTEGER,
            CpnValueKind.REAL,
            CpnValueKind.STRING,
        }:
            raise TypeError(
                "ordering guard requires integer, real, or string values"
            )
        left_ordered = cast(Any, left.value)
        right_ordered = cast(Any, right.value)
        if operator is CpnGuardOperator.LESS_THAN:
            value = left_ordered < right_ordered
        elif operator is CpnGuardOperator.LESS_THAN_OR_EQUAL:
            value = left_ordered <= right_ordered
        elif operator is CpnGuardOperator.GREATER_THAN:
            value = left_ordered > right_ordered
        else:
            value = left_ordered >= right_ordered
        return CpnGuardEvaluationResult(value)
