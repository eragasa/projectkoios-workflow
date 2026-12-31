"""Synthetic ports for single-call durable coordination, not crash evidence.

The scripted authority has no outstanding writes and lives for one test. It
cannot establish the guarantees of a real authority across process restart.
"""

from __future__ import annotations

import copy
import dataclasses
import functools
from collections.abc import Iterator
from typing import TYPE_CHECKING
from unittest import mock

import pytest
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.workflow.compilation import (
    execution_plan_bindings as compiler,
)
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    executor,
    firing,
    header,
    observations,
    references,
    repository,
    runtime,
    state,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )


class ScriptedRuns(repository.RunRepository):
    """Retain fresh proposals or script a stop and readback."""

    def __init__(self) -> None:
        """Start empty, without scripted responses."""
        self.prefix: tuple[events.RunEvent, ...] = ()
        self.trace: list[str] = []
        self.proposals: list[events.RunEvent] = []
        self.reads: list[repository.RunLoadResult] = []
        self.stop_at: int | None = None
        self.damaged_reply: repository.RunAppendResult | None = None
        self.damage_echo: str | None = None
        self.outcome: repository.AppendOutcome = repository.AppendOutcome.ERROR

    def _load(
        self, *, run_id: identities.WorkflowRunIdentity
    ) -> repository.RunLoadResult:
        """Return the next scripted snapshot, otherwise the retained prefix.

        Parameters
        ----------
        run_id
            Run required by the public checked load.

        Returns
        -------
        RunLoadResult
            Structural result; semantic verification stays in production.
        """
        self.trace.append("load")
        if self.reads:
            return self.reads.pop(0)
        if self.prefix:
            assert self.prefix[0].run_id == run_id
            return repository.RunLoadResult(
                outcome=repository.LoadOutcome.LOADED, events=self.prefix
            )
        return repository.RunLoadResult(
            outcome=repository.LoadOutcome.ABSENT, events=()
        )

    def _append(
        self,
        *,
        event: events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> repository.RunAppendResult:
        """Check the exact proposal against the actual local predecessor.

        Parameters
        ----------
        event, expected_predecessor_digest
            Proposal and compare coordinate delivered through the nominal ABC.

        Returns
        -------
        RunAppendResult
            Fresh success except at an explicitly scripted ordinal.
        """
        if self.damage_echo is not None and event.event_ordinal > len(
            self.prefix
        ):
            # Record attempted progress past an unconfirmed request, rather
            # than letting an adapter assertion hide the live call trace.
            self.trace.append(event.kind.value)
            return repository.RunAppendResult(
                outcome=repository.AppendOutcome.ERROR, event=None
            )
        assert event.event_ordinal == len(self.prefix)
        assert expected_predecessor_digest == (
            self.prefix[-1].digest if self.prefix else None
        )
        self.trace.append(event.kind.value)
        if self.damage_echo is not None and event.event_ordinal == self.stop_at:
            # Preserve the actual submission before touching the echo. No
            # request is stored, even if the new event is internally valid.
            self.proposals.append(copy.deepcopy(x=event))
            echo: repository.RunAppendResult = repository.RunAppendResult(
                outcome=repository.AppendOutcome.APPENDED, event=event
            )
            if self.damage_echo == "missing-digest":
                object.__delattr__(event, "digest")
            else:
                wrong: digests.EventDigest = digests.EventDigest(value="a" * 64)
                changed: events.RunEvent = dataclasses.replace(
                    event, predecessor_event_digest=wrong
                )
                object.__setattr__(event, "predecessor_event_digest", wrong)
                object.__setattr__(event, "digest", changed.digest)
            return copy.deepcopy(x=echo) if self.damage_echo == "copy" else echo
        self.proposals.append(event)
        if self.stop_at == event.event_ordinal:
            if self.damaged_reply is not None:
                return self.damaged_reply
            return repository.RunAppendResult(
                outcome=self.outcome,
                event=event
                if self.outcome is repository.AppendOutcome.IDEMPOTENT
                else None,
            )
        self.prefix = (*self.prefix, event)
        return repository.RunAppendResult(
            outcome=repository.AppendOutcome.APPENDED, event=event
        )


class SyntheticFirer(sdk.Firer):
    """Produce controlled SDK responses without external effects."""

    def __init__(
        self, *, descriptor: sdk.WorkflowFirerDescriptor, trace: list[str]
    ) -> None:
        """Record calls in the shared per-test sequence.

        Parameters
        ----------
        descriptor, trace
            Compiler descriptor and ordered probe shared with storage.
        """
        self.selected: sdk.WorkflowFirerDescriptor = descriptor
        self.descriptor_reads: int = 0
        self.trace: list[str] = trace
        self.response: str = "success"
        self.requests: list[sdk.WorkflowFiringRequest] = []
        self.outputs: tuple[payloads.WorkflowInlinePayload, ...] = ()

    @property
    def descriptor(self) -> sdk.WorkflowFirerDescriptor:
        """Return the fixture descriptor checked by SDK fire."""
        self.descriptor_reads += 1
        return self.selected

    def _fire(
        self, *, request: sdk.WorkflowFiringRequest
    ) -> sdk.WorkflowFiringResult:
        """Record a checked SDK call and produce a synthetic outcome.

        Parameters
        ----------
        request
            SDK-validated request after the confirmed request event.

        Returns
        -------
        WorkflowFiringResult
            Correlated response, optionally missing its derived digest.
        """
        self.trace.append("invoke")
        self.requests.append(request)
        if self.response == "raise":
            raise RuntimeError("private synthetic exception")
        if self.response == "reject":
            return sdk.WorkflowFiringRejected(
                request_identity=request.identity,
                occurrence_identity=request.context.occurrence_identity,
                attempt_identity=request.context.attempt_identity,
                firer_identity=request.firer_identity,
                reason_codes=("rejected",),
                evidence=(),
            )
        if self.response == "fail":
            return sdk.WorkflowFiringFailed(
                request_identity=request.identity,
                occurrence_identity=request.context.occurrence_identity,
                attempt_identity=request.context.attempt_identity,
                firer_identity=request.firer_identity,
                failure_codes=("failed",),
                evidence=(),
            )
        success: sdk.WorkflowFiringSucceeded = sdk.WorkflowFiringSucceeded(
            request_identity=request.identity,
            occurrence_identity=request.context.occurrence_identity,
            attempt_identity=request.context.attempt_identity,
            firer_identity=request.firer_identity,
            outputs=self.outputs,
            evidence=(),
        )
        if self.response == "missing-result-digest":
            # Keep request correlation intact but damage the result digest
            # that the SDK must verify before compact projection.
            object.__delattr__(success, "identity")
        return success


class DriftingFirer(SyntheticFirer):
    """Change declaration after materialization, not at a fixed read index."""

    fault: str

    @property
    def descriptor(self) -> sdk.WorkflowFirerDescriptor:
        """Keep preflight valid and substitute only on the dispatch path.

        Raises
        ------
        ValueError
            Simulated descriptor unavailability after preflight.
        """
        if "inputs" not in self.trace:
            return self.selected
        self.trace.append("dispatch-descriptor")
        if self.fault == "raise":
            raise ValueError("descriptor unavailable")
        if self.fault == "type":
            return mock.Mock(spec_set=sdk.WorkflowFirerDescriptor)
        if self.fault == "id":
            return dataclasses.replace(
                self.selected,
                identity=dataclasses.replace(
                    self.selected.identity, value="other"
                ),
            )
        if self.fault == "implementation":
            return dataclasses.replace(
                self.selected,
                implementation_identity=dataclasses.replace(
                    self.selected.implementation_identity, value="other"
                ),
            )
        return dataclasses.replace(
            self.selected,
            bounds=dataclasses.replace(
                self.selected.bounds, maximum_reason_count=1
            ),
        )


class SyntheticRuntime(runtime.DurableTaskRuntime):
    """Exercise the durable methods only; trap any inline fallback."""

    def __init__(
        self,
        *,
        binding: compiler.WorkflowTaskImplementationBinding,
        trace: list[str],
    ) -> None:
        """Configure an initially empty synchronous authority.

        Parameters
        ----------
        binding, trace
            Exact compiler binding and shared call-order probe.
        """
        self.binding: compiler.WorkflowTaskImplementationBinding = binding
        self.trace: list[str] = trace
        self.owner: SyntheticFirer = SyntheticFirer(
            descriptor=binding.firer_descriptor, trace=trace
        )
        self.views: list[state.RunState] = []
        self.inputs: tuple[payloads.WorkflowInlinePayload, ...] = ()
        self.fail_input: bool = False
        self.lookup: runtime.AdmissionLookup | Exception | None = None
        self.receipts: dict[tuple[str, str], runtime.AdmissionReceipt] = {}
        self.refusal: Exception | None = None
        self.projection: references.AdmittedTaskOutputs | None = None
        self.missing_output_field: str | None = None
        self.outputs: tuple[
            task_payloads.WorkflowDomainPayloadReference, ...
        ] = ()
        self.captures: int = 0

    @property
    def implementation_binding(
        self,
    ) -> compiler.WorkflowTaskImplementationBinding:
        """Expose deployment consultation in the shared trace."""
        self.trace.append("deployment")
        return self.binding

    @property
    def firer(self) -> SyntheticFirer:
        """Count captures independently of owner invocation."""
        self.captures += 1
        return self.owner

    def materialize_inputs(
        self,
        *,
        state: records.WorkflowPureExecutionState,
        decision: records.WorkflowPureTaskDecision,
    ) -> tuple[payloads.WorkflowInlinePayload, ...]:
        """Reject any use of the inline input port.

        Parameters
        ----------
        state, decision
            Inline history and selection, neither valid on the durable path.

        Raises
        ------
        AssertionError
            Always. A durable caller must use replay-safe materialization.
        """
        self.trace.append("inline-input")
        raise AssertionError("unexpected inline materialization")

    def admit_outputs(
        self,
        *,
        state: records.WorkflowPureExecutionState,
        decision: records.WorkflowPureTaskDecision,
        request: sdk.WorkflowFiringRequest,
        result: sdk.WorkflowFiringSucceeded,
    ) -> records.WorkflowPureAdmittedOutputs:
        """Reject any use of the inline output port.

        Parameters
        ----------
        state, decision, request, result
            Inline history, selection, request and successful response.

        Raises
        ------
        AssertionError
            Always. A durable caller must use idempotent admission.
        """
        self.trace.append("inline-output")
        raise AssertionError("unexpected inline admission")

    def materialize_inputs_replay_safely(
        self,
        *,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
    ) -> tuple[payloads.WorkflowInlinePayload, ...]:
        """Retain each predecessor supplied to the durable materializer.

        Parameters
        ----------
        state, decision
            Committed history and selected Task.

        Returns
        -------
        tuple
            Controlled fixture inputs unless failure was selected.
        """
        self.trace.append("inputs")
        self.views.append(state)
        assert decision.implementation_binding == self.binding
        if self.fail_input:
            raise ValueError("synthetic unavailable inputs")
        return self.inputs

    def lookup_admission(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
    ) -> runtime.AdmissionLookup:
        """Observe the scripted receipt or the synchronous fixture ledger.

        Parameters
        ----------
        run_id, pending_request
            Stable key across repeated materialization.

        Returns
        -------
        AdmissionLookup
            Explicitly controlled result, or definitive local presence/absence.
        """
        self.trace.append("lookup")
        if isinstance(self.lookup, Exception):
            raise self.lookup
        if self.lookup is not None:
            return self.lookup
        key: tuple[str, str] = (
            run_id.value,
            pending_request.context.occurrence_identity.value,
        )
        if key in self.receipts:
            return runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.FOUND,
                receipt=self.receipts[key],
            )
        return runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.ABSENT
        )

    def admit_success_idempotently(
        self,
        *,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
        request: sdk.WorkflowFiringRequest,
        result: sdk.WorkflowFiringSucceeded,
    ) -> references.AdmittedTaskOutputs:
        """Retain or compare a successful fixture admission synchronously.

        Parameters
        ----------
        state, decision, request, result
            Current predecessor, selected Task and correlated SDK records.

        Returns
        -------
        AdmittedTaskOutputs
            First projection, unless deliberately substituting a response.
        """
        self.trace.append("admit")
        assert self.views[-1] == state
        if self.refusal is not None:
            raise self.refusal
        if self.projection is not None:
            return self.projection
        key: tuple[str, str] = (
            state.run_id.value,
            request.context.occurrence_identity.value,
        )
        receipt: runtime.AdmissionReceipt = runtime.AdmissionReceipt(
            run_id=state.run_id,
            request=firing.TaskRequested.from_request(
                task_step_ordinal=state.next_task_step_ordinal,
                implementation_binding_id=decision.implementation_binding.identity,
                request=request,
            ),
            result=firing.FiringResultSummary.from_result(result=result),
            admitted_outputs=references.AdmittedTaskOutputs(
                output_references=self.outputs,
                evidence_references=(),
                external_output_binding=bindings.BindingState(
                    transition_name=decision.selected_binding.transition_name,
                    variables=(),
                ),
            ),
        )
        original: runtime.AdmissionReceipt = self.receipts.setdefault(
            key, receipt
        )
        if receipt != original:
            raise runtime.AdmissionConflict()
        if self.missing_output_field is not None:
            # Damage only the response, never the retained first admission.
            reply: references.AdmittedTaskOutputs = copy.deepcopy(
                x=original.admitted_outputs
            )
            object.__delattr__(
                reply.external_output_binding
                if self.missing_output_field == "variables"
                else reply,
                self.missing_output_field,
            )
            return reply
        return original.admitted_outputs


