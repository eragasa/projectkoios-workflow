"""Start semantics against compiler selections and isolated synthetic owners."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    executor,
    failures,
    firing,
    header,
    observations,
    replay,
    runtime,
)

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )
    from tests.projectkoios.workflow.execution.pure.durable.executor import (
        conftest,
    )


class TestRunExecutor:
    """Only fresh admission begins a live call; progress is event-confirmed."""

    def test__start__unsupported_sdk__cannot_create_run(
        self,
        *,
        unsupported_sdk: conftest.ExecutionCase,
    ) -> None:
        """Require the complete checked SDK surface before a first proposal.

        Parameters
        ----------
        unsupported_sdk
            Legacy or partial template paired with an otherwise valid runtime.
        """
        case: conftest.ExecutionCase = unsupported_sdk
        assert case.start() == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert case.store.trace == ["load"]
        assert not case.store.proposals and not case.store.prefix

    def test__start__unusable_port__rejects_before_admission(
        self,
        *,
        incomplete_deployment: conftest.ExecutionCase,
    ) -> None:
        """Reject incomplete runtime coverage even before the first route.

        Parameters
        ----------
        incomplete_deployment
            A nominal adapter cannot accept one required call. No
            workflow event or runtime work is permitted on configuration error.
        """
        case: conftest.ExecutionCase = incomplete_deployment
        assert case.start() == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert not case.store.proposals and not case.store.prefix
        assert case.store.trace[0] == "load"
        assert set(case.store.trace[1:]) <= {"deployment"}

    def test__start__descriptor_drift__cannot_invoke(
        self,
        *,
        drifting_deployment: conftest.ExecutionCase,
    ) -> None:
        """Recheck the descriptor inside dispatch, not before admission only.

        Parameters
        ----------
        drifting_deployment
            Drift starts after materialization. The fresh request stays pending.
        """
        case: conftest.ExecutionCase = drifting_deployment
        assert case.start() == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert case.store.prefix == case.example.request().prefix
        assert case.store.trace[-2:] == [
            "task_requested",
            "dispatch-descriptor",
        ]
        assert not case.adapter.owner.requests and not case.adapter.receipts

    def test__start__identical_admission__skips_port_checks(
        self,
        *,
        incomplete_deployment: conftest.ExecutionCase,
    ) -> None:
        """Observe a retained admission without deployment preflight.

        Parameters
        ----------
        incomplete_deployment
            The runtime would be rejected on live continuation.
        """
        case: conftest.ExecutionCase = incomplete_deployment
        case.store.prefix = case.example.prefix
        assert case.start() == case.example.observe()
        assert case.store.trace == ["load"]

    def test__start__invalid_response__is_not_an_owner_exception(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Keep the request when an owner returns an undeclared reason code.

        Parameters
        ----------
        execution_cases
            A real owner hook returns one code against a zero-code contract.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.adapter.owner.response = "reject"
        assert case.start() == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.prefix == case.example.request().prefix
        assert case.store.trace[-1] == "invoke" and not case.adapter.receipts

    @pytest.mark.parametrize(
        argnames="field",
        argvalues=[
            pytest.param("output_references", id="missing-references"),
            pytest.param("external_output_binding", id="missing-binding"),
            pytest.param("variables", id="missing-assignments"),
        ],
    )
    def test__start__damaged_admission_response__keeps_pending_request(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        field: str,
    ) -> None:
        """Do not turn incomplete output evidence into a Task settlement.

        Parameters
        ----------
        execution_cases, field
            Remove a field from the adapter response after admission. Only
            the request and separate authority receipt should survive.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.adapter.missing_output_field = field
        pending: examples.ReplayExample = case.example.request()
        assert case.start() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert (
            case.store.prefix == tuple(case.store.proposals) == pending.prefix
        )
        assert case.store.trace[-2:] == ["invoke", "admit"]
        assert len(case.adapter.receipts) == 1

    def test__start__missing_result_digest__leaves_request_pending(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """A malformed return cannot publish success or an owner failure.

        Parameters
        ----------
        execution_cases
            Only the synthetic response loses its digest. The checked SDK
            must reject it after the fresh request is confirmed.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.adapter.owner.response = "missing-result-digest"
        pending: examples.ReplayExample = case.example.request()
        assert case.start() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert (
            case.store.prefix == tuple(case.store.proposals) == pending.prefix
        )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "run_started",
            "inputs",
            "task_requested",
            "invoke",
        ]
        assert not case.adapter.receipts

    @pytest.mark.parametrize(
        argnames="fault",
        argvalues=[
            pytest.param(ValueError, id="invalid-projection"),
            pytest.param(AttributeError, id="missing-projection-field"),
        ],
    )
    def test__start__invalid_projection__does_not_publish_success(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        fault: type[Exception],
    ) -> None:
        """Treat a projection fault after a valid return as a recovery error.

        Parameters
        ----------
        execution_cases, fault
            Inject only at the compact conversion boundary. The checked SDK
            template and synthetic owner still execute exactly once.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        with mock.patch.object(
            target=firing.FiringResultSummary,
            attribute="from_result",
            side_effect=fault("invalid projection"),
        ):
            result: observations.RunObservation = case.start()
        assert result == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.prefix == case.example.request().prefix
        assert len(case.adapter.owner.requests) == 1
        assert case.store.trace[-1] == "invoke" and not case.adapter.receipts

    def test__start__two_tasks__commits_before_advancing(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Require revision zero, two routes, two Tasks and exact-limit success.

        Parameters
        ----------
        execution_cases
            Two request tokens and the priority route used by the fixed inline
            parity vectors. The expected history is built without a runtime.
        """
        start: examples.ReplayExample = execution_cases.histories.start(
            routing=True, copies=2
        )
        expected: examples.ReplayExample = (
            start.route()
            .route()
            .request()
            .commit()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        case: conftest.ExecutionCase = execution_cases.create(example=start)
        result: observations.RunObservation = case.start()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        assert case.store.prefix == expected.prefix
        assert result.state.marking == expected.marking
        assert result.state.marking_revision == 4
        assert result.state.next_task_step_ordinal == 2
        assert case.store.trace == [
            "load",
            "deployment",
            "run_started",
            "routing_committed",
            "routing_committed",
            "inputs",
            "task_requested",
            "invoke",
            "admit",
            "task_committed",
            "inputs",
            "task_requested",
            "invoke",
            "admit",
            "task_committed",
            "run_settled",
        ]
        assert case.adapter.captures == 1
        # One deployment check plus one SDK declaration per Task. No
        # independent caller-side reads between admission and dispatch.
        assert case.adapter.owner.descriptor_reads == 3
        first, second = case.adapter.views
        assert (first.marking_revision, first.next_task_step_ordinal) == (2, 0)
        assert (second.marking_revision, second.next_task_step_ordinal) == (
            3,
            1,
        )
        assert second.task_steps == result.state.task_steps[:1]
        assert first.task_steps == ()
        assert len(case.adapter.receipts) == 2
        assert all(
            request.context.attempt_ordinal == 0
            for request in case.adapter.owner.requests
        )
        assert result == expected.observe()

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("same", id="identical-start-observes-only"),
            pytest.param("tokens", id="different-tokens-same-id"),
            pytest.param("limit", id="different-budget"),
            pytest.param("plan", id="different-root"),
        ],
    )
    def test__start__existing_pending__never_resumes(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        change: str,
    ) -> None:
        """An identical start returns the pending observation without runtime.

        Parameters
        ----------
        execution_cases, change
            Fixed pending stream and independent caller admission variants.
        """
        original: examples.ReplayExample = (
            execution_cases.histories.start().request()
        )
        case: conftest.ExecutionCase = execution_cases.create(
            example=execution_cases.histories.start(
                routing=change == "plan",
                copies=2 if change == "tokens" else 1,
                limit=3 if change == "limit" else 4,
            )
        )
        case.store.prefix = original.prefix
        result: observations.RunObservation = case.start()
        if change == "same":
            assert type(result) is observations.InProgressObservation
            assert result.pending_request == original.head
        else:
            assert type(result) is observations.ConflictObservation
        assert case.store.prefix == original.prefix
        assert case.store.trace == ["load"]
        assert case.adapter.captures == 0

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("missing", id="missing-runtime"),
            pytest.param("duplicate", id="repeated-binding"),
            pytest.param("substituted", id="binding-from-other-plan"),
            pytest.param("bounds", id="same-firer-id-different-bounds"),
        ],
    )
    def test__start__deployment_mismatch__prevents_admission(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        change: str,
    ) -> None:
        """Require exact coverage and the entire compiler-selected descriptor.

        Parameters
        ----------
        execution_cases, change
            The nested source needs both bindings, even for an idle root.
            Do not create a stream before checking the full inventory.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        if change == "missing":
            case = dataclasses.replace(case, runtimes=(case.adapter,))
        elif change == "duplicate":
            case = dataclasses.replace(
                case, runtimes=(case.adapter, case.adapter)
            )
        elif change == "substituted":
            case.adapter.binding = execution_cases.create(
                example=execution_cases.histories.start(routing=True)
            ).adapter.binding
        else:
            case.adapter.owner.selected = dataclasses.replace(
                case.adapter.owner.selected,
                bounds=dataclasses.replace(
                    case.adapter.owner.selected.bounds, maximum_reason_count=1
                ),
            )
        assert case.start() == observations.ErrorObservation(
            run_id=case.example.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert case.store.prefix == ()
        assert not case.store.proposals
        assert "inputs" not in case.store.trace

    @pytest.mark.parametrize(
        argnames=("mode", "phase", "code"),
        argvalues=[
            pytest.param(
                "input",
                failures.FailurePhase.INPUT,
                "input_materialization_error",
                id="input-exception",
            ),
            pytest.param(
                "role",
                failures.FailurePhase.INPUT,
                "input_materialization_error",
                id="undeclared-input",
            ),
            pytest.param(
                "raise",
                failures.FailurePhase.INVOCATION,
                "owner_invocation_error",
                id="owner-exception",
            ),
            pytest.param(
                "reject",
                failures.FailurePhase.OWNER,
                "owner_rejected",
                id="owner-rejection",
            ),
            pytest.param(
                "fail",
                failures.FailurePhase.OWNER,
                "owner_failed",
                id="owner-failure",
            ),
            pytest.param(
                "refuse",
                failures.FailurePhase.OUTPUT,
                "output_admission_error",
                id="definitive-refusal",
            ),
            pytest.param(
                "transition",
                failures.FailurePhase.OUTPUT,
                "output_binding_transition_mismatch",
                id="wrong-output-transition",
            ),
            pytest.param(
                "variables",
                failures.FailurePhase.TASK_FIRING,
                "task_firing:external_output_binding_mismatch",
                id="extra-external-assignment",
            ),
        ],
    )
    def test__start__definite_failure__settles_the_correct_phase(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        mode: str,
        phase: failures.FailurePhase,
        code: str,
    ) -> None:
        """Require exact failure links and a reproducible unchanged predecessor.

        Parameters
        ----------
        execution_cases, mode, phase, code
            One synthetic attempt with a definite failure. Only input failures
            precede the request. Failed CPN firing retains the full projection.
        """
        case: conftest.ExecutionCase = execution_cases.create(
            example=execution_cases.histories.start(codes=True)
        )
        if mode == "input":
            case.adapter.fail_input = True
        elif mode == "role":
            case.adapter.inputs = (
                execution_cases.histories.fixture.output_payload(),
            )
        elif mode == "refuse":
            case.adapter.refusal = runtime.AdmissionRefused()
        elif mode in ("transition", "variables"):
            success: events.EventPayload = (
                case.example.request().commit().head.payload
            )
            route: events.EventPayload = (
                execution_cases.histories.start(routing=True)
                .route()
                .head.payload
            )
            assert (
                type(success) is events.TaskCommitted
                and type(route) is events.RoutingCommitted
            )
            case.adapter.projection = dataclasses.replace(
                success.admitted_outputs,
                external_output_binding=route.selected_binding
                if mode == "transition"
                else dataclasses.replace(
                    success.admitted_outputs.external_output_binding,
                    variables=route.selected_binding.variables,
                ),
            )
        else:
            case.adapter.owner.response = mode
        result: observations.RunObservation = case.start()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.FAILED
        )
        details: failures.ExecutionFailureDetails | None = (
            result.settlement.failure_details
        )
        assert (
            details is not None
            and details.phase is phase
            and details.code == code
        )
        assert result.state.marking == case.example.marking
        assert (
            result.state.task_steps == () and result.state.marking_revision == 0
        )
        if phase is failures.FailurePhase.INPUT:
            assert details.request_event_digest is None
            assert not case.adapter.owner.requests
            assert len(case.store.prefix) == 2
        else:
            assert details.request_event_digest == case.store.prefix[1].digest
            assert len(case.adapter.owner.requests) == 1
        assert b"private synthetic exception" not in result.to_json()
        assert (
            replay.RunReplay(repository=case.store).replay(
                plan=case.example.plan, run_id=case.example.head.run_id
            )
            == result
        )

    @pytest.mark.parametrize(
        argnames="operation",
        argvalues=[
            pytest.param("load", id="checked-load"),
            pytest.param("append", id="checked-append"),
            pytest.param("fire", id="checked-sdk-fire"),
        ],
    )
    def test__start__instance_shadow__uses_checked_template(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        operation: str,
    ) -> None:
        """An instance attribute must not displace the checked ABC entry.

        Parameters
        ----------
        execution_cases, operation
            Install a same-named instance attribute on the nominal adapter.
            Class construction checks alone cannot detect this substitution.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        target: object = (
            case.adapter.owner if operation == "fire" else case.store
        )
        with mock.patch.object(
            target=target,
            attribute=operation,
            side_effect=AssertionError("unchecked entry"),
        ) as shadow:
            result: observations.RunObservation = case.start()
            shadow.assert_not_called()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        assert case.store.trace.count("invoke") == 1
        assert case.store.trace.count("task_requested") == 1
        assert case.store.trace.count("load") == 1

    def test__start__invalid_marking__cannot_create_stream(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Reject an incomplete marking before consulting the deployment.

        Parameters
        ----------
        execution_cases
            Drop one nonterminal place without changing the marking name.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        admission: events.EventPayload = case.example.head.payload
        assert type(admission) is header.RunHeader
        result: observations.RunObservation = executor.RunExecutor(
            repository=case.store, task_runtimes=case.runtimes
        ).start(
            plan=case.example.plan,
            run_id=admission.run_id,
            initial_marking=dataclasses.replace(
                case.example.marking, places=case.example.marking.places[1:]
            ),
            maximum_transition_count=1,
        )
        assert result == observations.ErrorObservation(
            run_id=admission.run_id,
            reason=observations.RunErrorReason.ADMISSION,
        )
        assert case.store.trace == ["load"]
