"""Typed domain-state construction for immutable CPN values."""

from dataclasses import fields, is_dataclass
from enum import StrEnum

from projectkoios.serialization.typed_values import SerializableValue

_CANONICAL_FIELD_NAMES = {
    ("CpnEnablementFailure", "result_identity"): "identity",
    ("CpnEnablementResult", "marking_identifier"): "marking_identity",
    ("CpnEnablementResult", "expression_evaluator_version"): (
        "expression_evaluator_identity"
    ),
    ("CpnEnablementResult", "ordering_policy_version"): "ordering_policy_identity",
    ("CpnEnablementResult", "transition_enabler_version"): (
        "transition_enabler_identity"
    ),
    ("CpnFiringAudit", "firer_version"): "firer_identity",
    ("CpnFiringFailure", "result_identity"): "identity",
    ("CpnMarking", "identifier"): "identity",
    ("CpnSelectionResult", "selector_version"): "selector_identity",
    ("CpnSelectionResult", "ordering_policy_version"): "ordering_policy_identity",
    ("CpnToken", "token_identifier"): "token_identity",
    ("CpnTokenTemplate", "token_identifier_expression"): "token_identity_expression",
}


def _canonical_field_name(type_name: str, field_name: str) -> str:
    """Return the stable canonical name for one Python dataclass field."""
    return _CANONICAL_FIELD_NAMES.get((type_name, field_name), field_name)


def represented_state(value: object) -> SerializableValue:
    """Return typed state for one immutable CPN value."""
    if value is None:
        return None
    if isinstance(value, StrEnum):
        return {"enum": type(value).__name__, "value": value.value}
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        return value
    if type(value) is tuple:
        return tuple(represented_state(item) for item in value)
    if is_dataclass(value) and not isinstance(value, type):
        type_name = type(value).__name__
        return {
            "type": type_name,
            "fields": tuple(
                {
                    "name": _canonical_field_name(type_name, item.name),
                    "value": represented_state(getattr(value, item.name)),
                }
                for item in fields(value)
            ),
        }
    raise TypeError(f"unsupported represented state type: {type(value).__name__}")