class IncompatibleOperations(SyntheticRuntime):
    """Trap incorrect port calls with concrete but incompatible methods."""

    def missing_keyword(self, *, state: state.RunState) -> None:
        """Record an input call missing the decision.

        Parameters
        ----------
        state
            The only accepted keyword.
        """
        self.trace.append("invalid-input")

    def requires_extra(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
        extra: str,
    ) -> None:
        """Trap a lookup needing an unavailable argument.

        Parameters
        ----------
        run_id, pending_request, extra
            Both normal keys plus a required third keyword.
        """
        self.trace.append("invalid-lookup")

    def positional(
        self,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
        request: sdk.WorkflowFiringRequest,
        result: sdk.WorkflowFiringSucceeded,
        /,
    ) -> None:
        """Deliberately prohibit the executor's keyword admission call.

        Parameters
        ----------
        state, decision, request, result
            Correct names but positional-only for this negative partition.
        """
        self.trace.append("invalid-admission")

    @functools.wraps(wrapped=SyntheticRuntime.lookup_admission)
    def misleading(self, *, wrong: str) -> None:
        """Advertise the correct lookup signature without accepting it.

        Parameters
        ----------
        wrong
            The actual callable accepts this keyword only.
        """
        self.trace.append("invalid-wrapper")

    async def asynchronous(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
    ) -> None:
        """Present the right names on an asynchronous operation.

        Parameters
        ----------
        run_id, pending_request
            Normal lookup keys.
        """
        self.trace.append("invalid-coroutine")

    def generator(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
    ) -> Iterator[None]:
        """Present the right names on a generator.

        Parameters
        ----------
        run_id, pending_request
            Normal lookup keys.

        Yields
        ------
        None
            Never consumed by a conforming executor.
        """
        self.trace.append("invalid-generator")
        yield None


