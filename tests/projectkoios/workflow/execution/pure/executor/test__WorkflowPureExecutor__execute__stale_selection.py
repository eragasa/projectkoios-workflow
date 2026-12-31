"""Software verification of the pre-invocation guard, not durable replay.

Force stale evidence at the in-memory scheduler adapter only. No external
owner, stored history or deployment participates.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import executor, records, scheduler
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestWorkflowPureExecutor:
    """Require fresh selection evidence before the first runtime operation."""

    def test__execute__stale_task__stops_before_input_materialization(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Reject a previously enabled Task on an empty same-ID marking.

        Parameters
        ----------
        pure_execution_fixture
            Compile a synthetic net and select its Task with one request token.
            Inject that real decision for an empty marking. The marking-based
            scheduler and correlator remain real; neither input authority nor
            the synthetic Firer may be called before the error is reported.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile()
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        enabled: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        empty: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix=None
        )
        assert enabled.identifier == empty.identifier
        policy: scheduler.SequentialCpnScheduler = (
            scheduler.SequentialCpnScheduler()
        )
        stale: records.WorkflowPureSchedulingDecision = (
            policy.decide_for_marking(plan=plan, marking=enabled)
        )
        assert type(stale) is records.WorkflowPureTaskDecision
        assert (
            type(policy.decide_for_marking(plan=plan, marking=empty))
            is records.WorkflowPureSettledDecision
        )
        runtimes: tuple[_support.PureExecutionFixtureRuntime, ...] = (
            fixture.runtimes(plan=root)
        )
        live: executor.WorkflowPureExecutor = executor.WorkflowPureExecutor(
            task_runtimes=runtimes
        )
        with (
            mock.patch.object(
                target=scheduler.SequentialCpnScheduler,
                attribute="execute",
                return_value=stale,
            ),
            mock.patch.object(
                target=type(runtimes[0]),
                attribute="materialize_inputs",
                return_value=(),
            ) as materialize,
            pytest.raises(
                expected_exception=ValueError, match="another marking"
            ),
        ):
            live.execute(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="stale"),
                initial_marking=empty,
            )
        materialize.assert_not_called()
        assert all(not runtime.observed_requests for runtime in runtimes)
