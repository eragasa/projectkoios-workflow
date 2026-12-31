"""Shared reads are bound to the original key and repository, not leases."""

from __future__ import annotations

from unittest import mock

import pytest
from projectkoios.workflow.execution.pure.durable import replay, repository
from projectkoios.workflow.sdk.workflow import identities

from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestRunReplay:
    """Allow verification of one exact repository observation only."""

    def test__replay__snapshot__rejects_substitution_and_does_not_reload(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Changing the source or key cannot repurpose a checked read.

        Parameters
        ----------
        replay_examples
            One synthetic pending stream with a read-counting nominal port.
        """
        pending: conftest.ReplayExample = replay_examples.start().request()
        loaded: repository.RunLoadResult = repository.RunLoadResult(
            outcome=repository.LoadOutcome.LOADED, events=pending.prefix
        )
        source: conftest.SingleRead = conftest.SingleRead(result=loaded)
        other: conftest.SingleRead = conftest.SingleRead(result=loaded)
        run_id: identities.WorkflowRunIdentity = pending.head.run_id
        snapshot: replay.RunSnapshot = replay.RunSnapshot(
            repository=source, run_id=run_id
        )
        reader: replay.RunReplay = replay.RunReplay(repository=source)
        assert (
            reader.replay(plan=pending.plan, run_id=run_id, snapshot=snapshot)
            == pending.observe()
        )
        with pytest.raises(
            expected_exception=ValueError, match="another repository or run"
        ):
            reader.replay(
                plan=pending.plan,
                run_id=identities.WorkflowRunIdentity(value="other"),
                snapshot=snapshot,
            )
        with pytest.raises(
            expected_exception=ValueError, match="another repository or run"
        ):
            replay.RunReplay(repository=other).replay(
                plan=pending.plan, run_id=run_id, snapshot=snapshot
            )
        with pytest.raises(
            expected_exception=TypeError, match="exact run snapshot"
        ):
            reader.replay(
                plan=pending.plan,
                run_id=run_id,
                snapshot=mock.Mock(spec_set=replay.RunSnapshot),
            )
        assert source.loads == [run_id] and other.loads == []
        assert source.writes == other.writes == 0
