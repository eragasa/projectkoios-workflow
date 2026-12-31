"""Validate output and evidence references against ordered SDK metadata."""

from __future__ import annotations

import dataclasses
from typing import Self

from projectkoios.petrinet.cpn.binding import state as binding
from projectkoios.serialization import records
from projectkoios.workflow.execution.pure.durable import (
    _field_reader,
    firing,
    payloads,
)
from projectkoios.workflow.sdk import firing_metadata
from projectkoios.workflow.sdk.task import payloads as task_payloads

__all__ = ("AdmittedTaskOutputs",)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class AdmittedTaskOutputs(records.BaseTypedRecord):
    """Retain ordered immutable references and the exact CPN projection.

    Parameters
    ----------
    output_references
        Owner-retained output references in result order.
    evidence_references
        Owner-retained evidence references in evidence order.
    external_output_binding
        Canonical state of the external CPN output binding.
    """

    output_references: tuple[task_payloads.WorkflowDomainPayloadReference, ...]
    evidence_references: tuple[
        task_payloads.WorkflowDomainPayloadReference, ...
    ]
    external_output_binding: binding.BindingState

    def __post_init__(self) -> None:
        """Enforce nominal types and the correlated record invariants.

        Raises
        ------
        TypeError
            A field has the wrong nominal or primitive type.
        ValueError
            The supplied evidence violates the durable contract.
        """
        super().__post_init__()
        if any(
            type(item) is not task_payloads.WorkflowDomainPayloadReference
            for item in self.output_references
        ):
            raise TypeError("output_references requires exact records")
        if any(
            type(item) is not task_payloads.WorkflowDomainPayloadReference
            for item in self.evidence_references
        ):
            raise TypeError("evidence_references requires exact records")
        if type(self.external_output_binding) is not binding.BindingState:
            raise TypeError("external_output_binding must be exact")
        if any(
            type(item) is not binding.BindingVariableState
            for item in self.external_output_binding.variables
        ):
            raise TypeError(
                "external output requires exact binding assignments"
            )
        references: tuple[task_payloads.WorkflowDomainPayloadReference, ...]
        for references in (self.output_references, self.evidence_references):
            if len(references) > firing_metadata.MAX_PAYLOAD_COUNT or len(
                {r.identity for r in references}
            ) != len(references):
                raise ValueError("reference count or duplicate identity")
        self.external_output_binding.to_binding()

    def checked_copy(self) -> AdmittedTaskOutputs:
        """Rebuild a returned projection, including references and assignments.

        Returns
        -------
        AdmittedTaskOutputs
            Detached projection suitable for result and receipt comparisons.

        Raises
        ------
        ValueError
            A field is missing or the reconstructed projection differs.
        """
        try:
            checked: AdmittedTaskOutputs = AdmittedTaskOutputs.from_json(
                wire=self.to_json()
            )
            if checked != self:
                raise ValueError("projection changed during reconstruction")
            return checked
        except Exception as error:
            raise ValueError("invalid output admission evidence") from error

    def validate_payload_metadata(
        self, *, result: firing.FiringResultSummary
    ) -> None:
        """Compare ordered schema, media type, byte count and payload digest.

        Parameters
        ----------
        result
            Compact successful result whose bodies the owner retained.

        Raises
        ------
        ValueError
            The outcome, group size or metadata at a position differs.

        Notes
        -----
        SDK metadata contain no artifact locator. Two references to the
        same bytes with matching metadata pass this check. The event digest
        covers the full references; repeat admission must compare them in
        full, not just rerun this metadata check.
        """
        if result.outcome is not firing.FiringOutcome.SUCCEEDED:
            raise ValueError("admission requires SDK success")
        metadata: tuple[payloads.PayloadMetadata, ...]
        references: tuple[task_payloads.WorkflowDomainPayloadReference, ...]
        item: payloads.PayloadMetadata
        reference: task_payloads.WorkflowDomainPayloadReference
        for metadata, references in (
            (result.outputs, self.output_references),
            (result.evidence, self.evidence_references),
        ):
            for item, reference in zip(metadata, references, strict=True):
                if (
                    item.schema_id != reference.schema_identity
                    or item.media_type != reference.media_type
                    or item.payload_sha256 != reference.sha256
                    or item.byte_length != reference.byte_size
                ):
                    raise ValueError(
                        "admitted reference differs from payload metadata"
                    )

    def _mapping(self) -> _field_reader.RecordMapping:
        """Return closed typed state for Mothership serialization."""
        return {
            "output_references": self.output_references,
            "evidence_references": self.evidence_references,
            "external_output_binding": self.external_output_binding,
        }

    @classmethod
    def from_mapping(cls, values: _field_reader.RecordMapping) -> Self:
        """Reconstruct the closed AdmittedTaskOutputs state.

        Parameters
        ----------
        values
            Exact typed state; absence is explicit, never defaulted.

        Returns
        -------
        Self
            Validated immutable record.

        Raises
        ------
        TypeError
            A field has the wrong representation.
        ValueError
            Field inventory or domain evidence is inconsistent.
        """
        fields: _field_reader.RecordFieldReader = (
            _field_reader.RecordFieldReader(
                values=values,
                expected={
                    "output_references",
                    "evidence_references",
                    "external_output_binding",
                },
            )
        )
        return cls(
            output_references=tuple(
                fields.read_record(
                    value=item,
                    owner=task_payloads.WorkflowDomainPayloadReference,
                )
                for item in fields.read_tuple(
                    name="output_references",
                    maximum=firing_metadata.MAX_PAYLOAD_COUNT,
                )
            ),
            evidence_references=tuple(
                fields.read_record(
                    value=item,
                    owner=task_payloads.WorkflowDomainPayloadReference,
                )
                for item in fields.read_tuple(
                    name="evidence_references",
                    maximum=firing_metadata.MAX_PAYLOAD_COUNT,
                )
            ),
            external_output_binding=fields.read_record(
                value=values["external_output_binding"],
                owner=binding.BindingState,
            ),
        )
