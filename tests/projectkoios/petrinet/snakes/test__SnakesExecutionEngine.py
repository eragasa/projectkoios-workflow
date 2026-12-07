"""Software verification for the restricted experimental SNAKES adapter."""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
from projectkoios.petrinet.cpn.binding.selector.service import (
    CpnBindingSelector,
)
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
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
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringOutcomeKind
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
)
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)
from projectkoios.petrinet.snakes.engine import SnakesExecutionEngine
from projectkoios.petrinet.snakes.errors import SnakesUnsupportedProfileError


def _variable(name: str) -> CpnValueExpression:
    return CpnValueExpression(
        CpnValueExpressionKind.VARIABLE,
        variable_name=CpnBindingVariableName(name),
    )


def _cycle_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("attempt"),
        (CpnValueKind.INTEGER,),
    )
    architecture = CpnPlaceDefinition(
        CpnPlaceIdentifier("architecture"), (color.identifier,)
    )
    review = CpnPlaceDefinition(
        CpnPlaceIdentifier("review"), (color.identifier,)
    )
    attempt = CpnBindingVariableName("attempt")
    submit = CpnTransitionDefinition(
        CpnTransitionIdentifier("submit"),
        (attempt,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    revise = CpnTransitionDefinition(
        CpnTransitionIdentifier("revise"),
        (attempt,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )

    def input_arc(
        name: str,
        place: CpnPlaceDefinition,
        transition: CpnTransitionDefinition,
    ) -> CpnArcDefinition:
        return CpnArcDefinition(
            CpnArcIdentifier(name),
            place.identifier,
            transition.identifier,
            CpnInputInscription(
                CpnInputMode.CONSUME,
                (CpnTokenPattern(attempt, (color.identifier,)),),
            ),
        )

    def output_arc(
        name: str,
        place: CpnPlaceDefinition,
        transition: CpnTransitionDefinition,
    ) -> CpnArcDefinition:
        return CpnArcDefinition(
            CpnArcIdentifier(name),
            place.identifier,
            transition.identifier,
            output_inscription=CpnOutputInscription(
                (CpnTokenTemplate(color.identifier, _variable("attempt")),)
            ),
        )

    return CpnDefinition(
        CpnDefinitionIdentifier("development-cycle"),
        (color,),
        (architecture, review),
        (submit, revise),
        (
            input_arc("submit-input", architecture, submit),
            output_arc("submit-output", review, submit),
            input_arc("revise-input", review, revise),
            output_arc("revise-output", architecture, revise),
        ),
        (submit.identifier, revise.identifier),
    )


def _initial_marking(
    definition: CpnDefinition,
) -> CpnMarking:
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    places = {
        place.identifier.value: place.identifier for place in definition.places
    }
    return CpnMarking(
        CpnMarkingIdentifier("cycle-start"),
        definition.identifier,
        (
            CpnPlaceMarking(places["architecture"], (token,)),
            CpnPlaceMarking(places["review"], ()),
        ),
    )


def _firing_input(
    definition: CpnDefinition,
    marking: CpnMarking,
) -> CpnFiringInput:
    enablement = CpnTransitionEnabler().execute(definition, marking)
    selection = CpnBindingSelector().execute(definition, enablement)
    assert selection.outcome is CpnSelectionOutcomeKind.SELECTED
    assert selection.selected_binding is not None
    return CpnFiringInput(
        definition,
        selection.selected_binding.transition_identifier,
        marking,
        enablement,
        selection,
        selection.selected_binding,
        None,
        CpnBinding(selection.selected_binding.transition_identifier, ()),
    )


def test__cycle__reconstructs_real_snakes_net_after_every_firing() -> None:
    definition = _cycle_definition()
    initial = _initial_marking(definition)
    engine = SnakesExecutionEngine()

    initial_bindings = engine.enabled_bindings(definition, initial)
    assert tuple(
        binding.transition_identifier.value for binding in initial_bindings
    ) == ("submit",)

    submitted = engine.fire(_firing_input(definition, initial))
    assert submitted.outcome is CpnFiringOutcomeKind.SUCCESS
    assert submitted.successor_marking is not None
    submitted_places = {
        place.place_identifier.value: place.tokens
        for place in submitted.successor_marking.places
    }
    assert submitted_places["architecture"] == ()
    assert len(submitted_places["review"]) == 1

    review_bindings = engine.enabled_bindings(
        definition, submitted.successor_marking
    )
    assert tuple(
        binding.transition_identifier.value for binding in review_bindings
    ) == ("revise",)

    revised = engine.fire(
        _firing_input(definition, submitted.successor_marking)
    )
    assert revised.outcome is CpnFiringOutcomeKind.SUCCESS
    assert revised.successor_marking is not None
    revised_places = {
        place.place_identifier.value: place.tokens
        for place in revised.successor_marking.places
    }
    assert len(revised_places["architecture"]) == 1
    assert revised_places["review"] == ()
    assert revised_places["architecture"][0].value.value == 1


def _development_cycle_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("architecture-attempt"),
        (CpnValueKind.INTEGER,),
    )
    places = tuple(
        CpnPlaceDefinition(CpnPlaceIdentifier(name), (color.identifier,))
        for name in ("architecture", "review", "implementation")
    )
    place_by_name = {item.identifier.value: item for item in places}
    attempt = CpnBindingVariableName("attempt")
    submit = CpnTransitionDefinition(
        CpnTransitionIdentifier("submit"),
        (attempt,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    revise = CpnTransitionDefinition(
        CpnTransitionIdentifier("revise"),
        (attempt,),
        (),
        CpnGuardExpression(
            CpnGuardOperator.EQUAL,
            left=_variable("attempt"),
            right=CpnValueExpression(
                CpnValueExpressionKind.LITERAL,
                CpnValue(CpnValueKind.INTEGER, 1),
            ),
        ),
    )
    approve = CpnTransitionDefinition(
        CpnTransitionIdentifier("approve"),
        (attempt,),
        (),
        CpnGuardExpression(
            CpnGuardOperator.EQUAL,
            left=_variable("attempt"),
            right=CpnValueExpression(
                CpnValueExpressionKind.LITERAL,
                CpnValue(CpnValueKind.INTEGER, 2),
            ),
        ),
    )

    def input_arc(
        name: str,
        place_name: str,
        transition: CpnTransitionDefinition,
    ) -> CpnArcDefinition:
        return CpnArcDefinition(
            CpnArcIdentifier(name),
            place_by_name[place_name].identifier,
            transition.identifier,
            CpnInputInscription(
                CpnInputMode.CONSUME,
                (CpnTokenPattern(attempt, (color.identifier,)),),
            ),
        )

    def output_arc(
        name: str,
        place_name: str,
        transition: CpnTransitionDefinition,
        expression: CpnValueExpression,
    ) -> CpnArcDefinition:
        return CpnArcDefinition(
            CpnArcIdentifier(name),
            place_by_name[place_name].identifier,
            transition.identifier,
            output_inscription=CpnOutputInscription(
                (CpnTokenTemplate(color.identifier, expression),)
            ),
        )

    transitions = (submit, revise, approve)
    return CpnDefinition(
        CpnDefinitionIdentifier("reviewed-development-cycle"),
        (color,),
        places,
        transitions,
        (
            input_arc("submit-input", "architecture", submit),
            output_arc("submit-output", "review", submit, _variable("attempt")),
            input_arc("revise-input", "review", revise),
            output_arc(
                "revise-output",
                "architecture",
                revise,
                CpnValueExpression(
                    CpnValueExpressionKind.LITERAL,
                    CpnValue(CpnValueKind.INTEGER, 2),
                ),
            ),
            input_arc("approve-input", "review", approve),
            output_arc(
                "approve-output",
                "implementation",
                approve,
                _variable("attempt"),
            ),
        ),
        tuple(item.identifier for item in transitions),
    )


def test__development_cycle__revises_then_advances_to_implementation() -> None:
    definition = _development_cycle_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("development-start"),
        definition.identifier,
        tuple(
            CpnPlaceMarking(
                place.identifier,
                (token,) if place.identifier.value == "architecture" else (),
            )
            for place in definition.places
        ),
    )
    engine = SnakesExecutionEngine()
    expected = (
        ("submit", "review", 1),
        ("revise", "architecture", 2),
        ("submit", "review", 2),
        ("approve", "implementation", 2),
    )

    for transition_name, occupied_place, attempt in expected:
        bindings = engine.enabled_bindings(definition, marking)
        assert tuple(item.transition_identifier.value for item in bindings) == (
            transition_name,
        )
        result = engine.fire(_firing_input(definition, marking))
        assert result.successor_marking is not None
        marking = result.successor_marking
        occupied = tuple(place for place in marking.places if place.tokens)
        assert len(occupied) == 1
        assert occupied[0].place_identifier.value == occupied_place
        assert occupied[0].tokens[0].value.value == attempt


def _literal(
    kind: CpnValueKind,
    value: None | bool | int | float | str | tuple[str, ...],
) -> CpnValueExpression:
    return CpnValueExpression(
        CpnValueExpressionKind.LITERAL,
        CpnValue(kind, value),
    )


def _one_place_marking(
    definition: CpnDefinition,
    tokens: tuple[CpnToken, ...],
    identity: str = "marking",
) -> CpnMarking:
    return CpnMarking(
        CpnMarkingIdentifier(identity),
        definition.identifier,
        (CpnPlaceMarking(definition.places[0].identifier, tokens),),
    )


def _merged_arc_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("number"),
        (CpnValueKind.INTEGER,),
    )
    place = CpnPlaceDefinition(
        CpnPlaceIdentifier("shared"), (color.identifier,)
    )
    variables = tuple(CpnBindingVariableName(name) for name in ("x", "y", "z"))
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("merge"),
        variables,
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    consume = CpnArcDefinition(
        CpnArcIdentifier("a-consume"),
        place.identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.CONSUME,
            (CpnTokenPattern(variables[0], (color.identifier,)),),
        ),
    )
    read = CpnArcDefinition(
        CpnArcIdentifier("b-read"),
        place.identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.READ,
            (
                CpnTokenPattern(variables[1], (color.identifier,)),
                CpnTokenPattern(variables[2], (color.identifier,)),
            ),
        ),
    )
    output = CpnArcDefinition(
        CpnArcIdentifier("c-output"),
        place.identifier,
        transition.identifier,
        output_inscription=CpnOutputInscription(
            (CpnTokenTemplate(color.identifier, _variable("x")),)
        ),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier("merged-arcs"),
        (color,),
        (place,),
        (transition,),
        (consume, read, output),
        (transition.identifier,),
    )


