"""Fail-closed profile validation and generated-expression compilation."""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInputMode,
    CpnTokenPattern,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.petrinet.cpn.validation import (
    CpnDefinitionValidator,
    CpnMarkingValidator,
)
from projectkoios.petrinet.cpn.values import CpnValueKind

from .errors import SnakesUnsupportedProfileError

VariableSources = dict[CpnBindingVariableName, str]
VariableKinds = dict[
    CpnBindingVariableName,
    frozenset[CpnValueKind],
]


@final
class SnakesExpressionCompiler:
    """Compile only the closed canonical grammar to adapter-owned source."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected expression policy."""
        raise TypeError("SnakesExpressionCompiler does not support subclasses")

    def guard_source(
        self,
        guard: CpnGuardExpression,
        variable_sources: VariableSources,
    ) -> str:
        """Compile one closed canonical guard to generated-only source."""
        operator = guard.operator
        if operator is CpnGuardOperator.TRUE:
            return "True"
        if operator is CpnGuardOperator.FALSE:
            return "False"
        if operator in {
            CpnGuardOperator.ALL,
            CpnGuardOperator.ANY,
        }:
            joiner = " and " if operator is CpnGuardOperator.ALL else " or "
            return (
                "("
                + joiner.join(
                    self.guard_source(item, variable_sources)
                    for item in guard.operands
                )
                + ")"
            )
        if operator is CpnGuardOperator.NOT:
            nested = self.guard_source(guard.operands[0], variable_sources)
            return f"(not {nested})"
        assert guard.left is not None and guard.right is not None
        left_kind, left_value = self._guard_value_source(
            guard.left, variable_sources
        )
        right_kind, right_value = self._guard_value_source(
            guard.right, variable_sources
        )
        operator_source = {
            CpnGuardOperator.EQUAL: "==",
            CpnGuardOperator.NOT_EQUAL: "!=",
            CpnGuardOperator.LESS_THAN: "<",
            CpnGuardOperator.LESS_THAN_OR_EQUAL: "<=",
            CpnGuardOperator.GREATER_THAN: ">",
            CpnGuardOperator.GREATER_THAN_OR_EQUAL: ">=",
        }[operator]
        return (
            f"(({left_kind}) == ({right_kind}) and "
            f"({left_value}) {operator_source} ({right_value}))"
        )

    def output_value_source(
        self,
        expression: CpnValueExpression,
        variable_sources: VariableSources,
    ) -> tuple[str, str, bool]:
        """Return kind/value source and whether the expression is literal."""
        if expression.kind is CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            return (
                repr(expression.literal.kind.value),
                repr(expression.literal.value),
                True,
            )
        source = self._variable_source(expression, variable_sources, "output")
        return f"{source}.value_kind", f"{source}.value", False

    def output_identity_source(
        self,
        expression: CpnValueExpression | None,
        variable_sources: VariableSources,
    ) -> tuple[str, bool]:
        """Return source for one optional output identity."""
        if expression is None:
            return "None", True
        if expression.kind is CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            if expression.literal.kind is not CpnValueKind.STRING:
                raise SnakesUnsupportedProfileError(
                    "literal output token identity must be a string"
                )
            return repr(expression.literal.value), True
        source = self._variable_source(
            expression, variable_sources, "output identity"
        )
        return f"{source}.value", False

    def value_kind_options(
        self,
        expression: CpnValueExpression,
        variable_kinds: VariableKinds,
    ) -> frozenset[CpnValueKind]:
        """Return statically admitted kinds for one closed expression."""
        if expression.kind is CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            return frozenset((expression.literal.kind,))
        assert expression.variable_identity is not None
        try:
            return variable_kinds[expression.variable_identity]
        except KeyError as exc:
            raise SnakesUnsupportedProfileError(
                "expression variable is not bound by an input pattern"
            ) from exc

    def validate_guard(
        self,
        guard: CpnGuardExpression,
        variable_kinds: VariableKinds,
    ) -> None:
        """Require statically closed canonical comparison-kind behavior."""
        if guard.operator in {
            CpnGuardOperator.TRUE,
            CpnGuardOperator.FALSE,
        }:
            return
        if guard.operator in {
            CpnGuardOperator.ALL,
            CpnGuardOperator.ANY,
            CpnGuardOperator.NOT,
        }:
            for operand in guard.operands:
                self.validate_guard(operand, variable_kinds)
            return
        assert guard.left is not None and guard.right is not None
        left = self.value_kind_options(guard.left, variable_kinds)
        right = self.value_kind_options(guard.right, variable_kinds)
        if len(left) != 1 or left != right:
            raise SnakesUnsupportedProfileError(
                "guard comparison kinds must be one statically equal kind"
            )
        if guard.operator not in {
            CpnGuardOperator.EQUAL,
            CpnGuardOperator.NOT_EQUAL,
        } and next(iter(left)) not in {
            CpnValueKind.INTEGER,
            CpnValueKind.REAL,
            CpnValueKind.STRING,
        }:
            raise SnakesUnsupportedProfileError(
                "ordering guards require integer, real, or string values"
            )

    def _guard_value_source(
        self,
        expression: CpnValueExpression,
        variable_sources: VariableSources,
    ) -> tuple[str, str]:
        """Compile one closed value expression used by a guard."""
        if expression.kind is CpnValueExpressionKind.LITERAL:
            assert expression.literal is not None
            return repr(expression.literal.kind.value), repr(
                expression.literal.value
            )
        source = self._variable_source(expression, variable_sources, "guard")
        return f"{source}.value_kind", f"{source}.value"

    @staticmethod
    def _variable_source(
        expression: CpnValueExpression,
        variable_sources: VariableSources,
        role: str,
    ) -> str:
        """Resolve one definition-owned variable to a generated safe name."""
        assert expression.variable_identity is not None
        try:
            return variable_sources[expression.variable_identity]
        except KeyError as exc:
            raise SnakesUnsupportedProfileError(
                f"{role} variable is not bound by an input pattern"
            ) from exc


