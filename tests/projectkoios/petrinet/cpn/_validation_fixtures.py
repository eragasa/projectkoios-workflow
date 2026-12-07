"""Private synthetic constructors shared by class-owned validator tests."""

from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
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
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier
from projectkoios.petrinet.cpn.values import (
    CpnValue,
    CpnValueKind,
)


def literal(kind: CpnValueKind, value: object) -> CpnValueExpression:
    """Return one explicit generic literal expression."""
    return CpnValueExpression(
        CpnValueExpressionKind.LITERAL,
        CpnValue(kind, value),  # type: ignore[arg-type]
    )


def variable(name: str) -> CpnValueExpression:
    """Return one nominal variable expression."""
    return CpnValueExpression(
        CpnValueExpressionKind.VARIABLE,
        variable_identity=CpnBindingVariableName(name),
    )


def valid_definition() -> CpnDefinition:
    """Return a complete definition with separated input/external variables."""
    color = CpnColorDefinition(
        CpnColorIdentifier("number"),
        (CpnValueKind.INTEGER,),
    )
    place = CpnPlaceDefinition(CpnPlaceIdentifier("place"), (color.identity,))
    transition = CpnTransitionDefinition(
        CpnTransitionIdentifier("transition"),
        (CpnBindingVariableName("input"),),
        (CpnBindingVariableName("output"),),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    input_arc = CpnArcDefinition(
        CpnArcIdentifier("input"),
        place.identity,
        transition.identity,
        CpnInputInscription(
            CpnInputMode.CONSUME,
            (
                CpnTokenPattern(
                    CpnBindingVariableName("input"),
                    (color.identity,),
                ),
            ),
        ),
    )
    output_arc = CpnArcDefinition(
        CpnArcIdentifier("output"),
        place.identity,
        transition.identity,
        output_inscription=CpnOutputInscription(
            (CpnTokenTemplate(color.identity, variable("output")),)
        ),
    )
    return CpnDefinition(
        CpnDefinitionIdentifier("definition"),
        (color,),
        (place,),
        (transition,),
        (input_arc, output_arc),
        (transition.identity,),
    )
