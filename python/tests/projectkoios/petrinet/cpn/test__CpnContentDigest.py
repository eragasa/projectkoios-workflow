"""Software verification of the canonical CPN content-digest boundary.

Evidence profile: routine

Bounded artifact scope: typed-record adaptation before SHA-256 derivation.

Facet and represented meaning

CPN domain mappings use the standard Project Koios record methods.

Intrinsic and cross-object scope

The four standard mapping and JSON methods round-trip exact typed state.

VVUQ and scientific exclusions

This is software verification, not scientific validation or UQ.
"""

import pytest
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.content.digest import _CpnContentStateRecord

pytestmark = pytest.mark.software_verification


def test_typed_record__standard_methods__round_trip_exact_state() -> None:
    """Evidence ID: SV-PETRINET-161

    Requirement: CPN digest adaptation uses the standard typed-record API.

    Acceptance: ``from_dict``, ``to_dict``, ``to_json``, and ``from_json``
    preserve one exact typed domain mapping.
    """
    state: dict[str, SerializableValue] = {
        "domain": "projectkoios.petrinet.cpn.test-content-v1",
        "count": 3,
        "items": ("alpha", "beta"),
    }

    record = _CpnContentStateRecord.from_dict(state)
    encoded = record.to_json()
    restored = _CpnContentStateRecord.from_json(encoded)

    assert record.to_dict() == state
    assert restored.to_dict() == state
    assert restored.to_json() == encoded
