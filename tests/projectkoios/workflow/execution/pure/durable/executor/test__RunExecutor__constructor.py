"""Durable actions require concrete inheritance, not reported classes."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.workflow.execution.pure import executor as inline
from projectkoios.workflow.execution.pure.durable import (
    executor,
    repository,
    runtime,
)

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable.executor import (
        conftest,
    )


class TestRunExecutor:
    """Reject substitutes without consulting storage or an owner."""

    def test__constructor__reported_repository__does_not_inherit_checks(
        self,
    ) -> None:
        """An ABC-shaped mock does not supply checked load and append."""
        store: mock.Mock = mock.Mock(spec_set=repository.RunRepository)
        assert isinstance(store, repository.RunRepository)
        with pytest.raises(expected_exception=TypeError, match="RunRepository"):
            executor.RunExecutor(repository=store)
        assert not store.mock_calls

    def test__constructor__reported_runtime__not_a_durable_deployment(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Require a real durable ABC extending all inline obligations.

        Parameters
        ----------
        execution_cases
            A nominal repository with a visible operation log.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        assert issubclass(
            runtime.DurableTaskRuntime, inline.WorkflowPureTaskRuntime
        )
        assert inspect.isabstract(object=runtime.DurableTaskRuntime)
        assert runtime.DurableTaskRuntime.__abstractmethods__ == {
            "implementation_binding",
            "firer",
            "materialize_inputs",
            "admit_outputs",
            "lookup_admission",
            "materialize_inputs_replay_safely",
            "admit_success_idempotently",
        }
        adapter: mock.Mock = mock.Mock(spec_set=runtime.DurableTaskRuntime)
        assert isinstance(adapter, runtime.DurableTaskRuntime)
        with pytest.raises(
            expected_exception=TypeError, match="DurableTaskRuntime"
        ):
            executor.RunExecutor(
                repository=case.store, task_runtimes=(adapter,)
            )
        assert not adapter.mock_calls and not case.store.trace