def test__merged_arcs__preserve_anonymous_multiplicity_and_read_rules() -> None:
    definition = _merged_arc_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 7),
    )
    marking = _one_place_marking(definition, (token, token))
    engine = SnakesExecutionEngine()

    bindings = engine.enabled_bindings(definition, marking)
    assert len(bindings) == 1
    assert tuple(item.value.value for item in bindings[0].variables) == (
        7,
        7,
        7,
    )

    result = engine.fire(_firing_input(definition, marking))
    assert result.successor_marking is not None
    assert result.successor_marking.places[0].tokens == (token, token)


def _identified_token_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("identity"),
        (CpnValueKind.STRING,),
    )
    place = CpnPlaceDefinition(
        CpnPlaceIdentifier("identified"), (color.identifier,)
    )
    variable = CpnBindingVariableName("identity")
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("round-trip"),
        (variable,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier("identified-token"),
        (color,),
        (place,),
        (transition,),
        (
            CpnArcDefinition(
                CpnArcIdentifier("input"),
                place.identifier,
                transition.identifier,
                CpnInputInscription(
                    CpnInputMode.CONSUME,
                    (CpnTokenPattern(variable, (color.identifier,)),),
                ),
            ),
            CpnArcDefinition(
                CpnArcIdentifier("output"),
                place.identifier,
                transition.identifier,
                output_inscription=CpnOutputInscription(
                    (
                        CpnTokenTemplate(
                            color.identifier,
                            _variable("identity"),
                            _variable("identity"),
                        ),
                    )
                ),
            ),
        ),
        (transition.identifier,),
    )