class SingleCaptureRuntime(SyntheticRuntime):
    """Fail any attempt to fetch an operation again after preflight."""

    def __getattribute__(self, name: str) -> object:
        """Record method resolution separately from operational calls.

        Parameters
        ----------
        name
            Runtime attribute being requested.

        Returns
        -------
        object
            Original attribute, only on first access for the durable ports.

        Raises
        ------
        AssertionError
            The executor attempted to resolve an unchecked replacement.
        """
        if name in (
            "materialize_inputs_replay_safely",
            "lookup_admission",
            "admit_success_idempotently",
        ):
            if name in self.trace:
                raise AssertionError("port resolved twice")
            self.trace.append(name)
        return super().__getattribute__(name)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionCase:
    """One authored run, scripted store and synthetic deployment."""

    example: examples.ReplayExample
    store: ScriptedRuns
    adapter: SyntheticRuntime
    runtimes: tuple[SyntheticRuntime, ...]

    def start(self) -> observations.RunObservation:
        """Start with the authored admission and synthetic adapters."""
        admission: events.EventPayload = self.example.prefix[0].payload
        assert type(admission) is header.RunHeader
        return executor.RunExecutor(
            repository=self.store, task_runtimes=self.runtimes
        ).start(
            plan=self.example.plan,
            run_id=admission.run_id,
            initial_marking=admission.initial_marking,
            maximum_transition_count=admission.maximum_transition_count,
        )

    def resume(self) -> observations.RunObservation:
        """Construct a new coordinator without a new budget or marking."""
        return executor.RunExecutor(
            repository=self.store, task_runtimes=self.runtimes
        ).resume(plan=self.example.plan, run_id=self.example.head.run_id)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionCases:
    """Build isolated per-test adapters for compiler-backed replay examples."""

    histories: examples.ReplayExamples

    def create(
        self, *, example: examples.ReplayExample | None = None
    ) -> ExecutionCase:
        """Connect a synthetic runtime to the exact compiler binding.

        Parameters
        ----------
        example
            Optional authored history; the store always starts empty.

        Returns
        -------
        ExecutionCase
            The test explicitly chooses which prefix, if any, to seed.
        """
        if example is None:
            example = self.histories.start()
        store: ScriptedRuns = ScriptedRuns()
        bindings: tuple[compiler.WorkflowTaskImplementationBinding, ...] = (
            example.plan.execution_plan.task_implementation_bindings
        )
        runtimes: tuple[SyntheticRuntime, ...] = tuple(
            SyntheticRuntime(binding=binding, trace=store.trace)
            for binding in bindings
        )
        # Only the child consumes /request in the nested source. The routing
        # example has a single Task. Neither relies on compiler tuple order.
        adapter: SyntheticRuntime = next(
            item
            for item in runtimes
            if len(runtimes) == 1
            or item.binding.transition_name.value.endswith("/operation/run")
        )
        return ExecutionCase(
            example=example, store=store, adapter=adapter, runtimes=runtimes
        )


