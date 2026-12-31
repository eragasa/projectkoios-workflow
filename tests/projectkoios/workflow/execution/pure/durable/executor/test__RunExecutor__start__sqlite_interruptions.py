"""Verify RunExecutor.start across interrupted SQLite appends.

Software checks of local rollback and acknowledgement loss. No real owner,
power failure, production deployment or scientific validation is involved.
"""

from __future__ import annotations

import contextlib
import pathlib
import sqlite3
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    observations,
    repository,
)

from tests.projectkoios.workflow.execution.pure.durable import restart

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )


class TestRunExecutor:
    """Count start's operations and compare them with reopened storage."""

    @pytest.mark.parametrize(
        argnames="fault",
        argvalues=[
            pytest.param("rollback", id="rollback-after-insert"),
            pytest.param("before", id="unapplied-commit"),
            pytest.param("after", id="lost-commit-acknowledgement"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="ordinal",
        argvalues=[
            pytest.param(0, id="admission"),
            pytest.param(1, id="task-request"),
            pytest.param(2, id="task-commit"),
            pytest.param(3, id="settlement"),
        ],
    )
    def test__start__interrupted_append__observes_without_retry(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
        ordinal: int,
        fault: str,
    ) -> None:
        """Check actual retention and calls on both sides of COMMIT.

        Parameters
        ----------
        replay_examples, tmp_path
            One compiled Task, real run file and independent body admission.
        ordinal, fault
            Interrupt one event only. A new call must complete the run without
            a second admission insert, even if only the receipt survived.
        """
        files, end = restart.RunFiles.payload_run(
            root=tmp_path, histories=replay_examples
        )
        start: restart.LiveRun = restart.LiveRun(files=files)
        start.store.target = ordinal
        start.store.fault = fault
        observed: observations.RunObservation = start.start()
        expected: list[str] = [
            "load",
            "deployment",
            "deployment",
            "run_started",
        ]
        if ordinal >= 1:
            expected.extend(("inputs", "task_requested"))
        if ordinal >= 2:
            expected.extend(("invoke", "admit", "insert", "task_committed"))
        if ordinal == 3:
            expected.append("run_settled")
        expected.append(fault)
        if fault != "rollback":
            expected.append("load")
        assert start.trace == expected
        assert len(start.active.owner.requests) == int(ordinal >= 2)
        retained: int = ordinal + int(fault == "after")
        if fault == "rollback":
            assert observed == observations.WorkflowDurablePureError(
                run_id=end.head.run_id,
                reason=observations.RunErrorReason.STORAGE,
            )
        elif fault == "before":
            assert observed == observations.WorkflowDurablePureIndeterminate(
                run_id=end.head.run_id
            )
        elif ordinal == 3:
            assert type(observed) is observations.WorkflowDurablePureSettled
            assert observed.head == end.head
        else:
            assert type(observed) is observations.WorkflowDurablePureInProgress
            assert observed.head == end.prefix[ordinal]
            assert observed.pending_request == (
                end.prefix[1] if ordinal == 1 else None
            )

        # Reading only the reachable head would miss an orphaned revision.
        prefix: tuple[events.RunEvent, ...] = end.prefix[:retained]
        with contextlib.closing(
            thing=sqlite3.connect(
                database=f"{files.path.as_uri()}?mode=ro", uri=True
            )
        ) as reader:
            assert tuple(
                reader.execute("SELECT payload FROM revisions ORDER BY rowid")
            ) == tuple((item.to_json(),) for item in prefix)
            assert tuple(
                reader.execute("SELECT revision_identity FROM heads")
            ) == (((prefix[-1].digest.value,),) if retained else ())
        receipts: tuple[restart.ReceiptRow, ...] = files.ledger.rows()
        assert len(receipts) == int(ordinal >= 2)
        resumed: restart.LiveRun = restart.LiveRun(files=files)
        if retained:
            assert files.prefix() == prefix
            result: observations.RunObservation = resumed.resume()
        else:
            assert (
                resumed.store.actual.load(run_id=end.head.run_id).outcome
                is repository.LoadOutcome.ABSENT
            )
            result = resumed.start()
        assert type(result) is observations.WorkflowDurablePureSettled
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        assert files.prefix() == end.prefix
        assert resumed.trace.count("invoke") == int(retained < 3)
        assert resumed.trace.count("lookup:found") == int(
            retained == 2 and ordinal == 2
        )
        assert resumed.trace.count("lookup:absent") == int(
            retained == 2 and ordinal == 1
        )
        assert resumed.trace.count("insert") == int(not receipts)
        assert resumed.trace.count("repeat") == int(
            retained == 2 and ordinal == 2
        )
        assert len(files.ledger.rows()) == 1
        if receipts:
            assert files.ledger.rows() == receipts