def test__identified_token__projects_identity_exactly() -> None:
    definition = _identified_token_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.STRING, "token-1"),
        CpnTokenIdentifier("token-1"),
    )
    result = SnakesExecutionEngine().fire(
        _firing_input(definition, _one_place_marking(definition, (token,)))
    )

    assert result.successor_marking is not None
    assert result.successor_marking.places[0].tokens == (token,)


def _guarded_literal_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("number"),
        (CpnValueKind.INTEGER,),
    )
    place = CpnPlaceDefinition(
        CpnPlaceIdentifier("counter"), (color.identifier,)
    )
    variable = CpnBindingVariableName("value")
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("advance"),
        (variable,),
        (),
        CpnGuardExpression(
            CpnGuardOperator.LESS_THAN,
            left=_variable("value"),
            right=_literal(CpnValueKind.INTEGER, 2),
        ),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier("guarded-literal"),
        (color,),
        (place,),
        (transition,),
        (
            CpnArcDefinition(
                CpnArcIdentifier("input"),
                place.identifier,
                transition.identifier,
                CpnInputInscription(
                    CpnInputMode.CONSUME,
                    (CpnTokenPattern(variable, (color.identifier,)),),
                ),
            ),
            CpnArcDefinition(
                CpnArcIdentifier("output"),
                place.identifier,
                transition.identifier,
                output_inscription=CpnOutputInscription(
                    (
                        CpnTokenTemplate(
                            color.identifier,
                            _literal(CpnValueKind.INTEGER, 2),
                        ),
                    )
                ),
            ),
        ),
        (transition.identifier,),
    )