@pytest.fixture(
    params=[
        pytest.param(
            ("materialize_inputs_replay_safely", None),
            id="missing-materialization",
        ),
        pytest.param(("lookup_admission", None), id="missing-lookup"),
        pytest.param(
            ("admit_success_idempotently", None), id="missing-admission"
        ),
        pytest.param(
            (
                "materialize_inputs_replay_safely",
                IncompatibleOperations.missing_keyword,
            ),
            id="missing-decision",
        ),
        pytest.param(
            ("lookup_admission", IncompatibleOperations.requires_extra),
            id="extra-lookup-argument",
        ),
        pytest.param(
            ("admit_success_idempotently", IncompatibleOperations.positional),
            id="positional-admission",
        ),
        pytest.param(
            ("lookup_admission", IncompatibleOperations.misleading),
            id="wrapped-signature",
        ),
        pytest.param(
            ("lookup_admission", IncompatibleOperations.asynchronous),
            id="coroutine",
        ),
        pytest.param(
            ("lookup_admission", IncompatibleOperations.generator),
            id="generator",
        ),
        pytest.param(("lookup_admission", len), id="unverifiable-callable"),
    ]
)
def incomplete_deployment(
    *, request: pytest.FixtureRequest, execution_cases: ExecutionCases
) -> ExecutionCase:
    """Create a nominal runtime with one unusable durable operation.

    Parameters
    ----------
    request, execution_cases
        Operation and substitution, and the compiler-backed case builder.

    Returns
    -------
    ExecutionCase
        A valid routing plan and binding. ABC construction accepts None as an
        override, so a nominal instance alone does not establish callability.
    """
    case: ExecutionCase = execution_cases.create(
        example=execution_cases.histories.start(routing=True, limit=2)
    )
    name, substitute = request.param
    incomplete: type[SyntheticRuntime] = type(
        "IncompleteRuntime", (IncompatibleOperations,), {name: substitute}
    )
    adapter: SyntheticRuntime = incomplete(
        binding=case.adapter.binding, trace=case.store.trace
    )
    return dataclasses.replace(case, adapter=adapter, runtimes=(adapter,))


