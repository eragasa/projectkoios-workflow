"""Verify nominal effectful repository, materializer, loader, and host ports.

The owner is the effectful-port artifact exposed by the package facade. These
ordinary software tests cover runtime nominal enforcement, bounded repository
correlation, and side-effect-free retained-record loading. They use local test
doubles and do not invoke owner effects or prove concrete persistence behavior.
"""

from __future__ import annotations

import inspect
from dataclasses import replace

import pytest
from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.execution.effectful import (
    AuthorizationReference,
    EventKind,
    FailureReference,
    HistoryAppendResult,
    HistoryAppendStatus,
    HistoryEvent,
    HistoryKey,
    HistoryLoadResult,
    HistoryLoadStatus,
    InputMaterializer,
    OwnerRecordLoader,
    OwnerReference,
    RepositoryReference,
    RetainedIntent,
    RetainedOutcome,
    RunAdmitted,
    RunHistory,
    RunHistoryRepository,
    StartAuthorizationAdmissionKind,
    StartAuthorizationAdmissionResult,
    StartAuthorizationAdmitter,
    TaskMethodHost,
    TaskMethodPreparationDisposition,
    TaskMethodPreparationResult,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
    EffectfulTaskMethodOutcomeKind,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
)

type TestBinding = WorkflowEffectfulTaskMethodImplementationBinding


