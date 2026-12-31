"""Software verification of PayloadMetadata metadata admission.

Synthetic lengths test neither artifact availability nor scientific content.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure.durable import payloads


class TestPayloadMetadata:
    """Exercise exact byte counts and the prohibition on owner bodies."""

    def _metadata(self) -> dict[str, typed_values.SerializableValue]:
        """Build fresh metadata for a single byte of payload.

        Returns
        -------
        dict
            Synthetic commitment; reconstruction cannot verify its body.
        """
        return {
            "role": "sample",
            "owner_identity": "lab",
            "payload_type_identity": "count",
            "schema_identity": "v1",
            "codec_identity": "raw",
            "representation_identity": "ascii",
            "media_type": "text/plain",
            "byte_length": 1,
            "payload_sha256": "a" * 64,
        }

    def test__from_mapping__body__rejects_inline_payload(self) -> None:
        """Reject even a single body field rather than silently discarding it.

        Add only the SDK payload key to valid compact metadata. ValueError
        enforces field closure, not whether the owner stores the bytes.
        """
        with pytest.raises(expected_exception=ValueError):
            payloads.PayloadMetadata.from_mapping(
                values={**self._metadata(), "payload": "7"}
            )

    @pytest.mark.parametrize(
        argnames="length",
        argvalues=[
            pytest.param(True, id="boolean-unit"),
            pytest.param(1.0, id="floating-unit"),
            pytest.param("1", id="decimal-text"),
        ],
    )
    def test__from_mapping__byte_length__requires_integer(
        self, *, length: bool | float | str
    ) -> None:
        """Require TypeError rather than converting a one-byte lookalike.

        Parameters
        ----------
        length
            Noninteger representation of the otherwise admissible unit size.
        """
        with pytest.raises(expected_exception=TypeError):
            payloads.PayloadMetadata.from_mapping(
                values={**self._metadata(), "byte_length": length}
            )

    @pytest.mark.parametrize(
        argnames="length",
        argvalues=[
            pytest.param(0, id="empty-body"),
            pytest.param(4_194_305, id="above-four-mib"),
        ],
    )
    def test__from_mapping__byte_length__rejects_outside_sdk_bounds(
        self, *, length: int
    ) -> None:
        """Require ValueError outside the SDK's inclusive 1..4 MiB range.

        Parameters
        ----------
        length
            Adjacent invalid byte count, tested without allocating a body.
        """
        with pytest.raises(expected_exception=ValueError):
            payloads.PayloadMetadata.from_mapping(
                values={**self._metadata(), "byte_length": length}
            )