@pytest.fixture(
    params=[
        pytest.param("raise", id="unavailable"),
        pytest.param("type", id="reported-type"),
        pytest.param("id", id="changed-id"),
        pytest.param("implementation", id="same-id-new-implementation"),
        pytest.param("bounds", id="same-id-new-bounds"),
    ]
)
def drifting_deployment(
    *, request: pytest.FixtureRequest, execution_cases: ExecutionCases
) -> ExecutionCase:
    """Substitute the declaration only after materialization.

    Parameters
    ----------
    request, execution_cases
        Fault selection and a plan with no reason codes admitted.

    Returns
    -------
    ExecutionCase
        A real SDK dispatch fault, without mocking the projection or checks.
    """
    case: ExecutionCase = execution_cases.create()
    selected: sdk.WorkflowFirerDescriptor = (
        case.adapter.binding.firer_descriptor
    )
    assert selected.bounds.maximum_reason_count == 0
    owner: DriftingFirer = DriftingFirer(
        descriptor=selected, trace=case.store.trace
    )
    owner.fault = request.param
    case.adapter.owner = owner
    return case


class UnsupportedTemplates:
    """Stand-ins for SDKs without an explicit bound dispatch contract."""

    def request_only(self, *, request: sdk.WorkflowFiringRequest) -> None:
        """Reject a trial call to the previous signature.

        Parameters
        ----------
        request
            No expected descriptor is accepted.

        Raises
        ------
        AssertionError
            Always. Deployment may never invoke a probe.
        """
        raise AssertionError("request-only fallback")

    def catch_all(
        self, *, request: sdk.WorkflowFiringRequest, **kwargs: object
    ) -> None:
        """Reject a template merely accepting arbitrary keyword arguments.

        Parameters
        ----------
        request, **kwargs
            Bound dispatch is not an explicit capability here.

        Raises
        ------
        AssertionError
            Always. Dispatch must fail closed before this point.
        """
        raise AssertionError("unverified catch-all template")


