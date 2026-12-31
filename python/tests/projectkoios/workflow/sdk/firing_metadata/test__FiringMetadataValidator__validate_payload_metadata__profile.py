"""Check metadata syntax and bounds, not availability of the declared body."""

from __future__ import annotations

import pytest

from projectkoios.workflow.sdk import firing_metadata


class TestFiringMetadataValidator:
    """Use literal SDK profile limits independent of implementation constants."""

    @pytest.mark.parametrize(
        argnames="size",
        argvalues=[
            pytest.param(1, id="one-byte"),
            pytest.param(4_194_304, id="four-mib-inclusive"),
        ],
    )
    def test__validate_payload_metadata__valid_endpoints__accepts_without_body(
        self, *, size: int
    ) -> None:
        """Accept a declaration at either end of the inline size range.

        Parameters
        ----------
        size
            Byte count, not the size of the metadata or its encoding.
        """
        firing_metadata.FiringMetadataValidator().validate_payload_metadata(
            role="report",
            media_type="text/plain",
            byte_length=size,
            payload_sha256="a" * 64,
        )

    @pytest.mark.parametrize(
        argnames=("role", "media", "size", "digest", "error"),
        argvalues=[
            pytest.param(
                "bad role", "text/plain", 1, "a" * 64, ValueError, id="non-token-role"
            ),
            pytest.param(
                "report", "Text/Plain", 1, "a" * 64, ValueError, id="mixed-case-media"
            ),
            pytest.param(
                "report", "text/plain", True, "a" * 64, TypeError, id="boolean-length"
            ),
            pytest.param(
                "report", "text/plain", 0, "a" * 64, ValueError, id="empty-payload"
            ),
            pytest.param(
                "report",
                "text/plain",
                4_194_305,
                "a" * 64,
                ValueError,
                id="four-mib-plus-one",
            ),
            pytest.param(
                "report", "text/plain", 1, "A" * 64, ValueError, id="uppercase-digest"
            ),
        ],
    )
    def test__validate_payload_metadata__malformed_declaration__rejects_field(
        self, *, role: str, media: str, size: int, digest: str, error: type[Exception]
    ) -> None:
        """Reject one malformed field without content access.

        Parameters
        ----------
        role, media, size, digest
            One field differs from the accepted one-byte declaration.
        error
            Wrong built-in type versus invalid value.
        """
        validator: firing_metadata.FiringMetadataValidator = (
            firing_metadata.FiringMetadataValidator()
        )
        with pytest.raises(expected_exception=error):
            validator.validate_payload_metadata(
                role=role, media_type=media, byte_length=size, payload_sha256=digest
            )
