"""Canonical closed CPN expression evaluator."""

from __future__ import annotations

from ...expressions import (
    CpnGuardEvaluationResult as _CpnGuardEvaluationResult,
    CpnGuardExpression as _CpnGuardExpression,
    CpnGuardOperator as _CpnGuardOperator,
    CpnValueExpression as _CpnValueExpression,
    CpnValueExpressionKind as _CpnValueExpressionKind,
)
from ...markings import CpnBinding as _CpnBinding
from ...values import CpnValue as _CpnValue, CpnValueKind as _CpnValueKind


def _compare_integers(
    operator: _CpnGuardOperator,
    left: int,
    right: int,
) -> bool:
    """Compare two exact integer values with one ordering operator."""
    if operator is _CpnGuardOperator.LESS_THAN:
        return left < right
    if operator is _CpnGuardOperator.LESS_THAN_OR_EQUAL:
        return left <= right
    if operator is _CpnGuardOperator.GREATER_THAN:
        return left > right
    return left >= right


def _compare_reals(
    operator: _CpnGuardOperator,
    left: float,
    right: float,
) -> bool:
    """Compare two exact finite real values with one ordering operator."""
    if operator is _CpnGuardOperator.LESS_THAN:
        return left < right
    if operator is _CpnGuardOperator.LESS_THAN_OR_EQUAL:
        return left <= right
    if operator is _CpnGuardOperator.GREATER_THAN:
        return left > right
    return left >= right


def _compare_strings(
    operator: _CpnGuardOperator,
    left: str,
    right: str,
) -> bool:
    """Compare two exact strings with one ordering operator."""
    if operator is _CpnGuardOperator.LESS_THAN:
        return left < right
    if operator is _CpnGuardOperator.LESS_THAN_OR_EQUAL:
        return left <= right
    if operator is _CpnGuardOperator.GREATER_THAN:
        return left > right
    return left >= right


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
        expression: _CpnValueExpression,
        binding: _CpnBinding,
    ) -> _CpnValue:
        """Evaluate one literal or bound-variable expression.

        Raises
        ------
        TypeError
            An argument has the wrong nominal type.
        KeyError
            The requested variable is absent from ``binding``.
        """
        if type(expression) is not _CpnValueExpression:
            raise TypeError("expression must be CpnValueExpression")
        if type(binding) is not _CpnBinding:
            raise TypeError("binding must be CpnBinding")
        if expression.kind is _CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            return expression.literal
        assert expression.variable_identity is not None
        assignments = {
            item.variable_identity: item.value for item in binding.assignments
        }
        return assignments[expression.variable_identity]

    def evaluate_guard(
        self,
        guard: _CpnGuardExpression,
        binding: _CpnBinding,
    ) -> _CpnGuardEvaluationResult:
        """Evaluate one pure guard with strict equal-kind comparison semantics.

        Raises
        ------
        TypeError
            An argument has the wrong type, comparison kinds differ, or ordering is
            requested for a non-orderable value kind.
        KeyError
            A requested variable is absent from ``binding``.
        """
        if type(guard) is not _CpnGuardExpression:
            raise TypeError("guard must be CpnGuardExpression")
        if type(binding) is not _CpnBinding:
            raise TypeError("binding must be CpnBinding")
        operator = guard.operator
        if operator is _CpnGuardOperator.TRUE:
            return _CpnGuardEvaluationResult(True)
        if operator is _CpnGuardOperator.FALSE:
            return _CpnGuardEvaluationResult(False)
        if operator is _CpnGuardOperator.ALL:
            return _CpnGuardEvaluationResult(
                all(
                    self.evaluate_guard(item, binding).value
                    for item in guard.operands
                )
            )
        if operator is _CpnGuardOperator.ANY:
            return _CpnGuardEvaluationResult(
                any(
                    self.evaluate_guard(item, binding).value
                    for item in guard.operands
                )
            )
        if operator is _CpnGuardOperator.NOT:
            return _CpnGuardEvaluationResult(
                not self.evaluate_guard(guard.operands[0], binding).value
            )
        assert guard.left is not None and guard.right is not None
        left = self.evaluate_value(guard.left, binding)
        right = self.evaluate_value(guard.right, binding)
        if left.kind is not right.kind:
            raise TypeError("guard comparison requires equal value kinds")
        if operator is _CpnGuardOperator.EQUAL:
            return _CpnGuardEvaluationResult(left.value == right.value)
        if operator is _CpnGuardOperator.NOT_EQUAL:
            return _CpnGuardEvaluationResult(left.value != right.value)
        if left.kind is _CpnValueKind.INTEGER:
            assert type(left.value) is int
            assert type(right.value) is int
            value = _compare_integers(operator, left.value, right.value)
        elif left.kind is _CpnValueKind.REAL:
            assert type(left.value) is float
            assert type(right.value) is float
            value = _compare_reals(operator, left.value, right.value)
        elif left.kind is _CpnValueKind.STRING:
            assert type(left.value) is str
            assert type(right.value) is str
            value = _compare_strings(operator, left.value, right.value)
        else:
            raise TypeError(
                "ordering guard requires integer, real, or string values"
            )
        return _CpnGuardEvaluationResult(value)
