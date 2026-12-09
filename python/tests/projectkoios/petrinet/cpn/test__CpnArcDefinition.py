r"""Software verification of ``CpnArcDefinition``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnArcDefinition`` generic
colored-Petri-net contract.

Facet and represented meaning

The class represents its documented immutable data or deterministic action boundary.

Intrinsic and cross-object scope

The focused class contract is covered; enablement and firing remain excluded.

VVUQ and scientific exclusions

These synthetic checks establish software behavior only, not numerical verification,
scientific validation, UQ, authority, execution, or human acceptance.
"""

import pytest

from projectkoios.petrinet.cpn.definitions import CpnArcDefinition
from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.expressions import (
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
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import (
    CpnTransitionName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.values import (
    CpnValue,
    CpnValueKind,
)

pytestmark = pytest.mark.software_verification
SUT = CpnArcDefinition


def test_constructor__direction_variant__requires_exactly_one_inscription() -> None:
    """Evidence ID: SV-PETRINET-061

    Requirement: Arc direction is represented by exactly one inscription variant.

    Acceptance: Input constructs while absent and duplicated variants reject exactly.
    """
    pattern = CpnTokenPattern(
        CpnBindingVariableName("x"),
        (CpnColorName("color"),),
    )
    inscription = CpnInputInscription(CpnInputMode.CONSUME, (pattern,))
    args = (
        CpnArcName("arc"),
        CpnPlaceName("place"),
        CpnTransitionName("transition"),
    )
    assert SUT(*args, inscription).input_inscription is inscription
    with pytest.raises(ValueError):
        SUT(*args)
    expression = CpnValueExpression(
        CpnValueExpressionKind.LITERAL,
        CpnValue(CpnValueKind.NONE, None),
    )
    output = CpnOutputInscription(
        (CpnTokenTemplate(CpnColorName("color"), expression),)
    )
    with pytest.raises(ValueError):
        SUT(*args, inscription, output_inscription=output)
