"""Software verification of compiler-bound SDK roles without invoking a Task."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure import correlation, records, scheduler

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestTaskInvocationCorrelator:
    """Check binding provenance against independently compiled selections."""

    def test__transition_binding__changed_descriptor__rejects_substitution(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """A matching transition name does not identify the implementation.

        Parameters
        ----------
        pure_execution_fixture
            Compile the same source twice with different reason-code bounds.
            The original selection must match only the first compiler plan.
        """
        closure, root = pure_execution_fixture.compile()
        changed, _ = pure_execution_fixture.compile(allow_reason_codes=True)
        plan = pure_execution_fixture.admitted_plan(closure=closure)
        other = pure_execution_fixture.admitted_plan(closure=changed)
        marking = pure_execution_fixture.marking(
            plan=root, token_place_suffix="/request"
        )
        task = scheduler.SequentialCpnScheduler().decide_for_marking(
            plan=plan, marking=marking
        )
        assert type(task) is records.WorkflowPureTaskDecision
        alternative = other.task_binding(binding=task.selected_binding)
        assert alternative is not None
        assert alternative != task.implementation_binding
        correlator = correlation.TaskInvocationCorrelator()
        binding = correlator.transition_binding(plan=plan, decision=task)
        assert (
            binding.firer_identity
            == task.implementation_binding.firer_descriptor.identity
        )
        with pytest.raises(
            expected_exception=ValueError, match="compiler plan"
        ):
            correlator.transition_binding(plan=other, decision=task)
