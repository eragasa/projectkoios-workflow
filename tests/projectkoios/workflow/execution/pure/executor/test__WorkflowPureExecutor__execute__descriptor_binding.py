"""Exercise compiler-selected SDK firing on the in-memory executor path."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import executor, records
from projectkoios.workflow.sdk import firing
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestWorkflowPureExecutor:
    """Keep the original owner and the compiler's complete declaration."""

    def test__execute__same_id_implementation_drift__never_invokes(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
    ) -> None:
        """A changed declaration is not an exception from a running owner.

        Parameters
        ----------
        pure_execution_fixture
            Compile a route and Task. Only the implementation revision changes
            between preflight and dispatch. No request may reach the hook.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile(workflow=fixture.routing_workflow())
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        initial: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        (adapter,) = fixture.runtimes(plan=root)
        selected: firing.WorkflowFirerDescriptor = (
            adapter.implementation_binding.firer_descriptor
        )
        changed: firing.WorkflowFirerDescriptor = dataclasses.replace(
            selected,
            implementation_identity=dataclasses.replace(
                selected.implementation_identity, value="other"
            ),
        )
        live: executor.WorkflowPureExecutor = executor.WorkflowPureExecutor(
            task_runtimes=(adapter,)
        )
        with (
            mock.patch.object(
                target=type(adapter.firer),
                attribute="descriptor",
                new_callable=mock.PropertyMock,
                side_effect=(selected, changed),
            ),
            pytest.raises(expected_exception=ValueError, match="deployment"),
        ):
            live.execute(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="drift"),
                initial_marking=initial,
            )
        assert not adapter.observed_requests

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param("missing-digest", id="missing-result-digest"),
            pytest.param("wrong-digest", id="substituted-result-digest"),
        ],
    )
    def test__execute__invalid_result_digest__never_admits_or_advances(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
        outcome: str,
    ) -> None:
        """Reject malformed successes before retaining inline Task history.

        Parameters
        ----------
        pure_execution_fixture, outcome
            Start at the Task input to exclude any routing revision. Only
            the digest of the correlated SDK success is damaged.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile(workflow=fixture.routing_workflow())
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        initial: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/intermediate"
        )
        (adapter,) = fixture.runtimes(plan=root, outcome=outcome)
        live: executor.WorkflowPureExecutor = executor.WorkflowPureExecutor(
            task_runtimes=(adapter,)
        )
        with mock.patch.object(
            target=type(adapter), attribute="admit_outputs"
        ) as admit:
            result: records.WorkflowPureExecutionResult = live.execute(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="bad-result"),
                initial_marking=initial,
            )
        assert len(adapter.observed_requests) == 1
        admit.assert_not_called()
        assert result.kind is records.WorkflowPureResultKind.FAILED
        assert result.failure_code == "owner_result_unsupported"
        assert result.final_state.marking == initial
        assert result.final_state.marking_revision == 0
        assert result.final_state.task_steps == ()

    def test__execute__captured_firer__does_not_reread_runtime(
        self,
        *,
        pure_execution_fixture: _support.PureExecutionFixture,
    ) -> None:
        """Use the preflighted instance for both Task occurrences.

        Parameters
        ----------
        pure_execution_fixture
            Two tokens select the same Task twice. The adapter permits one
            owner resolution, but the real checked SDK may dispatch twice.
        """
        fixture: _support.PureExecutionFixture = pure_execution_fixture
        closure, root = fixture.compile(workflow=fixture.routing_workflow())
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        initial: markings.CpnMarking = fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        initial = dataclasses.replace(
            initial,
            places=tuple(
                dataclasses.replace(place, tokens=place.tokens * 2)
                for place in initial.places
            ),
        )
        (adapter,) = fixture.runtimes(plan=root)
        live: executor.WorkflowPureExecutor = executor.WorkflowPureExecutor(
            task_runtimes=(adapter,)
        )
        with mock.patch.object(
            target=type(adapter),
            attribute="firer",
            new_callable=mock.PropertyMock,
            side_effect=(adapter.firer,),
        ) as captured:
            result: records.WorkflowPureExecutionResult = live.execute(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="capture"),
                initial_marking=initial,
            )
        captured.assert_called_once_with()
        assert result.kind is records.WorkflowPureResultKind.COMPLETED
        assert len(adapter.observed_requests) == 2
