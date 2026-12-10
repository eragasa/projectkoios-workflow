"""Private synthetic constructors shared by class-owned validator tests."""

from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.arc.name import CpnArcName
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
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import (
    CpnTransitionName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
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
        variable_name=CpnBindingVariableName(name),
    )


def valid_definition() -> CpnDefinition:
    """Return a complete definition with separated input/external variables."""
    color = CpnColorDefinition(
        CpnColorName("number"),
        (CpnValueKind.INTEGER,),
    )
    place = CpnPlaceDefinition(CpnPlaceName("place"), (color.name,))
    transition = CpnTransitionDefinition(
        CpnTransitionName("transition"),
        (CpnBindingVariableName("input"),),
        (CpnBindingVariableName("output"),),
        CpnGuardExpression(CpnGuardOperator.TRUE),
    )
    input_arc = CpnArcDefinition(
        CpnArcName("input"),
        place.name,
        transition.name,
        CpnInputInscription(
            CpnInputMode.CONSUME,
            (
                CpnTokenPattern(
                    CpnBindingVariableName("input"),
                    (color.name,),
                ),
            ),
        ),
    )
    output_arc = CpnArcDefinition(
        CpnArcName("output"),
        place.name,
        transition.name,
        output_inscription=CpnOutputInscription(
            (CpnTokenTemplate(color.name, variable("output")),)
        ),
    )
    return CpnDefinition(
        CpnDefinitionName("definition"),
        (color,),
        (place,),
        (transition,),
        (input_arc, output_arc),
        (transition.name,),
    )
