r"""Software verification of ``CpnBindingSelectorVersion``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnBindingSelectorVersion`` contract.

Facet and represented meaning

Nominal identity of exact selector semantics.

Intrinsic and cross-object scope

The exact immutable lexical boundary is covered.

VVUQ and scientific exclusions

This is software verification, not scientific validation or UQ.
"""

import pytest

from projectkoios.petrinet.cpn.binding.selector.version import (
    CpnBindingSelectorVersion,
)

pytestmark = pytest.mark.software_verification
SUT = CpnBindingSelectorVersion


def test_constructor__nominality__rejects_empty_and_wrong_types() -> None:
    """Evidence ID: SV-PETRINET-109

    Requirement: Selector identities are exact nonempty strings.

    Acceptance: Empty and non-string values raise documented exceptions.
    """
    with pytest.raises(ValueError):
        SUT("")
    with pytest.raises(TypeError):
        SUT(1)  # type: ignore[arg-type]
