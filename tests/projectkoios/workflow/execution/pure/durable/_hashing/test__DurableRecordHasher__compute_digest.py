"""Verify DurableRecordHasher preimages as software, not execution or science.

The examples bind synthetic typed state, not a complete run or event schema.
"""

from __future__ import annotations

import hashlib

import pytest
from projectkoios.workflow.execution.pure.durable import _hashing


class TestDurableRecordHasher:
    """Check callers' purpose and state against literal canonical preimages."""

    @pytest.mark.parametrize(
        argnames=("domain", "ordinal", "wire_value"),
        argvalues=[
            pytest.param("event", 1, b"1", id="event-counter"),
            pytest.param("header", 1, b"1", id="distinct-purpose"),
            pytest.param("event", 2, b"2", id="distinct-position"),
        ],
    )
    def test__compute_digest__typed_state__binds_purpose_and_position(
        self, *, domain: str, ordinal: int, wire_value: bytes
    ) -> None:
        """Require SHA-256 of the exact typed JSON, not a storage envelope.

        Parameters
        ----------
        domain
            Synthetic purpose suffix, varied without changing the mapping.
        ordinal
            Integer in the deliberately reverse-ordered input.
        wire_value
            Independent decimal spelling for the fixed byte example.
        """
        # Typed JSON sorts object keys and retains the final newline. No
        # production serializer or domain constant supplies the oracle.
        preimage: bytes = (
            b'{\n  "domain": "projectkoios.workflow.durable-pure.'
            + domain.encode(encoding="ascii")
            + b'",\n  "state": {\n    "ordinal": '
            + wire_value
            + b',\n    "prior": null\n  }\n}\n'
        )
        actual: str = _hashing.DurableRecordHasher().compute_digest(
            domain=domain, fields={"prior": None, "ordinal": ordinal}
        )
        assert actual == hashlib.sha256(data=preimage).hexdigest()
