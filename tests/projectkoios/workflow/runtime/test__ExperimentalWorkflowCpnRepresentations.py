"""Verification of canonical experimental CPN definition and marking codecs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace

import pytest
from _pure_action_fixtures import _cpn_firing_fixture
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnArcIdentity,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInhibitorPattern,
    CpnInputInscription,
    CpnInputMode,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.markings import (
    CpnMarking,
    CpnMarkingIdentity,
    CpnPlaceIdentity,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.validation import (
    CpnDefinitionValidator,
    CpnMarkingValidator,
)
from projectkoios.petrinet.cpn.values import (
    CpnColorIdentity,
    CpnToken,
    CpnTokenIdentity,
    CpnValue,
    CpnValueKind,
)
from projectkoios.workflow.compilation import (
    ExperimentalWorkflowCpnDefinitionDecoder,
    ExperimentalWorkflowCpnDefinitionEncoder,
    ExperimentalWorkflowCpnMarkingDecoder,
    ExperimentalWorkflowCpnMarkingEncoder,
)


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def test_definition_codec_round_trips_exact_semantics() -> None:
    definition, _, _ = _cpn_firing_fixture()
    encoder = ExperimentalWorkflowCpnDefinitionEncoder()
    decoder = ExperimentalWorkflowCpnDefinitionDecoder()

    encoded = encoder.encode(definition)
    decoded = decoder.decode(encoded)

    assert decoded == definition
    assert encoder.encode(decoded) == encoded
    assert decoder.profile_identity == encoder.profile_identity
    assert CpnDefinitionValidator().execute(decoded).is_valid


def test_definition_codec_round_trips_closed_expression_variants() -> None:
    definition, _, _ = _cpn_firing_fixture()
    literal = CpnValueExpression(
        kind=CpnValueExpressionKind.LITERAL,
        literal=CpnValue(
            CpnValueKind.STRING, "literal"
        ),
    )
    guard_literal = CpnValueExpression(
        kind=CpnValueExpressionKind.LITERAL,
        literal=CpnValue(CpnValueKind.INTEGER, 1),
    )
    transition = replace(
        definition.transitions[0],
        guard=CpnGuardExpression(
            operator=CpnGuardOperator.EQUAL,
            left=guard_literal,
            right=guard_literal,
        ),
    )
    output_arc = definition.arcs[1]
    assert output_arc.output_inscription is not None
    template = replace(
        output_arc.output_inscription.templates[0],
        value_expression=literal,
        token_identity_expression=literal,
    )
    output_arc = replace(
        output_arc,
        output_inscription=replace(
            output_arc.output_inscription,
            templates=(template,),
        ),
    )
    inhibitor_arc = CpnArcDefinition(
        identity=CpnArcIdentity("fixture.inhibitor"),
        place_identity=definition.places[0].identity,
        transition_identity=transition.identity,
        input_inscription=CpnInputInscription(
            mode=CpnInputMode.INHIBIT,
            patterns=(
                CpnInhibitorPattern(
                    (definition.colors[0].identity,)
                ),
            ),
        ),
    )
    changed = replace(
        definition,
        transitions=(transition,),
        arcs=(definition.arcs[0], output_arc, inhibitor_arc),
    )

    encoded = ExperimentalWorkflowCpnDefinitionEncoder().encode(changed)

    assert ExperimentalWorkflowCpnDefinitionDecoder().decode(encoded) == changed


@pytest.mark.parametrize(
    "mutation",
    (
        lambda document: document | {"unknown": True},
        lambda document: document | {"schema": "unsupported"},
        lambda document: (
            document
            | {
                "definition": document["definition"]
                | {"selection_policy": "unsupported"}
            }
        ),
    ),
)
def test_definition_decoder_rejects_noncanonical_or_changed_documents(
    mutation: object,
) -> None:
    definition, _, _ = _cpn_firing_fixture()
    encoded = ExperimentalWorkflowCpnDefinitionEncoder().encode(definition)
    document = json.loads(encoded)
    assert callable(mutation)
    changed = mutation(document)

    with pytest.raises(ValueError):
        ExperimentalWorkflowCpnDefinitionDecoder().decode(_canonical(changed))

    with pytest.raises(ValueError):
        ExperimentalWorkflowCpnDefinitionDecoder().decode(b" " + encoded)


def test_marking_codec_round_trips_every_closed_value_kind() -> None:
    definition, _, _ = _cpn_firing_fixture()
    color = CpnColorIdentity("fixture.all-values")
    marking = CpnMarking(
        identity=CpnMarkingIdentity("fixture.all-values-marking"),
        definition_identity=definition.identity,
        places=(
            CpnPlaceMarking(
                place_identity=CpnPlaceIdentity("fixture.values"),
                tokens=(
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.NONE, None
                        ),
                    ),
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.BOOLEAN, True
                        ),
                    ),
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.INTEGER, -(2**63)
                        ),
                    ),
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.REAL, -0.0
                        ),
                    ),
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.STRING, "artifact:α"
                        ),
                        CpnTokenIdentity("fixture.identified"),
                    ),
                    CpnToken(
                        color,
                        CpnValue(
                            CpnValueKind.STRING_SEQUENCE,
                            ("a", "a", "β"),
                        ),
                    ),
                ),
            ),
        ),
    )
    encoder = ExperimentalWorkflowCpnMarkingEncoder()
    decoder = ExperimentalWorkflowCpnMarkingDecoder()

    encoded = encoder.encode(marking)
    decoded = decoder.decode(encoded)

    assert decoded == marking
    assert encoder.encode(decoded) == encoded
    assert decoder.profile_identity == encoder.profile_identity


def test_marking_codec_round_trips_a_definition_valid_marking() -> None:
    definition, marking, _ = _cpn_firing_fixture()
    encoded = ExperimentalWorkflowCpnMarkingEncoder().encode(marking)
    decoded = ExperimentalWorkflowCpnMarkingDecoder().decode(encoded)

    assert decoded == marking
    assert (
        CpnMarkingValidator().execute(definition, decoded).is_valid
    )
    assert hashlib.sha256(encoded).hexdigest() == (
        "93b117ab8a206d638e9138a9f3862e759495404b945d1650853ae45e5a19139b"
    )


def test_marking_decoder_rejects_unknown_fields_and_noncanonical_values() -> (
    None
):
    _, marking, _ = _cpn_firing_fixture()
    encoded = ExperimentalWorkflowCpnMarkingEncoder().encode(marking)
    document = json.loads(encoded)
    document["marking"]["places"][0]["tokens"][0]["unknown"] = True

    with pytest.raises(ValueError):
        ExperimentalWorkflowCpnMarkingDecoder().decode(_canonical(document))

    with pytest.raises(ValueError):
        ExperimentalWorkflowCpnMarkingDecoder().decode(b"\n" + encoded)


def test_representation_decoders_require_exact_bytes() -> None:
    with pytest.raises(TypeError):
        ExperimentalWorkflowCpnDefinitionDecoder().decode("{}")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        ExperimentalWorkflowCpnMarkingDecoder().decode("{}")  # type: ignore[arg-type]