@final
class SnakesProfileValidator:
    """Validate canonical inputs against the bounded first-spike profile."""

    def __init__(
        self, compiler: SnakesExpressionCompiler | None = None
    ) -> None:
        """Bind the exact closed expression compiler."""
        self._compiler = compiler or SnakesExpressionCompiler()
        if type(self._compiler) is not SnakesExpressionCompiler:
            raise TypeError("compiler must be SnakesExpressionCompiler")

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected profile policy."""
        raise TypeError("SnakesProfileValidator does not support subclasses")

    def validate(
        self,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> None:
        """Validate canonical structure and every admitted translation shape."""
        if type(definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        if not CpnDefinitionValidator().execute(definition).is_valid:
            raise SnakesUnsupportedProfileError("definition is not valid")
        if not CpnMarkingValidator().execute(definition, marking).is_valid:
            raise SnakesUnsupportedProfileError("marking is not valid")
        self._reject_external_outputs(definition)
        self._reject_mixed_inhibitors(definition)
        self._validate_expressions(definition)

    @staticmethod
    def _reject_external_outputs(definition: CpnDefinition) -> None:
        """Reject the deferred result-admission surface."""
        if any(
            transition.external_output_variable_identities
            for transition in definition.transitions
        ):
            raise SnakesUnsupportedProfileError(
                "external-output variables are outside Spike 1"
            )

    @staticmethod
    def _reject_mixed_inhibitors(definition: CpnDefinition) -> None:
        """Reject mixed inhibitor/read/consume shapes on one pair."""
        modes_by_pair: dict[tuple[object, object], set[CpnInputMode]] = {}
        for arc in definition.arcs:
            if arc.input_inscription is None:
                continue
            pair = (arc.place_identity, arc.transition_identity)
            modes_by_pair.setdefault(pair, set()).add(
                arc.input_inscription.mode
            )
        if any(
            CpnInputMode.INHIBIT in modes and len(modes) > 1
            for modes in modes_by_pair.values()
        ):
            raise SnakesUnsupportedProfileError(
                "mixed inhibit/read/consume input pairs are outside Spike 1"
            )

    def _validate_expressions(self, definition: CpnDefinition) -> None:
        """Validate static kind closure for guards and output identities."""
        colors = {
            item.identity: item.allowed_value_kinds
            for item in definition.colors
        }
        for transition in definition.transitions:
            variable_kinds: VariableKinds = {}
            for arc in definition.arcs:
                if (
                    arc.transition_identity != transition.identity
                    or arc.input_inscription is None
                    or arc.input_inscription.mode is CpnInputMode.INHIBIT
                ):
                    continue
                for pattern in arc.input_inscription.patterns:
                    if type(pattern) is not CpnTokenPattern:
                        raise SnakesUnsupportedProfileError(
                            "consume/read inputs require token patterns"
                        )
                    admitted = frozenset(
                        kind
                        for color in pattern.allowed_color_identities
                        for kind in colors[color]
                    )
                    previous = variable_kinds.get(pattern.variable_identity)
                    variable_kinds[pattern.variable_identity] = (
                        admitted if previous is None else previous & admitted
                    )
            if any(not kinds for kinds in variable_kinds.values()):
                raise SnakesUnsupportedProfileError(
                    "repeated input variables have no common value kind"
                )
            self._compiler.validate_guard(transition.guard, variable_kinds)
            self._validate_output_identities(
                definition, transition.identity, variable_kinds
            )

    def _validate_output_identities(
        self,
        definition: CpnDefinition,
        transition_identity: object,
        variable_kinds: VariableKinds,
    ) -> None:
        """Require optional produced-token identities to be strings."""
        for arc in definition.arcs:
            if (
                arc.transition_identity != transition_identity
                or arc.output_inscription is None
            ):
                continue
            for template in arc.output_inscription.templates:
                expression = template.token_identity_expression
                if expression is not None and self._compiler.value_kind_options(
                    expression, variable_kinds
                ) != frozenset((CpnValueKind.STRING,)):
                    raise SnakesUnsupportedProfileError(
                        "output token identities must be statically "
                        "string-valued"
                    )
