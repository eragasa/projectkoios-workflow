"""Software verification of FiringResultSummary and its outcome domains.

Fixed SDK vectors exercise no owner, payload authority or scientific model.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure.durable import firing


class TestFiringResultSummary:
    """Check the compact result against independently fixed SDK digests."""

    def _failure(self) -> dict[str, typed_values.SerializableValue]:
        """Provide fresh nominal failure state for each owner-result test.

        Returns
        -------
        dict
            Compact SDK failure for one synthetic request, not a live result.
        """
        # Independently hashed compact JSON for workflow-sdk-firing-result-
        # failed:1 with [failed, request, occ, attempt, run, [invalid], [],
        # 0.2.0a1]. The rejection vector below changes only domain and label.
        return {
            "outcome": "failed",
            "request_identity": (
                "ec2e6d35804ca565babf68f84f304583"
                "907867bfc327e4e8481f297df0d1a7ec"
            ),
            "occurrence_identity": "occ",
            "attempt_identity": "attempt",
            "firer_identity": "run",
            "result_identity": (
                "009f5f7f8f799515e769e952968bd767"
                "7b1030e63bab463ed4043a161d75aa7e"
            ),
            "outputs": (),
            "evidence": (),
            "codes": ("invalid",),
        }

    def test__from_mapping__failure__preserves_sdk_commitment(self) -> None:
        """Require the exact SDK failure variant and all represented fields.

        Comparing the public mapping with the literal vector checks an
        explicit empty evidence tuple, not the cause of the failure.
        """
        result: firing.FiringResultSummary = (
            firing.FiringResultSummary.from_mapping(values=self._failure())
        )
        assert result.outcome is firing.FiringOutcome.FAILED
        assert result.to_dict() == self._failure()

    def test__from_mapping__rejection__requires_own_digest(self) -> None:
        """A rejection with identical codes must not reuse a failure digest.

        The independent rejection vector must load, whereas swapping only
        the wire label must raise ValueError before correlation with a run.
        """
        values: dict[str, typed_values.SerializableValue] = self._failure()
        values["outcome"] = "rejected"
        with pytest.raises(
            expected_exception=ValueError, match="result digest"
        ):
            firing.FiringResultSummary.from_mapping(values=values)
        values["result_identity"] = (
            "4e4762dc5e33d0b3fa2525f80b060d473f953b0bcc819536a249389409468fce"
        )
        result: firing.FiringResultSummary = (
            firing.FiringResultSummary.from_mapping(values=values)
        )
        assert result.outcome is firing.FiringOutcome.REJECTED
        assert result.to_dict() == values

    def test__from_mapping__success__requires_absent_codes(self) -> None:
        """Require the SDK success domain and an empty diagnostic group.

        An independently hashed zero-output success vector must reconstruct;
        adding a failure token must raise ValueError before digest comparison.
        This checks the outcome shape, not output admission.
        """
        values: dict[str, typed_values.SerializableValue] = self._failure()
        values["outcome"] = "succeeded"
        # The SDK success preimage ends in empty outputs, empty evidence
        # and version 0.2.0a1. It contains no reason-code slot.
        values["result_identity"] = (
            "3c21b1e8c072e35938eef7eaf25a464dba667ef087860640363fe3598232fe67"
        )
        with pytest.raises(expected_exception=ValueError, match="codes"):
            firing.FiringResultSummary.from_mapping(values=values)
        values["codes"] = ()
        result: firing.FiringResultSummary = (
            firing.FiringResultSummary.from_mapping(values=values)
        )
        assert result.outcome is firing.FiringOutcome.SUCCEEDED
        assert result.to_dict() == values

    def _large_success(
        self, *, last_size: int, digest: str
    ) -> dict[str, typed_values.SerializableValue]:
        """Build fresh metadata for the combined SDK result byte limit.

        Parameters
        ----------
        last_size
            Fourth output's byte count, with three fixed 4 MiB outputs.
        digest
            Independent SDK success vector for these lengths and roles.

        Returns
        -------
        dict
            Compact result with one byte of evidence; no body is allocated.
        """
        metadata: dict[str, typed_values.SerializableValue] = {
            "owner_identity": "lab",
            "payload_type_identity": "count",
            "schema_identity": "v1",
            "codec_identity": "raw",
            "representation_identity": "ascii",
            "media_type": "application/json",
            "payload_sha256": "a" * 64,
        }
        return {
            "outcome": "succeeded",
            "request_identity": "b" * 64,
            "occurrence_identity": "occ",
            "attempt_identity": "attempt",
            "firer_identity": "run",
            "result_identity": digest,
            "outputs": tuple(
                {**metadata, "role": role, "byte_length": size}
                for role, size in (
                    ("out0", 4_194_304),
                    ("out1", 4_194_304),
                    ("out2", 4_194_304),
                    ("out3", last_size),
                )
            ),
            "evidence": ({**metadata, "role": "proof", "byte_length": 1},),
            "codes": (),
        }

    def test__from_mapping__combined_bytes__admits_exact_sdk_limit(
        self,
    ) -> None:
        """Accept a total of 16 MiB split across outputs and evidence.

        The compact SDK success preimage was hashed outside Workflow. Exact
        reconstruction proves the boundary is inclusive, not body integrity.
        """
        values: dict[str, typed_values.SerializableValue] = self._large_success(
            last_size=4_194_303,
            digest="da5604a078cd4787d66ea0300c0ff9c8184bac70831ba06e2907a29cd805dbfd",
        )
        result: firing.FiringResultSummary = (
            firing.FiringResultSummary.from_mapping(values=values)
        )
        assert result.result_digest.value == values["result_identity"]
        assert result.evidence[0].byte_length == 1

    def test__from_mapping__combined_bytes__rejects_excess_evidence(
        self,
    ) -> None:
        """Reject one additional evidence byte even with a valid digest.

        Each group fits alone, but no SDK firing descriptor can grant more
        than 16 MiB across both. The digest covers the larger literal vector.
        """
        values: dict[str, typed_values.SerializableValue] = self._large_success(
            last_size=4_194_304,
            digest="d179ea21bd55c970b82577fe328ccb9f8dacc47a6d0b8255b20e9de63deea216",
        )
        with pytest.raises(expected_exception=ValueError, match="result bytes"):
            firing.FiringResultSummary.from_mapping(values=values)

    @pytest.mark.parametrize(
        argnames="label",
        argvalues=[
            pytest.param("FAILED", id="case-variant"),
            pytest.param("pending", id="non-result"),
        ],
    )
    def test__from_mapping__unknown_outcome__rejects_label(
        self, *, label: str
    ) -> None:
        """Require a closed wire label, independently of digest validation.

        Parameters
        ----------
        label
            Nonmember substituted into an otherwise complete failure.
        """
        with pytest.raises(
            expected_exception=ValueError, match="FiringOutcome"
        ):
            firing.FiringResultSummary.from_mapping(
                values={**self._failure(), "outcome": label}
            )
