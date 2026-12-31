"""Correlated failure assertions and deterministic failed Task refiring.

No failure here is evidence about an actual owner or admission authority.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.petrinet.cpn import markings, values
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.petrinet.cpn.binding.variable import name
from projectkoios.petrinet.cpn.firing.result import record as firing_result
from projectkoios.workflow.execution.pure import firing as transitions
from projectkoios.workflow.execution.pure import records, scheduler
from projectkoios.workflow.execution.pure.durable import (
    events,
    failures,
    firing,
    observations,
)
from projectkoios.workflow.sdk import firing as sdk

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestRunReplay:
    """Distinguish correlated assertions from reproducible CPN failures."""

    @pytest.mark.parametrize(
        argnames=("phase", "code"),
        argvalues=[
            pytest.param(
                failures.FailurePhase.INPUT,
                "input_materialization_error",
                id="pre-request-input",
            ),
            pytest.param(
                failures.FailurePhase.INVOCATION,
                "owner_invocation_error",
                id="owner-exception",
            ),
            pytest.param(
                failures.FailurePhase.OWNER,
                "owner_rejected",
                id="nominal-rejection",
            ),
            pytest.param(
                failures.FailurePhase.OWNER,
                "owner_failed",
                id="nominal-failure",
            ),
            pytest.param(
                failures.FailurePhase.OUTPUT,
                "output_admission_error",
                id="output-refusal",
            ),
            pytest.param(
                failures.FailurePhase.OUTPUT,
                "output_binding_transition_mismatch",
                id="wrong-projection",
            ),
        ],
    )
    def test__replay__external_assertion__preserves_predecessor(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        phase: failures.FailurePhase,
        code: str,
    ) -> None:
        """Check every durable external failure without refiring that Task.

        Parameters
        ----------
        replay_examples, phase, code
            Compiler descriptor allows one code. Only input failure lacks a
            request event. Only nominal responses carry result evidence.
        """
        start: conftest.ReplayExample = replay_examples.start(codes=True)
        pending: conftest.ReplayExample = start.request()
        request: events.EventPayload = pending.head.payload
        assert type(request) is firing.TaskRequested
        nominal: firing.FiringResultSummary | None = None
        if phase is failures.FailurePhase.OWNER:
            response: sdk.WorkflowFiringRejected | sdk.WorkflowFiringFailed
            if code == "owner_failed":
                response = sdk.WorkflowFiringFailed(
                    request_identity=request.request_digest,
                    occurrence_identity=request.context.occurrence_identity,
                    attempt_identity=request.context.attempt_identity,
                    firer_identity=request.firer_id,
                    failure_codes=("failure",),
                    evidence=(),
                )
            else:
                response = sdk.WorkflowFiringRejected(
                    request_identity=request.request_digest,
                    occurrence_identity=request.context.occurrence_identity,
                    attempt_identity=request.context.attempt_identity,
                    firer_identity=request.firer_id,
                    reason_codes=("rejection",),
                    evidence=(),
                )
            nominal = firing.FiringResultSummary.from_result(result=response)
        elif phase is failures.FailurePhase.OUTPUT:
            success: events.EventPayload = pending.commit().head.payload
            assert type(success) is events.TaskCommitted
            nominal = success.firing_result
        before: bool = phase is failures.FailurePhase.INPUT
        details: failures.ExecutionFailureDetails = (
            failures.ExecutionFailureDetails(
                phase=phase,
                code=code,
                implementation_binding_id=request.implementation_binding_id,
                request_event_digest=None if before else pending.head.digest,
                occurrence_id=request.context.occurrence_identity,
                attempt_id=request.context.attempt_identity,
                firing_result=nominal,
            )
        )
        example: conftest.ReplayExample = (start if before else pending).settle(
            kind=records.WorkflowPureResultKind.FAILED, details=details
        )
        with mock.patch.object(
            target=transitions.PureTransitionFirer, attribute="fire_selected"
        ) as refire:
            result: observations.RunObservation = example.observe()
            refire.assert_not_called()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.FAILED
        )
        assert result.settlement.failure_code == code
        assert result.settlement.failure_details == details
        assert result.state.marking == start.marking
        assert result.state.marking_revision == 0
        assert result.state.task_steps == ()
        assert type(result).from_json(wire=result.to_json()) == result

    @pytest.mark.parametrize(
        argnames="substitution",
        argvalues=[
            pytest.param("attempt", id="wrong-input-attempt"),
            pytest.param("runtime", id="deployment-is-not-input-failure"),
            pytest.param("codes", id="excess-owner-codes"),
            pytest.param("evidence", id="undeclared-failure-evidence"),
            pytest.param(
                "output", id="refused-success-missing-required-output"
            ),
        ],
    )
    def test__replay__invalid_assertion__cannot_claim_workflow_failure(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        substitution: str,
    ) -> None:
        """Even a failed run must satisfy selected Task and result contracts.

        Parameters
        ----------
        replay_examples, substitution
            Change pre-request evidence, nominal failure or nominal success
            while retaining structurally valid failure records and links.
        """
        start: conftest.ReplayExample = replay_examples.start(
            codes=True, payload_result=substitution == "output"
        )
        pending: conftest.ReplayExample = start.request()
        request: events.EventPayload = pending.head.payload
        assert type(request) is firing.TaskRequested
        context: sdk.WorkflowOccurrenceContext = request.context
        if substitution in ("attempt", "runtime"):
            details: failures.ExecutionFailureDetails = (
                failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.INPUT,
                    code="task_runtime_missing"
                    if substitution == "runtime"
                    else "input_materialization_error",
                    implementation_binding_id=request.implementation_binding_id,
                    occurrence_id=context.occurrence_identity,
                    attempt_id=context.attempt_identity
                    if substitution == "runtime"
                    else dataclasses.replace(
                        context.attempt_identity, value="different"
                    ),
                )
            )
            predecessor: conftest.ReplayExample = start
        else:
            predecessor = pending
            if substitution == "output":
                success: events.EventPayload = pending.commit().head.payload
                assert type(success) is events.TaskCommitted
                summary: firing.FiringResultSummary = success.firing_result
                phase: failures.FailurePhase = failures.FailurePhase.OUTPUT
                code: str = "output_admission_error"
            else:
                summary = firing.FiringResultSummary.from_result(
                    result=sdk.WorkflowFiringFailed(
                        request_identity=request.request_digest,
                        occurrence_identity=context.occurrence_identity,
                        attempt_identity=context.attempt_identity,
                        firer_identity=request.firer_id,
                        failure_codes=("one", "two")
                        if substitution == "codes"
                        else ("one",),
                        evidence=(replay_examples.fixture.output_payload(),)
                        if substitution == "evidence"
                        else (),
                    )
                )
                phase = failures.FailurePhase.OWNER
                code = "owner_failed"
            details = failures.ExecutionFailureDetails(
                phase=phase,
                code=code,
                request_event_digest=pending.head.digest,
                implementation_binding_id=request.implementation_binding_id,
                occurrence_id=context.occurrence_identity,
                attempt_id=context.attempt_identity,
                firing_result=summary,
            )
        result: observations.RunObservation = predecessor.settle(
            kind=records.WorkflowPureResultKind.FAILED, details=details
        ).observe()
        assert result == observations.ErrorObservation(
            run_id=start.head.run_id, reason=observations.RunErrorReason.CORRUPT
        )

    def test__replay__task_firing_failure__requires_exact_refiring(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """An extra assignment fails control-only external binding validation.

        Parameters
        ----------
        replay_examples
            Retain the actual failed firing and, as negative controls, change
            the digest, code or binding into one that would have succeeded.
        """
        pending: conftest.ReplayExample = replay_examples.start().request()
        request: events.EventPayload = pending.head.payload
        assert type(request) is firing.TaskRequested
        commit: events.EventPayload = pending.commit().head.payload
        assert type(commit) is events.TaskCommitted
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=pending.plan, marking=pending.marking
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        external: markings.CpnBinding = markings.CpnBinding(
            transition_name=task.selected_binding.transition_name,
            variables=(
                markings.CpnBindingVariable(
                    name=name.CpnBindingVariableName(value="extra"),
                    value=values.CpnValue(
                        kind=values.CpnValueKind.NONE, value=None
                    ),
                ),
            ),
        )
        failed: firing_result.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=pending.plan,
                marking=pending.marking,
                decision=task,
                external_output_binding=external,
            )
        )
        assert failed.failure is not None
        assert failed.failure.code.value == "external_output_binding_mismatch"
        details: failures.ExecutionFailureDetails = (
            failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.TASK_FIRING,
                code="task_firing:external_output_binding_mismatch",
                request_event_digest=pending.head.digest,
                implementation_binding_id=request.implementation_binding_id,
                occurrence_id=request.context.occurrence_identity,
                attempt_id=request.context.attempt_identity,
                firing_result=commit.firing_result,
                firing_digest=failed.identity,
                admitted_outputs=dataclasses.replace(
                    commit.admitted_outputs,
                    external_output_binding=bindings.BindingState.from_binding(
                        binding=external
                    ),
                ),
            )
        )
        result: observations.RunObservation = pending.settle(
            kind=records.WorkflowPureResultKind.FAILED, details=details
        ).observe()
        assert type(result) is observations.SettledObservation
        assert result.settlement.failure_details == details
        assert result.state.marking == pending.marking
        assert result.state.next_task_step_ordinal == 0
        for wrong in (
            dataclasses.replace(details, firing_digest=commit.firing_digest),
            dataclasses.replace(
                details, code="task_firing:output_evaluation_failed"
            ),
            dataclasses.replace(
                details, admitted_outputs=commit.admitted_outputs
            ),
        ):
            assert pending.settle(
                kind=records.WorkflowPureResultKind.FAILED, details=wrong
            ).observe() == observations.ErrorObservation(
                run_id=pending.head.run_id,
                reason=observations.RunErrorReason.CORRUPT,
            )
