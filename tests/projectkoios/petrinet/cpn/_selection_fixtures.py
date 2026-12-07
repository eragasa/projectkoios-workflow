"""Private synthetic constructors shared by class-owned selection tests."""

from _validation_fixtures import valid_definition

from projectkoios.petrinet.cpn.definitions import (
    CpnDefinition,
    CpnSelectionPolicy,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.markings import (
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)


def selection_definition(
    policy: CpnSelectionPolicy = (CpnSelectionPolicy.DETERMINISTIC_ONLY),
) -> CpnDefinition:
    """Return one structurally valid definition with the requested policy."""
    base = valid_definition()
    return CpnDefinition(
        base.identifier,
        base.colors,
        base.places,
        base.transitions,
        base.arcs,
        base.transition_priority,
        policy,
    )


def selection_enablement(
    policy: CpnSelectionPolicy = (CpnSelectionPolicy.DETERMINISTIC_ONLY),
    values: tuple[int, ...] = (2, 1),
) -> tuple[CpnDefinition, CpnEnablementResult]:
    """Return one definition and successful complete enablement result."""
    definition = selection_definition(policy)
    tokens = tuple(
        CpnToken(
            definition.colors[0].identifier,
            CpnValue(CpnValueKind.INTEGER, value),
        )
        for value in values
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("marking"),
        definition.identifier,
        (CpnPlaceMarking(definition.places[0].identifier, tokens),),
    )
    return definition, CpnTransitionEnabler().execute(definition, marking)
