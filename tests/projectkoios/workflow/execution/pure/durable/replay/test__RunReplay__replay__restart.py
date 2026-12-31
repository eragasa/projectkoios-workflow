"""Verify RunReplay.replay at every retained SQLite prefix of a synthetic run.

Software checks only, without real owners, power-loss guarantees, production
adoption or scientific validation.
"""

from __future__ import annotations

import pathlib
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    observations,
    replay,
    repository,
)
from projectkoios.workflow.sdk import firing

from tests.projectkoios.workflow.execution.pure.durable import restart

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )


class TestRunReplay:
    """Prove replay neither resumes work nor resolves admitted bodies."""

    @pytest.mark.parametrize(
        argnames=("ordinal", "revision", "steps", "pending"),
        argvalues=[
            pytest.param(0, 0, 0, False, id="admitted"),
            pytest.param(1, 1, 0, False, id="first-route"),
            pytest.param(2, 2, 0, False, id="second-route"),
            pytest.param(3, 2, 0, True, id="first-pending"),
            pytest.param(4, 3, 1, False, id="first-committed"),
            pytest.param(5, 3, 1, True, id="second-pending"),
            pytest.param(6, 4, 2, False, id="final-before-settlement"),
            pytest.param(7, 4, 2, False, id="settled-at-limit"),
        ],
    )
    def test__replay__process_exit_after_commit__reads_only_that_prefix(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
        ordinal: int,
        revision: int,
        steps: int,
        pending: bool,
    ) -> None:
        """Observe SQLite after the worker exits without returning the ack.

        Parameters
        ----------
        replay_examples, tmp_path
            A two-token net with two priority routes and two Task occurrences.
            Run the real executor in a child, not the example history builder.
        ordinal, revision, steps, pending
            Cut after the given event. Literal counters distinguish routing,
            confirmed requests, committed Tasks and settlement.
        """
        start: examples.ReplayExample = replay_examples.start(
            routing=True, copies=2
        )
        files: restart.RunFiles = restart.RunFiles.prepare(
            root=tmp_path, example=start
        )
        files.interrupt(ordinal=ordinal)
        first: examples.ReplayExample = start.route()
        second: examples.ReplayExample = first.route()
        one: examples.ReplayExample = second.request().commit()
        two: examples.ReplayExample = one.request().commit()
        end: examples.ReplayExample = two.settle(
            kind=records.WorkflowPureResultKind.COMPLETED
        )
        prefix: tuple[events.RunEvent, ...] = files.prefix()
        assert prefix == end.prefix[: ordinal + 1]
        assert len(files.ledger.rows()) == steps
        before: bytes = files.path.read_bytes()
        authority: bytes = files.ledger.path.read_bytes()
        calls: list[str] = []
        reader: restart.ObservedRuns = restart.ObservedRuns(
            path=files.path, trace=calls
        )
        with (
            mock.patch.object(
                target=repository.RunRepository, attribute="append"
            ) as append,
            mock.patch.object(target=firing.Firer, attribute="fire") as invoke,
            mock.patch.object(
                target=restart.RetainedRuntime,
                attribute="materialize_inputs_replay_safely",
            ) as inputs,
            mock.patch.object(
                target=restart.RetainedRuntime,
                attribute="admit_success_idempotently",
            ) as admit,
            mock.patch.object(
                target=restart.RetainedRuntime, attribute="lookup_admission"
            ) as lookup,
            mock.patch.object(
                target=restart.ReceiptLedger, attribute="open"
            ) as resolve,
        ):
            observed: observations.RunObservation = replay.RunReplay(
                repository=reader
            ).replay(plan=start.plan, run_id=start.head.run_id)
            for port in (append, invoke, inputs, admit, lookup, resolve):
                port.assert_not_called()
        assert calls == ["load"]
        assert files.path.read_bytes() == before
        assert files.ledger.path.read_bytes() == authority
        if ordinal == 7:
            assert type(observed) is observations.WorkflowDurablePureSettled
            assert (
                observed.settlement.result_kind
                is records.WorkflowPureResultKind.COMPLETED
            )
        else:
            assert type(observed) is observations.WorkflowDurablePureInProgress
            assert observed.pending_request == (prefix[-1] if pending else None)
        assert observed.head == prefix[-1]
        assert observed.state.marking_revision == revision
        assert observed.state.next_task_step_ordinal == steps
        assert (
            observed.state.marking
            == (start, first, second, one, two)[revision].marking
        )
        assert (
            tuple(step.commit_event for step in observed.state.task_steps)
            == prefix[4::2]
        )
