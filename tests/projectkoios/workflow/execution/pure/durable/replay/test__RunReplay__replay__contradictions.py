"""Structurally accepted counterexamples must never expose a partial fold."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    firing,
    header,
    observations,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import identities as sdk_ids
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.workflow import identities as workflow_ids

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestRunReplay:
    """Change semantic commitments and regenerate the containing digests."""

    def _require_corrupt(self, *, example: conftest.ReplayExample) -> None:
        """Confirm structural acceptance but no workflow-state claim.

        Parameters
        ----------
        example
            Re-linked candidate history with one contradiction.
        """
        result: observations.RunObservation = example.observe()
        assert type(result) is observations.ErrorObservation
        assert result.reason is observations.RunErrorReason.CORRUPT
        assert set(result.to_dict()) == {"outcome", "run_identity", "reason"}

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("policy", id="changed-terminal-policy"),
            pytest.param("plan", id="different-compiler-root"),
        ],
    )
    def test__replay__changed_admission__returns_conflict(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Distinguish a different caller plan from damaged stored evidence.

        Parameters
        ----------
        replay_examples, change
            One unchanged stream, with a caller changing only terminal places
            or supplying a distinct compiled workflow under the same run key.
        """
        start: conftest.ReplayExample = replay_examples.start()
        plan: records.WorkflowPurePlan = (
            dataclasses.replace(
                start.plan,
                terminal_place_names=(start.marking.places[0].place_name,),
            )
            if change == "policy"
            else replay_examples.start(routing=True).plan
        )
        result: observations.RunObservation = dataclasses.replace(
            start, plan=plan
        ).observe()
        assert type(result) is observations.ConflictObservation
        assert result.to_dict() == {
            "outcome": "conflict",
            "run_identity": "compact-parity",
        }
        assert type(result).from_json(wire=result.to_json()) == result

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("place", id="same-definition-name-incomplete-marking"),
            pytest.param(
                "definition", id="same-closure-contradictory-definition"
            ),
        ],
    )
    def test__replay__false_header__checks_full_admission(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """A consistent header hash does not certify compiler provenance.

        Parameters
        ----------
        replay_examples, change
            Omit a nonterminal place or substitute another real definition ID
            without changing the admitted root and closure.
        """
        start: conftest.ReplayExample = replay_examples.start()
        admission: events.EventPayload = start.head.payload
        assert type(admission) is header.RunHeader
        if change == "place":
            partial: markings.CpnMarking = dataclasses.replace(
                start.marking, places=start.marking.places[1:]
            )
            altered: header.RunHeader = dataclasses.replace(
                admission, initial_marking=partial
            )
        else:
            other: events.EventPayload = replay_examples.start(
                routing=True
            ).head.payload
            assert type(other) is header.RunHeader
            altered = dataclasses.replace(
                admission, definition_id=other.definition_id
            )
        event: events.RunEvent = dataclasses.replace(
            start.head, payload=altered, run_header_digest=altered.digest
        )
        self._require_corrupt(
            example=dataclasses.replace(start, prefix=(event,))
        )

    @pytest.mark.parametrize(
        argnames="copies",
        argvalues=[
            pytest.param(0, id="quiescent"),
            pytest.param(1, id="enabled-task"),
        ],
    )
    def test__replay__false_completion__requires_empty_selection_and_terminal(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        copies: int,
    ) -> None:
        """Reject an internally consistent false completion at revision zero.

        Parameters
        ----------
        replay_examples, copies
            Neither an empty net nor a live request marks the result place.
        """
        start: conftest.ReplayExample = replay_examples.start(copies=copies)
        self._require_corrupt(
            example=start.settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        if copies == 0:
            result: observations.RunObservation = start.settle(
                kind=records.WorkflowPureResultKind.QUIESCENT
            ).observe()
            assert type(result) is observations.SettledObservation
            assert (
                result.settlement.result_kind
                is records.WorkflowPureResultKind.QUIESCENT
            )

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("context", id="changed-attempt-id"),
            pytest.param("binding", id="changed-transition-binding"),
            pytest.param("firer", id="changed-firer"),
            pytest.param("implementation", id="changed-implementation"),
            pytest.param("inputs", id="undeclared-input"),
            pytest.param("marking", id="same-label-no-enabled-task"),
        ],
    )
    def test__replay__unanswered_request__requires_exact_compiler_selection(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """Check even the last request, before it can authorize recovery.

        Parameters
        ----------
        replay_examples, change
            Rebuild SDK and envelope digests after a single substitution. For
            the stale case, attach a real request to an empty same-ID marking.
        """
        start: conftest.ReplayExample = replay_examples.start()
        request: events.EventPayload = start.request().head.payload
        assert type(request) is firing.TaskRequested
        context: sdk.WorkflowOccurrenceContext = request.context
        binding: sdk_ids.WorkflowTransitionBindingIdentity = (
            request.binding_digest
        )
        firer: sdk_ids.WorkflowFirerIdentity = request.firer_id
        implementation: workflow_ids.WorkflowTaskImplementationBindingIdentity
        implementation = request.implementation_binding_id
        if change == "context":
            context = dataclasses.replace(
                context,
                attempt_identity=dataclasses.replace(
                    context.attempt_identity, value="other"
                ),
            )
        elif change == "binding":
            binding = dataclasses.replace(binding, value="f" * 64)
        elif change == "firer":
            firer = dataclasses.replace(firer, value="other")
        elif change == "implementation":
            other: events.EventPayload = (
                replay_examples.start(routing=True)
                .route()
                .request()
                .head.payload
            )
            assert type(other) is firing.TaskRequested
            implementation = other.implementation_binding_id
            assert implementation != request.implementation_binding_id
        elif change == "marking":
            empty: conftest.ReplayExample = replay_examples.start(copies=0)
            assert start.marking.identifier == empty.marking.identifier
            start = empty
        inputs: tuple[payloads.WorkflowInlinePayload, ...] = (
            (replay_examples.fixture.output_payload(),)
            if change == "inputs"
            else ()
        )
        replacement: firing.TaskRequested = firing.TaskRequested.from_request(
            task_step_ordinal=0,
            implementation_binding_id=implementation,
            request=sdk.WorkflowFiringRequest(
                context=context,
                binding_identity=binding,
                firer_identity=firer,
                inputs=inputs,
            ),
        )
        self._require_corrupt(
            example=start.extend(
                kind=events.EventKind.TASK_REQUESTED, payload=replacement
            )
        )

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("binding", id="wrong-routing-binding"),
            pytest.param("selection", id="wrong-routing-selection"),
            pytest.param("route", id="wrong-routing-firing"),
            pytest.param("route-mark", id="wrong-routing-successor"),
            pytest.param("task", id="wrong-task-firing"),
            pytest.param("task-mark", id="wrong-task-successor"),
            pytest.param("external", id="wrong-output-transition"),
        ],
    )
    def test__replay__forged_commit__rejects_entire_loaded_history(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        change: str,
    ) -> None:
        """A digest-consistent head can contradict actual CPN refiring.

        Parameters
        ----------
        replay_examples, change
            Corrupt one field in a route or the subsequent Task commit. A
            verified earlier route alone must not escape as in-progress.
        """
        routed: conftest.ReplayExample = replay_examples.start(
            routing=True
        ).route()
        route: events.EventPayload = routed.head.payload
        assert type(route) is events.RoutingCommitted
        example: conftest.ReplayExample = routed
        changed: events.RoutingCommitted | events.TaskCommitted
        if change == "binding":
            changed = dataclasses.replace(
                route,
                selected_binding=dataclasses.replace(
                    route.selected_binding, variables=()
                ),
            )
        elif change == "selection":
            changed = dataclasses.replace(
                route,
                selection_digest=dataclasses.replace(
                    route.selection_digest, value="e" * 64
                ),
            )
        elif change == "route":
            changed = dataclasses.replace(
                route,
                firing_digest=dataclasses.replace(
                    route.firing_digest, value="d" * 64
                ),
            )
        elif change == "route-mark":
            changed = dataclasses.replace(
                route,
                successor_marking_identifier=dataclasses.replace(
                    route.successor_marking_identifier, value="other"
                ),
            )
        else:
            example = routed.request().commit()
            commit: events.EventPayload = example.head.payload
            assert type(commit) is events.TaskCommitted
            if change == "task":
                changed = dataclasses.replace(
                    commit, firing_digest=route.firing_digest
                )
            elif change == "task-mark":
                changed = dataclasses.replace(
                    commit,
                    successor_marking_identifier=route.successor_marking_identifier,
                )
            else:
                changed = dataclasses.replace(
                    commit,
                    admitted_outputs=dataclasses.replace(
                        commit.admitted_outputs,
                        external_output_binding=route.selected_binding,
                    ),
                )
        replacement: events.RunEvent = dataclasses.replace(
            example.head, payload=changed
        )
        assert replacement.digest != example.head.digest
        self._require_corrupt(
            example=dataclasses.replace(
                example, prefix=(*example.prefix[:-1], replacement)
            )
        )

    def test__replay__omitted_output__rejects_correlated_nominal_success(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
    ) -> None:
        """Check the selected output role beyond digest and reference counts.

        Parameters
        ----------
        replay_examples
            Real payload-result plan with an empty nominal success. The
            admission and CPN commit agree with the summary, not the contract.
        """
        self._require_corrupt(
            example=replay_examples.start(payload_result=True)
            .request()
            .commit()
        )
