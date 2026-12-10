r"""Software verification of canonical CPN name and identifier separation.

Evidence profile: routine

Bounded artifact scope: pairwise separation among owner-scoped identifiers and names.

Facet and represented meaning

The artifact represents nominal type separation across distinct name and identifier subjects.

Intrinsic and cross-object scope

Pairwise inequality is covered; each lexical boundary remains class-owned.

VVUQ and scientific exclusions

These synthetic checks establish name and identifier behavior only, not wire encoding,
scientific validity, UQ, authority, execution, or human acceptance.
"""

import pytest

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import (
    CpnTransitionName,
)

pytestmark = pytest.mark.software_verification


def test_artifact__name_and_identifier_types__remain_nominally_distinct() -> None:
    """Evidence ID: SV-PETRINET-025

    Requirement: Equal-looking names and identifiers for different subjects are not
    interchangeable.

    Acceptance: Five equal lexical values produce pairwise-unequal records.
    """
    values = (
        CpnDefinitionName("shared"),
        CpnMarkingIdentifier("shared"),
        CpnPlaceName("shared"),
        CpnTransitionName("shared"),
        CpnBindingVariableName("shared"),
    )
    assert all(
        left == right if left_index == right_index else left != right
        for left_index, left in enumerate(values)
        for right_index, right in enumerate(values)
    )
