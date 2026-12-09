"""Immutable generic colored-Petri-net values and tokens."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .color.name import CpnColorName as _CpnColorName
from .token.identifier import CpnTokenIdentifier as _CpnTokenIdentifier

_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1


class CpnValueKind(StrEnum):
    """Closed tags for generic colored-Petri-net scalar values."""

    NONE = "none"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    REAL = "real"
    STRING = "string"
    STRING_SEQUENCE = "string_sequence"


@dataclass(frozen=True, slots=True)
class CpnValue(BaseTypedRecord):
    """One explicitly tagged immutable generic colored-Petri-net value."""

    kind: CpnValueKind
    value: None | bool | int | float | str | tuple[str, ...]

    def __post_init__(self) -> None:
        """Enforce the closed tagged-value invariant."""
        super().__post_init__()
        if not isinstance(self.kind, CpnValueKind):
            raise TypeError("value kind must be CpnValueKind")
        value = self.value
        valid = {
            CpnValueKind.NONE: value is None,
            CpnValueKind.BOOLEAN: type(value) is bool,
            CpnValueKind.INTEGER: type(value) is int,
            CpnValueKind.REAL: type(value) in (int, float),
            CpnValueKind.STRING: type(value) is str,
            CpnValueKind.STRING_SEQUENCE: isinstance(value, tuple)
            and all(type(item) is str for item in value),
        }[self.kind]
        if not valid:
            raise TypeError(f"value does not match {self.kind.value} kind")
        if self.kind is CpnValueKind.INTEGER:
            assert type(value) is int
            if not _I64_MIN <= value <= _I64_MAX:
                raise ValueError("integer value must fit signed i64")
        if self.kind is CpnValueKind.REAL:
            if type(value) is int:
                try:
                    canonical_real = float(value)
                except OverflowError as exc:
                    raise ValueError("real value overflows binary64") from exc
            else:
                assert type(value) is float
                canonical_real = value
            if not math.isfinite(canonical_real):
                raise ValueError("real value must be finite binary64")
            object.__setattr__(self, "value", canonical_real)
        if self.kind is CpnValueKind.STRING_SEQUENCE:
            assert isinstance(value, tuple)
            if any(not item for item in value):
                raise ValueError("string-sequence entries must be nonempty")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact tagged-value state."""
        return {"kind": self.kind.value, "value": self.value}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one tagged value from exact typed state."""
        if set(values) != {"kind", "value"}:
            raise ValueError("CPN value fields do not match the closed schema")
        kind_wire = values["kind"]
        if type(kind_wire) is not str:
            raise TypeError("value kind must be a string")
        represented = values["value"]
        value: None | bool | int | float | str | tuple[str, ...]
        if represented is None:
            value = None
        elif (
            type(represented) is bool
            or type(represented) is int
            or type(represented) is float
            or type(represented) is str
        ):
            value = represented
        elif type(represented) is tuple:
            items: list[str] = []
            for item in represented:
                if type(item) is not str:
                    raise TypeError("string-sequence entries must be strings")
                items.append(item)
            value = tuple(items)
        else:
            raise TypeError("value contains an unsupported active representation")
        return cls(kind=CpnValueKind(kind_wire), value=value)


@dataclass(frozen=True, slots=True)
class CpnToken(BaseTypedRecord):
    """One color-qualified immutable generic token value."""

    color_name: _CpnColorName
    value: CpnValue
    token_identifier: _CpnTokenIdentifier | None = None

    def __post_init__(self) -> None:
        """Validate nominal owner-local token components."""
        super().__post_init__()
        if type(self.color_name) is not _CpnColorName:
            raise TypeError("color_name must be CpnColorName")
        if type(self.value) is not CpnValue:
            raise TypeError("value must be CpnValue")
        if self.token_identifier is not None and (
            type(self.token_identifier) is not _CpnTokenIdentifier
        ):
            raise TypeError("token_identifier must be CpnTokenIdentifier or None")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact token state."""
        return {
            "color_name": self.color_name,
            "value": self.value,
            "token_identifier": self.token_identifier,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one token from exact typed state."""
        if set(values) != {"color_name", "value", "token_identifier"}:
            raise ValueError("CPN token fields do not match the closed schema")
        color_mapping = _require_mapping(value=values["color_name"], label="color name")
        value_mapping = _require_mapping(value=values["value"], label="CPN value")
        represented_token_identifier = values["token_identifier"]
        token_identifier: _CpnTokenIdentifier | None
        if represented_token_identifier is None:
            token_identifier = None
        else:
            token_identifier = _CpnTokenIdentifier.from_dict(
                _require_mapping(
                    value=represented_token_identifier,
                    label="token identifier",
                )
            )
        return cls(
            color_name=_CpnColorName.from_dict(color_mapping),
            value=CpnValue.from_dict(value_mapping),
            token_identifier=token_identifier,
        )


def _require_mapping(
    *, value: SerializableValue, label: str
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value
