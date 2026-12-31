"""The external receipt binds a correlated success and its projection."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure.durable import events, firing, runtime
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestAdmissionReceipt:
    """Invalid evidence fails before the coordinator can observe FOUND."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("request", id="another-occurrence"),
            pytest.param("result", id="nominal-rejection"),
            pytest.param("projection", id="another-byte-count"),
        ],
    )
    def test__constructor__inconsistent_success__rejects_receipt(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Verify request correlation, success and retained payload metadata.

        Parameters
        ----------
        replay_examples, change
            Alter one component of a valid one-output receipt.
        """
        pending: conftest.ReplayExample = replay_examples.start(
            payload_result=True
        ).request()
        output: payloads.WorkflowInlinePayload = (
            replay_examples.fixture.output_payload()
        )
        reference: task_payloads.WorkflowDomainPayloadReference = (
            replay_examples.fixture.output_reference(output=output)
        )
        request: events.EventPayload = pending.head.payload
        commit: events.EventPayload = pending.commit(
            outputs=(output,), retained=(reference,)
        ).head.payload
        assert (
            type(request) is firing.TaskRequested
            and type(commit) is events.TaskCommitted
        )
        receipt: runtime.AdmissionReceipt = runtime.AdmissionReceipt(
            run_id=pending.head.run_id,
            request=request,
            result=commit.firing_result,
            admitted_outputs=commit.admitted_outputs,
        )
        if change == "request":
            other: events.EventPayload = (
                replay_examples.start().request().head.payload
            )
            assert type(other) is firing.TaskRequested
            with pytest.raises(expected_exception=ValueError):
                dataclasses.replace(receipt, request=other)
        elif change == "result":
            rejected: firing.FiringResultSummary = (
                firing.FiringResultSummary.from_result(
                    result=sdk.WorkflowFiringRejected(
                        request_identity=request.request_digest,
                        occurrence_identity=request.context.occurrence_identity,
                        attempt_identity=request.context.attempt_identity,
                        firer_identity=request.firer_id,
                        reason_codes=("rejected",),
                        evidence=(),
                    )
                )
            )
            with pytest.raises(expected_exception=ValueError, match="success"):
                dataclasses.replace(
                    receipt,
                    result=rejected,
                    admitted_outputs=dataclasses.replace(
                        receipt.admitted_outputs, output_references=()
                    ),
                )
        else:
            changed: task_payloads.WorkflowDomainPayloadReference = (
                dataclasses.replace(
                    reference, byte_size=reference.byte_size + 1
                )
            )
            with pytest.raises(expected_exception=ValueError):
                dataclasses.replace(
                    receipt,
                    admitted_outputs=dataclasses.replace(
                        receipt.admitted_outputs, output_references=(changed,)
                    ),
                )
