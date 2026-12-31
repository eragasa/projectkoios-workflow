"""Exercise scheduling priority, cycles and exact CPN failure commitments."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest import mock

from projectkoios.petrinet.cpn import definitions, expressions
from projectkoios.petrinet.cpn.firing.result import record as firing_result
from projectkoios.petrinet.cpn.place import name as place_name
from projectkoios.petrinet.cpn.selection.result import record as selection
from projectkoios.workflow.execution.pure import firing, records, scheduler
from projectkoios.workflow.execution.pure.durable import failures, observations
from projectkoios.workflow.sdk.task import source as task_source

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestRunReplay:
    """Change authored net behavior before compilation, never a plan binding."""

    def test__replay__routing_cycle__counts_commits_not_graph_size(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Route the request back to its own place for three firings.

        Parameters
        ----------
        replay_examples
            The source has only two transitions. With no intermediate token
            its Task never runs, and a selection remains after the third route.
        """
        source: task_source.Workflow = (
            replay_examples.fixture.routing_workflow()
        )
        net: definitions.CpnDefinition = source.fragment.definition
        request: place_name.CpnPlaceName = next(
            a.place_name for a in net.arcs if a.name.value == "consume-request"
        )
        cycle: definitions.CpnDefinition = dataclasses.replace(
            net,
            arcs=tuple(
                dataclasses.replace(a, place_name=request)
                if a.name.value == "produce-intermediate"
                else a
                for a in net.arcs
            ),
        )
        source = dataclasses.replace(
            source,
            fragment=dataclasses.replace(source.fragment, definition=cycle),
        )
        start: conftest.ReplayExample = replay_examples.start(
            source=source, limit=3
        )
        end: conftest.ReplayExample = (
            start.route()
            .route()
            .route()
            .settle(
                kind=records.WorkflowPureResultKind.STEP_LIMIT_REACHED,
                details=failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.LIMIT,
                    code="transition_limit_reached",
                ),
            )
        )
        result: observations.RunObservation = end.observe()
        assert type(result) is observations.SettledObservation
        assert result.state.marking.places == start.marking.places
        assert result.state.marking.identifier != start.marking.identifier
        assert result.state.marking_revision == 3
        assert result.state.task_steps == ()
        assert result.settlement.failure_code == "transition_limit_reached"

    def test__replay__isolated_token__requires_deadlock(
        self, *, replay_examples: conftest.ReplayExamples
    ) -> None:
        """Require a nonempty marking with no enabled work to be deadlocked.

        Parameters
        ----------
        replay_examples
            Unconnected ready place with one token, not a terminal result.
        """
        start: conftest.ReplayExample = replay_examples.start(
            token_place="/ready"
        )
        outcome: observations.RunObservation = start.settle(
            kind=records.WorkflowPureResultKind.DEADLOCKED
        ).observe()
        assert type(outcome) is observations.SettledObservation
        assert (
            outcome.settlement.result_kind
            is records.WorkflowPureResultKind.DEADLOCKED
        )
        assert start.settle(
            kind=records.WorkflowPureResultKind.QUIESCENT
        ).observe() == observations.ErrorObservation(
            run_id=start.head.run_id, reason=observations.RunErrorReason.CORRUPT
        )

    def test__replay__guard_failure_at_limit__requires_enablement_evidence(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """A failed comparison on the successor precedes budget classification.

        Parameters
        ----------
        replay_examples
            One route exhausts the budget. Only then is the Task guard
            evaluated: a NONE control value cannot be ordered against itself.
        """
        source: task_source.Workflow = (
            replay_examples.fixture.routing_workflow()
        )
        net: definitions.CpnDefinition = source.fragment.definition
        arc: definitions.CpnArcDefinition = next(
            a for a in net.arcs if a.name.value == "produce-intermediate"
        )
        assert arc.output_inscription is not None
        value: expressions.CpnValueExpression = (
            arc.output_inscription.templates[0].value_expression
        )
        guard: expressions.CpnGuardExpression = expressions.CpnGuardExpression(
            operator=expressions.CpnGuardOperator.LESS_THAN,
            left=value,
            right=value,
        )
        changed: definitions.CpnDefinition = dataclasses.replace(
            net,
            transitions=tuple(
                dataclasses.replace(t, guard=guard)
                if t.name.value == "run"
                else t
                for t in net.transitions
            ),
        )
        source = dataclasses.replace(
            source,
            fragment=dataclasses.replace(source.fragment, definition=changed),
        )
        routed: conftest.ReplayExample = replay_examples.start(
            source=source, limit=1
        ).route()
        failed: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=routed.plan, marking=routed.marking
            )
        )
        assert type(failed) is records.WorkflowPureSchedulingFailed
        assert failed.code == "enablement:guard_evaluation_failed"
        details: failures.ExecutionFailureDetails = (
            failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.ENABLEMENT,
                code="enablement:guard_evaluation_failed",
                enablement_digest=failed.enablement_result.identity,
            )
        )
        result: observations.RunObservation = routed.settle(
            kind=records.WorkflowPureResultKind.FAILED, details=details
        ).observe()
        assert type(result) is observations.SettledObservation
        assert result.settlement.failure_details == details
        assert result.state.marking_revision == 1
        corrupt: observations.ErrorObservation = observations.ErrorObservation(
            run_id=routed.head.run_id,
            reason=observations.RunErrorReason.CORRUPT,
        )
        assert (
            routed.settle(
                kind=records.WorkflowPureResultKind.STEP_LIMIT_REACHED,
                details=failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.LIMIT,
                    code="transition_limit_reached",
                ),
            ).observe()
            == corrupt
        )
        substituted: failures.ExecutionFailureDetails = dataclasses.replace(
            details,
            enablement_digest=dataclasses.replace(
                failed.enablement_result.identity, value="e" * 64
            ),
        )
        assert (
            routed.settle(
                kind=records.WorkflowPureResultKind.FAILED, details=substituted
            ).observe()
            == corrupt
        )

    def test__replay__routing_failure__refires_before_accepting_code(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """An anonymous control value cannot be used as a token identifier.

        Parameters
        ----------
        replay_examples
            Authored route with an ill-typed output expression. Preserve the
            predecessor and reject a different valid firing code or digest.
        """
        source: task_source.Workflow = (
            replay_examples.fixture.routing_workflow()
        )
        net: definitions.CpnDefinition = source.fragment.definition
        arc: definitions.CpnArcDefinition = next(
            a for a in net.arcs if a.name.value == "produce-intermediate"
        )
        inscription: expressions.CpnOutputInscription | None = (
            arc.output_inscription
        )
        assert inscription is not None
        (template,) = inscription.templates
        invalid: expressions.CpnTokenTemplate = dataclasses.replace(
            template, token_identifier_expression=template.value_expression
        )
        replacement: definitions.CpnArcDefinition = dataclasses.replace(
            arc,
            output_inscription=dataclasses.replace(
                inscription, templates=(invalid,)
            ),
        )
        changed: definitions.CpnDefinition = dataclasses.replace(
            net, arcs=tuple(replacement if a == arc else a for a in net.arcs)
        )
        source = dataclasses.replace(
            source,
            fragment=dataclasses.replace(source.fragment, definition=changed),
        )
        start: conftest.ReplayExample = replay_examples.start(source=source)
        route: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=start.plan, marking=start.marking
            )
        )
        assert type(route) is records.WorkflowPureRoutingDecision
        failed: firing_result.CpnFiringResult = (
            firing.PureTransitionFirer().fire_selected(
                plan=start.plan, marking=start.marking, decision=route
            )
        )
        assert failed.failure is not None
        assert failed.failure.code.value == "output_evaluation_failed"
        details: failures.ExecutionFailureDetails = (
            failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.ROUTING,
                code="routing_firing:output_evaluation_failed",
                firing_digest=failed.identity,
            )
        )
        result: observations.RunObservation = start.settle(
            kind=records.WorkflowPureResultKind.FAILED, details=details
        ).observe()
        assert type(result) is observations.SettledObservation
        assert result.state.marking == start.marking
        assert result.state.marking_revision == 0
        for wrong in (
            dataclasses.replace(
                details, code="routing_firing:token_identifier_collision"
            ),
            dataclasses.replace(
                details,
                firing_digest=dataclasses.replace(
                    failed.identity, value="a" * 64
                ),
            ),
        ):
            assert start.settle(
                kind=records.WorkflowPureResultKind.FAILED, details=wrong
            ).observe() == observations.ErrorObservation(
                run_id=start.head.run_id,
                reason=observations.RunErrorReason.CORRUPT,
            )

    def test__replay__injected_selection_failure__checks_exact_digest(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Exercise the scheduler boundary, not a real selector malfunction.

        Parameters
        ----------
        replay_examples
            A valid Task selection provides the enablement. Inject a closed
            failure for that enablement to isolate replay's selection branch.
        """
        start: conftest.ReplayExample = replay_examples.start()
        task: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=start.plan, marking=start.marking
            )
        )
        assert type(task) is records.WorkflowPureTaskDecision
        failed: selection.CpnSelectionResult = dataclasses.replace(
            task.selection_result,
            selected_binding=None,
            outcome=selection.CpnSelectionOutcomeKind.FAILURE,
            failure_code=selection.CpnSelectionFailureCode.DEFINITION_MISMATCH,
        )
        decision: records.WorkflowPureSchedulingFailed = (
            records.WorkflowPureSchedulingFailed(
                code="selection:failure:definition_mismatch",
                enablement_result=task.enablement_result,
                selection_result=failed,
            )
        )
        details: failures.ExecutionFailureDetails = (
            failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.SELECTION,
                code=decision.code,
                selection_digest=failed.identity,
            )
        )
        with mock.patch.object(
            target=scheduler.SequentialCpnScheduler,
            attribute="decide_for_marking",
            return_value=decision,
        ):
            result: observations.RunObservation = start.settle(
                kind=records.WorkflowPureResultKind.FAILED, details=details
            ).observe()
            assert type(result) is observations.SettledObservation
            assert result.settlement.failure_details == details
            wrong: failures.ExecutionFailureDetails = dataclasses.replace(
                details, selection_digest=task.selection_result.identity
            )
            assert start.settle(
                kind=records.WorkflowPureResultKind.FAILED, details=wrong
            ).observe() == observations.ErrorObservation(
                run_id=start.head.run_id,
                reason=observations.RunErrorReason.CORRUPT,
            )
