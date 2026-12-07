r"""Software verification of canonical CPN identifier separation.

Evidence profile: routine

Bounded artifact scope: pairwise separation among owner-scoped identifiers and names.

Facet and represented meaning

The artifact represents nominal type separation across distinct identifier subjects.

Intrinsic and cross-object scope

Pairwise inequality is covered; each lexical boundary remains class-owned.

VVUQ and scientific exclusions

These synthetic checks establish identifier behavior only, not wire encoding,
scientific validity, UQ, authority, execution, or human acceptance.
"""

import pytest

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)

pytestmark = pytest.mark.software_verification


def test_artifact__identifier_types__remain_nominally_distinct() -> None:
    """Evidence ID: SV-PETRINET-025

    Requirement: Equal-looking identifiers for different subjects are not
    interchangeable.

    Acceptance: Five equal lexical values produce pairwise-unequal records.
    """
    identifiers = (
        CpnDefinitionIdentifier("shared"),
        CpnMarkingIdentifier("shared"),
        CpnPlaceIdentifier("shared"),
        CpnTransitionIdentifier("shared"),
        CpnBindingVariableName("shared"),
    )
    assert all(
        left == right if left_index == right_index else left != right
        for left_index, left in enumerate(identifiers)
        for right_index, right in enumerate(identifiers)
    )
