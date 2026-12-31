"""Software verification of the SDK-level evidence and output contract.

Current pure Task compilation declares no evidence. These synthetic SDK
records exercise ordering without pretending such a plan was emitted.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure.durable import (
    descriptor,
    events,
    firing,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestFiringContractValidator:
    """Check evidence order independently of SDK result commitments."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("order", id="reordered-evidence"),
            pytest.param("unknown", id="unknown-evidence"),
            pytest.param("output", id="missing-mandatory-output"),
            pytest.param("correlation", id="different-request"),
        ],
    )
    def test__validate_result__ordered_subset__rejects_contract_drift(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Allow a skipped evidence role but reject changed group semantics.

        Parameters
        ----------
        replay_examples, change
            Descriptor requires one output and permits three ordered evidence
            roles. A success may omit the middle role. Each changed SDK result
            carries a fresh digest including its substituted fields.
        """
        fixture: _support.PureExecutionFixture = replay_examples.fixture
        start: conftest.ReplayExample = replay_examples.start()
        request: events.EventPayload = start.request().head.payload
        assert type(request) is firing.TaskRequested
        original: sdk.WorkflowFirerDescriptor = (
            start.plan.execution_plan.task_implementation_bindings[
                0
            ].firer_descriptor
        )
        output: payloads.WorkflowInlinePayload = fixture.output_payload()
        first, middle, last = (
            dataclasses.replace(output, role=role)
            for role in ("first", "middle", "last")
        )
        selected: sdk.WorkflowFirerDescriptor = dataclasses.replace(
            original,
            output_contracts=(fixture.output_contract(output=output),),
            evidence_contracts=tuple(
                fixture.output_contract(output=item)
                for item in (first, middle, last)
            ),
            bounds=dataclasses.replace(
                original.bounds,
                maximum_output_count=1,
                maximum_output_bytes=2,
                maximum_evidence_count=3,
                maximum_total_bytes=8,
            ),
        )
        check: descriptor.FiringContractValidator = (
            descriptor.FiringContractValidator(descriptor=selected)
        )
        response: sdk.WorkflowFiringSucceeded = sdk.WorkflowFiringSucceeded(
            request_identity=request.request_digest,
            occurrence_identity=request.context.occurrence_identity,
            attempt_identity=request.context.attempt_identity,
            firer_identity=request.firer_id,
            outputs=(output,),
            evidence=(first, last),
        )
        check.validate_result(
            request=request,
            result=firing.FiringResultSummary.from_result(result=response),
        )
        if change == "order":
            response = dataclasses.replace(response, evidence=(last, first))
        elif change == "unknown":
            response = dataclasses.replace(response, evidence=(output,))
        elif change == "output":
            response = dataclasses.replace(response, outputs=())
        else:
            response = dataclasses.replace(
                response,
                request_identity=dataclasses.replace(
                    request.request_digest, value="f" * 64
                ),
            )
        altered: firing.FiringResultSummary = (
            firing.FiringResultSummary.from_result(result=response)
        )
        with pytest.raises(expected_exception=ValueError, match="role|request"):
            check.validate_result(request=request, result=altered)
