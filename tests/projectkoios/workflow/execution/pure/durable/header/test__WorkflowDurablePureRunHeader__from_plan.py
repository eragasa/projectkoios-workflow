"""Software verification of WorkflowDurablePureRunHeader plan admission.

The compiler fixture exercises real owner records but no Task invocation,
operational recovery or scientific validation.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.compilation import execution_plan
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import header
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support


class TestWorkflowDurablePureRunHeader:
    """Capture compiler-owned commitments without inventing a second plan."""

    def test__from_plan__compiler_root__binds_admitted_inputs(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Compare header commitments with the independently compiled source.

        Parameters
        ----------
        pure_execution_fixture
            Synthetic compiler support supplying a complete empty marking.

        Notes
        -----
        The upper transition limit is inclusive. Identity checks use the
        compiler's public objects, not a second header or a production hash.
        """
        closure: execution_plan.WorkflowExecutionPlanClosure
        root: execution_plan.WorkflowExecutionPlan
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix=None
        )
        value: header.WorkflowDurablePureRunHeader = (
            header.WorkflowDurablePureRunHeader.from_plan(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="trial"),
                initial_marking=marking,
                maximum_transition_count=100_000,
            )
        )
        assert value.run_identity.value == "trial"
        assert value.closure_identity == closure.identity
        assert value.root_identity == closure.root_execution_plan_identity
        assert value.plan_identity == root.identity
        assert (
            value.definition_identity == root.compiled_cpn_definition.identity
        )
        assert (
            value.execution_profile_identity
            == root.cpn_execution_profile.identity
        )
        assert value.terminal_place_names == plan.terminal_place_names
        assert value.initial_marking == marking
        assert value.maximum_transition_count == 100_000

    def test__from_plan__incomplete_marking__rejects_missing_place(
        self, *, pure_execution_fixture: _support.PureExecutionFixture
    ) -> None:
        """Reject an incomplete marking even with the right definition name.

        Parameters
        ----------
        pure_execution_fixture
            Compiler support for a net with nonterminal places.

        Notes
        -----
        Keeping only terminal places defeats a membership-only check. The
        definition-relative validator must report the missing places instead.
        """
        closure: execution_plan.WorkflowExecutionPlanClosure
        root: execution_plan.WorkflowExecutionPlan
        closure, root = pure_execution_fixture.compile()
        plan: records.WorkflowPurePlan = pure_execution_fixture.admitted_plan(
            closure=closure
        )
        marking: markings.CpnMarking = pure_execution_fixture.marking(
            plan=root, token_place_suffix=None
        )
        terminals: tuple[markings.CpnPlaceMarking, ...] = tuple(
            p
            for p in marking.places
            if p.place_name in plan.terminal_place_names
        )
        assert 0 < len(terminals) < len(marking.places)
        with pytest.raises(expected_exception=ValueError, match="definition"):
            header.WorkflowDurablePureRunHeader.from_plan(
                plan=plan,
                run_identity=identities.WorkflowRunIdentity(value="trial"),
                initial_marking=dataclasses.replace(marking, places=terminals),
                maximum_transition_count=1,
            )
