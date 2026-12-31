"""Verify ordered compact output and evidence metadata without an owner.

Matching metadata does not prove artifact location or availability.
"""

from __future__ import annotations

import dataclasses
from typing import Literal

import pytest
from projectkoios.petrinet.cpn.binding import state
from projectkoios.petrinet.cpn.transition import name
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure.durable import firing, references
from projectkoios.workflow.sdk import identities
from projectkoios.workflow.sdk.task import payloads


class TestAdmittedTaskOutputs:
    """Check every reference against its own group and position."""

    def _success(self) -> firing.FiringResultSummary:
        """Build a compact success with an independently fixed SDK digest.

        Returns
        -------
        FiringResultSummary
            Two outputs and two evidence items in SDK order. The literal
            success preimage was hashed separately using compact JSON.
        """
        common: dict[str, typed_values.SerializableValue] = {
            "owner_identity": "lab",
            "payload_type_identity": "count",
            "schema_identity": "v1",
            "codec_identity": "raw",
            "representation_identity": "ascii",
            "media_type": "application/json",
        }
        return firing.FiringResultSummary.from_mapping(
            values={
                "outcome": "succeeded",
                "request_identity": "b" * 64,
                "occurrence_identity": "occ",
                "attempt_identity": "attempt",
                "firer_identity": "run",
                "result_identity": (
                    "60dfe0b2cb46318d83a91d3b9b0a83f8f7bb38b59af9d0c0469719c2cf17e885"
                ),
                "outputs": tuple(
                    {
                        **common,
                        "role": role,
                        "byte_length": size,
                        "payload_sha256": digest,
                    }
                    for role, size, digest in (
                        ("left", 1, "1" * 64),
                        ("right", 2, "2" * 64),
                    )
                ),
                "evidence": tuple(
                    {
                        **common,
                        "role": role,
                        "byte_length": size,
                        "payload_sha256": digest,
                    }
                    for role, size, digest in (
                        ("proof", 3, "3" * 64),
                        ("log", 4, "4" * 64),
                    )
                ),
                "codes": (),
            }
        )

    def _admission(self) -> references.AdmittedTaskOutputs:
        """Supply complete SDK references independently of the result record.

        Returns
        -------
        AdmittedTaskOutputs
            Ordered groups of distinct content references, with no bodies.
        """
        items: tuple[payloads.WorkflowDomainPayloadReference, ...] = tuple(
            payloads.WorkflowDomainPayloadReference(
                payload_identity=label,
                artifact_identity=f"artifact:{label}",
                schema_identity=identities.WorkflowPayloadSchemaIdentity(
                    value="v1"
                ),
                media_type="application/json",
                sha256=digit * 64,
                byte_size=size,
            )
            for label, size, digit in (
                ("first", 1, "1"),
                ("second", 2, "2"),
                ("report", 3, "3"),
                ("audit", 4, "4"),
            )
        )
        return references.AdmittedTaskOutputs(
            output_references=items[:2],
            evidence_references=items[2:],
            external_output_binding=state.BindingState(
                transition_name=name.CpnTransitionName(value="fire"),
                variables=(),
            ),
        )

    def test__validate_payload_metadata__ordered_groups__accepts_readback(
        self,
    ) -> None:
        """Accept all four independently specified references after decoding."""
        admitted: references.AdmittedTaskOutputs = (
            references.AdmittedTaskOutputs.from_json(
                wire=self._admission().to_json()
            )
        )
        admitted.validate_payload_metadata(result=self._success())
        assert tuple(
            item.payload_identity for item in admitted.output_references
        ) == ("first", "second")
        assert tuple(
            item.payload_identity for item in admitted.evidence_references
        ) == ("report", "audit")

    @pytest.mark.parametrize(
        argnames="group",
        argvalues=[
            pytest.param("outputs", id="output-references"),
            pytest.param("evidence", id="evidence-references"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("schema", id="different-schema"),
            pytest.param("media", id="different-media-type"),
            pytest.param("digest", id="different-content"),
            pytest.param("size", id="different-byte-count"),
            pytest.param("reverse", id="same-items-wrong-order"),
            pytest.param("omit", id="missing-reference"),
            pytest.param("extra", id="surplus-reference"),
        ],
    )
    def test__validate_payload_metadata__changed_group__rejects_mismatch(
        self,
        *,
        group: Literal["outputs", "evidence"],
        change: Literal[
            "schema", "media", "digest", "size", "reverse", "omit", "extra"
        ],
    ) -> None:
        """Reject valid references that do not match the retained success.

        Parameters
        ----------
        group
            Replace only one group, leaving the other fully correlated.
        change
            Alter the last item, order or cardinality. Reconstruct changed
            references before the assertion so stale identities cannot pass it.
        """
        result: firing.FiringResultSummary = self._success()
        admitted: references.AdmittedTaskOutputs = self._admission()
        first, last = (
            admitted.output_references
            if group == "outputs"
            else admitted.evidence_references
        )
        changed: tuple[payloads.WorkflowDomainPayloadReference, ...]
        match change:
            case "schema":
                changed = (
                    first,
                    dataclasses.replace(
                        last,
                        schema_identity=identities.WorkflowPayloadSchemaIdentity(
                            value="v2"
                        ),
                    ),
                )
            case "media":
                changed = (
                    first,
                    dataclasses.replace(
                        last, media_type="application/test+json"
                    ),
                )
            case "digest":
                changed = (first, dataclasses.replace(last, sha256="f" * 64))
            case "size":
                changed = (first, dataclasses.replace(last, byte_size=7))
            case "reverse":
                changed = (last, first)
            case "omit":
                changed = (first,)
            case "extra":
                changed = (
                    first,
                    last,
                    dataclasses.replace(last, payload_identity="extra"),
                )
        candidate: references.AdmittedTaskOutputs = (
            dataclasses.replace(admitted, output_references=changed)
            if group == "outputs"
            else dataclasses.replace(admitted, evidence_references=changed)
        )
        with pytest.raises(expected_exception=ValueError):
            candidate.validate_payload_metadata(result=result)