@pytest.fixture(
    params=[
        pytest.param(
            ("fire", UnsupportedTemplates.request_only), id="request-only"
        ),
        pytest.param(
            ("fire", UnsupportedTemplates.catch_all), id="kwargs-only"
        ),
        pytest.param(("InvalidResultError", None), id="missing-stage"),
        pytest.param(("InvocationError", None), id="aliased-stage"),
    ]
)
def unsupported_sdk(
    *, request: pytest.FixtureRequest, execution_cases: ExecutionCases
) -> Iterator[ExecutionCase]:
    """Limit one SDK capability substitution to a single test.

    Parameters
    ----------
    request, execution_cases
        Incomplete base SDK surface and a compiler-selected synthetic owner.

    Yields
    ------
    ExecutionCase
        Fully configured adapter; no deployment failure other than the SDK.
    """
    case: ExecutionCase = execution_cases.create()
    name: str
    replacement: object
    name, replacement = request.param
    # Keep this support module importable for real request-only SDK checks.
    if name == "InvocationError":
        replacement = sdk.Firer.DeploymentError
    with mock.patch.object(target=sdk.Firer, attribute=name, new=replacement):
        yield case


@pytest.fixture
def single_capture(*, execution_cases: ExecutionCases) -> ExecutionCase:
    """Provide a runtime that permits exactly one read of each operation.

    Parameters
    ----------
    execution_cases
        Isolated one-Task deployment builder.

    Returns
    -------
    ExecutionCase
        Synthetic runtime with a combined attribute and call trace.
    """
    case: ExecutionCase = execution_cases.create(
        example=execution_cases.histories.start(routing=True)
    )
    adapter: SingleCaptureRuntime = SingleCaptureRuntime(
        binding=case.adapter.binding, trace=case.store.trace
    )
    return dataclasses.replace(case, adapter=adapter, runtimes=(adapter,))


@pytest.fixture
def execution_cases(
    *, replay_examples: examples.ReplayExamples
) -> ExecutionCases:
    """Share compiler construction but no mutable test state.

    Parameters
    ----------
    replay_examples
        Existing owner-free synthetic history builder.

    Returns
    -------
    ExecutionCases
        Factory with a new store and runtime per call.
    """
    return ExecutionCases(histories=replay_examples)