def test__generated_guard_and_literal_output__match_canonical_oracle() -> None:
    definition = _guarded_literal_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    engine = SnakesExecutionEngine()
    marking = _one_place_marking(definition, (token,))

    assert len(engine.enabled_bindings(definition, marking)) == 1
    result = engine.fire(_firing_input(definition, marking))
    assert result.successor_marking is not None
    assert result.successor_marking.places[0].tokens[0].value.value == 2


def _guard_definition(
    kind: CpnValueKind,
    operator: CpnGuardOperator,
    literal_value: None | bool | int | float | str | tuple[str, ...],
) -> CpnDefinition:
    color = CpnColorDefinition(CpnColorIdentifier("guard"), (kind,))
    place = CpnPlaceDefinition(
        CpnPlaceIdentifier("guarded"), (color.identifier,)
    )
    variable = CpnBindingVariableName("value")
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("check"),
        (variable,),
        (),
        CpnGuardExpression(
            operator,
            left=_variable("value"),
            right=_literal(kind, literal_value),
        ),
    )
    arc = CpnArcDefinition(
        CpnArcIdentifier("input"),
        place.identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.CONSUME,
            (CpnTokenPattern(variable, (color.identifier,)),),
        ),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier(f"guard-{kind.value}-{operator.value}"),
        (color,),
        (place,),
        (transition,),
        (arc,),
        (transition.identifier,),
    )


@pytest.mark.parametrize(
    ("kind", "operator", "token_value", "literal_value", "enabled"),
    (
        (CpnValueKind.NONE, CpnGuardOperator.EQUAL, None, None, True),
        (CpnValueKind.NONE, CpnGuardOperator.NOT_EQUAL, None, None, False),
        (CpnValueKind.BOOLEAN, CpnGuardOperator.EQUAL, True, True, True),
        (CpnValueKind.BOOLEAN, CpnGuardOperator.NOT_EQUAL, True, False, True),
        (CpnValueKind.INTEGER, CpnGuardOperator.EQUAL, 2, 2, True),
        (CpnValueKind.INTEGER, CpnGuardOperator.NOT_EQUAL, 2, 3, True),
        (CpnValueKind.REAL, CpnGuardOperator.EQUAL, 2.5, 2.5, True),
        (CpnValueKind.REAL, CpnGuardOperator.NOT_EQUAL, 2.5, 3.5, True),
        (CpnValueKind.STRING, CpnGuardOperator.EQUAL, "b", "b", True),
        (CpnValueKind.STRING, CpnGuardOperator.NOT_EQUAL, "b", "c", True),
        (
            CpnValueKind.STRING_SEQUENCE,
            CpnGuardOperator.EQUAL,
            ("b",),
            ("b",),
            True,
        ),
        (
            CpnValueKind.STRING_SEQUENCE,
            CpnGuardOperator.NOT_EQUAL,
            ("b",),
            ("c",),
            True,
        ),
        (CpnValueKind.INTEGER, CpnGuardOperator.LESS_THAN, 1, 2, True),
        (CpnValueKind.INTEGER, CpnGuardOperator.LESS_THAN_OR_EQUAL, 2, 2, True),
        (CpnValueKind.INTEGER, CpnGuardOperator.GREATER_THAN, 2, 1, True),
        (
            CpnValueKind.INTEGER,
            CpnGuardOperator.GREATER_THAN_OR_EQUAL,
            2,
            2,
            True,
        ),
        (CpnValueKind.REAL, CpnGuardOperator.LESS_THAN, 1.5, 2.5, True),
        (
            CpnValueKind.REAL,
            CpnGuardOperator.LESS_THAN_OR_EQUAL,
            2.5,
            2.5,
            True,
        ),
        (CpnValueKind.REAL, CpnGuardOperator.GREATER_THAN, 2.5, 1.5, True),
        (
            CpnValueKind.REAL,
            CpnGuardOperator.GREATER_THAN_OR_EQUAL,
            2.5,
            2.5,
            True,
        ),
        (CpnValueKind.STRING, CpnGuardOperator.LESS_THAN, "a", "b", True),
        (
            CpnValueKind.STRING,
            CpnGuardOperator.LESS_THAN_OR_EQUAL,
            "b",
            "b",
            True,
        ),
        (CpnValueKind.STRING, CpnGuardOperator.GREATER_THAN, "b", "a", True),
        (
            CpnValueKind.STRING,
            CpnGuardOperator.GREATER_THAN_OR_EQUAL,
            "b",
            "b",
            True,
        ),
    ),
)
def test__generated_comparison_guard_matrix__matches_canonical_oracle(
    kind: CpnValueKind,
    operator: CpnGuardOperator,
    token_value: None | bool | int | float | str | tuple[str, ...],
    literal_value: None | bool | int | float | str | tuple[str, ...],
    *,
    enabled: bool,
) -> None:
    definition = _guard_definition(kind, operator, literal_value)
    token = CpnToken(
        definition.colors[0].identifier, CpnValue(kind, token_value)
    )
    marking = _one_place_marking(definition, (token,))

    observed = SnakesExecutionEngine().enabled_bindings(definition, marking)
    canonical = CpnTransitionEnabler().execute(definition, marking)

    assert canonical.enabled_bindings is not None
    assert observed == canonical.enabled_bindings
    assert bool(observed) is enabled


