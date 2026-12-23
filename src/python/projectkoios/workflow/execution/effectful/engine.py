"""Bounded live coordination for effectful Workflow execution."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.definitions import CpnTransitionDefinition
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.firer.service import (
    CpnTransitionFirer,
)
from projectkoios.petrinet.cpn.values import CpnToken
from projectkoios.serialization.enums import StrWireEnum
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.execution.effectful.history import (
    EventBody,
    EventKind,
    HistoryEvent,
    IntentLinked,
    OccurrenceSelected,
    OutcomeLinked,
    RoutingCommitted,
    RunAdmitted,
    RunHistory,
    RunSettled,
    SettlementKind,
    SuccessCommitted,
)
from projectkoios.workflow.execution.effectful.keys import (
    AuthorizationReference,
    BindingKey,
    EventKey,
    FailureReference,
    HistoryKey,
    InputWitness,
    OwnerReference,
    RepositoryReference,
    RequestCommitment,
)
from projectkoios.workflow.execution.effectful.plan import WorkflowEffectfulPlan
from projectkoios.workflow.execution.effectful.ports import (
    HistoryAppendResult,
    HistoryAppendStatus,
    HistoryLoadResult,
    HistoryLoadStatus,
    InputMaterializer,
    RetainedIntent,
    RetainedOutcome,
    RunHistoryRepository,
    TaskMethodHost,
)
from projectkoios.workflow.execution.effectful.replay import (
    WorkflowEffectfulReplay,
    WorkflowEffectfulReplayState,
)
from projectkoios.workflow.execution.effectful.scheduler import (
    WorkflowEffectfulRoutingDecision,
    WorkflowEffectfulScheduler,
    WorkflowEffectfulSchedulingDecision,
    WorkflowEffectfulSchedulingFailed,
    WorkflowEffectfulSettledDecision,
    WorkflowEffectfulTaskDecision,
)
from projectkoios.workflow.runtime.effectful_task_methods import (
    admit_effectful_task_method_success,
    construct_effectful_task_method_intent,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcomeKind,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

_MAX_HISTORY_EVENTS: int = 1_000_000
_MAX_TRANSITIONS: int = 100_000


class WorkflowEffectfulRunResultKind(StrWireEnum):
    """Closed technical outcomes for one effectful engine coordination call."""

    SETTLED = "SETTLED"
    PROGRESSED = "PROGRESSED"
    PAUSED = "PAUSED"
    WAITING_FOR_OWNER_EVIDENCE = "WAITING_FOR_OWNER_EVIDENCE"
    HISTORY_CONFLICT = "HISTORY_CONFLICT"
    REPOSITORY_INDETERMINATE = "REPOSITORY_INDETERMINATE"
    INCOMPATIBLE = "INCOMPATIBLE"
    TECHNICAL_ERROR = "TECHNICAL_ERROR"


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulRunResult:
    """Return one closed effectful-engine coordination observation.

    Parameters
    ----------
    run_identity
        Exact caller-owned Workflow run identity.
    kind
        Closed technical result kind.
    run_history
        Latest trusted complete history prefix, when available.
    committed_event_kind
        Routing or success event committed for ``PROGRESSED``.
    settlement_kind
        Exact retained settlement for ``SETTLED``.
    occurrence_identity
        Exact pending occurrence for paused or waiting results.
    outcome_content_identity
        Exact linked non-success outcome content identity for ``PAUSED``.
    owner_outcome_reference
        Opaque owner-retained outcome reference for ``PAUSED``.
    outcome_kind
        Exact linked non-success SDK outcome kind for ``PAUSED``.
    failure_reference
        Compact technical evidence correlation for failure families.
    code
        Stable Workflow code for waiting and failure families.
    """

    run_identity: WorkflowRunIdentity
    kind: WorkflowEffectfulRunResultKind
    run_history: RunHistory | None
    committed_event_kind: EventKind | None = None
    settlement_kind: SettlementKind | None = None
    occurrence_identity: WorkflowOccurrenceIdentity | None = None
    outcome_content_identity: str | None = None
    owner_outcome_reference: OwnerReference | None = None
    outcome_kind: EffectfulTaskMethodOutcomeKind | None = None
    failure_reference: FailureReference | None = None
    code: str | None = None

    def __post_init__(self) -> None:
        """Validate the closed result-field partition.

        Raises
        ------
        TypeError
            A public field has the wrong exact nominal type.
        ValueError
            Fields do not match the selected technical result kind.
        """
        if type(self.run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(self.kind) is not WorkflowEffectfulRunResultKind:
            raise TypeError("kind must be WorkflowEffectfulRunResultKind")
        if (
            self.run_history is not None
            and type(self.run_history) is not RunHistory
        ):
            raise TypeError("run_history must be RunHistory or None")
        if (
            self.committed_event_kind is not None
            and type(self.committed_event_kind) is not EventKind
        ):
            raise TypeError("committed_event_kind must be EventKind or None")
        if (
            self.settlement_kind is not None
            and type(self.settlement_kind) is not SettlementKind
        ):
            raise TypeError("settlement_kind must be SettlementKind or None")
        if (
            self.occurrence_identity is not None
            and type(self.occurrence_identity) is not WorkflowOccurrenceIdentity
        ):
            raise TypeError(
                "occurrence_identity must be WorkflowOccurrenceIdentity or None"
            )
        if self.outcome_content_identity is not None:
            if type(self.outcome_content_identity) is not str:
                raise TypeError(
                    "outcome_content_identity must be a built-in str or None"
                )
            if (
                not self.outcome_content_identity
                or len(self.outcome_content_identity) > 4_096
            ):
                raise ValueError(
                    "outcome_content_identity must be nonempty and bounded"
                )
        if (
            self.owner_outcome_reference is not None
            and type(self.owner_outcome_reference) is not OwnerReference
        ):
            raise TypeError(
                "owner_outcome_reference must be OwnerReference or None"
            )
        if (
            self.outcome_kind is not None
            and type(self.outcome_kind) is not EffectfulTaskMethodOutcomeKind
        ):
            raise TypeError(
                "outcome_kind must be EffectfulTaskMethodOutcomeKind or None"
            )
        if (
            self.failure_reference is not None
            and type(self.failure_reference) is not FailureReference
        ):
            raise TypeError(
                "failure_reference must be FailureReference or None"
            )
        if self.code is not None:
            if type(self.code) is not str:
                raise TypeError("code must be a built-in str or None")
            if not self.code or len(self.code) > 4_096:
                raise ValueError("code must be nonempty and bounded or None")
        if (
            self.run_history is not None
            and self.run_history.admission.run_identity != self.run_identity
        ):
            raise ValueError("run_history belongs to another run identity")
        outcome_fields: tuple[object | None, ...] = (
            self.outcome_content_identity,
            self.owner_outcome_reference,
            self.outcome_kind,
        )
        if self.kind is WorkflowEffectfulRunResultKind.PROGRESSED:
            if (
                self.run_history is None
                or self.committed_event_kind
                not in {
                    EventKind.ROUTING_COMMITTED,
                    EventKind.EFFECTFUL_SUCCESS_COMMITTED,
                }
                or self.settlement_kind is not None
                or self.occurrence_identity is not None
                or any(item is not None for item in outcome_fields)
                or self.failure_reference is not None
                or self.code is not None
            ):
                raise ValueError("PROGRESSED fields differ from the contract")
            return
        if self.kind is WorkflowEffectfulRunResultKind.SETTLED:
            if (
                self.run_history is None
                or self.settlement_kind is None
                or self.committed_event_kind is not None
                or self.occurrence_identity is not None
                or any(item is not None for item in outcome_fields)
                or self.failure_reference is not None
                or self.code is not None
            ):
                raise ValueError("SETTLED fields differ from the contract")
            return
        if self.kind is WorkflowEffectfulRunResultKind.PAUSED:
            if (
                self.run_history is None
                or self.occurrence_identity is None
                or any(item is None for item in outcome_fields)
                or self.outcome_kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED
                or self.committed_event_kind is not None
                or self.settlement_kind is not None
                or self.failure_reference is not None
                or self.code is not None
            ):
                raise ValueError("PAUSED fields differ from the contract")
            return
        if (
            self.kind
            is WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
        ):
            if (
                self.run_history is None
                or self.occurrence_identity is None
                or self.code is None
                or self.committed_event_kind is not None
                or self.settlement_kind is not None
                or any(item is not None for item in outcome_fields)
                or self.failure_reference is not None
            ):
                raise ValueError(
                    "WAITING_FOR_OWNER_EVIDENCE fields differ from the contract"
                )
            return
        if (
            self.failure_reference is None
            or self.code is None
            or self.committed_event_kind is not None
            or self.settlement_kind is not None
            or self.occurrence_identity is not None
            or any(item is not None for item in outcome_fields)
        ):
            raise ValueError(
                "failed engine-result fields differ from the contract"
            )


class WorkflowEffectfulEngine:
    """Coordinate one bounded effectful transition or terminal observation.

    Notes
    -----
    Each call loads and purely replays the complete generic history before live
    work. A host ``start`` is reachable only after this call receives the direct
    new-append acknowledgement for the corresponding intent link. Idempotence,
    readback, and restart from a retained link never reinvoke the owner.
    """

    _repository: RunHistoryRepository
    _input_materializer: InputMaterializer
    _hosts: dict[str, TaskMethodHost]

    __slots__: tuple[str, ...] = (
        "_repository",
        "_input_materializer",
        "_hosts",
    )

    def __init__(
        self,
        *,
        repository: RunHistoryRepository,
        input_materializer: InputMaterializer,
        task_method_hosts: tuple[TaskMethodHost, ...],
    ) -> None:
        """Configure one repository, materializer, and exact host inventory.

        Parameters
        ----------
        repository
            Nominal generic run-history authority.
        input_materializer
            Nominal bounded pre-attempt input authority.
        task_method_hosts
            Exact compiler-binding hosts available to this engine.

        Raises
        ------
        TypeError
            A collaborator or host property has the wrong nominal type.
        ValueError
            Host binding identities repeat.
        """
        if not isinstance(repository, RunHistoryRepository):
            raise TypeError("repository must be RunHistoryRepository")
        if not isinstance(input_materializer, InputMaterializer):
            raise TypeError("input_materializer must be InputMaterializer")
        if type(task_method_hosts) is not tuple or any(
            not isinstance(item, TaskMethodHost) for item in task_method_hosts
        ):
            raise TypeError(
                "task_method_hosts must be a tuple of TaskMethodHost"
            )
        hosts: dict[str, TaskMethodHost] = {}
        host: TaskMethodHost
        for host in task_method_hosts:
            binding: WorkflowEffectfulTaskMethodImplementationBinding = (
                host.implementation_binding
            )
            if type(binding) is not (
                WorkflowEffectfulTaskMethodImplementationBinding
            ):
                raise TypeError(
                    "host implementation_binding must be "
                    "WorkflowEffectfulTaskMethodImplementationBinding"
                )
            if binding.content_identity in hosts:
                raise ValueError(
                    "task method host binding identities must be unique"
                )
            hosts[binding.content_identity] = host
        self._repository = repository
        self._input_materializer = input_materializer
        self._hosts = hosts

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate engine orchestration policy.

        Parameters
        ----------
        **kwargs
            Ignored subclass-construction arguments.

        Raises
        ------
        TypeError
            Always; effectful engine ordering is closed.
        """
        del kwargs
        raise TypeError("WorkflowEffectfulEngine is not subclassable")

    def execute(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        initial_marking: CpnMarking,
        authorization_reference: AuthorizationReference,
        maximum_transition_count: int = 10_000,
    ) -> WorkflowEffectfulRunResult:
        """Coordinate at most one routing or effectful success transition.

        Parameters
        ----------
        plan
            Exact admitted effectful compiler plan.
        run_identity
            Exact caller-owned Workflow run identity.
        initial_marking
            Exact initial marking for first admission and restart validation.
        authorization_reference
            Opaque separately owned authorization for a newly selected attempt.
        maximum_transition_count
            Positive bound retained by first admission and reused on restart.

        Returns
        -------
        WorkflowEffectfulRunResult
            Closed progress, settlement, pause, wait, or technical result.

        Raises
        ------
        TypeError
            A public argument has the wrong exact nominal type.
        ValueError
            The transition bound is outside ``1..100000``.
        """
        if type(plan) is not WorkflowEffectfulPlan:
            raise TypeError("plan must be WorkflowEffectfulPlan")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(initial_marking) is not CpnMarking:
            raise TypeError("initial_marking must be CpnMarking")
        if type(authorization_reference) is not AuthorizationReference:
            raise TypeError(
                "authorization_reference must be AuthorizationReference"
            )
        if type(maximum_transition_count) is not int:
            raise TypeError("maximum_transition_count must be a built-in int")
        if not 1 <= maximum_transition_count <= _MAX_TRANSITIONS:
            raise ValueError("maximum_transition_count must be in 1..100000")
        if initial_marking.definition_name != plan.definition.name:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=None,
                failure_reference=FailureReference(
                    value="engine:initial-marking-definition"
                ),
                code="initial_marking_definition_mismatch",
            )
        try:
            self._validate_host_coverage(plan=plan)
        except TypeError, ValueError:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=None,
                failure_reference=FailureReference(
                    value="engine:host-coverage"
                ),
                code="host_coverage_mismatch",
            )

        history_key: HistoryKey = HistoryKey.from_run(run=run_identity)
        loaded: HistoryLoadResult
        try:
            loaded = self._repository.load(
                history_key=history_key,
                maximum_event_count=_MAX_HISTORY_EVENTS,
            )
        except Exception:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                history=None,
                failure_reference=FailureReference(
                    value="repository:load-exception"
                ),
                code="repository_load_exception",
            )
        history: RunHistory | None
        failed: WorkflowEffectfulRunResult | None
        append_status: HistoryAppendStatus | None
        if loaded.load_status is HistoryLoadStatus.ABSENT:
            admission: RunAdmitted = RunAdmitted(
                run_identity=run_identity,
                execution_plan_closure_identity=plan.execution_plan_closure.identity,
                execution_plan_identity=plan.execution_plan.identity,
                canonical_cpn_definition_identity=(
                    plan.execution_plan.compiled_cpn_definition.identity
                ),
                initial_marking=CpnMarkingState(initial_marking),
                initial_marking_revision=0,
                repository_reference=self._repository.repository_reference,
                terminal_place_names=plan.terminal_place_names,
                maximum_transition_count=maximum_transition_count,
            )
            history, failed, append_status = self._append(
                run_identity=run_identity,
                history_key=history_key,
                history=None,
                kind=EventKind.RUN_ADMITTED,
                body=admission,
            )
            del append_status
            if failed is not None:
                return failed
            if history is None:
                raise RuntimeError(
                    "committed admission omitted trusted history"
                )
        elif loaded.load_status is HistoryLoadStatus.LOADED:
            history = loaded.run_history
            if history is None:
                raise RuntimeError("LOADED omitted run history")
        else:
            return self._load_failure(run_identity=run_identity, loaded=loaded)

        if (
            history.admission.maximum_transition_count
            != maximum_transition_count
        ):
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:transition-limit-mismatch"
                ),
                code="maximum_transition_count_mismatch",
            )

        replay: WorkflowEffectfulReplay = WorkflowEffectfulReplay(
            task_method_hosts=tuple(self._hosts.values())
        )
        replay_state: WorkflowEffectfulReplayState
        try:
            replay_state = replay.replay(
                plan=plan,
                run_identity=run_identity,
                initial_marking=initial_marking,
                run_history=history,
            )
        except LookupError:
            pending_identity: WorkflowOccurrenceIdentity | None = (
                self._pending_occurrence_identity(history=history)
            )
            if pending_identity is None:
                return self._failure(
                    run_identity=run_identity,
                    kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                    history=history,
                    failure_reference=FailureReference(
                        value="owner:record-unavailable-without-occurrence"
                    ),
                    code="owner_record_unavailable_without_occurrence",
                )
            return WorkflowEffectfulRunResult(
                run_identity=run_identity,
                kind=(
                    WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
                ),
                run_history=history,
                occurrence_identity=pending_identity,
                code="owner_record_unavailable",
            )
        except TypeError, ValueError:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:replay-mismatch"
                ),
                code="history_replay_mismatch",
            )
        except Exception:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                history=history,
                failure_reference=FailureReference(
                    value="engine:replay-exception"
                ),
                code="history_replay_exception",
            )

        if replay_state.settlement is not None:
            return WorkflowEffectfulRunResult(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.SETTLED,
                run_history=history,
                settlement_kind=replay_state.settlement.settlement_kind,
            )
        if replay_state.pending_intent is not None and (
            replay_state.pending_outcome is None
        ):
            if replay_state.pending_occurrence is None:
                raise RuntimeError("pending intent omitted occurrence")
            # A retained intent link is an invocation fence. Restart never calls
            # start because prior owner entry cannot be excluded generically.
            return WorkflowEffectfulRunResult(
                run_identity=run_identity,
                kind=(
                    WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
                ),
                run_history=history,
                occurrence_identity=(
                    replay_state.pending_occurrence.occurrence_identity
                ),
                code="retained_intent_requires_owner_evidence",
            )
        if replay_state.pending_outcome is not None:
            if replay_state.pending_occurrence is None:
                raise RuntimeError("pending outcome omitted occurrence")
            if (
                replay_state.pending_outcome.outcome_kind
                is not EffectfulTaskMethodOutcomeKind.SUCCEEDED
            ):
                return self._paused(
                    run_identity=run_identity,
                    history=history,
                    outcome=replay_state.pending_outcome,
                )
            return self._commit_success(
                plan=plan,
                run_identity=run_identity,
                history=history,
                replay_state=replay_state,
            )
        if replay_state.pending_occurrence is not None:
            return self._execute_attempt(
                plan=plan,
                run_identity=run_identity,
                history=history,
                replay_state=replay_state,
                authorization_reference=authorization_reference,
            )

        marking: CpnMarking = replay_state.marking_state.marking
        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )
        if type(decision) is WorkflowEffectfulSchedulingFailed:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="scheduler:" + decision.code[:4_080]
                ),
                code="scheduling_failed",
            )
        if type(decision) is WorkflowEffectfulSettledDecision:
            settlement_kind: SettlementKind = self._settlement_kind(
                plan=plan, marking=marking
            )
            return self._settle(
                run_identity=run_identity,
                history=history,
                replay_state=replay_state,
                settlement_kind=settlement_kind,
            )
        if (
            replay_state.transition_count
            == history.admission.maximum_transition_count
        ):
            return self._settle(
                run_identity=run_identity,
                history=history,
                replay_state=replay_state,
                settlement_kind=SettlementKind.TRANSITION_LIMIT_REACHED,
            )
        if type(decision) is WorkflowEffectfulRoutingDecision:
            return self._commit_routing(
                plan=plan,
                run_identity=run_identity,
                history=history,
                replay_state=replay_state,
                decision=decision,
            )
        if type(decision) is not WorkflowEffectfulTaskDecision:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                history=history,
                failure_reference=FailureReference(
                    value="engine:unsupported-decision"
                ),
                code="unsupported_scheduling_decision",
            )
        binding_state: BindingState = BindingState.from_binding(
            binding=decision.selected_binding
        )
        binding_key: BindingKey = BindingKey.from_state(state=binding_state)
        occurrence_identity: WorkflowOccurrenceIdentity = (
            binding_key.occurrence(
                run=run_identity,
                plan=plan.execution_plan.identity,
                cpn=plan.execution_plan.compiled_cpn_definition.identity,
                transition=decision.selected_binding.transition_name,
                marking=marking.identifier,
                marking_revision=replay_state.marking_revision,
                ordinal=replay_state.occurrence_count,
            )
        )
        occurrence: OccurrenceSelected = OccurrenceSelected(
            occurrence_identity=occurrence_identity,
            implementation_binding_content_identity=(
                decision.implementation_binding.content_identity
            ),
            transition_name=decision.selected_binding.transition_name,
            binding_key=binding_key,
            predecessor_marking_identifier=marking.identifier,
            predecessor_marking_revision=replay_state.marking_revision,
            occurrence_ordinal=replay_state.occurrence_count,
        )
        history, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            body=occurrence,
        )
        if failed is not None:
            return failed
        if history is None:
            raise RuntimeError("committed occurrence omitted trusted history")
        if append_status is not HistoryAppendStatus.APPENDED:
            # A non-new occurrence can have a concurrent successor. Require a
            # fresh top-level load and replay before owner preparation.
            non_new_kind: WorkflowEffectfulRunResultKind = (
                WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
                if append_status is HistoryAppendStatus.INDETERMINATE
                else WorkflowEffectfulRunResultKind.HISTORY_CONFLICT
            )
            return self._failure(
                run_identity=run_identity,
                kind=non_new_kind,
                history=history,
                failure_reference=FailureReference(
                    value="repository:non-new-occurrence"
                ),
                code="non_new_occurrence_requires_replay",
            )
        next_state: WorkflowEffectfulReplayState = WorkflowEffectfulReplayState(
            marking_state=replay_state.marking_state,
            marking_revision=replay_state.marking_revision,
            transition_count=replay_state.transition_count,
            occurrence_count=replay_state.occurrence_count + 1,
            pending_occurrence=occurrence,
            pending_intent=None,
            pending_outcome=None,
            retained_intent=None,
            retained_outcome=None,
            settlement=None,
        )
        return self._execute_attempt(
            plan=plan,
            run_identity=run_identity,
            history=history,
            replay_state=next_state,
            authorization_reference=authorization_reference,
        )

    def _validate_host_coverage(self, *, plan: WorkflowEffectfulPlan) -> None:
        """Require exact object coverage of compiler-owned bindings.

        Parameters
        ----------
        plan
            Admitted effectful plan whose exact binding objects need hosts.

        Raises
        ------
        ValueError
            Host keys or exact binding objects do not match the plan.
        """
        expected: dict[str, WorkflowEffectfulTaskMethodImplementationBinding]
        expected = {
            item.content_identity: item
            for item in plan.execution_plan.effectful_task_method_bindings
        }
        if set(self._hosts) != set(expected):
            raise ValueError(
                "task method hosts must exactly cover plan bindings"
            )
        identity: str
        for identity in expected:
            if (
                self._hosts[identity].implementation_binding
                is not expected[identity]
            ):
                raise ValueError(
                    "task method host substituted its plan binding"
                )

    def _execute_attempt(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        history: RunHistory,
        replay_state: WorkflowEffectfulReplayState,
        authorization_reference: AuthorizationReference,
    ) -> WorkflowEffectfulRunResult:
        """Prepare, link, start, and link one ordinal-zero host attempt.

        Parameters
        ----------
        plan
            Admitted effectful execution plan.
        run_identity
            Caller-owned identity for the coordinated run.
        history
            Complete trusted generic history before this attempt.
        replay_state
            Reconstructed state containing the selected occurrence.
        authorization_reference
            Opaque owner-issued authority reference.

        Returns
        -------
        WorkflowEffectfulRunResult
            One paused, progressed, waiting, or technical result.

        Raises
        ------
        RuntimeError
            A confirmed repository commit omits trusted history.
        """
        occurrence: OccurrenceSelected | None = replay_state.pending_occurrence
        if occurrence is None:
            raise RuntimeError(
                "attempt execution requires a retained occurrence"
            )
        if replay_state.pending_intent is not None:
            raise RuntimeError(
                "attempt execution cannot replace a linked intent"
            )
        marking: CpnMarking = replay_state.marking_state.marking
        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)
        )
        if type(decision) is not WorkflowEffectfulTaskDecision:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:occurrence-not-selected"
                ),
                code="occurrence_not_selected",
            )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            decision.implementation_binding
        )
        if binding.content_identity != (
            occurrence.implementation_binding_content_identity
        ):
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:occurrence-binding-mismatch"
                ),
                code="occurrence_binding_mismatch",
            )
        host: TaskMethodHost = self._hosts[binding.content_identity]
        inputs: tuple[WorkflowInlinePayload, ...]
        try:
            inputs = self._input_materializer.materialize(
                execution_plan=plan.execution_plan,
                marking_state=replay_state.marking_state,
                binding_state=BindingState.from_binding(
                    binding=decision.selected_binding
                ),
                implementation_binding=binding,
                occurrence_identity=occurrence.occurrence_identity,
                attempt_ordinal=0,
                authorization_reference=authorization_reference,
            )
        except Exception:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                history=history,
                failure_reference=FailureReference(
                    value="materializer:input-error"
                ),
                code="input_materialization_error",
            )
        # Inputs and their request commitment must exist before attempt
        # identity; otherwise an attempt could name material never received.
        witnesses: tuple[InputWitness, ...] = tuple(
            InputWitness.from_payload(payload=item) for item in inputs
        )
        commitment: RequestCommitment = RequestCommitment.from_request(
            implementation=binding.content_identity,
            occurrence=occurrence.occurrence_identity,
            ordinal=0,
            authorization=authorization_reference,
            inputs=witnesses,
        )
        attempt_identity: WorkflowAttemptIdentity = commitment.attempt(
            occurrence=occurrence.occurrence_identity,
            implementation=binding.content_identity,
            ordinal=0,
            authorization=authorization_reference,
        )
        intent: EffectfulTaskMethodIntent
        try:
            intent = construct_effectful_task_method_intent(
                binding=binding,
                occurrence_identifier=occurrence.occurrence_identity.value,
                attempt_identifier=attempt_identity.value,
                attempt_ordinal=0,
                inputs=inputs,
            )
            retained_intent: RetainedIntent = host.prepare(
                intent=intent,
                authorization_reference=authorization_reference,
            )
        except Exception:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                history=history,
                failure_reference=FailureReference(value="owner:prepare-error"),
                code="owner_prepare_error",
            )
        intent_link: IntentLinked = IntentLinked(
            occurrence_identity=occurrence.occurrence_identity,
            attempt_identity=attempt_identity,
            implementation_binding_content_identity=binding.content_identity,
            attempt_ordinal=0,
            authorization_reference=authorization_reference,
            request_commitment=commitment,
            intent_content_identity=intent.content_identity,
            owner_intent_reference=retained_intent.owner_reference,
        )
        appended_history: RunHistory | None
        failed: WorkflowEffectfulRunResult | None
        append_status: HistoryAppendStatus | None
        appended_history, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.EFFECTFUL_INTENT_LINKED,
            body=intent_link,
        )
        if failed is not None:
            return failed
        if appended_history is None:
            raise RuntimeError("committed intent link omitted trusted history")
        history = appended_history
        if append_status is not HistoryAppendStatus.APPENDED:
            # Idempotence and readback prove retention, not which coordinator
            # created the fence. Only the direct appender may enter the owner.
            return WorkflowEffectfulRunResult(
                run_identity=run_identity,
                kind=(
                    WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
                ),
                run_history=history,
                occurrence_identity=occurrence.occurrence_identity,
                code="intent_link_not_newly_appended",
            )
        # This is the sole possible-entry call. The immediately preceding
        # direct append is the durable intent fence required by EEA-3.
        try:
            retained_outcome: RetainedOutcome = host.start(
                retained_intent=retained_intent,
                authorization_reference=authorization_reference,
            )
        except Exception:
            return WorkflowEffectfulRunResult(
                run_identity=run_identity,
                kind=(
                    WorkflowEffectfulRunResultKind.WAITING_FOR_OWNER_EVIDENCE
                ),
                run_history=history,
                occurrence_identity=occurrence.occurrence_identity,
                code="possible_owner_entry_interrupted",
            )
        outcome_link: OutcomeLinked = OutcomeLinked(
            occurrence_identity=occurrence.occurrence_identity,
            attempt_identity=attempt_identity,
            intent_content_identity=intent.content_identity,
            outcome_content_identity=retained_outcome.outcome.content_identity,
            owner_outcome_reference=retained_outcome.owner_reference,
            outcome_kind=retained_outcome.outcome.kind,
        )
        appended_history, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.EFFECTFUL_OUTCOME_LINKED,
            body=outcome_link,
        )
        if failed is not None:
            return failed
        if appended_history is None:
            raise RuntimeError("committed outcome link omitted trusted history")
        history = appended_history
        if append_status is not HistoryAppendStatus.APPENDED:
            # A concurrent successor cannot be ruled out from a non-new link.
            # A fresh top-level replay must decide whether success or pause is
            # current before any additional coordination.
            non_new_kind: WorkflowEffectfulRunResultKind = (
                WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
                if append_status is HistoryAppendStatus.INDETERMINATE
                else WorkflowEffectfulRunResultKind.HISTORY_CONFLICT
            )
            return self._failure(
                run_identity=run_identity,
                kind=non_new_kind,
                history=history,
                failure_reference=FailureReference(
                    value="repository:non-new-outcome"
                ),
                code="non_new_outcome_requires_replay",
            )
        if (
            retained_outcome.outcome.kind
            is not EffectfulTaskMethodOutcomeKind.SUCCEEDED
        ):
            return self._paused(
                run_identity=run_identity,
                history=history,
                outcome=outcome_link,
            )
        success_state: WorkflowEffectfulReplayState = (
            WorkflowEffectfulReplayState(
                marking_state=replay_state.marking_state,
                marking_revision=replay_state.marking_revision,
                transition_count=replay_state.transition_count,
                occurrence_count=replay_state.occurrence_count,
                pending_occurrence=occurrence,
                pending_intent=intent_link,
                pending_outcome=outcome_link,
                retained_intent=retained_intent,
                retained_outcome=retained_outcome,
                settlement=None,
            )
        )
        return self._commit_success(
            plan=plan,
            run_identity=run_identity,
            history=history,
            replay_state=success_state,
        )

    def _commit_routing(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        history: RunHistory,
        replay_state: WorkflowEffectfulReplayState,
        decision: WorkflowEffectfulRoutingDecision,
    ) -> WorkflowEffectfulRunResult:
        """Fire and retain one deterministic internal routing transition.

        Parameters
        ----------
        plan
            Admitted effectful execution plan.
        run_identity
            Identity of the run being advanced.
        history
            Complete history before routing commitment.
        replay_state
            Reconstructed current marking and revision.
        decision
            Exact EEA-2 routing selection.

        Returns
        -------
        WorkflowEffectfulRunResult
            Progress or technical failure for the routing transition.

        Raises
        ------
        RuntimeError
            A successful firing or commit omits required evidence.
        """
        firing: CpnFiringResult = self._fire(
            plan=plan,
            marking=replay_state.marking_state.marking,
            decision=decision,
        )
        if firing.outcome is not CpnFiringOutcomeKind.SUCCESS:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(value="cpn:routing-firing"),
                code="routing_firing_failed",
            )
        successor: CpnMarking | None = firing.successor_marking
        if successor is None:
            raise RuntimeError("successful routing firing omitted successor")
        body: RoutingCommitted = RoutingCommitted(
            selection_result_identity=decision.selection_result.identity,
            firing_result_identity=firing.identity,
            transition_name=decision.selected_binding.transition_name,
            binding_key=BindingKey.from_state(
                state=BindingState.from_binding(
                    binding=decision.selected_binding
                )
            ),
            predecessor_marking_identifier=(
                replay_state.marking_state.marking.identifier
            ),
            predecessor_marking_revision=replay_state.marking_revision,
            successor_marking=CpnMarkingState(successor),
            successor_marking_revision=replay_state.marking_revision + 1,
        )
        appended: RunHistory | None
        failed: WorkflowEffectfulRunResult | None
        append_status: HistoryAppendStatus | None
        appended, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.ROUTING_COMMITTED,
            body=body,
        )
        del append_status
        if failed is not None:
            return failed
        if appended is None:
            raise RuntimeError("routing commit omitted trusted history")
        return WorkflowEffectfulRunResult(
            run_identity=run_identity,
            kind=WorkflowEffectfulRunResultKind.PROGRESSED,
            run_history=appended,
            committed_event_kind=EventKind.ROUTING_COMMITTED,
        )

    def _commit_success(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        history: RunHistory,
        replay_state: WorkflowEffectfulReplayState,
    ) -> WorkflowEffectfulRunResult:
        """Re-admit, deterministically fire, and retain one linked success.

        Parameters
        ----------
        plan
            Admitted effectful execution plan.
        run_identity
            Identity of the run being advanced.
        history
            Complete history containing the linked owner success.
        replay_state
            Reconstructed pending owner chain and current marking.

        Returns
        -------
        WorkflowEffectfulRunResult
            Progress or technical failure for success admission.

        Raises
        ------
        RuntimeError
            The pending success chain or confirmed commit is incomplete.
        """
        occurrence: OccurrenceSelected | None = replay_state.pending_occurrence
        outcome_link: OutcomeLinked | None = replay_state.pending_outcome
        retained_intent: RetainedIntent | None = replay_state.retained_intent
        retained_outcome: RetainedOutcome | None = replay_state.retained_outcome
        if occurrence is None:
            raise RuntimeError("success commit requires retained occurrence")
        if outcome_link is None:
            raise RuntimeError("success commit requires retained outcome link")
        if retained_intent is None:
            raise RuntimeError("success commit requires retained owner intent")
        if retained_outcome is None:
            raise RuntimeError("success commit requires retained owner outcome")
        decision: WorkflowEffectfulSchedulingDecision = (
            WorkflowEffectfulScheduler().execute(
                plan=plan,
                marking=replay_state.marking_state.marking,
            )
        )
        if type(decision) is not WorkflowEffectfulTaskDecision:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:success-not-selected"
                ),
                code="success_transition_not_selected",
            )
        try:
            admit_effectful_task_method_success(
                binding=decision.implementation_binding,
                intent=retained_intent.intent,
                outcome=retained_outcome.outcome,
            )
            firing: CpnFiringResult = self._fire(
                plan=plan,
                marking=replay_state.marking_state.marking,
                decision=decision,
            )
        except TypeError, ValueError:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(
                    value="engine:success-admission"
                ),
                code="success_admission_failed",
            )
        if firing.outcome is not CpnFiringOutcomeKind.SUCCESS:
            return self._failure(
                run_identity=run_identity,
                kind=WorkflowEffectfulRunResultKind.INCOMPATIBLE,
                history=history,
                failure_reference=FailureReference(value="cpn:success-firing"),
                code="success_firing_failed",
            )
        successor: CpnMarking | None = firing.successor_marking
        if successor is None:
            raise RuntimeError("successful effectful firing omitted successor")
        body: SuccessCommitted = SuccessCommitted(
            occurrence_identity=occurrence.occurrence_identity,
            attempt_identity=outcome_link.attempt_identity,
            outcome_content_identity=outcome_link.outcome_content_identity,
            success_admission_identity=(
                SuccessCommitted.derive_admission_identity(
                    implementation_binding_content_identity=(
                        decision.implementation_binding.content_identity
                    ),
                    occurrence_identity=occurrence.occurrence_identity,
                    attempt_identity=outcome_link.attempt_identity,
                    outcome_content_identity=outcome_link.outcome_content_identity,
                )
            ),
            firing_result_identity=firing.identity,
            predecessor_marking_identifier=(
                replay_state.marking_state.marking.identifier
            ),
            predecessor_marking_revision=replay_state.marking_revision,
            successor_marking=CpnMarkingState(successor),
            successor_marking_revision=replay_state.marking_revision + 1,
        )
        appended: RunHistory | None
        failed: WorkflowEffectfulRunResult | None
        append_status: HistoryAppendStatus | None
        appended, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.EFFECTFUL_SUCCESS_COMMITTED,
            body=body,
        )
        del append_status
        if failed is not None:
            return failed
        if appended is None:
            raise RuntimeError("success commit omitted trusted history")
        return WorkflowEffectfulRunResult(
            run_identity=run_identity,
            kind=WorkflowEffectfulRunResultKind.PROGRESSED,
            run_history=appended,
            committed_event_kind=EventKind.EFFECTFUL_SUCCESS_COMMITTED,
        )

    def _settle(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        history: RunHistory,
        replay_state: WorkflowEffectfulReplayState,
        settlement_kind: SettlementKind,
    ) -> WorkflowEffectfulRunResult:
        """Append and return one exact deterministic run settlement.

        Parameters
        ----------
        run_identity
            Identity of the run being settled.
        history
            Complete history before settlement.
        replay_state
            Reconstructed marking, revision, and transition count.
        settlement_kind
            Canonically classified settlement value.

        Returns
        -------
        WorkflowEffectfulRunResult
            Settled or technical repository result.

        Raises
        ------
        RuntimeError
            A confirmed settlement append omits trusted history.
        """
        body: RunSettled = RunSettled(
            settlement_kind=settlement_kind,
            marking_identifier=replay_state.marking_state.marking.identifier,
            marking_revision=replay_state.marking_revision,
            transition_count=replay_state.transition_count,
            maximum_transition_count=history.admission.maximum_transition_count,
            failure_reference=None,
        )
        appended: RunHistory | None
        failed: WorkflowEffectfulRunResult | None
        append_status: HistoryAppendStatus | None
        appended, failed, append_status = self._append(
            run_identity=run_identity,
            history_key=history.history_key,
            history=history,
            kind=EventKind.RUN_SETTLED,
            body=body,
        )
        del append_status
        if failed is not None:
            return failed
        if appended is None:
            raise RuntimeError("settlement append omitted trusted history")
        return WorkflowEffectfulRunResult(
            run_identity=run_identity,
            kind=WorkflowEffectfulRunResultKind.SETTLED,
            run_history=appended,
            settlement_kind=settlement_kind,
        )

    def _append(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        history_key: HistoryKey,
        history: RunHistory | None,
        kind: EventKind,
        body: EventBody,
    ) -> tuple[
        RunHistory | None,
        WorkflowEffectfulRunResult | None,
        HistoryAppendStatus | None,
    ]:
        """Compare-and-append one event and preserve direct-append provenance.

        Parameters
        ----------
        run_identity
            Identity used for technical result correlation.
        history_key
            Exact repository key for the run history.
        history
            Trusted prefix, or ``None`` for admission.
        kind
            Closed event kind to append.
        body
            Event body corresponding exactly to ``kind``.

        Returns
        -------
        tuple
            Trusted history or technical failure plus the exact append status
            whose direct or readback resolution produced that result.

        Raises
        ------
        RuntimeError
            An impossible admission append omits the admission body.
        """
        sequence: int = 0 if history is None else len(history.events)
        predecessor: EventKey | None = (
            None if history is None else history.head_key
        )
        event: HistoryEvent = HistoryEvent(
            history_key=history_key,
            sequence=sequence,
            predecessor=predecessor,
            kind=kind,
            body=body,
        )
        result: HistoryAppendResult
        try:
            result = self._repository.compare_and_append(
                history_key=history_key,
                expected_head=predecessor,
                event=event,
            )
        except Exception:
            return (
                None,
                self._failure(
                    run_identity=run_identity,
                    kind=WorkflowEffectfulRunResultKind.TECHNICAL_ERROR,
                    history=history,
                    failure_reference=FailureReference(
                        value="repository:append-exception"
                    ),
                    code="repository_append_exception",
                ),
                None,
            )
        if result.append_status is HistoryAppendStatus.APPENDED:
            events: tuple[HistoryEvent, ...] = (
                (event,) if history is None else history.events + (event,)
            )
            repository_reference: RepositoryReference
            if history is None:
                if type(body) is not RunAdmitted:
                    raise RuntimeError("admission append requires RunAdmitted")
                repository_reference = body.repository_reference
            else:
                repository_reference = history.repository_reference
            return (
                RunHistory(
                    history_key=history_key,
                    repository_reference=repository_reference,
                    events=events,
                ),
                None,
                HistoryAppendStatus.APPENDED,
            )
        if result.append_status in {
            HistoryAppendStatus.IDEMPOTENT,
            HistoryAppendStatus.CONFLICT,
            HistoryAppendStatus.INDETERMINATE,
        }:
            # Idempotence and lost acknowledgement prove no invocation right.
            # Exact readback admits only the proposed event as the current head.
            readback: HistoryLoadResult
            try:
                readback = self._repository.load(
                    history_key=history_key,
                    maximum_event_count=_MAX_HISTORY_EVENTS,
                )
            except Exception:
                readback = HistoryLoadResult(
                    load_status=HistoryLoadStatus.ERROR,
                    run_history=None,
                    failure_reference=FailureReference(
                        value="repository:readback-exception"
                    ),
                )
            if readback.load_status is HistoryLoadStatus.LOADED:
                retained: RunHistory | None = readback.run_history
                expected_prefix: tuple[HistoryEvent, ...] = (
                    () if history is None else history.events
                )
                if (
                    retained is not None
                    and len(retained.events) == sequence + 1
                    and retained.events[:sequence] == expected_prefix
                    and retained.events[sequence] == event
                ):
                    return retained, None, result.append_status
            failure_kind: WorkflowEffectfulRunResultKind = (
                WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
                if result.append_status is HistoryAppendStatus.INDETERMINATE
                else WorkflowEffectfulRunResultKind.HISTORY_CONFLICT
            )
            failure_reference: FailureReference = (
                result.failure_reference
                if result.failure_reference is not None
                else FailureReference(value="repository:append-unresolved")
            )
            return (
                None,
                self._failure(
                    run_identity=run_identity,
                    kind=failure_kind,
                    history=history,
                    failure_reference=failure_reference,
                    code="repository_append_unresolved",
                ),
                None,
            )
        mapped_kind: WorkflowEffectfulRunResultKind = (
            WorkflowEffectfulRunResultKind.INCOMPATIBLE
            if result.append_status
            in {HistoryAppendStatus.INCOMPATIBLE, HistoryAppendStatus.CORRUPT}
            else WorkflowEffectfulRunResultKind.TECHNICAL_ERROR
        )
        mapped_reference: FailureReference = (
            result.failure_reference
            if result.failure_reference is not None
            else FailureReference(value="repository:append-failed")
        )
        return (
            None,
            self._failure(
                run_identity=run_identity,
                kind=mapped_kind,
                history=history,
                failure_reference=mapped_reference,
                code="repository_append_failed",
            ),
            None,
        )

    def _load_failure(
        self, *, run_identity: WorkflowRunIdentity, loaded: HistoryLoadResult
    ) -> WorkflowEffectfulRunResult:
        """Map one failed load without owner-outcome classification.

        Parameters
        ----------
        run_identity
            Identity of the requested run.
        loaded
            Closed repository load result to map.

        Returns
        -------
        WorkflowEffectfulRunResult
            Technical result preserving the repository failure family.
        """
        if loaded.load_status is HistoryLoadStatus.INDETERMINATE:
            kind: WorkflowEffectfulRunResultKind = (
                WorkflowEffectfulRunResultKind.REPOSITORY_INDETERMINATE
            )
        elif loaded.load_status in {
            HistoryLoadStatus.INCOMPATIBLE,
            HistoryLoadStatus.CORRUPT,
        }:
            kind = WorkflowEffectfulRunResultKind.INCOMPATIBLE
        else:
            kind = WorkflowEffectfulRunResultKind.TECHNICAL_ERROR
        failure_reference: FailureReference = (
            loaded.failure_reference
            if loaded.failure_reference is not None
            else FailureReference(value="repository:load-failed")
        )
        return self._failure(
            run_identity=run_identity,
            kind=kind,
            history=None,
            failure_reference=failure_reference,
            code="repository_load_failed",
        )

    def _failure(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        kind: WorkflowEffectfulRunResultKind,
        history: RunHistory | None,
        failure_reference: FailureReference,
        code: str,
    ) -> WorkflowEffectfulRunResult:
        """Return one technical result without an owner-state claim.

        Parameters
        ----------
        run_identity
            Identity of the affected run.
        kind
            Closed technical result family.
        history
            Trusted history when one remains available.
        failure_reference
            Compact reference to technical evidence.
        code
            Stable Workflow technical code.

        Returns
        -------
        WorkflowEffectfulRunResult
            Validated technical result.
        """
        del self
        return WorkflowEffectfulRunResult(
            run_identity=run_identity,
            kind=kind,
            run_history=history,
            failure_reference=failure_reference,
            code=code,
        )

    def _paused(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        history: RunHistory,
        outcome: OutcomeLinked,
    ) -> WorkflowEffectfulRunResult:
        """Return one exact linked non-success owner outcome unchanged.

        Parameters
        ----------
        run_identity
            Identity of the paused run.
        history
            Complete history containing the linked outcome.
        outcome
            Exact retained generic outcome link.

        Returns
        -------
        WorkflowEffectfulRunResult
            Paused result preserving the SDK outcome kind.
        """
        del self
        return WorkflowEffectfulRunResult(
            run_identity=run_identity,
            kind=WorkflowEffectfulRunResultKind.PAUSED,
            run_history=history,
            occurrence_identity=outcome.occurrence_identity,
            outcome_content_identity=outcome.outcome_content_identity,
            owner_outcome_reference=outcome.owner_outcome_reference,
            outcome_kind=outcome.outcome_kind,
        )

    def _pending_occurrence_identity(
        self, *, history: RunHistory
    ) -> WorkflowOccurrenceIdentity | None:
        """Return the most recent unresolved occurrence identity.

        Parameters
        ----------
        history
            Complete history whose pending chain is inspected.

        Returns
        -------
        WorkflowOccurrenceIdentity | None
            Pending occurrence identity when one remains unresolved.
        """
        del self
        pending: WorkflowOccurrenceIdentity | None = None
        event: HistoryEvent
        for event in history.events:
            if event.kind is EventKind.EFFECTFUL_OCCURRENCE_SELECTED:
                body: object = event.body
                if type(body) is OccurrenceSelected:
                    pending = body.occurrence_identity
            elif event.kind is EventKind.EFFECTFUL_SUCCESS_COMMITTED:
                pending = None
        return pending

    def _settlement_kind(
        self, *, plan: WorkflowEffectfulPlan, marking: CpnMarking
    ) -> SettlementKind:
        """Classify a canonically settled marking without duplicate state.

        Parameters
        ----------
        plan
            Admitted plan defining terminal places.
        marking
            Canonical current marking.

        Returns
        -------
        SettlementKind
            Completed, quiescent, or deadlocked classification.
        """
        del self
        by_name: dict[CpnPlaceName, tuple[CpnToken, ...]] = {
            place_marking.place_name: place_marking.tokens
            for place_marking in marking.places
        }
        if all(
            by_name[terminal_place_name]
            for terminal_place_name in plan.terminal_place_names
        ):
            return SettlementKind.COMPLETED
        if not any(place_tokens for place_tokens in by_name.values()):
            return SettlementKind.QUIESCENT
        return SettlementKind.DEADLOCKED

    def _fire(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        marking: CpnMarking,
        decision: WorkflowEffectfulRoutingDecision
        | WorkflowEffectfulTaskDecision,
    ) -> CpnFiringResult:
        """Fire one canonical selected binding with no external CPN output.

        Parameters
        ----------
        plan
            Admitted plan owning the canonical CPN definition.
        marking
            Current canonical predecessor marking.
        decision
            Exact selected routing or effectful Task decision.

        Returns
        -------
        CpnFiringResult
            Deterministic canonical firer result.

        Raises
        ------
        ValueError
            The selected EEA-3 transition requires external CPN output.
        """
        del self
        transition: CpnTransitionDefinition = next(
            item
            for item in plan.definition.transitions
            if item.name == decision.selected_binding.transition_name
        )
        if transition.external_output_variable_names:
            raise ValueError(
                "EEA-3 effectful execution does not admit external CPN outputs"
            )
        external_binding: CpnBinding = CpnBinding(
            transition_name=decision.selected_binding.transition_name,
            variables=(),
        )
        firing_input: CpnFiringInput = CpnFiringInput(
            definition=plan.definition,
            transition_name=decision.selected_binding.transition_name,
            predecessor_marking=marking,
            enablement_result=decision.enablement_result,
            selection_result=decision.selection_result,
            selected_binding=decision.selected_binding,
            directive_identity=decision.selection_result.directive_identity,
            external_output_binding=external_binding,
        )
        return CpnTransitionFirer().execute(firing_input=firing_input)


__all__: tuple[str, ...] = ()
