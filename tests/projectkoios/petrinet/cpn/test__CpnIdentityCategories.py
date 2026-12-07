"""Nominal-category verification for canonical CPN identifiers and versions."""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.definitions import CpnArcIdentifier
from projectkoios.petrinet.cpn.enablement import (
    CpnEnablementResultContentIdentity,
    CpnExpressionEvaluatorVersion,
    CpnOrderingPolicyVersion,
    CpnTransitionEnablerVersion,
)
from projectkoios.petrinet.cpn.firing import (
    CpnFiringResultContentIdentity,
    CpnTransitionFirerVersion,
)
from projectkoios.petrinet.cpn.identity import (
    CpnContentIdentity,
    CpnOwnerScopedIdentifier,
    CpnSemanticsVersion,
)
from projectkoios.petrinet.cpn.markings import (
    CpnBindingVariableName,
    CpnDefinitionIdentifier,
    CpnMarkingIdentifier,
    CpnPlaceIdentifier,
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.selection import (
    CpnBindingSelectorVersion,
    CpnSelectionDirectiveContentIdentity,
    CpnSelectionResultContentIdentity,
)
from projectkoios.petrinet.cpn.values import (
    CpnColorIdentifier,
    CpnTokenIdentifier,
)

pytestmark = pytest.mark.software_verification


def test__identity_categories__are_abstract_nominal_boundaries() -> None:
    for category in (
        CpnOwnerScopedIdentifier,
        CpnContentIdentity,
        CpnSemanticsVersion,
    ):
        with pytest.raises(TypeError):
            category()  # type: ignore[abstract]


def test__owner_scoped_identifiers__share_only_the_identifier_boundary() -> (
    None
):
    values = (
        CpnDefinitionIdentifier("definition"),
        CpnMarkingIdentifier("marking"),
        CpnArcIdentifier("arc"),
        CpnColorIdentifier("color"),
        CpnPlaceIdentifier("place"),
        CpnTransitionIdentifier("transition"),
        CpnTokenIdentifier("token"),
    )
    assert all(isinstance(value, CpnOwnerScopedIdentifier) for value in values)
    assert not isinstance(
        CpnBindingVariableName("variable"), CpnOwnerScopedIdentifier
    )


def test__content_identities__share_the_digest_identity_boundary() -> None:
    digest = "0" * 64
    values = (
        CpnEnablementResultContentIdentity(digest),
        CpnSelectionDirectiveContentIdentity(digest),
        CpnSelectionResultContentIdentity(digest),
        CpnFiringResultContentIdentity(digest),
    )
    assert all(isinstance(value, CpnContentIdentity) for value in values)


def test__semantics_versions__share_the_version_boundary() -> None:
    values = (
        CpnExpressionEvaluatorVersion("expression-v1"),
        CpnOrderingPolicyVersion("ordering-v1"),
        CpnTransitionEnablerVersion("enablement-v1"),
        CpnBindingSelectorVersion("selection-v1"),
        CpnTransitionFirerVersion("firing-v1"),
    )
    assert all(isinstance(value, CpnSemanticsVersion) for value in values)