def test__generated_composite_guard__matches_canonical_oracle() -> None:
    definition = _guard_definition(
        CpnValueKind.INTEGER, CpnGuardOperator.EQUAL, 1
    )
    transition = definition.transitions[0]
    comparison = CpnGuardExpression(
        CpnGuardOperator.EQUAL,
        left=_variable("value"),
        right=_literal(CpnValueKind.INTEGER, 1),
    )
    composite = CpnGuardExpression(
        CpnGuardOperator.ALL,
        (
            CpnGuardExpression(CpnGuardOperator.TRUE),
            CpnGuardExpression(
                CpnGuardOperator.NOT,
                (CpnGuardExpression(CpnGuardOperator.FALSE),),
            ),
            CpnGuardExpression(
                CpnGuardOperator.ANY,
                (
                    CpnGuardExpression(CpnGuardOperator.FALSE),
                    comparison,
                ),
            ),
        ),
    )
    transition = CpnTransitionDefinition(
        transition.identifier,
        transition.input_variable_names,
        transition.external_output_variable_names,
        composite,
    )
    definition = CpnDefinition(
        definition.identifier,
        definition.colors,
        definition.places,
        (transition,),
        definition.arcs,
        definition.transition_priority,
    )
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    marking = _one_place_marking(definition, (token,))

    observed = SnakesExecutionEngine().enabled_bindings(definition, marking)
    canonical = CpnTransitionEnabler().execute(definition, marking)

    assert canonical.enabled_bindings is not None
    assert observed == canonical.enabled_bindings
    assert len(observed) == 1


def _inhibitor_definition() -> CpnDefinition:
    color = CpnColorDefinition(
        CpnColorIdentifier("signal"),
        (CpnValueKind.NONE,),
    )
    control = CpnPlaceDefinition(
        CpnPlaceIdentifier("control"), (color.identifier,)
    )
    blocker = CpnPlaceDefinition(
        CpnPlaceIdentifier("blocker"), (color.identifier,)
    )
    variable = CpnBindingVariableName("signal")
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("proceed"),
        (variable,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier("inhibitor"),
        (color,),
        (control, blocker),
        (transition,),
        (
            CpnArcDefinition(
                CpnArcIdentifier("consume-control"),
                control.identifier,
                transition.identifier,
                CpnInputInscription(
                    CpnInputMode.CONSUME,
                    (CpnTokenPattern(variable, (color.identifier,)),),
                ),
            ),
            CpnArcDefinition(
                CpnArcIdentifier("inhibit-blocker"),
                blocker.identifier,
                transition.identifier,
                CpnInputInscription(
                    CpnInputMode.INHIBIT,
                    (CpnInhibitorPattern((color.identifier,)),),
                ),
            ),
            CpnArcDefinition(
                CpnArcIdentifier("restore-control"),
                control.identifier,
                transition.identifier,
                output_inscription=CpnOutputInscription(
                    (CpnTokenTemplate(color.identifier, _variable("signal")),)
                ),
            ),
        ),
        (transition.identifier,),
    )


