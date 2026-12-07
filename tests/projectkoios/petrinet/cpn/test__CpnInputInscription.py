r"""Software verification of ``CpnInputInscription``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnInputInscription`` generic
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

from projectkoios.petrinet.cpn.expressions import (
    CpnInhibitorPattern,
    CpnInputInscription,
    CpnInputMode,
    CpnTokenPattern,
)
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier

pytestmark = pytest.mark.software_verification
SUT = CpnInputInscription


def test_constructor__mode_and_patterns__preserves_multiplicity_and_types() -> (
    None
):
    """Evidence ID: SV-PETRINET-053

    Requirement: Consume/read use binding patterns and inhibit uses absence patterns.

    Acceptance: Repetition is retained while empty and mismatched modes reject.
    """
    color = CpnColorIdentifier("color")
    token = CpnTokenPattern(CpnBindingVariableName("x"), (color,))
    inhibitor = CpnInhibitorPattern((color,))
    assert SUT(CpnInputMode.READ, (token, token)).patterns == (token, token)
    assert SUT(CpnInputMode.INHIBIT, (inhibitor,)).patterns == (inhibitor,)
    with pytest.raises(TypeError):
        SUT(CpnInputMode.INHIBIT, (token,))
    with pytest.raises(ValueError):
        SUT(CpnInputMode.CONSUME, ())
