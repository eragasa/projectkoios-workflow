"""Verify the EEA-3 effectful execution integration artifact.

The artifact owner is the public agreement among the effectful engine, replay,
history, repository, materializer, owner-record loader, and non-effecting host
boundaries. These ordinary software-verification tests use immutable in-memory
records and cannot enter a protected owner operation. They cover routing, all
five owner outcomes, restart fences, readback, transition limits, and replay
without claiming storage durability, external-owner adoption, reconciliation,
release readiness, or scientific validity.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace

import pytest
from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.definitions import CpnPlaceDefinition
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowEffectfulTaskMethodImplementationSelection,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.execution.effectful import (
    AuthorizationReference,
    EventKey,
    EventKind,
    FailureReference,
    HistoryAppendResult,
    HistoryAppendStatus,
    HistoryEvent,
    HistoryKey,
    HistoryLoadResult,
    HistoryLoadStatus,
    InputMaterializer,
    IntentLinked,
    OutcomeLinked,
    OwnerRecordLoader,
    OwnerReference,
    RepositoryReference,
    RetainedIntent,
    RetainedOutcome,
    RunHistory,
    RunHistoryRepository,
    SettlementKind,
    SuccessCommitted,
    TaskMethodHost,
    WorkflowEffectfulEngine,
    WorkflowEffectfulPlan,
    WorkflowEffectfulReplay,
    WorkflowEffectfulReplayState,
    WorkflowEffectfulRunResult,
    WorkflowEffectfulRunResultKind,
)
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
    EffectfulTaskMethodOutcomeKind,
    effectful_task_method_outcome_blocks_automatic_redispatch,
)
from projectkoios.workflow.sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow.sdk.task.boundary.contracts import TaskErrorContract
from projectkoios.workflow.sdk.task.boundary.records import TaskErrorPort
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodErrorContract,
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.payloads import WorkflowTaskPayloadContract
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

from tests.projectkoios.workflow.compilation import _source_fixture
from tests.projectkoios.workflow.compilation._execution_plan_support import (
    WORKFLOW_EXECUTION_PLAN_FIXTURE,
)


class InMemoryRunHistoryRepository(RunHistoryRepository):
    """Retain one generic history stream without external persistence."""

    retained: RunHistory | None
    indeterminate_before_commit: EventKind | None
    indeterminate_after_commit: EventKind | None
    idempotent_after_commit: EventKind | None
    neighboring_outcome_after_commit: EventKind | None

    def __init__(self) -> None:
        """Initialize an empty deterministic test-owned repository.

        The instance lives for one test fixture and retains only immutable
        in-memory history. It provides no durability or concurrency evidence.
        """
        self.retained = None
        self.indeterminate_before_commit = None
        self.indeterminate_after_commit = None
        self.idempotent_after_commit = None
        self.neighboring_outcome_after_commit = None

    @property
    def repository_reference(self) -> RepositoryReference:
        """Return the stable authority reference for this test repository.

        Returns
        -------
        RepositoryReference
            Stable test-owned repository authority reference.
        """
        return RepositoryReference(value="eea3-in-memory-repository")

    def _load(
        self, *, history_key: HistoryKey, maximum_event_count: int
    ) -> HistoryLoadResult:
        """Return the complete retained stream or exact absence.

        Parameters
        ----------
        history_key
            Exact generic-history key requested by the engine.
        maximum_event_count
            Caller-owned repository read bound.

        Returns
        -------
        HistoryLoadResult
            Exact loaded or absent repository result.
        """
        del maximum_event_count
        if self.retained is None:
            return HistoryLoadResult(
                load_status=HistoryLoadStatus.ABSENT,
                run_history=None,
                failure_reference=None,
            )
        if self.retained.history_key != history_key:
            return HistoryLoadResult(
                load_status=HistoryLoadStatus.ABSENT,
                run_history=None,
                failure_reference=None,
            )
        return HistoryLoadResult(
            load_status=HistoryLoadStatus.LOADED,
            run_history=self.retained,
            failure_reference=None,
        )

    def _compare_and_append(
        self,
        *,
        history_key: HistoryKey,
        expected_head: EventKey | None,
        event: HistoryEvent,
    ) -> HistoryAppendResult:
        """Append one exact event and optionally lose its acknowledgement.

        Parameters
        ----------
        history_key
            Exact generic-history key to mutate.
        expected_head
            Caller-observed predecessor used by the nominal contract.
        event
            Exact immutable event proposed for append.

        Returns
        -------
        HistoryAppendResult
            Appended, idempotent, or deliberately indeterminate test result.
        """
        del expected_head
        if self.indeterminate_before_commit is event.kind:
            self.indeterminate_before_commit = None
            return HistoryAppendResult(
                append_status=HistoryAppendStatus.INDETERMINATE,
                history_event=None,
                failure_reference=FailureReference(
                    value="eea3-uncommitted-append-indeterminacy"
                ),
            )
        events: tuple[HistoryEvent, ...] = (
            (event,)
            if self.retained is None
            else self.retained.events + (event,)
        )
        self.retained = RunHistory(
            history_key=history_key,
            repository_reference=self.repository_reference,
            events=events,
        )
        if self.neighboring_outcome_after_commit is event.kind:
            self.neighboring_outcome_after_commit = None
            if type(event.body) is not IntentLinked:
                raise TypeError("neighboring outcome requires an intent link")
            intent_link: IntentLinked = event.body
            neighboring_outcome: HistoryEvent = HistoryEvent(
                history_key=history_key,
                sequence=event.sequence + 1,
                predecessor=event.key,
                kind=EventKind.EFFECTFUL_OUTCOME_LINKED,
                body=OutcomeLinked(
                    occurrence_identity=intent_link.occurrence_identity,
                    attempt_identity=intent_link.attempt_identity,
                    intent_content_identity=(
                        intent_link.intent_content_identity
                    ),
                    outcome_content_identity="eea3-neighboring-outcome",
                    owner_outcome_reference=OwnerReference(
                        value="eea3-neighboring-outcome-reference"
                    ),
                    outcome_kind=(
                        EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED
                    ),
                ),
            )
            self.retained = RunHistory(
                history_key=history_key,
                repository_reference=self.repository_reference,
                events=self.retained.events + (neighboring_outcome,),
            )
            return HistoryAppendResult(
                append_status=HistoryAppendStatus.INDETERMINATE,
                history_event=None,
                failure_reference=FailureReference(
                    value="eea3-neighboring-event-readback"
                ),
            )
        if self.indeterminate_after_commit is event.kind:
            self.indeterminate_after_commit = None
            return HistoryAppendResult(
                append_status=HistoryAppendStatus.INDETERMINATE,
                history_event=None,
                failure_reference=FailureReference(
                    value="eea3-lost-append-acknowledgement"
                ),
            )
        if self.idempotent_after_commit is event.kind:
            self.idempotent_after_commit = None
            return HistoryAppendResult(
                append_status=HistoryAppendStatus.IDEMPOTENT,
                history_event=event,
                failure_reference=None,
            )
        return HistoryAppendResult(
            append_status=HistoryAppendStatus.APPENDED,
            history_event=event,
            failure_reference=None,
        )


class EmptyInputMaterializer(InputMaterializer):
    """Return the empty input tuple declared by the EEA-3 fixture descriptor."""

    calls: int
    raise_error: bool

    def __init__(self) -> None:
        """Initialize the materialization invocation count.

        The counter and interruption flag belong to one test fixture. They
        observe boundary usage without supplying owner payload authority.
        """
        self.calls = 0
        self.raise_error = False

    def _materialize(
        self,
        *,
        execution_plan: WorkflowExecutionPlan,
        marking_state: CpnMarkingState,
        binding_state: BindingState,
        implementation_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        ),
        occurrence_identity: WorkflowOccurrenceIdentity,
        attempt_ordinal: int,
        authorization_reference: AuthorizationReference,
    ) -> tuple[WorkflowInlinePayload, ...]:
        """Return no owner payload while counting the pure boundary call.

        Parameters
        ----------
        execution_plan
            Exact compiler plan owning the binding.
        marking_state
            Current canonical CPN marking state.
        binding_state
            Exact selected canonical binding state.
        implementation_binding
            Exact compiler-owned effectful implementation binding.
        occurrence_identity
            Derived durable occurrence identity.
        attempt_ordinal
            Attempt ordinal requested by the engine.
        authorization_reference
            Opaque owner-issued authorization reference.

        Returns
        -------
        tuple[WorkflowInlinePayload, ...]
            Empty payload tuple declared by the fixture descriptor.

        Raises
        ------
        RuntimeError
            The test case requests interruption before preparation.
        """
        del (
            execution_plan,
            marking_state,
            binding_state,
            implementation_binding,
            occurrence_identity,
            attempt_ordinal,
            authorization_reference,
        )
        self.calls += 1
        if self.raise_error:
            raise RuntimeError("test-owned materialization interruption")
        return ()


class InMemoryOwnerRecordLoader(OwnerRecordLoader):
    """Load exact fake-host records without invoking or reconciling an owner."""

    intents: dict[OwnerReference, RetainedIntent]
    outcomes: dict[OwnerReference, RetainedOutcome]
    intent_loads: int
    outcome_loads: int

    def __init__(self) -> None:
        """Initialize empty owner-record dictionaries and load counters.

        The dictionaries retain fake immutable records for one test fixture.
        They do not discover, reconcile, or mutate an external owner journal.
        """
        self.intents = {}
        self.outcomes = {}
        self.intent_loads = 0
        self.outcome_loads = 0

    def _load_intent(
        self, *, owner_reference: OwnerReference
    ) -> RetainedIntent:
        """Return one retained intent or signal exact absence.

        Parameters
        ----------
        owner_reference
            Exact opaque owner intent reference.

        Returns
        -------
        RetainedIntent
            Exact owner-retained intent record.

        Raises
        ------
        LookupError
            No intent is retained for the reference.
        """
        self.intent_loads += 1
        try:
            return self.intents[owner_reference]
        except KeyError as error:
            raise LookupError("retained intent is unavailable") from error

    def _load_outcome(
        self, *, owner_reference: OwnerReference
    ) -> RetainedOutcome:
        """Return one retained outcome or signal exact absence.

        Parameters
        ----------
        owner_reference
            Exact opaque owner outcome reference.

        Returns
        -------
        RetainedOutcome
            Exact owner-retained outcome record.

        Raises
        ------
        LookupError
            No outcome is retained for the reference.
        """
        self.outcome_loads += 1
        try:
            return self.outcomes[owner_reference]
        except KeyError as error:
            raise LookupError("retained outcome is unavailable") from error


class NonEffectingTaskMethodHost(TaskMethodHost):
    """Retain records without entering a protected owner operation."""

    hosted_binding: WorkflowEffectfulTaskMethodImplementationBinding
    retained_loader: InMemoryOwnerRecordLoader
    configured_outcome_kind: EffectfulTaskMethodOutcomeKind
    error_payload: WorkflowInlinePayload
    prepare_calls: int
    start_calls: int
    interrupt_start: bool

    def __init__(
        self,
        *,
        binding: WorkflowEffectfulTaskMethodImplementationBinding,
        outcome_kind: EffectfulTaskMethodOutcomeKind,
        error_payload: WorkflowInlinePayload,
    ) -> None:
        """Configure one exact binding and deterministic fake outcome.

        Parameters
        ----------
        binding
            Exact compiler-owned binding hosted by this test double.
        outcome_kind
            Exact SDK owner outcome returned by ``start``.
        error_payload
            Descriptor-compatible payload for failed-after-apply.
        """
        self.hosted_binding = binding
        self.retained_loader = InMemoryOwnerRecordLoader()
        self.configured_outcome_kind = outcome_kind
        self.error_payload = error_payload
        self.prepare_calls = 0
        self.start_calls = 0
        self.interrupt_start = False

    @property
    def implementation_binding(
        self,
    ) -> WorkflowEffectfulTaskMethodImplementationBinding:
        """Return the exact compiler-owned binding configured for this host.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationBinding
            Exact compiler-owned binding object.
        """
        return self.hosted_binding

    @property
    def owner_record_loader(self) -> OwnerRecordLoader:
        """Return the query-only in-memory retained-record loader.

        Returns
        -------
        OwnerRecordLoader
            Query-only in-memory retained-record boundary.
        """
        return self.retained_loader

    def _prepare(
        self,
        *,
        intent: EffectfulTaskMethodIntent,
        authorization_reference: AuthorizationReference,
    ) -> RetainedIntent:
        """Retain one exact intent without possible owner effect entry.

        Parameters
        ----------
        intent
            Exact plan-bound SDK intent to retain.
        authorization_reference
            Opaque authorization reference supplied by the engine.

        Returns
        -------
        RetainedIntent
            Immutable test-owned retained intent record.
        """
        del authorization_reference
        self.prepare_calls += 1
        reference: OwnerReference = OwnerReference(
            value="intent-" + intent.content_identity[-32:]
        )
        retained: RetainedIntent = RetainedIntent(
            owner_reference=reference,
            intent=intent,
        )
        self.retained_loader.intents[reference] = retained
        return retained

    def _start(
        self,
        *,
        retained_intent: RetainedIntent,
        authorization_reference: AuthorizationReference,
    ) -> RetainedOutcome:
        """Return one configured record without an external owner operation.

        Parameters
        ----------
        retained_intent
            Exact retained intent previously returned by ``prepare``.
        authorization_reference
            Opaque authorization reference supplied by the engine.

        Returns
        -------
        RetainedOutcome
            Immutable configured owner-outcome record.

        Raises
        ------
        RuntimeError
            The test requests interruption after possible owner entry.
        """
        del authorization_reference
        self.start_calls += 1
        if self.interrupt_start:
            raise RuntimeError("test-owned possible-entry interruption")
        kind: EffectfulTaskMethodOutcomeKind = self.configured_outcome_kind
        error_code: str | None = (
            "owner-failure"
            if kind is EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY
            else None
        )
        outcome: EffectfulTaskMethodOutcome = EffectfulTaskMethodOutcome(
            intent_content_identity=retained_intent.intent.content_identity,
            occurrence_identifier=(
                retained_intent.intent.occurrence_identifier
            ),
            attempt_identifier=retained_intent.intent.attempt_identifier,
            kind=kind,
            outputs=(),
            error_code=error_code,
            error_payload=(
                self.error_payload
                if kind is EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY
                else None
            ),
            reason_codes=(
                ()
                if kind
                in {
                    EffectfulTaskMethodOutcomeKind.SUCCEEDED,
                    EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY,
                }
                else (kind.value,)
            ),
            evidence=(),
        )
        reference: OwnerReference = OwnerReference(
            value="outcome-" + outcome.content_identity[-32:]
        )
        retained: RetainedOutcome = RetainedOutcome(
            owner_reference=reference,
            outcome=outcome,
        )
        self.retained_loader.outcomes[reference] = retained
        return retained


@dataclass(frozen=True, slots=True, kw_only=True)
class EffectfulEngineFixture:
    """Carry one compiler-backed EEA-3 test configuration.

    Parameters
    ----------
    plan
        Exact admitted compiler plan.
    initial_marking
        Caller-owned canonical initial marking.
    repository
        Fresh test-owned generic history repository.
    materializer
        Fresh pure input materializer.
    host
        Fresh non-effecting owner host.
    engine
        Fresh bounded Workflow effectful engine.
    authorization_reference
        Explicit opaque attempt authority reference.
    run_identity
        Caller-owned Workflow run identity.
    """

    plan: WorkflowEffectfulPlan
    initial_marking: CpnMarking
    repository: InMemoryRunHistoryRepository
    materializer: EmptyInputMaterializer
    host: NonEffectingTaskMethodHost
    engine: WorkflowEffectfulEngine
    authorization_reference: AuthorizationReference
    run_identity: WorkflowRunIdentity


class TestEffectfulExecutionEea3:
    """Own software verification of the EEA-3 boundary agreement.

    The tests exercise the public engine, replay, history, and nominal port
    surfaces together over non-effecting in-memory implementations. Passing
    establishes only the specified software behavior under these bounded
    fixtures; it does not establish durable-adapter, owner-integration,
    protected-effect, release, or deployment acceptance.
    """

    def _payload_contract(self) -> WorkflowPayloadContract:
        """Return the exact fake-host typed error payload contract.

        Returns
        -------
        WorkflowPayloadContract
            Literal descriptor-compatible error payload contract.
        """
        return WorkflowPayloadContract(
            role="owner-error",
            owner_identity=WorkflowPayloadOwnerIdentity("test.owner"),
            payload_type_identity=WorkflowPayloadTypeIdentity("test.error"),
            schema_identity=WorkflowPayloadSchemaIdentity("test.error.schema"),
            codec_identity=WorkflowPayloadCodecIdentity("test.error.codec"),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                "test.error.representation"
            ),
            media_type="application/octet-stream",
            maximum_byte_length=64,
        )

    def _error_payload(self) -> WorkflowInlinePayload:
        """Return one literal descriptor-compatible fake error payload.

        Returns
        -------
        WorkflowInlinePayload
            Bounded literal failed-after-apply payload.
        """
        payload: bytes = b"non-effecting-owner-failure"
        contract: WorkflowPayloadContract = self._payload_contract()
        return WorkflowInlinePayload(
            role=contract.role,
            owner_identity=contract.owner_identity,
            payload_type_identity=contract.payload_type_identity,
            schema_identity=contract.schema_identity,
            codec_identity=contract.codec_identity,
            representation_identity=contract.representation_identity,
            media_type=contract.media_type,
            payload=payload,
            byte_length=len(payload),
            payload_sha256=hashlib.sha256(payload).hexdigest(),
        )

    def _closure(self, *, routing: bool) -> WorkflowExecutionPlanClosure:
        """Compile one unit-result effectful Workflow with an error contract.

        Parameters
        ----------
        routing
            Whether the source includes an internal routing transition.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Compiler-produced closure with one effectful binding.
        """
        source: Workflow = (
            _source_fixture.effectful_routing_workflow()
            if routing
            else _source_fixture.effectful_workflow()
        )
        error_contract: WorkflowPayloadContract = self._payload_contract()
        task_error_contract: WorkflowTaskPayloadContract = (
            WorkflowTaskPayloadContract(
                owner_identity=error_contract.owner_identity,
                payload_type_identity=error_contract.payload_type_identity,
                schema_identity=error_contract.schema_identity,
                codec_identity=error_contract.codec_identity,
                representation_identity=(
                    error_contract.representation_identity
                ),
                media_type=error_contract.media_type,
                maximum_owner_byte_length=(error_contract.maximum_byte_length),
                contract_version="0.2.0a1",
            )
        )
        error_place_name: CpnPlaceName = CpnPlaceName("owner-error")
        error_port_name: CpnFragmentPortName = CpnFragmentPortName(
            "owner-error"
        )
        error_port: CpnFragmentPort = CpnFragmentPort(
            name=error_port_name,
            place_name=error_place_name,
            color_name=source.fragment.definition.colors[0].name,
        )
        source = replace(
            source,
            fragment=replace(
                source.fragment,
                definition=replace(
                    source.fragment.definition,
                    places=tuple(
                        sorted(
                            source.fragment.definition.places
                            + (
                                CpnPlaceDefinition(
                                    name=error_place_name,
                                    allowed_color_names=(
                                        source.fragment.definition.colors[
                                            0
                                        ].name,
                                    ),
                                ),
                            ),
                            key=lambda item: item.name.value,
                        )
                    ),
                ),
                exit_ports=tuple(
                    sorted(
                        source.fragment.exit_ports + (error_port,),
                        key=lambda item: item.name.value,
                    )
                ),
            ),
            method_boundaries=(
                replace(
                    source.method_boundaries[0],
                    errors=(
                        TaskErrorPort(
                            contract=TaskErrorContract(
                                error_code="owner-failure",
                                payload_contract=task_error_contract,
                                contract_version="0.2.0a1",
                            ),
                            port_name=error_port_name,
                        ),
                    ),
                ),
            ),
        )
        descriptor: EffectfulTaskMethodImplementationDescriptor = (
            EffectfulTaskMethodImplementationDescriptor(
                operation_name="test.eea3-non-effecting-operation",
                implementation_revision="test.eea3-non-effecting-operation.v1",
                input_contracts=(),
                output_contracts=(),
                error_contracts=(
                    EffectfulTaskMethodErrorContract(
                        error_code="owner-failure",
                        payload_contract=error_contract,
                    ),
                ),
                evidence_contracts=(),
                bounds=EffectfulTaskMethodImplementationBounds(
                    maximum_input_count=0,
                    maximum_output_count=0,
                    maximum_error_count=1,
                    maximum_evidence_count=0,
                    maximum_input_bytes=0,
                    maximum_output_bytes=0,
                    maximum_error_bytes=64,
                    maximum_evidence_bytes=0,
                    maximum_total_bytes=64,
                    maximum_reason_count=1,
                ),
            )
        )
        manifest: EffectfulTaskMethodImplementationManifest = (
            EffectfulTaskMethodImplementationManifest(
                package_name="test-eea3-non-effecting-host",
                package_version="1.0.0",
                distribution_sha256="9" * 64,
                descriptors=(descriptor,),
            )
        )
        selection: WorkflowEffectfulTaskMethodImplementationSelection = (
            WorkflowEffectfulTaskMethodImplementationSelection(
                task_identity=source.identity,
                method_boundary_identity=source.method_boundaries[0].identity,
                descriptor=descriptor,
                manifest=manifest,
            )
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(),
            effectful_implementation_selections=(selection,),
            cpn_execution_profile=_source_fixture.profile(),
            compiler_descriptor=_source_fixture.compiler_descriptor(),
        )

    def _fixture(
        self,
        *,
        outcome_kind: EffectfulTaskMethodOutcomeKind,
        routing: bool = False,
    ) -> EffectfulEngineFixture:
        """Return one fresh compiler-backed engine and non-effecting host.

        Parameters
        ----------
        outcome_kind
            Exact SDK outcome configured for the non-effecting host.
        routing
            Whether the compiler fixture includes internal routing.

        Returns
        -------
        EffectfulEngineFixture
            Fresh engine, repository, materializer, host, plan, and authorities.
        """
        closure: WorkflowExecutionPlanClosure = self._closure(routing=routing)
        plan: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )
        initial_marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=plan.execution_plan,
            token_place_suffix="/request",
            identifier="eea3-initial-marking",
        )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            plan.execution_plan.effectful_task_method_bindings[0]
        )
        repository: InMemoryRunHistoryRepository = (
            InMemoryRunHistoryRepository()
        )
        materializer: EmptyInputMaterializer = EmptyInputMaterializer()
        host: NonEffectingTaskMethodHost = NonEffectingTaskMethodHost(
            binding=binding,
            outcome_kind=outcome_kind,
            error_payload=self._error_payload(),
        )
        engine: WorkflowEffectfulEngine = WorkflowEffectfulEngine(
            repository=repository,
            input_materializer=materializer,
            task_method_hosts=(host,),
        )
        return EffectfulEngineFixture(
            plan=plan,
            initial_marking=initial_marking,
            repository=repository,
            materializer=materializer,
            host=host,
            engine=engine,
            authorization_reference=AuthorizationReference(
                value="eea3-explicit-attempt-authorization"
            ),
            run_identity=WorkflowRunIdentity("eea3-test-run"),
        )

    def _execute(
        self,
        *,
        fixture: EffectfulEngineFixture,
        maximum_transition_count: int = 10,
    ) -> WorkflowEffectfulRunResult:
        """Execute one bounded coordination call with fixture authorities.

        Parameters
        ----------
        fixture
            Fresh compiler-backed EEA-3 fixture.
        maximum_transition_count
            Exact durable transition bound for admission or replay.

        Returns
        -------
        WorkflowEffectfulRunResult
            Closed result of one bounded coordination call.
        """
        return fixture.engine.execute(
            plan=fixture.plan,
            run_identity=fixture.run_identity,
            initial_marking=fixture.initial_marking,
            authorization_reference=fixture.authorization_reference,
            maximum_transition_count=maximum_transition_count,
        )

    @pytest.mark.parametrize(
        (
            "outcome_kind",
            "expected_result_kind",
            "expected_event_count",
            "expected_redispatch_block",
        ),
        (
            pytest.param(
                EffectfulTaskMethodOutcomeKind.REJECTED_BEFORE_EFFECT,
                WorkflowEffectfulRunResultKind.PAUSED,
                4,
                False,
                id="rejected-before-effect-pauses-with-linked-outcome",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
                WorkflowEffectfulRunResultKind.PAUSED,
                4,
                False,
                id="known-not-applied-pauses-with-linked-outcome",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.SUCCEEDED,
                WorkflowEffectfulRunResultKind.PROGRESSED,
                5,
                True,
                id="succeeded-commits-one-cpn-transition",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY,
                WorkflowEffectfulRunResultKind.PAUSED,
                4,
                True,
                id="failed-after-apply-pauses-with-linked-outcome",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
                WorkflowEffectfulRunResultKind.PAUSED,
                4,
                True,
                id="ambiguous-pauses-with-linked-outcome",
            ),
        ),
    )
    def test__execute__preserves_all_five_owner_outcomes(
        self,
        *,
        outcome_kind: EffectfulTaskMethodOutcomeKind,
        expected_result_kind: WorkflowEffectfulRunResultKind,
        expected_event_count: int,
        expected_redispatch_block: bool,
    ) -> None:
        """Preserve every exact owner-outcome classification.

        Parameters
        ----------
        outcome_kind
            Exact SDK owner outcome configured for this case.
        expected_result_kind
            Independent expected Workflow technical result family.
        expected_event_count
            Independent expected durable history length.
        expected_redispatch_block
            Independent replacement-dispatch predicate oracle.

        The public engine executes the same bounded host shape for each closed
        SDK outcome partition. Literal result families, event counts, and the
        public redispatch predicate are the independent oracles. Acceptance
        requires exact equality and one prepare/start pair per case. These
        non-effecting fixtures do not establish owner-domain classification.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=outcome_kind
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert result.kind is expected_result_kind
        assert result.run_history is not None
        assert len(result.run_history.events) == expected_event_count
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 1
        assert fixture.materializer.calls == 1
        retained_outcome: RetainedOutcome = next(
            iter(fixture.host.retained_loader.outcomes.values())
        )
        assert (
            effectful_task_method_outcome_blocks_automatic_redispatch(
                retained_outcome.outcome
            )
            is expected_redispatch_block
        )
        if outcome_kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED:
            assert result.committed_event_kind is (
                EventKind.EFFECTFUL_SUCCESS_COMMITTED
            )
            assert result.outcome_kind is None
        else:
            assert result.outcome_kind is outcome_kind
            assert result.run_history.events[-1].kind is (
                EventKind.EFFECTFUL_OUTCOME_LINKED
            )

    def test__execute__rejects_equal_reconstructed_host_binding(self) -> None:
        """Reject a host whose equal binding is not the compiler object.

        The public engine receives a host rebuilt from equal represented state.
        Object identity against the compiler plan is the independent oracle.
        Acceptance requires incompatibility before history or owner calls. This
        test does not establish deployment-host discovery or adoption.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        substituted_binding: WorkflowEffectfulTaskMethodImplementationBinding
        substituted_binding = replace(fixture.host.hosted_binding)
        substituted_host: NonEffectingTaskMethodHost = (
            NonEffectingTaskMethodHost(
                binding=substituted_binding,
                outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
                error_payload=self._error_payload(),
            )
        )
        substituted_engine: WorkflowEffectfulEngine = WorkflowEffectfulEngine(
            repository=fixture.repository,
            input_materializer=fixture.materializer,
            task_method_hosts=(substituted_host,),
        )
        fixture = replace(
            fixture,
            host=substituted_host,
            engine=substituted_engine,
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        exact_binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            fixture.plan.execution_plan.effectful_task_method_bindings[0]
        )
        assert substituted_binding == exact_binding
        assert substituted_binding is not exact_binding
        assert result.kind is WorkflowEffectfulRunResultKind.INCOMPATIBLE
        assert result.code == "host_coverage_mismatch"
        assert fixture.repository.retained is None
        assert substituted_host.prepare_calls == 0
        assert substituted_host.start_calls == 0

    def test__success_admission_identity__matches_literal_preimage(
        self,
    ) -> None:
        """Lock the EEA-3 success-admission domain to a literal oracle.

        The public derivation method receives fixed literal semantic inputs.
        The independently recorded digest string is the exact oracle, and
        equality is the acceptance condition. This vector establishes only the
        declared identity preimage, not cryptographic suitability generally.
        """
        identity: str = SuccessCommitted.derive_admission_identity(
            implementation_binding_content_identity="binding-literal",
            occurrence_identity=WorkflowOccurrenceIdentity(
                "occurrence-literal"
            ),
            attempt_identity=WorkflowAttemptIdentity("attempt-literal"),
            outcome_content_identity="outcome-literal",
        )

        assert identity == (
            "projectkoios.workflow.effectful-success-admission:1:"
            "ec277fd6ef5e4beac9fd6a4a53bd5e4c5366d06f34294188ae86bdb887a1646a"
        )

    def test__execute__routes_then_succeeds_then_settles(self) -> None:
        """Commit routing, success, and completion separately.

        Three public engine calls advance one routed effectful run and a fourth
        replays its settlement. The literal event-kind sequence is the oracle.
        Acceptance requires one owner start, exact ordering, and
        side-effect-free settled replay. In-memory retention is not durability
        evidence.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
            routing=True,
        )

        routing: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        success: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        settled: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        replayed_settlement: WorkflowEffectfulRunResult = self._execute(
            fixture=fixture
        )

        assert routing.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert routing.committed_event_kind is EventKind.ROUTING_COMMITTED
        assert success.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert success.committed_event_kind is (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )
        assert settled.kind is WorkflowEffectfulRunResultKind.SETTLED
        assert settled.settlement_kind is SettlementKind.COMPLETED
        assert (
            replayed_settlement.kind is WorkflowEffectfulRunResultKind.SETTLED
        )
        assert replayed_settlement.settlement_kind is SettlementKind.COMPLETED
        assert fixture.host.start_calls == 1
        assert fixture.repository.retained is not None
        assert tuple(
            event.kind for event in fixture.repository.retained.events
        ) == (
            EventKind.RUN_ADMITTED,
            EventKind.ROUTING_COMMITTED,
            EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            EventKind.EFFECTFUL_INTENT_LINKED,
            EventKind.EFFECTFUL_OUTCOME_LINKED,
            EventKind.EFFECTFUL_SUCCESS_COMMITTED,
            EventKind.RUN_SETTLED,
        )

    def test__settlement__classifies_empty_marking_as_quiescent(self) -> None:
        """Settle an empty canonical marking without owner preparation.

        The public engine receives an admitted marking with every token removed.
        The contract's empty-marking classification is the independent oracle.
        Acceptance requires `QUIESCENT` and zero owner calls. This case does not
        classify nonempty unenabled or terminal markings.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        empty_marking: CpnMarking = replace(
            fixture.initial_marking,
            places=tuple(
                replace(place_marking, tokens=())
                for place_marking in fixture.initial_marking.places
            ),
        )
        fixture = replace(fixture, initial_marking=empty_marking)

        settled: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert settled.kind is WorkflowEffectfulRunResultKind.SETTLED
        assert settled.settlement_kind is SettlementKind.QUIESCENT
        assert fixture.host.prepare_calls == 0
        assert fixture.host.start_calls == 0

    def test__settlement__classifies_unenabled_marking_as_deadlocked(
        self,
    ) -> None:
        """Settle an unenabled nonempty marking as deadlocked.

        The public engine receives one nonterminal token that enables no
        transition. The settlement partition supplies the independent oracle.
        Acceptance requires `DEADLOCKED` and zero owner calls. This fixture does
        not establish domain-level deadlock recovery policy.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        deadlocked_marking: CpnMarking = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
                plan=fixture.plan.execution_plan,
                token_place_suffix="/ready",
                identifier="eea3-deadlocked-marking",
            )
        )
        fixture = replace(fixture, initial_marking=deadlocked_marking)

        settled: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert settled.kind is WorkflowEffectfulRunResultKind.SETTLED
        assert settled.settlement_kind is SettlementKind.DEADLOCKED
        assert fixture.host.prepare_calls == 0
        assert fixture.host.start_calls == 0

    def test__restart__linked_intent_never_reinvokes_start(self) -> None:
        """Stop for owner evidence after possible entry and on every restart.

        The fake host interrupts the sole public start boundary after counting
        possible entry, then the engine is called again. The retained intent
        fence is the oracle. Acceptance requires waiting twice and exactly one
        start call; no owner reconciliation behavior is claimed.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.host.interrupt_start = True

        interrupted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        fixture.host.interrupt_start = False
        restarted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert interrupted.kind is (
            WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        )
        assert restarted.kind is (
            WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        )
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 1
        assert restarted.run_history is not None
        assert restarted.run_history.events[-1].kind is (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

    def test__append_readback__retained_intent_link_returns_waiting(
        self,
    ) -> None:
        """Treat lost intent-link acknowledgement as no invocation grant.

        The repository retains the intent link but returns indeterminate from
        compare-and-append. Direct `APPENDED` status is the independent grant
        oracle. Acceptance requires waiting, an exact retained link, and zero
        start calls. This does not infer which concurrent writer appended it.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.indeterminate_after_commit = (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert result.kind is (
            WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        )
        assert result.code == "intent_link_not_newly_appended"
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 0
        assert result.run_history is not None
        assert result.run_history.events[-1].kind is (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

    def test__idempotent_intent_link__returns_waiting_without_start(
        self,
    ) -> None:
        """Treat an idempotent intent-link response as no invocation grant.

        The repository reports that the exact intent link was already retained.
        The append-status contract is the independent oracle. Acceptance
        requires waiting with one preparation and zero starts. This test does
        not authorize retry or reconciliation after the wait.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.idempotent_after_commit = (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert result.kind is (
            WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        )
        assert result.code == "intent_link_not_newly_appended"
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 0
        assert result.run_history is not None
        assert result.run_history.events[-1].kind is (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

    def test__idempotent_outcome__requires_fresh_replay_before_success(
        self,
    ) -> None:
        """Require replay after a non-new owner outcome link.

        The direct intent appender starts once, then receives an idempotent
        outcome-link response. The technical conflict and owner call snapshot
        are the independent oracles. Acceptance requires success only on a
        fresh replay with no second start; durability is not established.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.idempotent_after_commit = (
            EventKind.EFFECTFUL_OUTCOME_LINKED
        )

        retained: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        start_calls_after_retention: int = fixture.host.start_calls
        resumed: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert retained.kind is WorkflowEffectfulRunResultKind.HISTORY_CONFLICT
        assert retained.code == "non_new_outcome_requires_replay"
        assert start_calls_after_retention == 1
        assert resumed.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert resumed.committed_event_kind is (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )
        assert fixture.host.start_calls == 1

    def test__outcome_readback__preserves_indeterminate_then_replays(
        self,
    ) -> None:
        """Preserve outcome-link indeterminacy before fresh success replay.

        The owner starts once and the repository retains the outcome link while
        losing its acknowledgement. The repository status and owner counters
        are the independent oracles. Acceptance requires an indeterminate first
        result and success on fresh replay without a second owner start.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.indeterminate_after_commit = (
            EventKind.EFFECTFUL_OUTCOME_LINKED
        )

        retained: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        start_calls_after_retention: int = fixture.host.start_calls
        resumed: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert retained.kind is (
            WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
        )
        assert retained.code == "non_new_outcome_requires_replay"
        assert start_calls_after_retention == 1
        assert resumed.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert resumed.committed_event_kind is (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )
        assert fixture.host.start_calls == 1

    def test__readback_with_neighbor__rejects_stale_intent_prefix(
        self,
    ) -> None:
        """Reject readback when a neighboring event follows the proposal.

        The repository retains the proposed intent link and a later outcome
        before returning indeterminate. Exact-head readback is the independent
        oracle. Acceptance requires repository indeterminacy and zero starts;
        the synthetic neighboring record is not owner-effect evidence.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.neighboring_outcome_after_commit = (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert result.kind is (
            WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
        )
        assert result.code == "repository_append_unresolved"
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 0
        assert fixture.repository.retained is not None
        assert fixture.repository.retained.events[-1].kind is (
            EventKind.EFFECTFUL_OUTCOME_LINKED
        )

    def test__idempotent_occurrence__requires_fresh_replay_before_prepare(
        self,
    ) -> None:
        """Return after a non-new occurrence before owner preparation.

        The first engine call receives an idempotent occurrence response and a
        second call performs fresh replay. The zero-call snapshot after the
        first call is the oracle. Acceptance requires a technical conflict and
        preparation/start only on the resumed call; this does not establish
        multi-process liveness.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.idempotent_after_commit = (
            EventKind.EFFECTFUL_OCCURRENCE_SELECTED
        )

        retained: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        prepare_calls_after_retention: int = fixture.host.prepare_calls
        start_calls_after_retention: int = fixture.host.start_calls
        resumed: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert retained.kind is WorkflowEffectfulRunResultKind.HISTORY_CONFLICT
        assert retained.code == "non_new_occurrence_requires_replay"
        assert prepare_calls_after_retention == 0
        assert start_calls_after_retention == 0
        assert resumed.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert resumed.committed_event_kind is (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 1

    def test__crash_before_occurrence_retention__does_not_prepare(self) -> None:
        """Stop before owner work when occurrence append is unresolved.

        The repository returns indeterminate without retaining the proposed
        occurrence. The retained admission-only stream is the independent
        oracle. Acceptance requires repository indeterminacy and zero owner
        calls. This does not claim the backend can resolve the uncertainty.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.indeterminate_before_commit = (
            EventKind.EFFECTFUL_OCCURRENCE_SELECTED
        )

        result: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert result.kind is (
            WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
        )
        assert fixture.host.prepare_calls == 0
        assert fixture.host.start_calls == 0
        assert fixture.repository.retained is not None
        assert tuple(
            event.kind for event in fixture.repository.retained.events
        ) == (EventKind.RUN_ADMITTED,)

    def test__crash_before_preparation__reuses_retained_occurrence(
        self,
    ) -> None:
        """Retry pure materialization under one retained occurrence.

        The first call interrupts input materialization after occurrence
        retention, and the second repeats the pure step. Exact occurrence
        identity reuse is the oracle. Acceptance requires one occurrence event
        and one eventual start; no protected owner effect is exercised.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.materializer.raise_error = True

        interrupted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        fixture.materializer.raise_error = False
        resumed: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert (
            interrupted.kind is WorkflowEffectfulRunResultKind.TECHNICAL_ERROR
        )
        assert resumed.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert fixture.host.prepare_calls == 1
        assert fixture.host.start_calls == 1
        assert resumed.run_history is not None
        occurrences: tuple[HistoryEvent, ...] = tuple(
            event
            for event in resumed.run_history.events
            if event.kind is EventKind.EFFECTFUL_OCCURRENCE_SELECTED
        )
        assert len(occurrences) == 1

    def test__crash_after_owner_retention__waits_without_redispatch(
        self,
    ) -> None:
        """Leave a committed intent fence when outcome linkage is unresolved.

        The fake owner retains an outcome while the generic outcome-link append
        remains unresolved. Absence of a generic outcome reference is the
        independent boundary oracle. Acceptance requires waiting and no second
        start. EEA-3 discovery or reconciliation is explicitly not claimed.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.indeterminate_before_commit = (
            EventKind.EFFECTFUL_OUTCOME_LINKED
        )

        interrupted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        restarted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert interrupted.kind is (
            WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
        )
        assert restarted.kind is (
            WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        )
        assert fixture.host.start_calls == 1
        assert fixture.repository.retained is not None
        assert fixture.repository.retained.events[-1].kind is (
            EventKind.EFFECTFUL_INTENT_LINKED
        )

    def test__crash_before_success_commit__refires_without_owner_entry(
        self,
    ) -> None:
        """Resume linked success by deterministic CPN refiring only.

        The first call retains a linked owner success but loses the generic
        success commit, and the next call replays it. The canonical successor
        and unchanged owner counters are the oracles. Acceptance requires one
        success commit and no owner re-entry; durability is not established.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        fixture.repository.indeterminate_before_commit = (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )

        interrupted: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        starts_before_restart: int = fixture.host.start_calls
        resumed: WorkflowEffectfulRunResult = self._execute(fixture=fixture)

        assert interrupted.kind is (
            WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
        )
        assert resumed.kind is WorkflowEffectfulRunResultKind.PROGRESSED
        assert resumed.committed_event_kind is (
            EventKind.EFFECTFUL_SUCCESS_COMMITTED
        )
        assert fixture.host.start_calls == starts_before_restart

    def test__transition_limit__settles_before_owner_preparation(self) -> None:
        """Let exact-limit settlement win before owner preparation.

        A retained history is reconstructed at its admitted transition bound
        while a transition remains selected. The exact bound and settlement
        contract are the independent oracle. Acceptance requires limit
        settlement and zero owner calls; natural settlement retains priority.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
            routing=True,
        )

        routing: WorkflowEffectfulRunResult = self._execute(
            fixture=fixture,
            maximum_transition_count=1,
        )
        limited: WorkflowEffectfulRunResult = self._execute(
            fixture=fixture,
            maximum_transition_count=1,
        )

        assert routing.committed_event_kind is EventKind.ROUTING_COMMITTED
        assert limited.kind is WorkflowEffectfulRunResultKind.SETTLED
        assert limited.settlement_kind is (
            SettlementKind.TRANSITION_LIMIT_REACHED
        )
        assert fixture.host.prepare_calls == 0
        assert fixture.host.start_calls == 0

    def test__replay__refires_success_without_host_invocation(self) -> None:
        """Refire retained success with zero new owner entry.

        Public replay receives the exact retained occurrence, intent, outcome,
        and owner records after the generic success commit is removed. Canonical
        refiring and literal counters are the independent oracles. Acceptance
        requires the successor state with unchanged host calls and no mutation.
        """
        fixture: EffectfulEngineFixture = self._fixture(
            outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED
        )
        live: WorkflowEffectfulRunResult = self._execute(fixture=fixture)
        assert live.run_history is not None
        starts_before_replay: int = fixture.host.start_calls
        prepares_before_replay: int = fixture.host.prepare_calls
        replay: WorkflowEffectfulReplay = WorkflowEffectfulReplay(
            task_method_hosts=(fixture.host,)
        )

        state: WorkflowEffectfulReplayState = replay.replay(
            plan=fixture.plan,
            run_identity=fixture.run_identity,
            initial_marking=fixture.initial_marking,
            run_history=live.run_history,
        )

        assert state.transition_count == 1
        assert state.marking_revision == 1
        assert state.pending_occurrence is None
        assert fixture.host.start_calls == starts_before_replay
        assert fixture.host.prepare_calls == prepares_before_replay
        assert fixture.host.retained_loader.intent_loads == 1
        assert fixture.host.retained_loader.outcome_loads == 1
