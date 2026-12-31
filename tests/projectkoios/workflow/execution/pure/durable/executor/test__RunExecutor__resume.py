"""Explicit continuation from verified synthetic histories, not crash replay."""

from __future__ import annotations

import dataclasses
import hashlib
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn import markings
from projectkoios.workflow.compilation import (
    execution_plan,
    workflow_compiler,
)
from projectkoios.workflow.compilation import (
    implementation_selections as selections,
)
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    executor,
    firing,
    observations,
    repository,
    runtime,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.cpn import port as cpn_port
from projectkoios.workflow.sdk.task import payloads as task_payloads
from projectkoios.workflow.sdk.task import source as task_source
from projectkoios.workflow.sdk.task.boundary import records as ports

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure import _support
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )
    from tests.projectkoios.workflow.execution.pure.durable.executor import (
        conftest,
    )


class TestRunExecutor:
    """Only the current pending request can reach lookup and reinvocation."""

    @pytest.mark.parametrize(
        argnames="damage",
        argvalues=[
            pytest.param("missing", id="missing-events-slot"),
            pytest.param("empty", id="empty-loaded-history"),
            pytest.param("link", id="rehashed-broken-interior-link"),
            pytest.param("digest", id="stale-head-digest"),
        ],
    )
    def test__resume__damaged_load__stops_before_deployment(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        damage: str,
    ) -> None:
        """Do not run a Task after a damaged repository response.

        Parameters
        ----------
        execution_cases, damage
            Two legal routes precede the first Task. Change the returned
            record after construction, not the retained history. A semantic
            refiring alone cannot detect every broken structural link.
        """
        history: examples.ReplayExample = (
            execution_cases.histories.start(routing=True, copies=2)
            .route()
            .route()
        )
        case: conftest.ExecutionCase = execution_cases.create(example=history)
        case.store.prefix = history.prefix
        reply: repository.RunLoadResult = repository.RunLoadResult(
            outcome=repository.LoadOutcome.LOADED, events=history.prefix
        )
        if damage == "missing":
            object.__delattr__(reply, "events")
        elif damage == "empty":
            object.__setattr__(reply, "events", ())
        elif damage == "link":
            first: events.RunEvent = dataclasses.replace(
                history.prefix[1],
                predecessor_event_digest=digests.EventDigest(value="f" * 64),
            )
            object.__setattr__(
                reply, "events", (history.prefix[0], first, history.head)
            )
        else:
            head: events.RunEvent = dataclasses.replace(history.head)
            object.__setattr__(
                head, "digest", digests.EventDigest(value="f" * 64)
            )
            object.__setattr__(reply, "events", (*history.prefix[:2], head))
        case.store.reads = [reply]
        assert case.resume() == observations.ErrorObservation(
            run_id=history.head.run_id,
            reason=observations.RunErrorReason.CORRUPT,
        )
        assert case.store.trace == ["load"]
        assert not case.store.proposals and case.store.prefix == history.prefix

    def test__resume__unsupported_sdk__blocks_live_work_only(
        self,
        *,
        unsupported_sdk: conftest.ExecutionCase,
    ) -> None:
        """Leave a pending request intact but allow a settled observation.

        Parameters
        ----------
        unsupported_sdk
            Legacy or incomplete bound firing API. The verified settlement
            comes from an independent history, not a retried action.
        """
        case: conftest.ExecutionCase = unsupported_sdk
        pending: examples.ReplayExample = case.example.request()
        case.store.prefix = pending.prefix
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert case.store.prefix == pending.prefix
        end: examples.ReplayExample = pending.commit().settle(
            kind=records.WorkflowPureResultKind.COMPLETED
        )
        case.store.prefix = end.prefix
        assert case.resume() == end.observe()
        assert case.store.trace == ["load", "load"] and not case.store.proposals

    def test__resume__unusable_port__leaves_pending_prefix_untouched(
        self,
        *,
        incomplete_deployment: conftest.ExecutionCase,
    ) -> None:
        """Preflight all durable operations before rematerializing inputs.

        Parameters
        ----------
        incomplete_deployment
            A real nominal adapter with one unusable port. Missing output
            admission must be detected before any invocation or lookup.
        """
        case: conftest.ExecutionCase = incomplete_deployment
        pending: examples.ReplayExample = case.example.route().request()
        case.store.prefix = pending.prefix
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.DEPLOYMENT,
        )
        assert not case.store.proposals and case.store.prefix == pending.prefix
        assert case.store.trace[0] == "load"
        assert set(case.store.trace[1:]) <= {"deployment"}

    @pytest.mark.parametrize(
        argnames="found",
        argvalues=[
            pytest.param(False, id="definitive-absence"),
            pytest.param(True, id="prior-success"),
        ],
    )
    def test__resume__descriptor_drift__preserves_pending_request(
        self,
        *,
        drifting_deployment: conftest.ExecutionCase,
        found: bool,
    ) -> None:
        """Reject deployment drift before repeating an owner call.

        Parameters
        ----------
        drifting_deployment, found
            Substitute the dispatch declaration with or without prior success.
        """
        case: conftest.ExecutionCase = drifting_deployment
        pending: examples.ReplayExample = case.example.request()
        case.store.prefix = pending.prefix
        if found:
            request: events.EventPayload = pending.head.payload
            commit: events.EventPayload = pending.commit().head.payload
            assert type(request) is firing.TaskRequested
            assert type(commit) is events.TaskCommitted
            case.adapter.lookup = runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.FOUND,
                receipt=runtime.AdmissionReceipt(
                    run_id=pending.head.run_id,
                    request=request,
                    result=commit.firing_result,
                    admitted_outputs=commit.admitted_outputs,
                ),
            )
        result: observations.RunObservation = case.resume()
        assert type(result) is observations.ErrorObservation
        assert result.reason is observations.RunErrorReason.DEPLOYMENT
        assert case.store.prefix == pending.prefix and not case.store.proposals
        assert case.store.trace[-2:] == ["lookup", "dispatch-descriptor"]
        assert (
            not case.adapter.owner.requests and "admit" not in case.store.trace
        )

    def test__resume__captured_ports__uses_each_checked_method(
        self,
        *,
        single_capture: conftest.ExecutionCase,
    ) -> None:
        """Do not re-resolve methods on the adapter after checking them.

        Parameters
        ----------
        single_capture
            The runtime traps a second attribute read. A pending request
            exercises materialization, lookup and admission in that order.
        """
        case: conftest.ExecutionCase = single_capture
        pending: examples.ReplayExample = case.example.route().request()
        case.store.prefix = pending.prefix
        end: examples.ReplayExample = pending.commit().settle(
            kind=records.WorkflowPureResultKind.COMPLETED
        )
        assert case.resume() == end.observe()
        assert case.store.prefix == end.prefix
        assert case.store.trace[-6:] == [
            "inputs",
            "lookup",
            "invoke",
            "admit",
            "task_committed",
            "run_settled",
        ]
        assert set(case.store.trace[1:-6]) == {
            "deployment",
            "materialize_inputs_replay_safely",
            "lookup_admission",
            "admit_success_idempotently",
        }

    def test__resume__settlement__skips_port_checks(
        self,
        *,
        incomplete_deployment: conftest.ExecutionCase,
    ) -> None:
        """A settlement can be observed with an unusable runtime.

        Parameters
        ----------
        incomplete_deployment
            Preserve the retained result without inspecting deployment.
        """
        case: conftest.ExecutionCase = incomplete_deployment
        end: examples.ReplayExample = (
            case.example.route()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        case.store.prefix = end.prefix
        assert case.resume() == end.observe()
        assert case.store.trace == ["load"]

    @pytest.mark.parametrize(
        argnames=("cut", "invocations", "lookups"),
        argvalues=[
            pytest.param(1, 2, 0, id="admission-only"),
            pytest.param(2, 2, 0, id="first-route"),
            pytest.param(3, 2, 0, id="two-routes"),
            pytest.param(4, 2, 1, id="first-pending"),
            pytest.param(5, 1, 0, id="first-committed"),
            pytest.param(6, 1, 1, id="second-pending"),
            pytest.param(7, 0, 0, id="final-before-settlement"),
            pytest.param(8, 0, 0, id="retained-settlement"),
        ],
    )
    def test__resume__each_prefix__performs_only_remaining_work(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        cut: int,
        invocations: int,
        lookups: int,
    ) -> None:
        """Check exact proposals and calls, including a second pending Task.

        Parameters
        ----------
        execution_cases, cut, invocations, lookups
            Compiler-backed two-token history. Committed steps are never
            rematerialized. Only the cut after a request performs a lookup.
        """
        end: examples.ReplayExample = (
            execution_cases.histories.start(routing=True, copies=2)
            .route()
            .route()
            .request()
            .commit()
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        case: conftest.ExecutionCase = execution_cases.create(example=end)
        case.store.prefix = end.prefix[:cut]
        result: observations.RunObservation = case.resume()
        assert result == end.observe()
        assert case.store.prefix == end.prefix
        assert tuple(case.store.proposals) == end.prefix[cut:]
        assert case.store.trace.count("load") == 1
        assert case.store.trace.count("deployment") == int(cut < 8)
        assert case.store.trace.count("lookup") == lookups
        assert case.store.trace.count("inputs") == invocations
        assert case.store.trace.count("admit") == invocations
        assert len(case.adapter.owner.requests) == invocations
        if lookups:
            assert case.store.trace[:5] == [
                "load",
                "deployment",
                "inputs",
                "lookup",
                "invoke",
            ]
        for view, request in zip(
            case.adapter.views, case.adapter.owner.requests, strict=True
        ):
            ordinal: int = view.next_task_step_ordinal
            pending: events.EventPayload = end.prefix[3 + 2 * ordinal].payload
            assert type(pending) is firing.TaskRequested
            assert view.marking_revision == 2 + ordinal
            assert request.identity == pending.request_digest
            assert request.context == pending.context
            assert request.context.attempt_ordinal == 0

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(repository.LoadOutcome.ABSENT, id="absent"),
            pytest.param(repository.LoadOutcome.CORRUPT, id="corrupt"),
            pytest.param(repository.LoadOutcome.ERROR, id="error"),
            pytest.param(
                repository.LoadOutcome.INCOMPATIBLE, id="incompatible"
            ),
            pytest.param(
                repository.LoadOutcome.INDETERMINATE, id="indeterminate"
            ),
        ],
    )
    def test__resume__unsuccessful_load__never_consults_runtime(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        outcome: repository.LoadOutcome,
    ) -> None:
        """Verify entry-specific behavior and no implicit admission or retry.

        Parameters
        ----------
        execution_cases, outcome
            Only start may create an absent run. All other read failures stop
            both operations without any deployment lookup.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        failed: repository.RunLoadResult = repository.RunLoadResult(
            outcome=outcome, events=()
        )
        case.store.reads = [failed]
        result: observations.RunObservation = case.resume()
        assert result == case.example.observe(outcome=outcome)
        assert case.store.trace == ["load"]
        if outcome is not repository.LoadOutcome.ABSENT:
            case.store.reads = [failed]
            assert case.start() == result
            assert case.store.trace == ["load", "load"]

    def test__resume__false_suffix__stops_before_deployment(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Do not continue from a valid leading fragment.

        Parameters
        ----------
        execution_cases
            Re-digested false completion with another enabled Task after a
            genuine first commit. The load is structurally valid.
        """
        invalid: examples.ReplayExample = (
            execution_cases.histories.start(copies=2)
            .request()
            .commit()
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        case: conftest.ExecutionCase = execution_cases.create(example=invalid)
        case.store.prefix = invalid.prefix
        assert case.resume() == observations.ErrorObservation(
            run_id=invalid.head.run_id,
            reason=observations.RunErrorReason.CORRUPT,
        )
        assert case.store.trace == ["load"]
        assert case.store.prefix == invalid.prefix

    def test__resume__exhausted_prefix__uses_retained_budget(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """A remaining enabled Task after the only route implies exhaustion.

        Parameters
        ----------
        execution_cases
            The original limit is one. No current default can extend it.
        """
        routed: examples.ReplayExample = execution_cases.histories.start(
            routing=True, limit=1
        ).route()
        case: conftest.ExecutionCase = execution_cases.create(example=routed)
        case.store.prefix = routed.prefix
        result: observations.RunObservation = case.resume()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.STEP_LIMIT_REACHED
        )
        assert result.settlement.failure_code == "transition_limit_reached"
        assert case.store.trace == ["load", "deployment", "run_settled"]
        assert (
            executor.RunExecutor(repository=case.store).resume(
                plan=routed.plan, run_id=routed.head.run_id
            )
            == result
        )
        assert case.store.trace[-1] == "load"

    @pytest.mark.parametrize(
        argnames="problem",
        argvalues=[
            pytest.param("exception", id="unavailable"),
            pytest.param("role", id="undeclared-role"),
        ],
    )
    def test__resume__invalid_inputs__leaves_original_request_pending(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        problem: str,
    ) -> None:
        """Never append a post-request input failure or allocate a new attempt.

        Parameters
        ----------
        execution_cases, problem
            An exception or a descriptor-incompatible repeat input.
        """
        pending: examples.ReplayExample = (
            execution_cases.histories.start().request()
        )
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        if problem == "exception":
            case.adapter.fail_input = True
        else:
            case.adapter.inputs = (
                execution_cases.histories.fixture.output_payload(),
            )
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
        ]
        assert case.store.prefix == pending.prefix

    def test__resume__valid_changed_input__matches_bytes_before_lookup(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """Compare complete SDK commitments, not just role, size and schema.

        Parameters
        ----------
        execution_cases
            Add a real argument port to the authored route source, compile
            it, then rematerialize two different two-byte JSON documents.
            Both satisfy the same descriptor. Only the original may invoke.
        """
        fixture: _support.PureExecutionFixture = (
            execution_cases.histories.fixture
        )
        original: payloads.WorkflowInlinePayload = dataclasses.replace(
            fixture.output_payload(), role="argument"
        )
        source: task_source.Workflow = fixture.routing_workflow()
        (port,) = source.fragment.entry_ports
        argument: cpn_port.CpnFragmentPort = dataclasses.replace(
            port, name=dataclasses.replace(port.name, value="argument")
        )
        contract: task_payloads.WorkflowTaskPayloadContract = (
            task_payloads.WorkflowTaskPayloadContract(
                owner_identity=original.owner_identity,
                payload_type_identity=original.payload_type_identity,
                schema_identity=original.schema_identity,
                codec_identity=original.codec_identity,
                representation_identity=original.representation_identity,
                media_type=original.media_type,
                maximum_owner_byte_length=2,
                contract_version="0.2.0a1",
            )
        )
        source = dataclasses.replace(
            source,
            fragment=dataclasses.replace(
                source.fragment, entry_ports=(argument, port)
            ),
            method_boundaries=(
                dataclasses.replace(
                    source.method_boundaries[0],
                    arguments=(
                        ports.TaskArgumentPort(
                            role="argument",
                            ordinal=0,
                            payload_contract=contract,
                            port_name=argument.name,
                        ),
                    ),
                ),
            ),
        )
        selection: selections.WorkflowPureTaskImplementationSelection
        selection = fixture.source_fixture.implementation_selection(task=source)
        descriptor: sdk.WorkflowFirerDescriptor = dataclasses.replace(
            selection.firer_descriptor,
            input_contracts=(fixture.output_contract(output=original),),
            bounds=dataclasses.replace(
                selection.firer_descriptor.bounds,
                maximum_input_count=1,
                maximum_input_bytes=2,
                maximum_total_bytes=2,
            ),
        )
        selection = dataclasses.replace(
            selection,
            firer_descriptor=descriptor,
            integration_manifest=dataclasses.replace(
                selection.integration_manifest, firer_descriptors=(descriptor,)
            ),
        )
        closure: execution_plan.WorkflowExecutionPlanClosure
        closure = workflow_compiler.WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(selection,),
            cpn_execution_profile=fixture.source_fixture.profile(),
            compiler_descriptor=fixture.source_fixture.compiler_descriptor(),
        )
        plan: records.WorkflowPurePlan = fixture.admitted_plan(closure=closure)
        start: examples.ReplayExample = execution_cases.histories.start(
            routing=True
        )
        # The coordinator, not the fixture history, creates the new admission.
        case: conftest.ExecutionCase = execution_cases.create(
            example=dataclasses.replace(start, plan=plan)
        )
        case.adapter.inputs = (original,)
        case.adapter.lookup = runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.ABSENT
        )
        case.store.stop_at = 2
        case.store.outcome = repository.AppendOutcome.INDETERMINATE
        initial: markings.CpnMarking = fixture.marking(
            plan=plan.execution_plan,
            token_place_suffix="/request",
            identifier="input",
        )
        unresolved: observations.RunObservation = executor.RunExecutor(
            repository=case.store, task_runtimes=case.runtimes
        ).start(
            plan=plan,
            run_id=start.head.run_id,
            initial_marking=initial,
            maximum_transition_count=2,
        )
        assert type(unresolved) is observations.IndeterminateObservation
        pending: events.RunEvent = case.store.proposals[-1]
        assert type(pending.payload) is firing.TaskRequested
        case.store.prefix = tuple(case.store.proposals)
        case.store.stop_at = None
        case.adapter.inputs = (
            dataclasses.replace(
                original,
                payload=b"[]",
                payload_sha256=hashlib.sha256(data=b"[]").hexdigest(),
            ),
        )
        case.store.trace.clear()
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.run_id, reason=observations.RunErrorReason.RECOVERY
        )
        assert case.store.trace == ["load", "deployment", "inputs"]
        assert case.store.prefix[-1] == pending
        case.adapter.inputs = (original,)
        result: observations.RunObservation = case.resume()
        assert type(result) is observations.SettledObservation
        assert (
            result.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        (request,) = case.adapter.owner.requests
        assert request.identity == pending.payload.request_digest
        assert (
            case.adapter.views[0]
            == case.adapter.views[1]
            == case.adapter.views[2]
        )
