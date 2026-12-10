"""Closed declarative expressions, inscriptions, and pure evaluation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName as _CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.name import (
    CpnColorName as _CpnColorName,
)
from projectkoios.petrinet.cpn.values import CpnValue as _CpnValue


class CpnValueExpressionKind(StrEnum):
    """Closed alternatives for obtaining one generic value."""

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
    """Generic input-inscription token behavior."""

    CONSUME = "consume"
    READ = "read"
    INHIBIT = "inhibit"


@dataclass(frozen=True, slots=True)
class CpnValueExpression(BaseTypedRecord):
    """One closed declarative generic value expression."""

    kind: CpnValueExpressionKind
    literal: _CpnValue | None = None
    variable_name: _CpnBindingVariableName | None = None

    def __post_init__(self) -> None:
        """Enforce one exact closed expression variant."""
        super().__post_init__()
        if not isinstance(self.kind, CpnValueExpressionKind):
            raise TypeError("kind must be CpnValueExpressionKind")
        if self.literal is not None and type(self.literal) is not _CpnValue:
            raise TypeError("literal must be CpnValue or None")
        if self.variable_name is not None and (
            type(self.variable_name) is not _CpnBindingVariableName
        ):
            raise TypeError("variable_name must be CpnBindingVariableName or None")
        valid = (
            self.kind is CpnValueExpressionKind.LITERAL
            and self.literal is not None
            and self.variable_name is None
        ) or (
            self.kind is CpnValueExpressionKind.VARIABLE
            and self.literal is None
            and self.variable_name is not None
        )
        if not valid:
            raise ValueError("expression fields do not match its kind")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact value-expression state."""
        return {
            "kind": self.kind.value,
            "literal": self.literal,
            "variable_name": self.variable_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one value expression from exact typed state."""
        _require_fields(
            values=values,
            expected={"kind", "literal", "variable_name"},
            label="value expression",
        )
        kind = CpnValueExpressionKind(_require_string(values["kind"], "kind"))
        literal_value = values["literal"]
        variable_value = values["variable_name"]
        literal = (
            None
            if literal_value is None
            else _CpnValue.from_dict(_require_mapping(literal_value, "literal"))
        )
        variable_name = (
            None
            if variable_value is None
            else _CpnBindingVariableName.from_dict(
                _require_mapping(variable_value, "variable_name")
            )
        )
        return cls(kind=kind, literal=literal, variable_name=variable_name)


@dataclass(frozen=True, slots=True)
class CpnGuardExpression(BaseTypedRecord):
    """One pure Boolean expression with operator-specific arity."""

    operator: CpnGuardOperator
    operands: tuple[CpnGuardExpression, ...] = ()
    left: CpnValueExpression | None = None
    right: CpnValueExpression | None = None

    def __post_init__(self) -> None:
        """Validate closed guard structure and arity."""
        super().__post_init__()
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
        constants = {CpnGuardOperator.TRUE, CpnGuardOperator.FALSE}
        composites = {CpnGuardOperator.ALL, CpnGuardOperator.ANY}
        comparisons = (
            set(CpnGuardOperator) - constants - composites - {CpnGuardOperator.NOT}
        )
        if self.operator in constants:
            valid = not self.operands and self.left is None and self.right is None
        elif self.operator in composites:
            valid = bool(self.operands) and self.left is None and self.right is None
        elif self.operator is CpnGuardOperator.NOT:
            valid = len(self.operands) == 1 and self.left is None and self.right is None
        else:
            valid = (
                self.operator in comparisons
                and not self.operands
                and self.left is not None
                and self.right is not None
            )
        if not valid:
            raise ValueError("guard fields do not match operator arity")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact guard-expression state."""
        return {
            "operator": self.operator.value,
            "operands": self.operands,
            "left": self.left,
            "right": self.right,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one guard expression from exact typed state."""
        _require_fields(
            values=values,
            expected={"operator", "operands", "left", "right"},
            label="guard expression",
        )
        operands = tuple(
            cls.from_dict(_require_mapping(item, "guard operand"))
            for item in _require_tuple(values["operands"], "operands")
        )
        left_value = values["left"]
        right_value = values["right"]
        return cls(
            operator=CpnGuardOperator(_require_string(values["operator"], "operator")),
            operands=operands,
            left=(
                None
                if left_value is None
                else CpnValueExpression.from_dict(_require_mapping(left_value, "left"))
            ),
            right=(
                None
                if right_value is None
                else CpnValueExpression.from_dict(
                    _require_mapping(right_value, "right")
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnTokenPattern(BaseTypedRecord):
    """One input variable and its nonempty admitted color set."""

    variable_name: _CpnBindingVariableName
    allowed_color_names: tuple[_CpnColorName, ...]

    def __post_init__(self) -> None:
        """Validate nominal fields and canonicalize the admitted color set."""
        super().__post_init__()
        if type(self.variable_name) is not _CpnBindingVariableName:
            raise TypeError("variable_name must be CpnBindingVariableName")
        if type(self.allowed_color_names) is not tuple or any(
            type(item) is not _CpnColorName for item in self.allowed_color_names
        ):
            raise TypeError("allowed_color_names must be a tuple of CpnColorName")
        if not self.allowed_color_names:
            raise ValueError("allowed_color_names must not be empty")
        if len(set(self.allowed_color_names)) != len(self.allowed_color_names):
            raise ValueError("allowed_color_names must be unique")
        object.__setattr__(
            self,
            "allowed_color_names",
            tuple(sorted(self.allowed_color_names, key=lambda item: item.value)),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact binding pattern state."""
        return {
            "variable_name": self.variable_name,
            "allowed_color_names": self.allowed_color_names,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one binding pattern from exact typed state."""
        _require_fields(
            values=values,
            expected={"variable_name", "allowed_color_names"},
            label="token pattern",
        )
        return cls(
            variable_name=_CpnBindingVariableName.from_dict(
                _require_mapping(values["variable_name"], "variable_name")
            ),
            allowed_color_names=tuple(
                _CpnColorName.from_dict(_require_mapping(item, "allowed color name"))
                for item in _require_tuple(
                    values["allowed_color_names"],
                    "allowed_color_names",
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnInhibitorPattern(BaseTypedRecord):
    """One nonbinding color predicate for an inhibitor input arc."""

    allowed_color_names: tuple[_CpnColorName, ...]

    def __post_init__(self) -> None:
        """Validate and canonicalize the nonbinding admitted color set."""
        super().__post_init__()
        if type(self.allowed_color_names) is not tuple or any(
            type(item) is not _CpnColorName for item in self.allowed_color_names
        ):
            raise TypeError("allowed_color_names must be a tuple of CpnColorName")
        if not self.allowed_color_names:
            raise ValueError("allowed_color_names must not be empty")
        if len(set(self.allowed_color_names)) != len(self.allowed_color_names):
            raise ValueError("allowed_color_names must be unique")
        object.__setattr__(
            self,
            "allowed_color_names",
            tuple(sorted(self.allowed_color_names, key=lambda item: item.value)),
        )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact inhibitor pattern state."""
        return {"allowed_color_names": self.allowed_color_names}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one inhibitor pattern from exact typed state."""
        _require_fields(
            values=values,
            expected={"allowed_color_names"},
            label="inhibitor pattern",
        )
        return cls(
            allowed_color_names=tuple(
                _CpnColorName.from_dict(_require_mapping(item, "allowed color name"))
                for item in _require_tuple(
                    values["allowed_color_names"],
                    "allowed_color_names",
                )
            )
        )


@dataclass(frozen=True, slots=True)
class CpnInputInscription(BaseTypedRecord):
    """Ordered multiset demand for one generic input arc."""

    mode: CpnInputMode
    patterns: tuple[CpnTokenPattern | CpnInhibitorPattern, ...]

    def __post_init__(self) -> None:
        """Validate exact mode and immutable nonempty pattern demand."""
        super().__post_init__()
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

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact input-inscription state."""
        return {"mode": self.mode.value, "patterns": self.patterns}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one input inscription from exact typed state."""
        _require_fields(
            values=values,
            expected={"mode", "patterns"},
            label="input inscription",
        )
        mode = CpnInputMode(_require_string(values["mode"], "mode"))
        pattern_type = (
            CpnInhibitorPattern if mode is CpnInputMode.INHIBIT else CpnTokenPattern
        )
        patterns = tuple(
            pattern_type.from_dict(_require_mapping(item, "input pattern"))
            for item in _require_tuple(values["patterns"], "patterns")
        )
        return cls(mode=mode, patterns=patterns)


@dataclass(frozen=True, slots=True)
class CpnTokenTemplate(BaseTypedRecord):
    """Declarative template for one produced generic token."""

    color_name: _CpnColorName
    value_expression: CpnValueExpression
    token_identifier_expression: CpnValueExpression | None = None

    def __post_init__(self) -> None:
        """Validate exact nominal template components."""
        super().__post_init__()
        if type(self.color_name) is not _CpnColorName:
            raise TypeError("color_name must be CpnColorName")
        if type(self.value_expression) is not CpnValueExpression:
            raise TypeError("value_expression must be CpnValueExpression")
        if self.token_identifier_expression is not None and (
            type(self.token_identifier_expression) is not CpnValueExpression
        ):
            raise TypeError(
                "token_identifier_expression must be CpnValueExpression or None"
            )

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact token-template state."""
        return {
            "color_name": self.color_name,
            "value_expression": self.value_expression,
            "token_identifier_expression": self.token_identifier_expression,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one token template from exact typed state."""
        _require_fields(
            values=values,
            expected={
                "color_name",
                "value_expression",
                "token_identifier_expression",
            },
            label="token template",
        )
        identifier_expression = values["token_identifier_expression"]
        return cls(
            color_name=_CpnColorName.from_dict(
                _require_mapping(values["color_name"], "color_name")
            ),
            value_expression=CpnValueExpression.from_dict(
                _require_mapping(values["value_expression"], "value_expression")
            ),
            token_identifier_expression=(
                None
                if identifier_expression is None
                else CpnValueExpression.from_dict(
                    _require_mapping(
                        identifier_expression,
                        "token_identifier_expression",
                    )
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class CpnOutputInscription(BaseTypedRecord):
    """Nonempty ordered token templates for one generic output arc."""

    templates: tuple[CpnTokenTemplate, ...]

    def __post_init__(self) -> None:
        """Require an immutable nonempty ordered template tuple."""
        super().__post_init__()
        if type(self.templates) is not tuple or any(
            type(item) is not CpnTokenTemplate for item in self.templates
        ):
            raise TypeError("templates must be a tuple of CpnTokenTemplate")
        if not self.templates:
            raise ValueError("templates must not be empty")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact output-inscription state."""
        return {"templates": self.templates}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one output inscription from exact typed state."""
        _require_fields(
            values=values,
            expected={"templates"},
            label="output inscription",
        )
        return cls(
            templates=tuple(
                CpnTokenTemplate.from_dict(_require_mapping(item, "token template"))
                for item in _require_tuple(values["templates"], "templates")
            )
        )


@dataclass(frozen=True, slots=True)
class CpnGuardEvaluationResult(BaseTypedRecord):
    """Immutable result of one successful pure guard evaluation."""

    value: bool

    def __post_init__(self) -> None:
        """Require an exact built-in Boolean."""
        super().__post_init__()
        if type(self.value) is not bool:
            raise TypeError("value must be bool")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact guard-result state."""
        return {"value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one guard result from exact typed state."""
        _require_fields(
            values=values,
            expected={"value"},
            label="guard evaluation result",
        )
        value = values["value"]
        if type(value) is not bool:
            raise TypeError("value must be bool")
        return cls(value=value)


def _require_fields(
    *,
    values: Mapping[str, SerializableValue],
    expected: set[str],
    label: str,
) -> None:
    """Require one exact closed field inventory."""
    if set(values) != expected:
        raise ValueError(f"{label} fields do not match the closed schema")


def _require_mapping(
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value


def _require_tuple(
    value: SerializableValue,
    label: str,
) -> tuple[SerializableValue, ...]:
    """Require one decoded typed tuple."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return value


def _require_string(value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    return value
