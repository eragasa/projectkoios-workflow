"""Shared semantic-category verification for CPN identifiers and versions."""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.enablement.result.identity import (
    CpnEnablementResultContentIdentity,
)
from projectkoios.petrinet.cpn.expression.evaluator.version import (
    CpnExpressionEvaluatorVersion,
)
from projectkoios.petrinet.cpn.ordering.policy.version import (
    CpnOrderingPolicyVersion,
)
from projectkoios.petrinet.cpn.transition.enabler.version import (
    CpnTransitionEnablerVersion,
)
from projectkoios.petrinet.cpn.firing.result.identity import (
    CpnFiringResultContentIdentity,
)
from projectkoios.petrinet.cpn.transition.firer.version import (
    CpnTransitionFirerVersion,
)
from projectkoios.petrinet.cpn.content.identity import CpnContentIdentity
from projectkoios.petrinet.cpn.identifier.owner_scoped import (
    CpnOwnerScopedIdentifier,
)
from projectkoios.petrinet.cpn.name.owner_scoped import CpnOwnerScopedName
from projectkoios.petrinet.cpn.semantics.version import CpnSemanticsVersion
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
from projectkoios.petrinet.cpn.binding.selector.version import (
    CpnBindingSelectorVersion,
)
from projectkoios.petrinet.cpn.selection.directive.identity import (
    CpnSelectionDirectiveContentIdentity,
)
from projectkoios.petrinet.cpn.selection.result.identity import (
    CpnSelectionResultContentIdentity,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier

pytestmark = pytest.mark.software_verification


def test__identity_categories__are_abstract_semantic_boundaries() -> None:
    for category in (
        CpnOwnerScopedIdentifier,
        CpnOwnerScopedName,
        CpnContentIdentity,
        CpnSemanticsVersion,
    ):
        with pytest.raises(TypeError):
            category()  # type: ignore[abstract,call-arg]


def test__owner_scoped_identifiers__share_only_the_identifier_boundary() -> None:
    values = (
        CpnMarkingIdentifier("marking"),
        CpnTokenIdentifier("token"),
    )
    assert all(isinstance(value, CpnOwnerScopedIdentifier) for value in values)
    assert tuple(value.semantic_key() for value in values) == (
        ("marking", "marking"),
        ("token", "token"),
    )
    assert all(
        type(value).__post_init__ is CpnOwnerScopedIdentifier.__post_init__
        for value in values
    )


def test__owner_scoped_names__share_only_the_lexical_name_boundary() -> None:
    values = (
        CpnDefinitionName("definition"),
        CpnArcName("arc"),
        CpnColorName("color"),
        CpnPlaceName("place"),
        CpnTransitionName("transition"),
    )
    assert all(isinstance(value, CpnOwnerScopedName) for value in values)
    assert tuple(value.semantic_key() for value in values) == (
        ("definition", "definition"),
        ("arc", "arc"),
        ("color", "color"),
        ("place", "place"),
        ("transition", "transition"),
    )
    assert all(
        type(value).__post_init__ is CpnOwnerScopedName.__post_init__
        for value in values
    )
    assert not isinstance(CpnBindingVariableName("variable"), CpnOwnerScopedName)


def test__content_identities__share_the_digest_identity_boundary() -> None:
    digest = "0" * 64
    values = (
        CpnEnablementResultContentIdentity(digest),
        CpnSelectionDirectiveContentIdentity(digest),
        CpnSelectionResultContentIdentity(digest),
        CpnFiringResultContentIdentity(digest),
    )
    assert all(isinstance(value, CpnContentIdentity) for value in values)
    assert tuple(value.semantic_key() for value in values) == (
        ("enablement_result", digest),
        ("selection_directive", digest),
        ("selection_result", digest),
        ("firing_result", digest),
    )
    assert all(
        type(value).__post_init__ is CpnContentIdentity.__post_init__
        for value in values
    )


def test__semantics_versions__share_the_version_boundary() -> None:
    values = (
        CpnExpressionEvaluatorVersion("expression-v1"),
        CpnOrderingPolicyVersion("ordering-v1"),
        CpnTransitionEnablerVersion("enablement-v1"),
        CpnBindingSelectorVersion("selection-v1"),
        CpnTransitionFirerVersion("firing-v1"),
    )
    assert all(isinstance(value, CpnSemanticsVersion) for value in values)
    assert tuple(value.semantic_key() for value in values) == (
        ("expression_evaluator", "expression-v1"),
        ("ordering_policy", "ordering-v1"),
        ("transition_enabler", "enablement-v1"),
        ("binding_selector", "selection-v1"),
        ("transition_firer", "firing-v1"),
    )
    assert all(
        type(value).__post_init__ is CpnSemanticsVersion.__post_init__
        for value in values
    )