class TestEffectfulPorts:
    """Own tests for the nominal EEA-1 runtime boundaries.

    Local subclasses implement only the abstract test seam needed by each
    method. Assertions target public final methods and closed result records,
    not a concrete repository, materializer, owner loader, or host.
    """

    def _binding(
        self,
    ) -> WorkflowEffectfulTaskMethodImplementationBinding:
        """Return one exact compiler-binding value for boundary tests.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationBinding
            Immutable effectful binding with no payload contracts.

        Notes
        -----
        The value is test-owned setup and does not claim compiler provenance.
        """
        bounds: EffectfulTaskMethodImplementationBounds = (
            EffectfulTaskMethodImplementationBounds(
                maximum_input_count=0,
                maximum_output_count=0,
                maximum_error_count=0,
                maximum_evidence_count=0,
                maximum_input_bytes=0,
                maximum_output_bytes=0,
                maximum_error_bytes=0,
                maximum_evidence_bytes=0,
                maximum_total_bytes=0,
                maximum_reason_count=1,
            )
        )
        descriptor: EffectfulTaskMethodImplementationDescriptor = (
            EffectfulTaskMethodImplementationDescriptor(
                operation_name="references.refresh-index",
                implementation_revision="references.refresh-index.v1",
                input_contracts=(),
                output_contracts=(),
                error_contracts=(),
                evidence_contracts=(),
                bounds=bounds,
            )
        )
        manifest: EffectfulTaskMethodImplementationManifest = (
            EffectfulTaskMethodImplementationManifest(
                package_name="projectkoios-references",
                package_version="1.0.0",
                distribution_sha256="c" * 64,
                descriptors=(descriptor,),
            )
        )
        return WorkflowEffectfulTaskMethodImplementationBinding(
            task_identity=TaskContentIdentity(
                "projectkoios.workflow.task:1:" + "a" * 64
            ),
            method_boundary_identity=TaskMethodBoundaryIdentity(
                "projectkoios.workflow.task-method-boundary:1:" + "b" * 64
            ),
            task_path=("root-workflow", "refresh-index"),
            transition_name=CpnTransitionName(
                "root-workflow/refresh-index/run"
            ),
            descriptor=descriptor,
            manifest=manifest,
            contract_version="0.2.0a1",
        )

    def _history(self) -> RunHistory:
        """Return one admitted single-event history for port tests.

        Returns
        -------
        RunHistory
            Complete immutable history prefix naming one repository authority.

        Notes
        -----
        The record is assembled in memory and does not claim repository
        durability, compare-and-append atomicity, or scheduling correctness.
        """
        admission: RunAdmitted = RunAdmitted(
            run_identity=WorkflowRunIdentity("run-ports"),
            execution_plan_closure_identity=WorkflowExecutionPlanClosureIdentity(
                "projectkoios.workflow.execution-plan-closure:1:" + "1" * 64
            ),
            execution_plan_identity=WorkflowExecutionPlanIdentity(
                "projectkoios.workflow.execution-plan:1:" + "2" * 64
            ),
            canonical_cpn_definition_identity=WorkflowCanonicalCpnDefinitionIdentity(
                "projectkoios.workflow.canonical-cpn-definition:1:" + "3" * 64
            ),
            initial_marking=CpnMarkingState(
                CpnMarking(
                    identifier=CpnMarkingIdentifier("marking-ports"),
                    definition_name=CpnDefinitionName("workflow"),
                    places=(),
                )
            ),
            initial_marking_revision=0,
            repository_reference=RepositoryReference(value="repository-ports"),
            terminal_place_names=(CpnPlaceName("done"),),
            maximum_transition_count=3,
        )
        history_key: HistoryKey = HistoryKey.from_run(
            run=admission.run_identity
        )
        event: HistoryEvent = HistoryEvent(
            history_key=history_key,
            sequence=0,
            predecessor=None,
            kind=EventKind.RUN_ADMITTED,
            body=admission,
        )
        return RunHistory(
            history_key=history_key,
            repository_reference=admission.repository_reference,
            events=(event,),
        )

    def test__repository__bounded_load_and_append_correlation(self) -> None:
        """Enforce load bounds and exact repository admission correlation.

        A local nominal repository returns one complete history and idempotent
        append acknowledgement. Acceptance requires exact readback, hard-bound
        rejection, and rejection of a first event naming another repository.
        The test does not prove storage atomicity or crash recovery.
        """
        history: RunHistory = self._history()

        class Repository(RunHistoryRepository):
            """Provide deterministic in-memory results for this test only."""

            def __init__(self, *, retained: RunHistory) -> None:
                """Retain the immutable history returned by this test double."""
                self.retained: RunHistory = retained

            @property
            def repository_reference(self) -> RepositoryReference:
                """Return the repository named by the retained admission."""
                return self.retained.repository_reference

            def _load(
                self, *, history_key: HistoryKey, maximum_event_count: int
            ) -> HistoryLoadResult:
                """Return the retained history without external I/O."""
                del history_key, maximum_event_count
                return HistoryLoadResult(
                    load_status=HistoryLoadStatus.LOADED,
                    run_history=self.retained,
                    failure_reference=None,
                )

            def _compare_and_append(
                self,
                *,
                history_key: HistoryKey,
                expected_head: object,
                event: HistoryEvent,
            ) -> HistoryAppendResult:
                """Return an idempotent acknowledgement for the exact event."""
                del history_key, expected_head
                return HistoryAppendResult(
                    append_status=HistoryAppendStatus.IDEMPOTENT,
                    history_event=event,
                    failure_reference=None,
                )

        repository: Repository = Repository(retained=history)
        loaded: HistoryLoadResult = repository.load(
            history_key=history.history_key,
            maximum_event_count=1,
        )
        appended: HistoryAppendResult = repository.compare_and_append(
            history_key=history.history_key,
            expected_head=None,
            event=history.events[0],
        )

        assert loaded.run_history == history
        assert appended.history_event == history.events[0]
        with pytest.raises(ValueError, match="outside its hard bound"):
            repository.load(
                history_key=history.history_key,
                maximum_event_count=0,
            )

        foreign_admission: RunAdmitted = replace(
            history.admission,
            repository_reference=RepositoryReference(
                value="another-repository"
            ),
        )
        foreign_event: HistoryEvent = HistoryEvent(
            history_key=history.history_key,
            sequence=0,
            predecessor=None,
            kind=EventKind.RUN_ADMITTED,
            body=foreign_admission,
        )
        with pytest.raises(ValueError, match="another repository"):
            repository.compare_and_append(
                history_key=history.history_key,
                expected_head=None,
                event=foreign_event,
            )

    def test__repository_results__failure_families_remain_distinct(
        self,
    ) -> None:
        """Keep repository outcomes separate from load and Workflow outcomes.

        Literal corrupt-load and conflict-append records demonstrate the allowed
        status partitions. Acceptance also requires an append status to be
        rejected by ``HistoryLoadResult``. This does not classify a real backend
        failure or owner outcome.
        """
        failure: FailureReference = FailureReference(
            value="repository-conflict"
        )

        assert (
            HistoryLoadResult(
                load_status=HistoryLoadStatus.CORRUPT,
                run_history=None,
                failure_reference=failure,
            ).load_status
            is HistoryLoadStatus.CORRUPT
        )
        assert (
            HistoryAppendResult(
                append_status=HistoryAppendStatus.CONFLICT,
                history_event=None,
                failure_reference=failure,
            ).append_status
            is HistoryAppendStatus.CONFLICT
        )
        with pytest.raises(TypeError, match="must match"):
            HistoryLoadResult(
                load_status=HistoryAppendStatus.CONFLICT,  # type: ignore[arg-type]
                run_history=None,
                failure_reference=failure,
            )

    def test__owner_loader__exact_reference_correlation(self) -> None:
        """Reject retained owner records returned for another reference.

        A local nominal loader returns immutable intent and outcome records.
        Matching references must load successfully, while a substituted intent
        reference must fail. No owner query, reconciliation, or protected effect
        is executed.
        """
        intent: EffectfulTaskMethodIntent = EffectfulTaskMethodIntent(
            binding_content_identity="binding-1",
            occurrence_identifier="occurrence-1",
            attempt_identifier="attempt-1",
            attempt_ordinal=0,
            inputs=(),
        )
        outcome: EffectfulTaskMethodOutcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("NOT_APPLIED",),
            evidence=(),
        )
        intent_reference: OwnerReference = OwnerReference(value="owner-intent")
        outcome_reference: OwnerReference = OwnerReference(
            value="owner-outcome"
        )

        class Loader(OwnerRecordLoader):
            """Return two preconstructed retained records for this test."""

            def __init__(
                self,
                *,
                retained_intent: RetainedIntent,
                retained_outcome: RetainedOutcome,
            ) -> None:
                """Retain immutable owner records returned by this double."""
                self.retained_intent: RetainedIntent = retained_intent
                self.retained_outcome: RetainedOutcome = retained_outcome

            def _load_intent(
                self, *, owner_reference: OwnerReference
            ) -> RetainedIntent:
                """Return the preconstructed intent without owner activity."""
                del owner_reference
                return self.retained_intent

            def _load_outcome(
                self, *, owner_reference: OwnerReference
            ) -> RetainedOutcome:
                """Return the preconstructed outcome without owner activity."""
                del owner_reference
                return self.retained_outcome

        loader: Loader = Loader(
            retained_intent=RetainedIntent(
                owner_reference=intent_reference,
                intent=intent,
            ),
            retained_outcome=RetainedOutcome(
                owner_reference=outcome_reference,
                outcome=outcome,
            ),
        )

        assert (
            loader.load_intent(owner_reference=intent_reference).intent
            == intent
        )
        assert (
            loader.load_outcome(owner_reference=outcome_reference).outcome
            == outcome
        )
        with pytest.raises(ValueError, match="reference differs"):
            loader.load_intent(
                owner_reference=OwnerReference(value="another-intent")
            )

    def test__input_materializer__pre_attempt_signature(self) -> None:
        """Materialize inputs without receiving a provisional attempt identity.

        The public method signature is inspected as a literal boundary oracle.
        Acceptance requires execution plan, marking state, binding state,
        implementation binding, occurrence identity, attempt ordinal, and
        authorization reference parameters, with no attempt identity. This
        structural test does not materialize owner payloads.
        """
        parameters: tuple[str, ...] = tuple(
            inspect.signature(InputMaterializer.materialize).parameters
        )

        assert parameters == (
            "self",
            "execution_plan",
            "marking_state",
            "binding_state",
            "implementation_binding",
            "occurrence_identity",
            "attempt_ordinal",
            "authorization_reference",
        )

    def test__input_materializer__rejects_equal_reconstructed_binding(
        self,
    ) -> None:
        """Reject an equal binding not owned by the execution-plan tuple.

        The test uses a minimal exact-type execution-plan shell because the
        identity-membership guard must fail before any other plan field is
        observed.
        The concrete materializer counts calls and must remain uninvoked.
        """
        owned: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._binding()
        )
        reconstructed: WorkflowEffectfulTaskMethodImplementationBinding = (
            replace(owned)
        )
        # Bypass full execution-plan construction deliberately: the identity-
        # membership fence must reject before any other plan attribute is read.
        execution_plan: WorkflowExecutionPlan = object.__new__(
            WorkflowExecutionPlan
        )
        object.__setattr__(
            execution_plan, "effectful_task_method_bindings", (owned,)
        )
        binding_state: BindingState = BindingState.from_binding(
            binding=CpnBinding(
                transition_name=owned.transition_name,
                variables=(),
            )
        )

        class Materializer(InputMaterializer):
            """Count any attempted materialization call."""

            def __init__(self) -> None:
                """Initialize the test-owned invocation counter."""
                self.calls: int = 0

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
                """Record a call that the final boundary must prevent."""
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
                return ()

        materializer: Materializer = Materializer()
        history: RunHistory = self._history()
        assert reconstructed == owned
        assert reconstructed is not owned

        with pytest.raises(ValueError, match="plan-owned binding"):
            materializer.materialize(
                execution_plan=execution_plan,
                marking_state=history.admission.initial_marking,
                binding_state=binding_state,
                implementation_binding=reconstructed,
                occurrence_identity=WorkflowOccurrenceIdentity(
                    "occurrence_identity-1"
                ),
                attempt_ordinal=0,
                authorization_reference=AuthorizationReference(
                    value="authorization_reference-1"
                ),
            )

        assert materializer.calls == 0

    @pytest.mark.parametrize(
        ("substitution", "expected_message"),
        (
            pytest.param("run", "another run", id="substituted-run"),
            pytest.param(
                "binding", "another binding", id="substituted-binding"
            ),
            pytest.param(
                "occurrence",
                "another occurrence",
                id="substituted-occurrence",
            ),
            pytest.param(
                "attempt", "another attempt", id="substituted-attempt"
            ),
            pytest.param("intent", "another intent", id="substituted-intent"),
            pytest.param(
                "owner_reference",
                "another owner intent reference",
                id="substituted-owner-intent-reference",
            ),
            pytest.param(
                "authorization_reference",
                "another authorization reference",
                id="substituted-authorization-reference",
            ),
        ),
    )
    def test__authorization_admitter__rejects_substituted_result(
        self,
        *,
        substitution: str,
        expected_message: str,
    ) -> None:
        """Reject every substituted final-authorization correlation field.

        Parameters
        ----------
        substitution
            Exact result field replaced by the local fake adapter.
        expected_message
            Literal public-boundary error fragment for that field.

        Each case changes one field from an otherwise exact result. The literal
        error family is the independent oracle. This proves Workflow
        correlation enforcement only, not application grant evaluation.
        """
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._binding()
        )
        execution_plan: WorkflowExecutionPlan = object.__new__(
            WorkflowExecutionPlan
        )
        object.__setattr__(
            execution_plan, "effectful_task_method_bindings", (binding,)
        )
        run_identity: WorkflowRunIdentity = WorkflowRunIdentity("run-admit")
        occurrence_identity: WorkflowOccurrenceIdentity = (
            WorkflowOccurrenceIdentity("occurrence-admit")
        )
        attempt_identity: WorkflowAttemptIdentity = WorkflowAttemptIdentity(
            "attempt-admit"
        )
        authorization_reference: AuthorizationReference = (
            AuthorizationReference(value="authorization-admit")
        )
        retained_intent: RetainedIntent = RetainedIntent(
            owner_reference=OwnerReference(value="owner-intent-admit"),
            intent=EffectfulTaskMethodIntent(
                binding_content_identity=binding.content_identity,
                occurrence_identifier=occurrence_identity.value,
                attempt_identifier=attempt_identity.value,
                attempt_ordinal=0,
                inputs=(),
            ),
        )

        class Admitter(StartAuthorizationAdmitter):
            """Return one deliberately substituted result."""

            def _admit(
                self,
                *,
                execution_plan: WorkflowExecutionPlan,
                run_identity: WorkflowRunIdentity,
                implementation_binding: (
                    WorkflowEffectfulTaskMethodImplementationBinding
                ),
                occurrence_identity: WorkflowOccurrenceIdentity,
                attempt_identity: WorkflowAttemptIdentity,
                retained_intent: RetainedIntent,
                authorization_reference: AuthorizationReference,
            ) -> StartAuthorizationAdmissionResult:
                """Return a result with one selected correlation replacement.

                Parameters
                ----------
                execution_plan
                    Exact admitted test plan.
                run_identity
                    Exact Workflow run identity.
                implementation_binding
                    Exact plan-owned compiler binding.
                occurrence_identity
                    Exact retained occurrence identity.
                attempt_identity
                    Exact expected attempt identity.
                retained_intent
                    Exact fake owner-retained intent.
                authorization_reference
                    Exact correlation-only authorization reference.

                Returns
                -------
                StartAuthorizationAdmissionResult
                    Deliberately mismatched result for rejection.
                """
                del execution_plan
                result: StartAuthorizationAdmissionResult = (
                    StartAuthorizationAdmissionResult(
                        admission_kind=(
                            StartAuthorizationAdmissionKind.ADMITTED
                        ),
                        run_identity=run_identity,
                        implementation_binding_content_identity=(
                            implementation_binding.content_identity
                        ),
                        occurrence_identity=occurrence_identity,
                        attempt_identity=attempt_identity,
                        intent_content_identity=(
                            retained_intent.intent.content_identity
                        ),
                        owner_intent_reference=(
                            retained_intent.owner_reference
                        ),
                        authorization_reference=authorization_reference,
                    )
                )
                if substitution == "run":
                    return replace(
                        result,
                        run_identity=WorkflowRunIdentity("substituted-run"),
                    )
                if substitution == "binding":
                    return replace(
                        result,
                        implementation_binding_content_identity=(
                            "substituted-binding"
                        ),
                    )
                if substitution == "occurrence":
                    return replace(
                        result,
                        occurrence_identity=WorkflowOccurrenceIdentity(
                            "substituted-occurrence"
                        ),
                    )
                if substitution == "attempt":
                    return replace(
                        result,
                        attempt_identity=WorkflowAttemptIdentity(
                            "substituted-attempt"
                        ),
                    )
                if substitution == "intent":
                    return replace(
                        result,
                        intent_content_identity="substituted-intent",
                    )
                if substitution == "owner_reference":
                    return replace(
                        result,
                        owner_intent_reference=OwnerReference(
                            value="substituted-owner-intent-reference"
                        ),
                    )
                return replace(
                    result,
                    authorization_reference=AuthorizationReference(
                        value="substituted-authorization-reference"
                    ),
                )

        with pytest.raises(ValueError, match=expected_message):
            Admitter().admit(
                execution_plan=execution_plan,
                run_identity=run_identity,
                implementation_binding=binding,
                occurrence_identity=occurrence_identity,
                attempt_identity=attempt_identity,
                retained_intent=retained_intent,
                authorization_reference=authorization_reference,
            )

    def test__preparation_result__round_trips_closed_disposition(self) -> None:
        """Preserve exact retained intent and owner disposition serialization.

        A literal preparation result is serialized and reconstructed through
        Mothership typed-record behavior. Exact equality is the oracle. This
        test does not claim that an owner journal derived the disposition.
        """
        intent: EffectfulTaskMethodIntent = EffectfulTaskMethodIntent(
            binding_content_identity="binding-preparation",
            occurrence_identifier="occurrence-preparation",
            attempt_identifier="attempt-preparation",
            attempt_ordinal=0,
            inputs=(),
        )
        result: TaskMethodPreparationResult = TaskMethodPreparationResult(
            retained_intent=RetainedIntent(
                owner_reference=OwnerReference(
                    value="owner-intent-preparation"
                ),
                intent=intent,
            ),
            disposition=(TaskMethodPreparationDisposition.PRIOR_START_CLAIM),
        )

        reconstructed: TaskMethodPreparationResult = (
            TaskMethodPreparationResult.from_json(result.to_json())
        )

        assert reconstructed == result
        assert reconstructed.disposition is (
            TaskMethodPreparationDisposition.PRIOR_START_CLAIM
        )

    def test__authorization_result__round_trips_all_correlations(
        self,
    ) -> None:
        """Preserve a final authorization result through the JSON boundary.

        Exact equality after inherited Mothership ``to_json`` and ``from_json``
        is the oracle. The literal result represents only a typed correlation
        record; it does not claim that any application grant was evaluated.
        """
        result: StartAuthorizationAdmissionResult = (
            StartAuthorizationAdmissionResult(
                admission_kind=StartAuthorizationAdmissionKind.ADMITTED,
                run_identity=WorkflowRunIdentity("run-authorization-json"),
                implementation_binding_content_identity=(
                    "binding-authorization-json"
                ),
                occurrence_identity=WorkflowOccurrenceIdentity(
                    "occurrence-authorization-json"
                ),
                attempt_identity=WorkflowAttemptIdentity(
                    "attempt-authorization-json"
                ),
                intent_content_identity="intent-authorization-json",
                owner_intent_reference=OwnerReference(
                    value="owner-intent-authorization-json"
                ),
                authorization_reference=AuthorizationReference(
                    value="authorization-json"
                ),
            )
        )

        reconstructed: StartAuthorizationAdmissionResult = (
            StartAuthorizationAdmissionResult.from_json(result.to_json())
        )

        assert reconstructed == result
        assert reconstructed.admission_kind is (
            StartAuthorizationAdmissionKind.ADMITTED
        )

    def test__task_host__rejects_foreign_binding_before_owner_entry(
        self,
    ) -> None:
        """Reject a foreign retained intent before possible owner entry.

        A local host counts calls to ``_start``. The retained intent names a
        different implementation-binding content identity, so the final public
        boundary must reject it while the counter remains zero.
        """
        implementation_binding = self._binding()
        intent: EffectfulTaskMethodIntent = EffectfulTaskMethodIntent(
            binding_content_identity="foreign-binding",
            occurrence_identifier="occurrence-1",
            attempt_identifier="attempt-1",
            attempt_ordinal=0,
            inputs=(),
        )
        retained_intent: RetainedIntent = RetainedIntent(
            owner_reference=OwnerReference(value="owner-intent"),
            intent=intent,
        )

        class Loader(OwnerRecordLoader):
            """Provide the nominal record loader required by the host."""

            def _load_intent(
                self, *, owner_reference: OwnerReference
            ) -> RetainedIntent:
                """Remain unreachable during foreign-binding rejection."""
                del owner_reference
                raise AssertionError("owner_record_loader must remain unused")

            def _load_outcome(
                self, *, owner_reference: OwnerReference
            ) -> RetainedOutcome:
                """Remain unreachable during foreign-binding rejection."""
                del owner_reference
                raise AssertionError("owner_record_loader must remain unused")

        class Host(TaskMethodHost):
            """Count possible-entry calls for one exact hosted binding."""

            def __init__(
                self,
                *,
                hosted: WorkflowEffectfulTaskMethodImplementationBinding,
                retained_loader: OwnerRecordLoader,
            ) -> None:
                """Retain the hosted binding, loader, and call counter."""
                hosted_binding: TestBinding = hosted
                self.hosted = hosted_binding
                self.retained_loader: OwnerRecordLoader = retained_loader
                self.starts: int = 0

            @property
            def implementation_binding(
                self,
            ) -> WorkflowEffectfulTaskMethodImplementationBinding:
                """Return the exact hosted implementation binding."""
                return self.hosted

            @property
            def owner_record_loader(self) -> OwnerRecordLoader:
                """Return the query-only retained-record loader."""
                return self.retained_loader

            def _prepare(
                self,
                *,
                intent: EffectfulTaskMethodIntent,
                authorization_reference: AuthorizationReference,
            ) -> TaskMethodPreparationResult:
                """Remain unreachable because this test begins after prepare."""
                del intent, authorization_reference
                raise AssertionError("prepare must remain unused")

            def _start(
                self,
                *,
                retained_intent: RetainedIntent,
                authorization_reference: AuthorizationReference,
            ) -> RetainedOutcome:
                """Count an invalid owner-entry call before failing the test."""
                del retained_intent, authorization_reference
                self.starts += 1
                raise AssertionError(
                    "foreign implementation_binding reached owner entry"
                )

        host: Host = Host(
            hosted=implementation_binding, retained_loader=Loader()
        )

        # The zero counter is the effect-safety oracle; an exception after
        # `_start` would be too late because the owner could already have acted.
        with pytest.raises(ValueError, match="retained intent binding differs"):
            host.start(
                retained_intent=retained_intent,
                authorization_reference=AuthorizationReference(
                    value="authorization_reference-1"
                ),
            )

        assert host.starts == 0

    def test__nominality__abstract_boundaries_are_non_overridable(self) -> None:
        """Expose runtime-enforced ABCs with final public operations.

        The five public port classes must remain abstract. Local subclasses that
        replace a final public operation are declared inside expected failure
        contexts. Acceptance is structural and does not demonstrate a valid
        concrete adapter implementation.
        """
        assert inspect.isabstract(RunHistoryRepository)
        assert inspect.isabstract(InputMaterializer)
        assert inspect.isabstract(OwnerRecordLoader)
        assert inspect.isabstract(StartAuthorizationAdmitter)
        assert inspect.isabstract(TaskMethodHost)

        with pytest.raises(TypeError, match="non-overridable"):

            class InvalidRepository(RunHistoryRepository):
                """Attempt to replace the final repository load operation."""

                def load(self) -> None:  # type: ignore[override]
                    """Illegally replace the final public method."""
                    return None

                @property
                def repository_reference(self) -> RepositoryReference:
                    """Return an otherwise valid repository reference."""
                    return RepositoryReference(value="invalid")

                def _load(self, **kwargs: object) -> HistoryLoadResult:
                    """Remain unreachable because class creation must fail."""
                    del kwargs
                    raise AssertionError

                def _compare_and_append(
                    self, **kwargs: object
                ) -> HistoryAppendResult:
                    """Remain unreachable because class creation must fail."""
                    del kwargs
                    raise AssertionError

        with pytest.raises(TypeError, match="non-overridable"):

            class InvalidMaterializer(InputMaterializer):
                """Attempt to replace the final materialization operation."""

                def materialize(self) -> None:  # type: ignore[override]
                    """Illegally replace the final public method."""
                    return None

        with pytest.raises(TypeError, match="non-overridable"):

            class InvalidLoader(OwnerRecordLoader):
                """Attempt to replace the final retained-intent loader."""

                def load_intent(self) -> None:  # type: ignore[override]
                    """Illegally replace the final public method."""
                    return None

                def _load_intent(  # type: ignore[override]
                    self, **kwargs: object
                ) -> object:
                    """Remain unreachable because class creation must fail."""
                    del kwargs
                    raise AssertionError

                def _load_outcome(  # type: ignore[override]
                    self, **kwargs: object
                ) -> object:
                    """Remain unreachable because class creation must fail."""
                    del kwargs
                    raise AssertionError

        with pytest.raises(TypeError, match="non-overridable"):

            class InvalidAdmitter(StartAuthorizationAdmitter):
                """Attempt to replace the final authorization operation."""

                def admit(self) -> None:  # type: ignore[override]
                    """Illegally replace the final public method."""
                    return None

        class AdmitMixin:
            """Supply an inherited method that would precede the final port."""

            def admit(self) -> None:
                """Illegally shadow the final authorization operation."""
                return None

        with pytest.raises(TypeError, match="non-overridable"):
            type(
                "InvalidMixedAdmitter",
                (AdmitMixin, StartAuthorizationAdmitter),
                {
                    "__doc__": (
                        "Attempt to bypass the final method through MRO "
                        "ordering."
                    )
                },
            )

        with pytest.raises(TypeError, match="non-overridable"):

            class InvalidHost(TaskMethodHost):
                """Attempt to replace the final owner preparation operation."""

                def prepare(self) -> None:  # type: ignore[override]
                    """Illegally replace the final public method."""
                    return None
