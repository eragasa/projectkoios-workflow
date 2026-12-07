r"""Software verification of ``CpnSelectionResultContentIdentity``.

Evidence profile: routine

Bounded artifact scope: the public ``CpnSelectionResultContentIdentity`` contract.

Facet and represented meaning

Content identity of one closed selection result.

Intrinsic and cross-object scope

The lowercase SHA-256 spelling boundary is covered.

VVUQ and scientific exclusions

This is software verification, not scientific validation or UQ.
"""

import pytest

from projectkoios.petrinet.cpn.selection.result.identity import (
    CpnSelectionResultContentIdentity,
)

pytestmark = pytest.mark.software_verification
SUT = CpnSelectionResultContentIdentity


def test_constructor__digest_boundary__accepts_exact_digest_only() -> None:
    """Evidence ID: SV-PETRINET-111

    Requirement: Selection-result identities use lowercase SHA-256 spellings.

    Acceptance: One valid digest is retained and malformed text is rejected.
    """
    assert SUT("0" * 64).value == "0" * 64
    with pytest.raises(ValueError):
        SUT("result")
