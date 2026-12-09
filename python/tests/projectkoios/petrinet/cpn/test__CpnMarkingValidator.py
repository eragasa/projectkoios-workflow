r"""Software verification of ``CpnMarkingValidator``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnMarkingValidator`` generic
colored-Petri-net contract.

Facet and represented meaning

The class represents its documented immutable data or deterministic action boundary.

Intrinsic and cross-object scope

The focused class contract is covered; enablement and firing remain excluded.

VVUQ and scientific exclusions

These synthetic checks establish software behavior only, not numerical verification,
scientific validation, UQ, authority, execution, or human acceptance.
"""

from dataclasses import replace

import pytest
from _validation_fixtures import valid_definition

from projectkoios.petrinet.cpn.definitions import (
    CpnColorDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.markings import (
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.validation import (
    CpnMarkingValidator,
    CpnValidationIssueCode,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.values import (
    CpnToken,
    CpnValue,
    CpnValueKind,
)

pytestmark = pytest.mark.software_verification
SUT = CpnMarkingValidator


def test_method__execute__accepts_anonymous_multiplicity() -> None:
    """Evidence ID: SV-PETRINET-069

    Requirement: Equal anonymous tokens represent valid marking-owned multiplicity.

    Acceptance: Two compatible equal tokens return the exact empty issue tuple.
    """
    definition = valid_definition()
    token = CpnToken(
        definition.colors[0].name,
        CpnValue(CpnValueKind.INTEGER, 1),
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("marking"),
        definition.name,
        (CpnPlaceMarking(definition.places[0].name, (token, token)),),
    )
    assert SUT().execute(definition, marking).issues == ()


def test_method__execute__returns_exact_ordered_relationship_findings() -> None:
    """Evidence ID: SV-PETRINET-070

    Requirement: Validation reports identity, place, color, and value-kind defects.

    Acceptance: Exact canonical paths, codes, related names, and messages equal
    the fixed complete oracle.
    """
    definition = valid_definition()
    wrong_kind = CpnToken(
        definition.colors[0].name,
        CpnValue(CpnValueKind.STRING, "wrong"),
    )
    unknown = CpnToken(
        CpnColorName("unknown"),
        CpnValue(CpnValueKind.NONE, None),
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("marking"),
        CpnDefinitionName("other-definition"),
        (
            CpnPlaceMarking(definition.places[0].name, (wrong_kind,)),
            CpnPlaceMarking(CpnPlaceName("extra"), (unknown,)),
        ),
    )
    assert tuple(
        (item.path, item.code, item.related_names, item.message)
        for item in SUT().execute(definition, marking).issues
    ) == (
        (
            ("marking", "definition_name"),
            CpnValidationIssueCode.DEFINITION_NAME_MISMATCH,
            ("definition", "other-definition"),
            "marking and supplied definition identities differ",
        ),
        (
            ("marking", "places"),
            CpnValidationIssueCode.PLACE_SET_MISMATCH,
            ("extra",),
            "marking place set differs from definition place set",
        ),
        (
            ("marking", "places", "extra", "tokens", "0", "color"),
            CpnValidationIssueCode.UNKNOWN_COLOR,
            ("unknown",),
            "token references an unknown color",
        ),
        (
            ("marking", "places", "place", "tokens", "0", "value_kind"),
            CpnValidationIssueCode.VALUE_KIND_NOT_ALLOWED,
            ("number", "string"),
            "token value kind is not admitted by its color",
        ),
    )


def test_method__execute__retains_equal_nominal_spellings() -> None:
    """Evidence ID: SV-PETRINET-088

    Requirement: Distinct nominal place and color identities may share lexical text
    without making validation partial.

    Acceptance: The color-not-allowed finding retains both equal spellings.
    """
    base = valid_definition()
    same_color = CpnColorDefinition(CpnColorName("same"), (CpnValueKind.NONE,))
    admitted = CpnColorDefinition(CpnColorName("admitted"), (CpnValueKind.NONE,))
    same_place = CpnPlaceDefinition(CpnPlaceName("same"), (admitted.name,))
    definition = replace(base, colors=(same_color, admitted), places=(same_place,))
    token = CpnToken(
        same_color.name,
        CpnValue(CpnValueKind.NONE, None),
    )
    marking = CpnMarking(
        CpnMarkingIdentifier("marking"),
        definition.name,
        (CpnPlaceMarking(same_place.name, (token,)),),
    )
    result = SUT().execute(definition, marking)
    assert tuple(
        (item.path, item.code, item.related_names, item.message)
        for item in result.issues
    ) == (
        (
            ("marking", "places", "same", "tokens", "0", "color"),
            CpnValidationIssueCode.COLOR_NOT_ALLOWED,
            ("same", "same"),
            "token color is not admitted by the place",
        ),
    )


def test_method__execute__rejects_wrong_nominal_types() -> None:
    """Evidence ID: SV-PETRINET-089

    Requirement: Marking validation accepts exact public definition and marking types.

    Acceptance: Each equal-looking wrong-type argument raises ``TypeError`` exactly.
    """
    definition = valid_definition()
    marking = CpnMarking(CpnMarkingIdentifier("marking"), definition.name, ())
    with pytest.raises(TypeError):
        SUT().execute("definition", marking)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        SUT().execute(definition, "marking")  # type: ignore[arg-type]
