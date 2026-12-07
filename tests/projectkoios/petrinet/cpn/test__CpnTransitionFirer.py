r"""Software verification of ``CpnTransitionFirer``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnTransitionFirer`` ActionObject.

Facet and represented meaning

Identity-closed pure successor construction with complete occurrence audit.

Intrinsic and cross-object scope

Replay closure, consumption, production, external binding, and failures are covered.

VVUQ and scientific exclusions

This is software verification, not external execution, scientific validation, or UQ.
"""

from dataclasses import replace

import pytest
from _firing_fixtures import firing_input_for, valid_firing_input
from _validation_fixtures import literal, variable

from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
from projectkoios.petrinet.cpn.expressions import (
    CpnInhibitorPattern,
    CpnInputInscription,
    CpnInputMode,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
)
from projectkoios.petrinet.cpn.firing.failure import CpnFiringFailureCode
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringOutcomeKind
from projectkoios.petrinet.cpn.transition.firer.service import (
    CpnTransitionFirer,
)
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnBindingVariable,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.selection.directive.identity import (
    CpnSelectionDirectiveContentIdentity,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier

pytestmark = pytest.mark.software_verification
SUT = CpnTransitionFirer


def test_method__execute__success__consumes_and_produces_pure_successor() -> (
    None
):
    """Evidence ID: SV-PETRINET-122

    Requirement: Firing removes exact consume occurrences and evaluates outputs.

    Acceptance: One token is consumed, value two is produced, and replay is equal.
    """
    firing_input = valid_firing_input()
    result = SUT().execute(firing_input)
    replay = SUT().execute(firing_input)
    assert result == replay
    assert result.outcome is CpnFiringOutcomeKind.SUCCESS
    assert result.successor_marking is not None
    assert result.audit is not None
    assert len(result.audit.consumed_occurrences) == 1
    assert result.audit.read_occurrences == ()
    assert len(result.audit.produced_tokens) == 1
    assert result.successor_marking.places[0].tokens[0].value.value == 2
    assert firing_input.predecessor_marking.places[0].tokens[0].value.value == 1


def test_method__execute__external_binding__returns_closed_mismatch_failure() -> (
    None
):
    """Evidence ID: SV-PETRINET-123

    Requirement: External output assignments exactly match declared order and identity.

    Acceptance: An empty external binding returns the stable mismatch failure.
    """
    firing_input = valid_firing_input()
    empty = CpnBinding(firing_input.transition_identifier, ())
    result = SUT().execute(replace(firing_input, external_output_binding=empty))
    assert result.outcome is CpnFiringOutcomeKind.FAILURE
    assert result.failure is not None
    assert result.failure.code is (
        CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH
    )
    assert result.successor_marking is None


def test_method__execute__selection_replay__rejects_stale_predecessor() -> None:
    """Evidence ID: SV-PETRINET-124

    Requirement: Firing recomputes enablement from the full predecessor state.

    Acceptance: A changed predecessor returns ``ENABLEMENT_MISMATCH``.
    """
    firing_input = valid_firing_input()
    empty_place = replace(firing_input.predecessor_marking.places[0], tokens=())
    changed = replace(firing_input.predecessor_marking, places=(empty_place,))
    result = SUT().execute(replace(firing_input, predecessor_marking=changed))
    assert result.failure is not None
    assert result.failure.code is CpnFiringFailureCode.ENABLEMENT_MISMATCH


def test_method__execute__selection_replay__rejects_changed_representation() -> (
    None
):
    """Evidence ID: SV-PETRINET-138

    Requirement: Enablement identity binds exact represented predecessor state, not
    only its nominal identity and enabled value bindings.

    Acceptance: Replacing an anonymous consumed token by differently identified
    equal-valued tokens while retaining the marking identity returns distinct
    content-identified ``ENABLEMENT_MISMATCH`` results.
    """
    firing_input = valid_firing_input()
    place = firing_input.predecessor_marking.places[0]
    identified = replace(
        place.tokens[0], token_identifier=CpnTokenIdentifier("replacement")
    )
    changed_place = replace(place, tokens=(identified,))
    changed = replace(firing_input.predecessor_marking, places=(changed_place,))
    result = SUT().execute(replace(firing_input, predecessor_marking=changed))
    other_token = replace(
        place.tokens[0], token_identifier=CpnTokenIdentifier("other")
    )
    other_marking = replace(
        firing_input.predecessor_marking,
        places=(replace(place, tokens=(other_token,)),),
    )
    other_result = SUT().execute(
        replace(firing_input, predecessor_marking=other_marking)
    )
    assert result.failure is not None
    assert result.failure.code is CpnFiringFailureCode.ENABLEMENT_MISMATCH
    assert other_result.failure is not None
    assert other_result.failure.code is (
        CpnFiringFailureCode.ENABLEMENT_MISMATCH
    )
    assert result.identity != other_result.identity


def test_method__execute__definition_replay__rejects_changed_representation() -> (
    None
):
    """Evidence ID: SV-PETRINET-139

    Requirement: Enablement identity binds exact represented definition state.

    Acceptance: Expanding an admitted-kind set under the same nominal definition
    identity returns ``ENABLEMENT_MISMATCH``.
    """
    firing_input = valid_firing_input()
    color = firing_input.definition.colors[0]
    changed_color = replace(
        color,
        allowed_value_kinds=(
            CpnValueKind.INTEGER,
            CpnValueKind.STRING,
        ),
    )
    changed_definition = replace(
        firing_input.definition, colors=(changed_color,)
    )
    result = SUT().execute(replace(firing_input, definition=changed_definition))
    assert result.failure is not None
    assert result.failure.code is CpnFiringFailureCode.ENABLEMENT_MISMATCH


def test_method__execute__occurrence_capacity__shares_across_modes() -> None:
    """Evidence ID: SV-PETRINET-140

    Requirement: Consume and read capacity are separate while each mode reserves
    distinct occurrences internally.

    Acceptance: One predecessor occurrence satisfies one consume and one read demand.
    """
    base = valid_firing_input()
    definition = base.definition
    transition = definition.transitions[0]
    read_variable = CpnBindingVariableName("read")
    changed_transition = replace(
        transition,
        input_variable_names=(
            transition.input_variable_names[0],
            read_variable,
        ),
    )
    read_arc = CpnArcDefinition(
        CpnArcIdentifier("read"),
        definition.places[0].identifier,
        transition.identifier,
        CpnInputInscription(
            CpnInputMode.READ,
            (
                CpnTokenPattern(
                    read_variable, (definition.colors[0].identifier,)
                ),
            ),
        ),
    )
    changed_definition = replace(
        definition,
        transitions=(changed_transition,),
        arcs=definition.arcs + (read_arc,),
    )
    marking = replace(
        base.predecessor_marking,
        definition_identifier=changed_definition.identifier,
    )
    firing_input = firing_input_for(
        changed_definition,
        marking,
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
    result = SUT().execute(firing_input)
    assert result.audit is not None
    assert result.audit.consumed_occurrences[0].occurrence_ordinal == 0
    assert result.audit.read_occurrences[0].occurrence_ordinal == 0


def test_method__execute__occurrence_ordering__uses_distinct_least_tuple() -> (
    None
):
    """Evidence ID: SV-PETRINET-141

    Requirement: Multiple consume demands reserve distinct occurrences and choose the
    lexically least feasible occurrence tuple.

    Acceptance: Two equal demands consume predecessor ordinals zero and one.
    """
    base = valid_firing_input()
    definition = base.definition
    transition = definition.transitions[0]
    second = CpnBindingVariableName("second")
    changed_transition = replace(
        transition,
        input_variable_names=(
            transition.input_variable_names[0],
            second,
        ),
    )
    input_arc = next(arc for arc in definition.arcs if arc.input_inscription)
    assert input_arc.input_inscription is not None
    first_pattern = input_arc.input_inscription.patterns[0]
    assert type(first_pattern) is CpnTokenPattern
    changed_input = replace(
        input_arc,
        input_inscription=CpnInputInscription(
            CpnInputMode.CONSUME,
            (
                first_pattern,
                CpnTokenPattern(second, (definition.colors[0].identifier,)),
            ),
        ),
    )
    changed_definition = replace(
        definition,
        transitions=(changed_transition,),
        arcs=tuple(
            changed_input if arc is input_arc else arc
            for arc in definition.arcs
        ),
    )
    token = base.predecessor_marking.places[0].tokens[0]
    marking = replace(
        base.predecessor_marking,
        places=(
            replace(base.predecessor_marking.places[0], tokens=(token, token)),
        ),
    )
    firing_input = firing_input_for(
        changed_definition,
        marking,
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
    result = SUT().execute(firing_input)
    assert result.audit is not None
    assert tuple(
        item.occurrence_ordinal for item in result.audit.consumed_occurrences
    ) == (0, 1)


def test_method__execute__inhibitor__audits_absence_and_rejects_presence() -> (
    None
):
    """Evidence ID: SV-PETRINET-142

    Requirement: Inhibitors are nonbinding absence constraints with explicit success
    audit; changed presence cannot pass stale replay.

    Acceptance: Absence records count zero and later presence yields mismatch failure.
    """
    base = valid_firing_input()
    definition = base.definition
    empty_place = CpnPlaceDefinition(
        CpnPlaceIdentifier("inhibitor-place"),
        (definition.colors[0].identifier,),
    )
    inhibitor_arc = CpnArcDefinition(
        CpnArcIdentifier("inhibitor"),
        empty_place.identifier,
        definition.transitions[0].identifier,
        CpnInputInscription(
            CpnInputMode.INHIBIT,
            (CpnInhibitorPattern((definition.colors[0].identifier,)),),
        ),
    )
    changed_definition = replace(
        definition,
        places=definition.places + (empty_place,),
        arcs=definition.arcs + (inhibitor_arc,),
    )
    empty_marking = replace(
        base.predecessor_marking,
        places=base.predecessor_marking.places
        + (CpnPlaceMarking(empty_place.identifier, ()),),
    )
    firing_input = firing_input_for(
        changed_definition,
        empty_marking,
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
    success = SUT().execute(firing_input)
    assert success.audit is not None
    assert success.audit.inhibitor_evaluations[0].matching_count == 0
    present = replace(
        empty_marking,
        places=tuple(
            CpnPlaceMarking(
                item.place_identifier,
                (base.predecessor_marking.places[0].tokens[0],),
            )
            if item.place_identifier == empty_place.identifier
            else item
            for item in empty_marking.places
        ),
    )
    failure = SUT().execute(replace(firing_input, predecessor_marking=present))
    assert failure.failure is not None
    assert failure.failure.code is CpnFiringFailureCode.ENABLEMENT_MISMATCH


@pytest.mark.parametrize(
    "variant",
    ["extra", "wrong_transition", "wrong_value"],
    ids=["extra_assignment", "wrong_transition", "wrong_value_kind"],
)
def test_method__execute__external_binding__rejects_defects(
    variant: str,
) -> None:
    """Evidence ID: SV-PETRINET-143

    Requirement: External outputs match exact transition, variables, order, and
    definition-compatible values.

    Acceptance: Extra, wrong-transition, and wrong-valued variants fail closed.
    """
    firing_input = valid_firing_input()
    assignment = firing_input.external_output_binding.variables[0]
    if variant == "extra":
        external = replace(
            firing_input.external_output_binding,
            variables=firing_input.external_output_binding.variables
            + (
                CpnBindingVariable(
                    CpnBindingVariableName("extra"), assignment.value
                ),
            ),
        )
        expected = CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH
    elif variant == "wrong_transition":
        external = replace(
            firing_input.external_output_binding,
            transition_identifier=CpnTransitionIdentifier("other"),
        )
        expected = CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH
    else:
        external = replace(
            firing_input.external_output_binding,
            variables=(
                replace(
                    assignment,
                    value=CpnValue(CpnValueKind.STRING, "wrong-kind"),
                ),
            ),
        )
        expected = CpnFiringFailureCode.PRODUCED_TOKEN_INVALID
    result = SUT().execute(
        replace(firing_input, external_output_binding=external)
    )
    assert result.failure is not None
    assert result.failure.code is expected


def test_method__execute__external_order__rejects_reordering() -> None:
    """Evidence ID: SV-PETRINET-144

    Requirement: External assignment order is definition-declared order.

    Acceptance: A complete reversed two-variable binding returns mismatch.
    """
    base = valid_firing_input()
    definition = base.definition
    transition = definition.transitions[0]
    first, second = (
        CpnBindingVariableName("first"),
        CpnBindingVariableName("second"),
    )
    changed_transition = replace(
        transition, external_output_variable_names=(first, second)
    )
    output_arc = next(arc for arc in definition.arcs if arc.output_inscription)
    changed_output = replace(
        output_arc,
        output_inscription=CpnOutputInscription(
            (
                CpnTokenTemplate(
                    definition.colors[0].identifier, variable("first")
                ),
                CpnTokenTemplate(
                    definition.colors[0].identifier, variable("second")
                ),
            )
        ),
    )
    changed_definition = replace(
        definition,
        transitions=(changed_transition,),
        arcs=tuple(
            changed_output if arc is output_arc else arc
            for arc in definition.arcs
        ),
    )
    firing_input = firing_input_for(
        changed_definition,
        base.predecessor_marking,
        (
            CpnValue(CpnValueKind.INTEGER, 2),
            CpnValue(CpnValueKind.INTEGER, 3),
        ),
    )
    reversed_external = replace(
        firing_input.external_output_binding,
        variables=tuple(
            reversed(firing_input.external_output_binding.variables)
        ),
    )
    result = SUT().execute(
        replace(firing_input, external_output_binding=reversed_external)
    )
    assert result.failure is not None
    assert result.failure.code is (
        CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH
    )


def test_method__execute__output_evaluation__closes_identity_type_failure() -> (
    None
):
    """Evidence ID: SV-PETRINET-145

    Requirement: Output evaluation type defects return a closed failure.

    Acceptance: An integer token-identity expression returns evaluation failure.
    """
    base = valid_firing_input()
    definition = base.definition
    output_arc = next(arc for arc in definition.arcs if arc.output_inscription)
    assert output_arc.output_inscription is not None
    template = output_arc.output_inscription.templates[0]
    changed_output = replace(
        output_arc,
        output_inscription=CpnOutputInscription(
            (replace(template, token_identifier_expression=variable("output")),)
        ),
    )
    changed_definition = replace(
        definition,
        arcs=tuple(
            changed_output if arc is output_arc else arc
            for arc in definition.arcs
        ),
    )
    firing_input = firing_input_for(
        changed_definition,
        base.predecessor_marking,
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
    result = SUT().execute(firing_input)
    assert result.failure is not None
    assert result.failure.code is CpnFiringFailureCode.OUTPUT_EVALUATION_FAILED


@pytest.mark.parametrize(
    "retained", [True, False], ids=["retained_collision", "released_reuse"]
)
def test_method__execute__token_identifier__handles_collision_and_reuse(
    retained: bool,
) -> None:
    """Evidence ID: SV-PETRINET-146

    Requirement: Produced identities cannot collide with retained tokens, while an
    identity released by consumption may be reused.

    Acceptance: Retained collision fails; consumed-only reuse succeeds.
    """
    base = valid_firing_input()
    definition = base.definition
    output_arc = next(arc for arc in definition.arcs if arc.output_inscription)
    assert output_arc.output_inscription is not None
    template = output_arc.output_inscription.templates[0]
    changed_output = replace(
        output_arc,
        output_inscription=CpnOutputInscription(
            (
                replace(
                    template,
                    token_identifier_expression=literal(
                        CpnValueKind.STRING, "shared"
                    ),
                ),
            )
        ),
    )
    changed_definition = replace(
        definition,
        arcs=tuple(
            changed_output if arc is output_arc else arc
            for arc in definition.arcs
        ),
    )
    consumed = replace(
        base.predecessor_marking.places[0].tokens[0],
        token_identifier=(None if retained else CpnTokenIdentifier("shared")),
    )
    tokens: tuple[CpnToken, ...] = (consumed,)
    if retained:
        tokens += (
            CpnToken(
                definition.colors[0].identifier,
                CpnValue(CpnValueKind.INTEGER, 9),
                CpnTokenIdentifier("shared"),
            ),
        )
    marking = replace(
        base.predecessor_marking,
        places=(replace(base.predecessor_marking.places[0], tokens=tokens),),
    )
    firing_input = firing_input_for(
        changed_definition,
        marking,
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
    result = SUT().execute(firing_input)
    if retained:
        assert result.failure is not None
        assert result.failure.code is (
            CpnFiringFailureCode.TOKEN_IDENTIFIER_COLLISION
        )
    else:
        assert result.outcome is CpnFiringOutcomeKind.SUCCESS


@pytest.mark.parametrize(
    "variant",
    ["selection", "directive", "binding", "transition"],
    ids=["selection", "directive", "binding", "transition"],
)
def test_method__execute__derivation_links__rejects_mismatch(
    variant: str,
) -> None:
    """Evidence ID: SV-PETRINET-147

    Requirement: Firing rejects altered selection, directive, and selected binding.

    Acceptance: Each altered derivation link returns its dedicated failure code.
    """
    firing_input = valid_firing_input()
    assignment = firing_input.selected_binding.variables[0]
    alternate = CpnBinding(
        firing_input.transition_identifier,
        (
            replace(
                assignment,
                value=CpnValue(CpnValueKind.INTEGER, 99),
            ),
        ),
    )
    if variant == "selection":
        changed = replace(
            firing_input,
            selection_result=replace(
                firing_input.selection_result, selected_binding=alternate
            ),
        )
        expected = CpnFiringFailureCode.SELECTION_MISMATCH
    elif variant == "directive":
        changed = replace(
            firing_input,
            directive_identity=CpnSelectionDirectiveContentIdentity("0" * 64),
        )
        expected = CpnFiringFailureCode.DIRECTIVE_MISMATCH
    elif variant == "binding":
        changed = replace(firing_input, selected_binding=alternate)
        expected = CpnFiringFailureCode.TRANSITION_OR_BINDING_MISMATCH
    else:
        changed = replace(
            firing_input,
            transition_identifier=CpnTransitionIdentifier("other"),
        )
        expected = CpnFiringFailureCode.TRANSITION_OR_BINDING_MISMATCH
    result = SUT().execute(changed)
    assert result.failure is not None
    assert result.failure.code is expected


def test_method__execute__argument__rejects_wrong_nominal_type() -> None:
    """Evidence ID: SV-PETRINET-125

    Requirement: The firer accepts exactly one ``CpnFiringInput``.

    Acceptance: An equal-looking object raises ``TypeError``.
    """
    with pytest.raises(TypeError):
        SUT().execute("input")  # type: ignore[arg-type]
