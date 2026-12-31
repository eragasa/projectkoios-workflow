"""Verify the SDK code sequence independently of result hash computation."""

from __future__ import annotations

import pytest

from projectkoios.workflow.sdk import firing_metadata


class TestFiringMetadataValidator:
    """Use fixed reason and failure vectors, not the production bounds."""

    def test__validate_result_codes__sixty_four_codes__accepts_canonical_tuple(
        self,
    ) -> None:
        """The count cap includes a sorted tuple of 64 distinct tokens."""
        codes: tuple[str, ...] = tuple(f"code_{i:02d}" for i in range(64))
        firing_metadata.FiringMetadataValidator().validate_result_codes(
            codes=codes, label="failure_codes"
        )

    @pytest.mark.parametrize(
        argnames="codes",
        argvalues=[
            pytest.param((), id="missing-reason"),
            pytest.param(("z", "a"), id="out-of-order"),
            pytest.param(("a", "a"), id="duplicate"),
            pytest.param(("invalid code",), id="non-token"),
            pytest.param(
                tuple(f"code_{i:02d}" for i in range(65)), id="one-over-count-limit"
            ),
        ],
    )
    def test__validate_result_codes__invalid_reasons__rejects_without_normalizing(
        self, *, codes: tuple[str, ...]
    ) -> None:
        """Require the caller to supply a canonical tuple before hashing.

        Parameters
        ----------
        codes
            A sequence violating exactly one SDK reason constraint.
        """
        validator: firing_metadata.FiringMetadataValidator = (
            firing_metadata.FiringMetadataValidator()
        )
        with pytest.raises(expected_exception=ValueError, match="reason_codes"):
            validator.validate_result_codes(codes=codes, label="reason_codes")
