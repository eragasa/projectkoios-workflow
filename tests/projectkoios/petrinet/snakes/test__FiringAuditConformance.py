"""Complete SNAKES firing-audit conformance checks."""

from __future__ import annotations

from dataclasses import replace

import pytest
from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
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
    CpnInputInscription,
    CpnInputMode,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.firing.audit import CpnFiringAudit
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringResult
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import (
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier
from projectkoios.petrinet.cpn.transition.firer.service import (
    CpnTransitionFirer,
)
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)
from projectkoios.petrinet.snakes._records import (
    ConstructedSnakesNet,
    SnakesOccurrenceOrigin,
)
from projectkoios.petrinet.snakes.conformance import SnakesConformanceOracle
from projectkoios.petrinet.snakes.cpn.conversion import (
    SnakesFiringToCpnConverter,
    SnakesModeToCpnBindingConverter,
)
from projectkoios.petrinet.snakes.errors import SnakesConformanceError
from projectkoios.petrinet.snakes.runtime import ExactSnakesRuntimeLoader
from projectkoios.petrinet.snakes.translation import SnakesNetTranslator
from test__SnakesExecutionEngine import (
    _firing_input,
    _identified_token_definition,
    _inhibitor_definition,
    _inhibitor_marking,
    _merged_arc_definition,
    _one_place_marking,
)


def _convert_audit(
    definition: CpnDefinition,
    marking: CpnMarking,
    *,
    constructed: ConstructedSnakesNet | None = None,
) -> tuple[CpnFiringResult, CpnFiringAudit, ConstructedSnakesNet]:
    firing_input = _firing_input(definition, marking)
    canonical = CpnTransitionFirer().execute(firing_input)
    runtime = ExactSnakesRuntimeLoader().load()
    active = constructed or SnakesNetTranslator().construct(
        runtime, definition, marking
    )
    enumerated = SnakesModeToCpnBindingConverter().enumerate(definition, active)
    converter = SnakesFiringToCpnConverter()
    selected = converter.select_mode(
        firing_input.transition_identifier.value,
        firing_input.selected_binding,
        active,
        enumerated,
    )
    converter.prepare_fire(
        firing_input.transition_identifier.value,
        selected,
        active,
    )
    active.net.transition(firing_input.transition_identifier.value).fire(
        selected.substitution
    )
    observed = converter.convert_audit(
        firing_input.transition_identifier.value,
        canonical,
        selected,
        active,
    )
    return canonical, observed, active


def test__merged_inputs__convert_full_consumed_and_read_coordinates() -> None:
    definition = _merged_arc_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 7),
    )

    canonical, observed, _ = _convert_audit(
        definition, _one_place_marking(definition, (token, token))
    )

    assert canonical.audit is not None
    assert observed == canonical.audit
    assert observed.consumed_occurrences
    assert observed.read_occurrences


def test__inhibitor_and_output__convert_complete_audit() -> None:
    inhibitor_definition = _inhibitor_definition()
    canonical, observed, _ = _convert_audit(
        inhibitor_definition,
        _inhibitor_marking(inhibitor_definition, False),
    )
    assert canonical.audit is not None
    assert observed == canonical.audit
    assert observed.inhibitor_evaluations
    assert observed.produced_tokens

    output_definition = _identified_token_definition()
    token = CpnToken(
        output_definition.colors[0].identifier,
        CpnValue(CpnValueKind.STRING, "token-1"),
        token_identifier=CpnTokenIdentifier("token-1"),
    )
    canonical, observed, _ = _convert_audit(
        output_definition,
        _one_place_marking(output_definition, (token,)),
    )
    assert canonical.audit is not None
    assert observed == canonical.audit


