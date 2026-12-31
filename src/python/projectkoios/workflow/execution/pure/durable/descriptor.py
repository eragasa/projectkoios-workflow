"""Check body-free firing records against compiler-selected SDK contracts."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from typing import final

from projectkoios.workflow.execution.pure.durable import firing, payloads
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads as contracts

__all__ = ("FiringContractValidator",)


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class FiringContractValidator:
    """Apply one immutable descriptor without resolving any payload bodies.

    Parameters
    ----------
    descriptor
        The selected compiler binding's exact descriptor. The compact records
        already check SDK hard bounds, role uniqueness and SDK digests.
    """

    descriptor: sdk.WorkflowFirerDescriptor

    def __post_init__(self) -> None:
        """Require an exact SDK descriptor, not a runtime or registry."""
        if type(self.descriptor) is not sdk.WorkflowFirerDescriptor:
            raise TypeError("expected an exact firer descriptor")

    def validate_request(self, *, request: firing.TaskRequested) -> None:
        """Require the complete ordered input contract for this firer.

        Parameters
        ----------
        request
            Compact projection of the proposed or retained request.

        Raises
        ------
        TypeError, ValueError
            Wrong record, firer, roles, metadata or byte bounds.
        """
        if type(request) is not firing.TaskRequested:
            raise TypeError("expected a compact Task request")
        if request.firer_id != self.descriptor.identity:
            raise ValueError("request names another firer")
        size: int = self._validate_payloads(
            items=request.inputs,
            declared=self.descriptor.input_contracts,
            require_all=True,
        )
        bounds: sdk.WorkflowFiringBounds = self.descriptor.bounds
        if (
            len(request.inputs) > bounds.maximum_input_count
            or size > bounds.maximum_input_bytes
            or size > bounds.maximum_total_bytes
        ):
            raise ValueError("request exceeds descriptor bounds")

    def validate_result(
        self,
        *,
        request: firing.TaskRequested,
        result: firing.FiringResultSummary,
    ) -> None:
        """Verify a nominal response to an already checked request.

        Parameters
        ----------
        request, result
            Pending request and correlated success, rejection or failure.
            Evidence may omit roles, but never change their relative order.

        Raises
        ------
        TypeError, ValueError
            An invalid result, correlation, contract or descriptor limit.
        """
        if (
            type(request) is not firing.TaskRequested
            or type(result) is not firing.FiringResultSummary
        ):
            raise TypeError("expected compact Task records")
        result.validate_request_correlation(request=request)
        if result.firer_id != self.descriptor.identity:
            raise ValueError("result names another firer")
        output_bytes: int = self._validate_payloads(
            items=result.outputs,
            declared=self.descriptor.output_contracts
            if result.outcome is firing.FiringOutcome.SUCCEEDED
            else (),
            require_all=True,
        )
        evidence_bytes: int = self._validate_payloads(
            items=result.evidence,
            declared=self.descriptor.evidence_contracts,
            require_all=False,
        )
        bounds: sdk.WorkflowFiringBounds = self.descriptor.bounds
        if (
            len(result.outputs) > bounds.maximum_output_count
            or len(result.evidence) > bounds.maximum_evidence_count
            or len(result.codes) > bounds.maximum_reason_count
            or output_bytes > bounds.maximum_output_bytes
            or output_bytes + evidence_bytes > bounds.maximum_total_bytes
        ):
            raise ValueError("result exceeds descriptor bounds")

    def _validate_payloads(
        self,
        *,
        items: tuple[payloads.PayloadMetadata, ...],
        declared: tuple[contracts.WorkflowPayloadContract, ...],
        require_all: bool,
    ) -> int:
        """Consume contracts once, in order, without sorting retained roles.

        Parameters
        ----------
        items, declared
            One metadata group and its ordered role contracts.
        require_all
            Only evidence may skip a contract.

        Returns
        -------
        int
            Sum of byte lengths for the group.
        """
        if require_all and len(items) != len(declared):
            raise ValueError("incomplete or extra payload roles")
        remaining: Iterator[contracts.WorkflowPayloadContract] = iter(declared)
        total: int = 0
        for item in items:
            contract: contracts.WorkflowPayloadContract | None = next(
                (c for c in remaining if c.role == item.role), None
            )
            if contract is None:
                raise ValueError("unknown or out-of-order payload role")
            if (
                item.owner_id != contract.owner_identity
                or item.payload_type_id != contract.payload_type_identity
                or item.schema_id != contract.schema_identity
                or item.codec_id != contract.codec_identity
                or item.representation_id != contract.representation_identity
                or item.media_type != contract.media_type
                or item.byte_length > contract.maximum_byte_length
            ):
                raise ValueError("payload differs from its contract")
            total += item.byte_length
        return total
