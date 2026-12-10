"""Canonical representation codec for experimental shadow-CPN definitions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from hashlib import sha256
from typing import final

from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnSelectionPolicy,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInhibitorPattern,
    CpnInputInscription,
    CpnInputMode,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import (
    CpnTransitionName,
)
from projectkoios.petrinet.cpn.validation import (
    CpnDefinitionValidator,
)
from projectkoios.petrinet.cpn.values import CpnValueKind

from ._cpn_representation import (
    MAX_CPN_REPRESENTATION_ITEMS as _MAX_ITEMS,
)
from ._cpn_representation import (
    bounded_count as _bounded_count,
)
from ._cpn_representation import (
    bounded_text as _bounded,
)
from ._cpn_representation import (
    closed_array as _array,
)
from ._cpn_representation import (
    closed_object as _object,
)
from ._cpn_representation import (
    exact_text as _text,
)
from ._cpn_representation import (
    validate_text as _validate_text,
)
from ._cpn_representation import (
    value_from_state as _value_from_state,
)
from ._cpn_representation import (
    value_state as _value_state,
)

_DEFINITION_PROFILE = "projectkoios.workflow.experimental-cpn-definition-json:0"
_MAX_DEFINITION_BYTES = 4 * 1024 * 1024
_MAX_EXPRESSION_DEPTH = 64


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity:
    """Identity of the bounded canonical flat-definition representation."""

    value: str

    def __post_init__(self) -> None:
        _validate_text(self.value, "definition representation profile identity")


@final
class ExperimentalWorkflowCpnDefinitionEncoder:
    """Encode exact shadow-CPN definition state as bounded canonical JSON."""

    __slots__ = ()

    @property
    def profile_identity(
        self,
    ) -> ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity:
        return ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity(
            _DEFINITION_PROFILE
        )

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowCpnDefinitionEncoder is not subclassable"
        )

    def encode(self, definition: CpnDefinition) -> bytes:
        """Return the exact bounded representation selected by this profile."""
        if type(definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        state = _definition_state(definition)
        payload = json.dumps(
            {
                "definition": state,
                "schema": _DEFINITION_PROFILE,
            },
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        if len(payload) > _MAX_DEFINITION_BYTES:
            raise ValueError("encoded definition exceeds its byte bound")
        return payload


@final
class ExperimentalWorkflowCpnDefinitionDecoder:
    """Decode only the exact bounded canonical definition representation."""

    __slots__ = ()

    @property
    def profile_identity(
        self,
    ) -> ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity:
        return ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity(
            _DEFINITION_PROFILE
        )

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowCpnDefinitionDecoder is not subclassable"
        )

    def decode(self, value: bytes) -> CpnDefinition:
        """Return the exact definition represented by canonical ``value``."""
        parsed = _parse_canonical_payload(value)
        if (
            set(parsed) != {"definition", "schema"}
            or parsed.get("schema") != _DEFINITION_PROFILE
            or type(parsed.get("definition")) is not dict
        ):
            raise ValueError(
                "definition representation has an invalid envelope"
            )
        try:
            definition = _definition_from_state(parsed["definition"])
        except (
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
            RecursionError,
        ) as exc:
            raise ValueError("definition representation is invalid") from exc
        if (
            ExperimentalWorkflowCpnDefinitionEncoder().encode(definition)
            != value
        ):
            raise ValueError("definition representation is not canonical")
        return definition


def _parse_canonical_payload(value: bytes) -> dict[str, object]:
    if type(value) is not bytes:
        raise TypeError("definition representation must be bytes")
    if not value:
        raise ValueError("definition representation must not be empty")
    if len(value) > _MAX_DEFINITION_BYTES:
        raise ValueError("definition representation exceeds its byte bound")
    try:
        parsed = json.loads(value.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(
            "definition representation must be UTF-8 JSON"
        ) from exc
    if type(parsed) is not dict:
        raise ValueError("definition representation must be a JSON object")
    try:
        canonical = json.dumps(
            parsed,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (ValueError, UnicodeEncodeError) as exc:
        raise ValueError(
            "definition representation contains invalid JSON values"
        ) from exc
    if canonical != value:
        raise ValueError("definition representation must be canonical JSON")
    return parsed


def _inspect_definition_representation(
    value: bytes,
    definition_name: CpnDefinitionName,
) -> tuple[int, str]:
    """Validate canonical representation bytes and return length and digest."""
    definition = ExperimentalWorkflowCpnDefinitionDecoder().decode(value)
    if definition.name != definition_name:
        raise ValueError("definition_bytes differ from retained metadata")
    if not CpnDefinitionValidator().execute(definition).is_valid:
        raise ValueError("definition_bytes contain an invalid CPN definition")
    return len(value), sha256(value).hexdigest()


def _definition_state(
    definition: CpnDefinition,
) -> dict[str, object]:
    _validate_text(definition.name.value, "definition name")
    _validate_count(definition.colors, "colors")
    _validate_count(definition.places, "places")
    _validate_count(definition.transitions, "transitions")
    _validate_count(definition.arcs, "arcs")
    return {
        "name": definition.name.value,
        "selection_policy": definition.selection_policy.value,
        "colors": [
            {
                "name": _bounded(item.name.value, "color name"),
                "allowed_value_kinds": [
                    kind.value for kind in item.allowed_value_kinds
                ],
            }
            for item in definition.colors
        ],
        "places": [
            {
                "name": _bounded(item.name.value, "place name"),
                "allowed_color_names": [
                    _bounded(value.value, "place color name")
                    for value in item.allowed_color_names
                ],
            }
            for item in definition.places
        ],
        "transitions": [
            {
                "name": _bounded(item.name.value, "transition name"),
                "input_variable_names": [
                    _bounded(value.value, "input variable name")
                    for value in item.input_variable_names
                ],
                "external_output_variable_names": [
                    _bounded(value.value, "external variable name")
                    for value in item.external_output_variable_names
                ],
                "guard": _guard_state(item.guard, 0),
            }
            for item in definition.transitions
        ],
        "arcs": [_arc_state(item) for item in definition.arcs],
        "transition_priority": [
            _bounded(item.value, "priority transition name")
            for item in definition.transition_priority
        ],
    }


def _arc_state(arc: CpnArcDefinition) -> dict[str, object]:
    if arc.input_inscription is not None:
        inscription: dict[str, object] = {
            "kind": "input",
            "value": _input_state(arc.input_inscription),
        }
    else:
        assert arc.output_inscription is not None
        _validate_count(arc.output_inscription.templates, "output templates")
        inscription = {
            "kind": "output",
            "value": {
                "templates": [
                    {
                        "color_name": _bounded(
                            item.color_name.value,
                            "template color name",
                        ),
                        "value_expression": _value_expression_state(
                            item.value_expression
                        ),
                        "token_identity_expression": (
                            None
                            if item.token_identifier_expression is None
                            else _value_expression_state(
                                item.token_identifier_expression
                            )
                        ),
                    }
                    for item in arc.output_inscription.templates
                ]
            },
        }
    return {
        "name": _bounded(arc.name.value, "arc name"),
        "place_name": _bounded(arc.place_name.value, "arc place name"),
        "transition_name": _bounded(
            arc.transition_name.value,
            "arc transition name",
        ),
        "inscription": inscription,
    }


def _input_state(value: CpnInputInscription) -> dict[str, object]:
    _validate_count(value.patterns, "input patterns")
    patterns: list[dict[str, object]] = []
    for pattern in value.patterns:
        if type(pattern) is CpnTokenPattern:
            patterns.append(
                {
                    "kind": "token",
                    "variable_name": _bounded(
                        pattern.variable_name.value,
                        "pattern variable name",
                    ),
                    "allowed_color_names": [
                        _bounded(item.value, "pattern color name")
                        for item in pattern.allowed_color_names
                    ],
                }
            )
        elif type(pattern) is CpnInhibitorPattern:
            patterns.append(
                {
                    "kind": "inhibitor",
                    "allowed_color_names": [
                        _bounded(item.value, "inhibitor color name")
                        for item in pattern.allowed_color_names
                    ],
                }
            )
        else:
            raise TypeError("input inscription contains an unsupported pattern")
    return {"mode": value.mode.value, "patterns": patterns}


def _guard_state(
    value: CpnGuardExpression,
    depth: int,
) -> dict[str, object]:
    if depth > _MAX_EXPRESSION_DEPTH:
        raise ValueError("guard expression exceeds its depth bound")
    _validate_count(value.operands, "guard operands")
    return {
        "operator": value.operator.value,
        "operands": [_guard_state(item, depth + 1) for item in value.operands],
        "left": (
            None if value.left is None else _value_expression_state(value.left)
        ),
        "right": (
            None
            if value.right is None
            else _value_expression_state(value.right)
        ),
    }


def _value_expression_state(
    value: CpnValueExpression,
) -> dict[str, object]:
    if value.kind is CpnValueExpressionKind.LITERAL:
        assert value.literal is not None
        return {
            "kind": value.kind.value,
            "literal": _value_state(value.literal),
        }
    assert value.variable_name is not None
    return {
        "kind": value.kind.value,
        "variable_name": _bounded(
            value.variable_name.value,
            "expression variable name",
        ),
    }


def _definition_from_state(value: object) -> CpnDefinition:
    state = _object(
        value,
        {
            "name",
            "selection_policy",
            "colors",
            "places",
            "transitions",
            "arcs",
            "transition_priority",
        },
    )
    colors = tuple(_color_from_state(item) for item in _array(state["colors"]))
    places = tuple(_place_from_state(item) for item in _array(state["places"]))
    transitions = tuple(
        _transition_from_state(item) for item in _array(state["transitions"])
    )
    arcs = tuple(_arc_from_state(item) for item in _array(state["arcs"]))
    priorities = tuple(
        CpnTransitionName(_text(item))
        for item in _array(state["transition_priority"])
    )
    _bounded_count(colors, "colors")
    _bounded_count(places, "places")
    _bounded_count(transitions, "transitions")
    _bounded_count(arcs, "arcs")
    _bounded_count(priorities, "transition priorities")
    return CpnDefinition(
        name=CpnDefinitionName(_text(state["name"])),
        colors=colors,
        places=places,
        transitions=transitions,
        arcs=arcs,
        transition_priority=priorities,
        selection_policy=CpnSelectionPolicy(_text(state["selection_policy"])),
    )


def _color_from_state(value: object) -> CpnColorDefinition:
    state = _object(value, {"name", "allowed_value_kinds"})
    kinds = tuple(
        CpnValueKind(_text(item))
        for item in _array(state["allowed_value_kinds"])
    )
    _bounded_count(kinds, "allowed value kinds")
    return CpnColorDefinition(
        name=CpnColorName(_text(state["name"])),
        allowed_value_kinds=kinds,
    )


def _place_from_state(value: object) -> CpnPlaceDefinition:
    state = _object(value, {"name", "allowed_color_names"})
    colors = tuple(
        CpnColorName(_text(item))
        for item in _array(state["allowed_color_names"])
    )
    _bounded_count(colors, "allowed color names")
    return CpnPlaceDefinition(
        name=CpnPlaceName(_text(state["name"])),
        allowed_color_names=colors,
    )


def _transition_from_state(
    value: object,
) -> CpnTransitionDefinition:
    state = _object(
        value,
        {
            "name",
            "input_variable_names",
            "external_output_variable_names",
            "guard",
        },
    )
    inputs = tuple(
        CpnBindingVariableName(_text(item))
        for item in _array(state["input_variable_names"])
    )
    outputs = tuple(
        CpnBindingVariableName(_text(item))
        for item in _array(state["external_output_variable_names"])
    )
    _bounded_count(inputs, "input variables")
    _bounded_count(outputs, "external output variables")
    return CpnTransitionDefinition(
        name=CpnTransitionName(_text(state["name"])),
        input_variable_names=inputs,
        external_output_variable_names=outputs,
        guard=_guard_from_state(state["guard"], 0),
    )


def _arc_from_state(value: object) -> CpnArcDefinition:
    state = _object(
        value,
        {"name", "place_name", "transition_name", "inscription"},
    )
    inscription = _object(state["inscription"], {"kind", "value"})
    kind = _text(inscription["kind"])
    name = CpnArcName(_text(state["name"]))
    place_name = CpnPlaceName(_text(state["place_name"]))
    transition_name = CpnTransitionName(_text(state["transition_name"]))
    if kind == "input":
        return CpnArcDefinition(
            name=name,
            place_name=place_name,
            transition_name=transition_name,
            input_inscription=_input_from_state(inscription["value"]),
        )
    if kind == "output":
        output = _object(inscription["value"], {"templates"})
        templates = tuple(
            _template_from_state(item) for item in _array(output["templates"])
        )
        _bounded_count(templates, "output templates")
        return CpnArcDefinition(
            name=name,
            place_name=place_name,
            transition_name=transition_name,
            output_inscription=CpnOutputInscription(templates),
        )
    raise ValueError("arc inscription kind is unsupported")


def _input_from_state(value: object) -> CpnInputInscription:
    state = _object(value, {"mode", "patterns"})
    patterns = tuple(
        _pattern_from_state(item) for item in _array(state["patterns"])
    )
    _bounded_count(patterns, "input patterns")
    return CpnInputInscription(
        mode=CpnInputMode(_text(state["mode"])),
        patterns=patterns,
    )


def _pattern_from_state(
    value: object,
) -> CpnTokenPattern | CpnInhibitorPattern:
    if type(value) is not dict:
        raise TypeError("pattern must be an object")
    kind = _text(value.get("kind"))
    if kind == "token":
        state = _object(
            value,
            {"kind", "variable_name", "allowed_color_names"},
        )
        colors = _color_names(state["allowed_color_names"])
        return CpnTokenPattern(
            variable_name=CpnBindingVariableName(_text(state["variable_name"])),
            allowed_color_names=colors,
        )
    if kind == "inhibitor":
        state = _object(value, {"kind", "allowed_color_names"})
        return CpnInhibitorPattern(
            allowed_color_names=_color_names(state["allowed_color_names"])
        )
    raise ValueError("input pattern kind is unsupported")


def _color_names(
    value: object,
) -> tuple[CpnColorName, ...]:
    result = tuple(CpnColorName(_text(item)) for item in _array(value))
    _bounded_count(result, "pattern color names")
    return result


def _template_from_state(value: object) -> CpnTokenTemplate:
    state = _object(
        value,
        {
            "color_name",
            "value_expression",
            "token_identity_expression",
        },
    )
    token_identifier = state["token_identity_expression"]
    return CpnTokenTemplate(
        color_name=CpnColorName(_text(state["color_name"])),
        value_expression=_value_expression_from_state(
            state["value_expression"]
        ),
        token_identifier_expression=(
            None
            if token_identifier is None
            else _value_expression_from_state(token_identifier)
        ),
    )


def _guard_from_state(value: object, depth: int) -> CpnGuardExpression:
    if depth > _MAX_EXPRESSION_DEPTH:
        raise ValueError("guard expression exceeds its depth bound")
    state = _object(value, {"operator", "operands", "left", "right"})
    operands = tuple(
        _guard_from_state(item, depth + 1) for item in _array(state["operands"])
    )
    _bounded_count(operands, "guard operands")
    left = state["left"]
    right = state["right"]
    return CpnGuardExpression(
        operator=CpnGuardOperator(_text(state["operator"])),
        operands=operands,
        left=(None if left is None else _value_expression_from_state(left)),
        right=(None if right is None else _value_expression_from_state(right)),
    )


def _value_expression_from_state(
    value: object,
) -> CpnValueExpression:
    if type(value) is not dict:
        raise TypeError("value expression must be an object")
    kind = CpnValueExpressionKind(_text(value.get("kind")))
    if kind is CpnValueExpressionKind.LITERAL:
        state = _object(value, {"kind", "literal"})
        return CpnValueExpression(
            kind=kind,
            literal=_value_from_state(state["literal"]),
        )
    state = _object(value, {"kind", "variable_name"})
    return CpnValueExpression(
        kind=kind,
        variable_name=CpnBindingVariableName(_text(state["variable_name"])),
    )


def _validate_count(values: tuple[object, ...], label: str) -> None:
    if len(values) > _MAX_ITEMS:
        raise ValueError(f"{label} exceed their count bound")


__all__ = [
    "ExperimentalWorkflowCpnDefinitionDecoder",
    "ExperimentalWorkflowCpnDefinitionEncoder",
    "ExperimentalWorkflowCpnDefinitionRepresentationProfileIdentity",
]
