r"""Software verification of ``CpnPlaceDefinition``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnPlaceDefinition`` generic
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

from projectkoios.petrinet.cpn.definitions import (
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier

pytestmark = pytest.mark.software_verification
SUT = CpnPlaceDefinition


def test_constructor__allowed_colors__canonicalizes_unique_nonempty_set() -> (
    None
):
    """Evidence ID: SV-PETRINET-082

    Requirement: A place admits a canonical nonempty unique color set.

    Acceptance: Reversed colors sort; empty and duplicate tuples reject exactly.
    """
    a = CpnColorIdentifier("a")
    b = CpnColorIdentifier("b")
    place = SUT(CpnPlaceIdentifier("place"), (b, a))
    assert place.allowed_color_identifiers == (a, b)
    with pytest.raises(ValueError):
        SUT(place.identifier, ())
    with pytest.raises(ValueError):
        SUT(place.identifier, (a, a))
