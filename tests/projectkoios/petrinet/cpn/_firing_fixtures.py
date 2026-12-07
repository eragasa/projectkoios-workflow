"""Private synthetic constructors shared by class-owned firing tests."""

from _selection_fixtures import selection_enablement

from projectkoios.petrinet.cpn.definitions import (
    CpnDefinition,
)
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnBindingVariable,
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.binding.selector.service import (
    CpnBindingSelector,
)
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)


def predecessor(definition: CpnDefinition) -> CpnMarking:
    """Return the exact one-token predecessor used by selection enablement."""
    token = CpnToken(
        definition.colors[0].identifier,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    return CpnMarking(
        CpnMarkingIdentifier("marking"),
        definition.identifier,
        (CpnPlaceMarking(definition.places[0].identifier, (token,)),),
    )


def firing_input_for(
    definition: CpnDefinition,
    marking: CpnMarking,
    external_values: tuple[CpnValue, ...],
) -> CpnFiringInput:
    """Return a complete canonical firing input for supplied represented state."""
    enablement = CpnTransitionEnabler().execute(definition, marking)
    selection = CpnBindingSelector().execute(definition, enablement)
    assert selection.outcome is CpnSelectionOutcomeKind.SELECTED
    assert selection.selected_binding is not None
    transition = definition.transitions[0]
    external = CpnBinding(
        transition.identifier,
        tuple(
            CpnBindingVariable(variable, value)
            for variable, value in zip(
                transition.external_output_variable_names,
                external_values,
                strict=True,
            )
        ),
    )
    return CpnFiringInput(
        definition,
        transition.identifier,
        marking,
        enablement,
        selection,
        selection.selected_binding,
        None,
        external,
    )


def valid_firing_input() -> CpnFiringInput:
    """Return one complete selected firing with one external output value."""
    definition, _ = selection_enablement(values=(1,))
    return firing_input_for(
        definition,
        predecessor(definition),
        (CpnValue(CpnValueKind.INTEGER, 2),),
    )
