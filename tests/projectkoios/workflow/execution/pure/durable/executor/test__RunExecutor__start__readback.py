"""Deterministic append decisions, not crash or multi-writer guarantees."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    observations,
    repository,
)

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )
    from tests.projectkoios.workflow.execution.pure.durable.executor import (
        conftest,
    )


class TestRunExecutor:
    """A readback always ends the call, even at the exact pending head."""

    @pytest.mark.parametrize(
        argnames="damage",
        argvalues=[
            pytest.param("null", id="appended-with-null-event"),
            pytest.param("missing", id="appended-with-missing-event"),
            pytest.param("string", id="non-nominal-outcome"),
            pytest.param("echo", id="rehashed-link-on-echoed-proposal"),
            pytest.param("copy", id="copied-after-rehashing-echoed-link"),
            pytest.param("missing-digest", id="deleted-digest-on-echo"),
        ],
    )
    def test__start__damaged_request_acknowledgement__never_invokes(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        damage: str,
    ) -> None:
        """Require evidence of the fresh request before allowing any owner call.

        Parameters
        ----------
        execution_cases, damage
            Retain only admission. Damage an otherwise exact receipt after
            construction, independently of the repository's checked template.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        pending: examples.ReplayExample = case.example.request()
        reply: repository.RunAppendResult = repository.RunAppendResult(
            outcome=repository.AppendOutcome.APPENDED, event=pending.head
        )
        if damage == "null":
            object.__setattr__(reply, "event", None)
        elif damage == "missing":
            object.__delattr__(reply, "event")
        elif damage == "string":
            object.__setattr__(reply, "outcome", "appended")
        else:
            case.store.damage_echo = damage
        case.store.stop_at = 1
        if case.store.damage_echo is None:
            case.store.damaged_reply = reply
        assert case.start() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.STORAGE,
        )
        assert case.store.prefix == case.example.prefix
        assert tuple(case.store.proposals) == pending.prefix
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "run_started",
            "inputs",
            "task_requested",
        ]
        assert not case.adapter.owner.requests and not case.adapter.receipts

    @pytest.mark.parametrize(
        argnames="position",
        argvalues=[
            pytest.param(0, id="start"),
            pytest.param(1, id="route"),
            pytest.param(2, id="request"),
            pytest.param(3, id="commit"),
            pytest.param(4, id="settlement"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT, id="historical-receipt"
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                id="unconfirmed-then-present",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT, id="winner-observed"
            ),
            pytest.param(repository.AppendOutcome.ERROR, id="storage-error"),
        ],
    )
    def test__start__nonfresh_append__never_continues_in_same_call(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        position: int,
        outcome: repository.AppendOutcome,
    ) -> None:
        """Exercise the same acknowledgement decision at all five positions.

        Parameters
        ----------
        execution_cases, position, outcome
            One route and one Task. Non-error readbacks show the exact proposal
            at the new head. Only earlier fresh requests permit invocation.
        """
        start: examples.ReplayExample = execution_cases.histories.start(
            routing=True, limit=2
        )
        end: examples.ReplayExample = (
            start.route()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        case: conftest.ExecutionCase = execution_cases.create(example=start)
        case.store.stop_at = position
        case.store.outcome = outcome
        prefix: tuple[events.RunEvent, ...] = end.prefix[: position + 1]
        case.store.reads = [
            repository.RunLoadResult(
                outcome=repository.LoadOutcome.ABSENT, events=()
            ),
            repository.RunLoadResult(
                outcome=repository.LoadOutcome.LOADED, events=prefix
            ),
        ]
        result: observations.RunObservation = case.start()
        assert tuple(case.store.proposals) == prefix
        assert case.store.trace.count("invoke") == int(position > 2)
        assert case.store.trace.count("admit") == int(position > 2)
        assert case.store.trace.count("inputs") == int(position >= 2)
        assert "lookup" not in case.store.trace
        if outcome is repository.AppendOutcome.ERROR:
            assert case.store.trace.count("load") == 1
            assert result == observations.ErrorObservation(
                run_id=start.head.run_id,
                reason=observations.RunErrorReason.STORAGE,
            )
        else:
            assert case.store.trace.count("load") == 2
            assert case.store.trace[-1] == "load"
            if outcome is repository.AppendOutcome.CONFLICT:
                assert type(result) is observations.ConflictObservation
            else:
                assert (
                    result == dataclasses.replace(end, prefix=prefix).observe()
                )

    @pytest.mark.parametrize(
        argnames=("outcome", "readback", "expected"),
        argvalues=[
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "later",
                "settled",
                id="historical-pending-below-settlement",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                "later",
                "settled",
                id="confirmed-below-settlement",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "same",
                "corrupt",
                id="missing-receipt",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                "same",
                "indeterminate",
                id="request-still-unconfirmed",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                "same",
                "conflict",
                id="unchanged-head-conflict",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "other",
                "corrupt",
                id="receipt-differs",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                "other",
                "conflict",
                id="alternative-valid-successor",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                "changed",
                "corrupt",
                id="changed-admission-after-confirmation",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                "short",
                "corrupt",
                id="truncated-route",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                "absent",
                "corrupt",
                id="lost-predecessor",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "invalid",
                "corrupt",
                id="invalid-later-suffix",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                "invalid",
                "corrupt",
                id="invalid-winner",
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                "indeterminate",
                "indeterminate",
                id="unconfirmed-reload",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                "error",
                "storage",
                id="failed-reload",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "incompatible",
                "incompatible",
                id="incompatible-reload",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                "corrupt",
                "corrupt",
                id="damaged-reload",
            ),
        ],
    )
    def test__start__request_readback__checks_full_prefix_and_actual_head(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        outcome: repository.AppendOutcome,
        readback: str,
        expected: str,
    ) -> None:
        """Never turn a request acknowledgement or reload into an invocation.

        Parameters
        ----------
        execution_cases, outcome, readback, expected
            Script the request receipt and one observation. A correlated
            pre-request input failure is a different valid successor; an
            internally linked false completion is not.
        """
        start: examples.ReplayExample = execution_cases.histories.start(
            routing=True
        )
        routed: examples.ReplayExample = start.route()
        end: examples.ReplayExample = routed.request().commit()
        case: conftest.ExecutionCase = execution_cases.create(example=start)
        case.store.stop_at = 2
        case.store.outcome = outcome
        if readback == "other":
            alternate: conftest.ExecutionCase = execution_cases.create(
                example=start
            )
            alternate.adapter.fail_input = True
            alternate.start()
            loaded: repository.RunLoadResult = repository.RunLoadResult(
                outcome=repository.LoadOutcome.LOADED,
                events=alternate.store.prefix,
            )
        elif readback in ("same", "short", "changed", "later", "invalid"):
            observed: examples.ReplayExample = {
                "same": routed,
                "short": start,
                "changed": execution_cases.histories.start(
                    routing=True, limit=3
                ),
                "later": end.settle(
                    kind=records.WorkflowPureResultKind.COMPLETED
                ),
                "invalid": end.settle(
                    kind=records.WorkflowPureResultKind.QUIESCENT
                ),
            }[readback]
            loaded = repository.RunLoadResult(
                outcome=repository.LoadOutcome.LOADED, events=observed.prefix
            )
        else:
            loaded = repository.RunLoadResult(
                outcome=repository.LoadOutcome.from_wire(wire=readback),
                events=(),
            )
        case.store.reads = [
            repository.RunLoadResult(
                outcome=repository.LoadOutcome.ABSENT, events=()
            ),
            loaded,
        ]
        result: observations.RunObservation = case.start()
        assert case.store.trace == [
            "load",
            "deployment",
            "run_started",
            "routing_committed",
            "inputs",
            "task_requested",
            "load",
        ]
        if expected == "settled":
            assert type(result) is observations.SettledObservation
            assert result.head == loaded.events[-1]
            assert result.state.marking_revision == 2
            assert result.state.next_task_step_ordinal == 1
        elif expected == "indeterminate":
            assert type(result) is observations.IndeterminateObservation
        elif expected == "conflict":
            assert type(result) is observations.ConflictObservation
        else:
            assert type(result) is observations.ErrorObservation
            assert result.reason.value == expected

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(repository.AppendOutcome.ERROR, id="storage-error"),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE, id="not-confirmed"
            ),
            pytest.param(
                repository.AppendOutcome.CONFLICT, id="lost-comparison"
            ),
        ],
    )
    def test__start__unconfirmed_failure__is_not_a_workflow_result(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        outcome: repository.AppendOutcome,
    ) -> None:
        """A definite owner exception alone cannot settle the workflow.

        Parameters
        ----------
        execution_cases, outcome
            Stop the failed settlement and leave the verified request at head.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.adapter.owner.response = "raise"
        case.store.stop_at = 2
        case.store.outcome = outcome
        result: observations.RunObservation = case.start()
        assert case.store.prefix == case.example.request().prefix
        assert len(case.store.proposals) == 3
        failure: events.EventPayload = case.store.proposals[-1].payload
        assert type(failure) is events.RunSettled
        assert failure.failure_code == "owner_invocation_error"
        assert case.store.trace.count("invoke") == 1
        assert "lookup" not in case.store.trace
        if outcome is repository.AppendOutcome.ERROR:
            assert type(result) is observations.ErrorObservation
            assert result.reason is observations.RunErrorReason.STORAGE
            assert case.store.trace.count("load") == 1
        else:
            assert case.store.trace.count("load") == 2
            if outcome is repository.AppendOutcome.CONFLICT:
                assert type(result) is observations.ConflictObservation
            else:
                assert type(result) is observations.IndeterminateObservation

    @pytest.mark.parametrize(
        argnames=("outcome", "changed", "expected"),
        argvalues=[
            pytest.param(
                repository.AppendOutcome.CONFLICT,
                False,
                "conflict",
                id="global-key-collision",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                False,
                "indeterminate",
                id="absent-unconfirmed-start",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                False,
                "corrupt",
                id="absent-historical-start",
            ),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                True,
                "conflict",
                id="other-initial-admission",
            ),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT,
                True,
                "corrupt",
                id="other-start-contradicts-receipt",
            ),
        ],
    )
    def test__start__initial_readback__distinguishes_absence_and_contention(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        outcome: repository.AppendOutcome,
        changed: bool,
        expected: str,
    ) -> None:
        """Distinguish competing initial admissions from lost history.

        Parameters
        ----------
        execution_cases, outcome, changed, expected
            The caller has no confirmed predecessor yet. The second read is
            either absent or a different valid budget for the same run key.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.store.stop_at = 0
        case.store.outcome = outcome
        absent: repository.RunLoadResult = repository.RunLoadResult(
            outcome=repository.LoadOutcome.ABSENT, events=()
        )
        case.store.reads = [
            absent,
            repository.RunLoadResult(
                outcome=repository.LoadOutcome.LOADED,
                events=execution_cases.histories.start(limit=3).prefix,
            )
            if changed
            else absent,
        ]
        result: observations.RunObservation = case.start()
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "run_started",
            "load",
        ]
        if expected == "corrupt":
            assert type(result) is observations.ErrorObservation
            assert result.reason is observations.RunErrorReason.CORRUPT
        else:
            assert result.outcome == expected