def test__output_coordinate__is_disjoint_from_colliding_predecessor_key() -> (
    None
):
    color = CpnColorDefinition(
        CpnColorIdentifier("color"),
        (CpnValueKind.STRING,),
    )
    place = CpnPlaceDefinition(
        CpnPlaceIdentifier("output:t:a"),
        (color.identifier,),
    )
    variable = CpnBindingVariableName("value")
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("t"),
        (variable,),
        (),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    read_arc = CpnArcDefinition(
        CpnArcIdentifier("read"),
        place.identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.READ,
            (CpnTokenPattern(variable, (color.identifier,)),),
        ),
    )
    output_arc = CpnArcDefinition(
        CpnArcIdentifier("a"),
        place.identifier,
        transition.identifier,
        output_inscription=CpnOutputInscription(
            (
                CpnTokenTemplate(
                    color.identifier,
                    CpnValueExpression(
                        CpnValueExpressionKind.VARIABLE,
                        variable_name=variable,
                    ),
                ),
            )
        ),
    )
    definition = CpnDefinition(
        CpnDefinitionIdentifier("coordinate-collision"),
        (color,),
        (place,),
        (transition,),
        (read_arc, output_arc),
        (transition.identifier,),
    )
    token = CpnToken(
        color.identifier,
        CpnValue(CpnValueKind.STRING, "retained"),
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("collision-start"),
        definition.identifier,
        (CpnPlaceMarking(place.identifier, (token,)),),
    )

    canonical, observed, fired = _convert_audit(definition, marking)

    assert canonical.audit is not None
    assert observed == canonical.audit
    wrappers = tuple(fired.net.place(place.identifier.value).tokens)
    assert tuple(wrapper.occurrence_key for wrapper in wrappers) == (
        "output:t:a:00000000000000000000",
        "output:t:a:00000000000000000000",
    )
    assert {wrapper.origin for wrapper in wrappers} == {
        SnakesOccurrenceOrigin.PREDECESSOR,
        SnakesOccurrenceOrigin.PRODUCED,
    }


def test__wrong_input_coordinates__fail_even_when_successor_is_equal() -> None:
    definition = _merged_arc_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 7),
    )
    marking = _one_place_marking(definition, (token, token))
    runtime = ExactSnakesRuntimeLoader().load()
    constructed = SnakesNetTranslator().construct(runtime, definition, marking)
    translation = constructed.transition_demands[0]
    wrong_input = replace(
        translation.inputs[0],
        arc_identifier=CpnArcIdentifier("b-read"),
    )
    tampered = ConstructedSnakesNet(
        constructed.net,
        (
            replace(
                translation,
                inputs=(wrong_input,) + translation.inputs[1:],
            ),
        ),
    )

    canonical, observed, fired = _convert_audit(
        definition,
        marking,
        constructed=tampered,
    )

    assert canonical.successor_marking is not None
    assert (
        SnakesFiringToCpnConverter.convert_successor_places(definition, fired)
        == canonical.successor_marking.places
    )
    with pytest.raises(SnakesConformanceError, match="firing audit"):
        SnakesConformanceOracle.audit(canonical, observed)


def test__wrong_output_coordinates__fail_even_when_successor_is_equal() -> None:
    definition = _identified_token_definition()
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.STRING, "token-1"),
        token_identifier=CpnTokenIdentifier("token-1"),
    )
    marking = _one_place_marking(definition, (token,))
    runtime = ExactSnakesRuntimeLoader().load()
    constructed = SnakesNetTranslator().construct(runtime, definition, marking)
    translation = constructed.transition_demands[0]
    wrong_output = replace(translation.outputs[0], template_index=1)
    tampered = ConstructedSnakesNet(
        constructed.net,
        (replace(translation, outputs=(wrong_output,)),),
    )

    canonical, observed, fired = _convert_audit(
        definition,
        marking,
        constructed=tampered,
    )

    assert canonical.successor_marking is not None
    assert (
        SnakesFiringToCpnConverter.convert_successor_places(definition, fired)
        == canonical.successor_marking.places
    )
    with pytest.raises(SnakesConformanceError, match="firing audit"):
        SnakesConformanceOracle.audit(canonical, observed)
