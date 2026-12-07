r"""Software verification of ``CpnEnablementResult``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnEnablementResult`` contract.

Facet and represented meaning

Identity-bound complete success or failure for one definition and marking.

Intrinsic and cross-object scope

Nominal correlation and exact closed-variant invariants are covered.

VVUQ and scientific exclusions

This is software verification, not scientific validation or UQ.
"""

import pytest

from projectkoios.petrinet.cpn.definitions import (
    CpnSelectionPolicy,
)
from projectkoios.petrinet.cpn.enablement.failure import (
    CpnEnablementFailure,
    CpnEnablementFailureCode,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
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
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier

pytestmark = pytest.mark.software_verification
SUT = CpnEnablementResult


def arguments() -> tuple[
    CpnEnablementResultContentIdentity,
    CpnDefinitionIdentifier,
    CpnSelectionPolicy,
    CpnMarkingIdentifier,
    CpnExpressionEvaluatorVersion,
    CpnOrderingPolicyVersion,
    CpnTransitionEnablerVersion,
]:
    """Evidence ID: Owns no identifier; supports result examples.

    Requirement: Result tests need one fixed tuple of exact nominal identities.

    Acceptance: The helper returns all correlation fields in constructor order.
    """
    return (
        CpnEnablementResultContentIdentity("0" * 64),
        CpnDefinitionIdentifier("definition"),
        CpnSelectionPolicy.DETERMINISTIC_ONLY,
        CpnMarkingIdentifier("marking"),
        CpnExpressionEvaluatorVersion("expression"),
        CpnOrderingPolicyVersion("ordering"),
        CpnTransitionEnablerVersion("enabler"),
    )


def test_constructor__outcome__requires_exactly_one_variant() -> None:
    """Evidence ID: SV-PETRINET-096

    Requirement: A result is exactly successful or failed.

    Acceptance: Empty success is valid; absent or simultaneous variants are rejected.
    """
    success = SUT(*arguments(), enabled_bindings=())
    assert success.is_success
    assert success.enabled_bindings == ()
    with pytest.raises(ValueError):
        SUT(*arguments())
    failure = CpnEnablementFailure(
        arguments()[0],
        CpnEnablementFailureCode.INVALID_MARKING,
        "validation",
        "valid",
        "invalid",
        "not evaluated",
    )
    failed = SUT(*arguments(), failure=failure)
    assert not failed.is_success
    with pytest.raises(ValueError):
        SUT(*arguments(), enabled_bindings=(), failure=failure)


def test_constructor__nominality__rejects_equal_looking_identity() -> None:
    """Evidence ID: SV-PETRINET-097

    Requirement: Correlation fields preserve their exact nominal classes.

    Acceptance: A lexical string in the result-identity position raises ``TypeError``.
    """
    values = arguments()
    with pytest.raises(TypeError):
        SUT("result", *values[1:], enabled_bindings=())  # type: ignore[arg-type]
