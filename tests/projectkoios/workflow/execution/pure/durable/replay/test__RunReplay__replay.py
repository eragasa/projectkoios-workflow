"""Owner-free replay of compiler-backed prefixes; no deployment claims."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.workflow.execution.pure import executor, records
from projectkoios.workflow.execution.pure.durable import (
    events,
    failures,
    observations,
    replay,
    repository,
    sqlite_repository,
    state,
)
from projectkoios.workflow.persistence import sqlite
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads

if TYPE_CHECKING:
    import pathlib

    from tests.projectkoios.workflow.execution.pure import _support
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestRunReplay:
    """Only a complete checked observation can expose workflow progress."""

    def test__replay__every_prefix__preserves_the_actual_predecessor(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Two priority routes precede two Tasks and exact-limit completion.

        Parameters
        ----------
        replay_examples
            Synthetic compiler plan and two anonymous tokens. The first three
            successor IDs and final firing digest are fixed by the pre-DPE-3B
            inline parity vectors, not calculated by RunReplay.
        """
        example: conftest.ReplayExample = (
            replay_examples.start(routing=True, copies=2)
            .route()
            .route()
            .request()
            .commit()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        marks: tuple[str, ...] = (
            "two-requests",
            "f1dcc92f443391a9c32f685eba2280413fd133bc7bd1c3d9f55022b83f2563ba",
            "6a07832152ecbb32825677e9c3e9d1bf9099bbd301bccba3cf46a712e02eb278",
            "476c68c62e70e241aabf65cba0b1d948a7b8ceb8b5e7aa87440d53b897dc378d",
            "e61cbb4994414a2ffb82514d24893f1fe79c1cb44b11adddcdab165ac38972f5",
        )
        timeline: tuple[tuple[int, int], ...] = (
            (0, 0),
            (1, 0),
            (2, 0),
            (2, 0),
            (3, 1),
            (3, 1),
            (4, 2),
            (4, 2),
        )
        commit: events.EventPayload = example.prefix[6].payload
        assert type(commit) is events.TaskCommitted
        assert commit.firing_digest.value == (
            "745f3c6c9a115d219ab47b191ab4780eba857554bcbf14563dd75827253692a0"
        )
        prior: state.RunState | None = None
        with (
            mock.patch.object(target=sdk.Firer, attribute="fire") as owner,
            mock.patch.object(
                target=executor.WorkflowPureTaskRuntime,
                attribute="materialize_inputs",
            ) as inputs,
            mock.patch.object(
                target=executor.WorkflowPureTaskRuntime,
                attribute="admit_outputs",
            ) as outputs,
        ):
            for index, (revision, ordinal) in enumerate(iterable=timeline):
                cut: conftest.ReplayExample = dataclasses.replace(
                    example, prefix=example.prefix[: index + 1]
                )
                result: observations.RunObservation = cut.observe()
                if index == 7:
                    assert type(result) is observations.SettledObservation
                    assert (
                        result.settlement.result_kind
                        is records.WorkflowPureResultKind.COMPLETED
                    )
                else:
                    assert type(result) is observations.InProgressObservation
                    assert result.pending_request == (
                        cut.head if index in (3, 5) else None
                    )
                assert result.start == example.prefix[0]
                assert result.head == cut.head
                assert result.state.marking_revision == revision
                assert result.state.next_task_step_ordinal == ordinal
                assert result.state.marking.identifier.value == marks[revision]
                assert (
                    tuple(
                        (step.request_event, step.commit_event)
                        for step in result.state.task_steps
                    )
                    == (
                        (example.prefix[3], example.prefix[4]),
                        (example.prefix[5], example.prefix[6]),
                    )[:ordinal]
                )
                assert type(result).from_json(wire=result.to_json()) == result
                if index in (3, 5, 7):
                    assert result.state == prior
                prior = result.state
            owner.assert_not_called()
            inputs.assert_not_called()
            outputs.assert_not_called()

    @pytest.mark.parametrize(
        argnames=("outcome", "reason"),
        argvalues=[
            pytest.param(repository.LoadOutcome.ABSENT, "absent", id="absent"),
            pytest.param(
                repository.LoadOutcome.INCOMPATIBLE,
                "incompatible",
                id="unsupported-profile",
            ),
            pytest.param(
                repository.LoadOutcome.CORRUPT, "corrupt", id="damaged-stream"
            ),
            pytest.param(
                repository.LoadOutcome.ERROR, "storage", id="read-error"
            ),
            pytest.param(
                repository.LoadOutcome.INDETERMINATE,
                None,
                id="unconfirmed-read",
            ),
        ],
    )
    def test__replay__unavailable_history__makes_no_progress_claim(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        outcome: repository.LoadOutcome,
        reason: str | None,
    ) -> None:
        """Keep repository outcomes distinct from each other and FAILED.

        Parameters
        ----------
        replay_examples
            Single-read probe rejects any attempt to write or retry.
        outcome, reason
            Independent cause expected for each unavailable stream; uncertainty
            is its own action variant and has no reason or workflow state.
        """
        example: conftest.ReplayExample = replay_examples.start()
        result: observations.RunObservation = example.observe(outcome=outcome)
        if reason is None:
            assert type(result) is observations.IndeterminateObservation
            assert result.to_dict() == {
                "outcome": "indeterminate",
                "run_identity": "compact-parity",
            }
        else:
            assert type(result) is observations.ErrorObservation
            assert result.to_dict() == {
                "outcome": "error",
                "run_identity": "compact-parity",
                "reason": reason,
            }
        assert type(result).from_json(wire=result.to_json()) == result

    def test__replay__reopened_sqlite__retains_payload_reference_without_writes(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        tmp_path: pathlib.Path,
    ) -> None:
        """Replay real SQLite rows from a fresh repository, not a cached view.

        Parameters
        ----------
        replay_examples
            Synthetic two-byte output and immutable reference. No runtime is
            assembled and no payload resolver is supplied.
        tmp_path
            Per-test private database. Only fixture setup appends events.
        """
        path: pathlib.Path = tmp_path / "private" / "run.sqlite3"
        fixture: _support.PureExecutionFixture = replay_examples.fixture
        output: payloads.WorkflowInlinePayload = fixture.output_payload()
        reference: task_payloads.WorkflowDomainPayloadReference = (
            fixture.output_reference(output=output)
        )
        example: conftest.ReplayExample = (
            replay_examples.start(payload_result=True)
            .request()
            .commit(outputs=(output,), retained=(reference,))
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        writer: sqlite_repository.SQLiteRunRepository = (
            sqlite_repository.SQLiteRunRepository(
                store=sqlite.SQLiteAtomicRevisionStore(database_path=path)
            )
        )
        for event in example.prefix:
            assert (
                writer.append(
                    event=event,
                    expected_predecessor_digest=event.predecessor_event_digest,
                ).outcome
                is repository.AppendOutcome.APPENDED
            )
        before: bytes = path.read_bytes()
        reader: sqlite_repository.SQLiteRunRepository = (
            sqlite_repository.SQLiteRunRepository(
                store=sqlite.SQLiteAtomicRevisionStore(database_path=path)
            )
        )
        with mock.patch.object(
            target=repository.RunRepository, attribute="append"
        ) as append:
            result: observations.RunObservation = replay.RunReplay(
                repository=reader
            ).replay(plan=example.plan, run_id=example.head.run_id)
            append.assert_not_called()
        assert path.read_bytes() == before
        assert type(result) is observations.SettledObservation
        assert result.state.marking == example.marking
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        retained: events.EventPayload = result.state.task_steps[
            0
        ].commit_event.payload
        assert type(retained) is events.TaskCommitted
        assert retained.admitted_outputs.output_references == (reference,)
        assert retained.firing_result.outputs[0].byte_length == 2

    @pytest.mark.parametrize(
        argnames="copies",
        argvalues=[
            pytest.param(1, id="empty-at-limit"),
            pytest.param(2, id="enabled-at-limit"),
        ],
    )
    def test__replay__exact_budget__classifies_before_exhaustion(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        copies: int,
    ) -> None:
        """An enabled Task at exhaustion differs from empty selection.

        Parameters
        ----------
        replay_examples, copies
            Each firing consumes one request. With two requests the terminal
            place is marked but another Task remains enabled at the limit.
        """
        progress: conftest.ReplayExample = (
            replay_examples.start(copies=copies, limit=1).request().commit()
        )
        complete: conftest.ReplayExample = progress.settle(
            kind=records.WorkflowPureResultKind.COMPLETED
        )
        exhausted: conftest.ReplayExample = progress.settle(
            kind=records.WorkflowPureResultKind.STEP_LIMIT_REACHED,
            details=failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.LIMIT,
                code="transition_limit_reached",
            ),
        )
        correct, wrong = (
            (complete, exhausted) if copies == 1 else (exhausted, complete)
        )
        result: observations.RunObservation = correct.observe()
        assert type(result) is observations.SettledObservation
        assert result.settlement == correct.head.payload
        assert result.state.marking_revision == 1
        assert wrong.observe() == observations.ErrorObservation(
            run_id=wrong.head.run_id, reason=observations.RunErrorReason.CORRUPT
        )