def _inhibitor_marking(definition: CpnDefinition, blocked: bool) -> CpnMarking:
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.NONE, None),
    )
    places = {
        place.identifier.value: place.identifier for place in definition.places
    }
    return CpnMarking(
        CpnMarkingIdentifier("blocked" if blocked else "clear"),
        definition.identifier,
        (
            CpnPlaceMarking(places["control"], (token,)),
            CpnPlaceMarking(places["blocker"], (token,) if blocked else ()),
        ),
    )


def test__inhibitor__uses_real_snakes_absence_semantics() -> None:
    definition = _inhibitor_definition()
    engine = SnakesExecutionEngine()

    clear = _inhibitor_marking(definition, False)
    assert len(engine.enabled_bindings(definition, clear)) == 1
    fired = engine.fire(_firing_input(definition, clear))
    assert fired.audit is not None
    assert len(fired.audit.inhibitor_evaluations) == 1
    assert fired.audit.inhibitor_evaluations[0].matching_count == 0
    assert (
        engine.enabled_bindings(
            definition, _inhibitor_marking(definition, True)
        )
        == ()
    )


def test__caller_order__does_not_change_canonical_binding_order() -> None:
    definition = _guarded_literal_definition()
    color = definition.colors[0].identifier
    first = CpnToken(color, CpnValue(CpnValueKind.INTEGER, 0))
    second = CpnToken(color, CpnValue(CpnValueKind.INTEGER, 1))
    forward = _one_place_marking(definition, (first, second), "same")
    reverse = _one_place_marking(definition, (second, first), "same")

    engine = SnakesExecutionEngine()
    assert engine.enabled_bindings(
        definition, forward
    ) == engine.enabled_bindings(definition, reverse)


def test__unavailable_selected_binding__fails_without_state_change() -> None:
    definition = _guarded_literal_definition()
    color = definition.colors[0].identifier
    enabled_token = CpnToken(color, CpnValue(CpnValueKind.INTEGER, 1))
    disabled_token = CpnToken(color, CpnValue(CpnValueKind.INTEGER, 2))
    enabled_marking = _one_place_marking(
        definition, (enabled_token,), "enabled"
    )
    disabled_marking = _one_place_marking(
        definition, (disabled_token,), "disabled"
    )
    original = _firing_input(definition, enabled_marking)
    mismatched = CpnFiringInput(
        definition,
        original.transition_identifier,
        disabled_marking,
        original.enablement_result,
        original.selection_result,
        original.selected_binding,
        original.directive_identity,
        original.external_output_binding,
    )

    with pytest.raises(
        SnakesUnsupportedProfileError, match="selected binding is not enabled"
    ):
        SnakesExecutionEngine().fire(mismatched)
    assert disabled_marking.places[0].tokens == (disabled_token,)


def test__mixed_inhibitor_and_consume_pair__fails_closed() -> None:
    definition = _inhibitor_definition()
    control = next(
        place
        for place in definition.places
        if place.identifier.value == "control"
    )
    transition = definition.transitions[0]
    mixed_arc = CpnArcDefinition(
        CpnArcIdentifier("mixed-inhibitor"),
        control.identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.INHIBIT,
            (CpnInhibitorPattern((definition.colors[0].identifier,)),),
        ),
    )
    mixed = CpnDefinition(
        definition.identifier,
        definition.colors,
        definition.places,
        definition.transitions,
        definition.arcs + (mixed_arc,),
        definition.transition_priority,
    )

    with pytest.raises(
        SnakesUnsupportedProfileError,
        match="mixed inhibit/read/consume",
    ):
        SnakesExecutionEngine().enabled_bindings(
            mixed, _inhibitor_marking(mixed, False)
        )


def test__external_output_variables__fail_closed() -> None:
    definition = _cycle_definition()
    transition = definition.transitions[0]
    unsupported = CpnTransitionDefinition(
        transition.identifier,
        transition.input_variable_names,
        (CpnBindingVariableName("external"),),
        transition.guard,
    )
    definition = CpnDefinition(
        definition.identifier,
        definition.colors,
        definition.places,
        (unsupported, definition.transitions[1]),
        definition.arcs,
        definition.transition_priority,
    )

    try:
        SnakesExecutionEngine().enabled_bindings(
            definition, _initial_marking(definition)
        )
    except SnakesUnsupportedProfileError as exc:
        assert "external-output" in str(exc)
    else:
        raise AssertionError("external-output variables must fail closed")
