"""Pure validation and deterministic refiring for effectful run history."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.definitions import CpnTransitionDefinition
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.identity import (
    CpnFiringResultContentIdentity,
)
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
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.execution.effectful.history import (
    EventBody,
    EventKind,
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
    BindingKey,
    InputWitness,
    RequestCommitment,
)
from projectkoios.workflow.execution.effectful.plan import WorkflowEffectfulPlan
from projectkoios.workflow.execution.effectful.ports import (
    OwnerRecordLoader,
    RetainedIntent,
    RetainedOutcome,
    TaskMethodHost,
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
    validate_effectful_task_method_outcome,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulReplayState:
    """Expose the exact state reconstructed from one verified history prefix.

    Parameters
    ----------
    marking_state
        Exact current canonical CPN marking state.
    marking_revision
        Contiguous current marking revision.
    transition_count
        Reconstructed committed-transition count.
    occurrence_count
        Reconstructed selected-occurrence count.
    pending_occurrence
        Exact unresolved selected occurrence, when present.
    pending_intent
        Exact unresolved generic intent link, when present.
    pending_outcome
        Exact unresolved generic outcome link, when present.
    retained_intent
        Exact owner intent loaded without owner invocation.
    retained_outcome
        Exact owner outcome loaded without owner invocation.
    settlement
        Exact terminal event when the history is closed.
    """

    marking_state: CpnMarkingState
    marking_revision: int
    transition_count: int
    occurrence_count: int
    pending_occurrence: OccurrenceSelected | None
    pending_intent: IntentLinked | None
    pending_outcome: OutcomeLinked | None
    retained_intent: RetainedIntent | None
    retained_outcome: RetainedOutcome | None
    settlement: RunSettled | None

    def __post_init__(self) -> None:
        """Validate the replay-state correlation partition.

        Raises
        ------
        TypeError
            A count or retained field has the wrong exact nominal type.
        ValueError
            Counts or pending/retained/settled fields are inconsistent.
        """
        if type(self.marking_state) is not CpnMarkingState:
            raise TypeError("marking_state must be CpnMarkingState")
        if type(self.marking_revision) is not int:
            raise TypeError("marking_revision must be a built-in int")
        if self.marking_revision < 0:
            raise ValueError("marking_revision must be nonnegative")
        if type(self.transition_count) is not int:
            raise TypeError("transition_count must be a built-in int")
        if self.transition_count < 0:
            raise ValueError("transition_count must be nonnegative")
        if type(self.occurrence_count) is not int:
            raise TypeError("occurrence_count must be a built-in int")
        if self.occurrence_count < 0:
            raise ValueError("occurrence_count must be nonnegative")
        if (
            self.pending_occurrence is not None
            and type(self.pending_occurrence) is not OccurrenceSelected
        ):
            raise TypeError(
                "pending_occurrence must be OccurrenceSelected or None"
            )
        if (
            self.pending_intent is not None
            and type(self.pending_intent) is not IntentLinked
        ):
            raise TypeError("pending_intent must be IntentLinked or None")
        if (
            self.pending_outcome is not None
            and type(self.pending_outcome) is not OutcomeLinked
        ):
            raise TypeError("pending_outcome must be OutcomeLinked or None")
        if (
            self.retained_intent is not None
            and type(self.retained_intent) is not RetainedIntent
        ):
            raise TypeError("retained_intent must be RetainedIntent or None")
        if (
            self.retained_outcome is not None
            and type(self.retained_outcome) is not RetainedOutcome
        ):
            raise TypeError("retained_outcome must be RetainedOutcome or None")
        if (
            self.settlement is not None
            and type(self.settlement) is not RunSettled
        ):
            raise TypeError("settlement must be RunSettled or None")
        if self.pending_occurrence is None:
            if any(
                item is not None
                for item in (
                    self.pending_intent,
                    self.pending_outcome,
                    self.retained_intent,
                    self.retained_outcome,
                )
            ):
                raise ValueError("pending attempt state requires an occurrence")
        if (self.pending_intent is None) != (self.retained_intent is None):
            raise ValueError("pending intent and retained intent must coincide")
        if (self.pending_outcome is None) != (self.retained_outcome is None):
            raise ValueError(
                "pending outcome and retained outcome must coincide"
            )
        if self.pending_outcome is not None and self.pending_intent is None:
            raise ValueError("pending outcome requires a pending intent")
        if self.pending_intent is not None:
            if self.pending_occurrence is None:
                raise ValueError("pending intent requires an occurrence")
            if self.pending_intent.occurrence_identity != (
                self.pending_occurrence.occurrence_identity
            ):
                raise ValueError("pending intent belongs to another occurrence")
            if self.retained_intent is None:
                raise ValueError("pending intent requires its retained record")
            if (
                self.retained_intent.owner_reference
                != self.pending_intent.owner_intent_reference
                or self.retained_intent.intent.content_identity
                != self.pending_intent.intent_content_identity
                or self.retained_intent.intent.occurrence_identifier
                != self.pending_intent.occurrence_identity.value
                or self.retained_intent.intent.attempt_identifier
                != self.pending_intent.attempt_identity.value
            ):
                raise ValueError("retained intent differs from pending link")
        if self.pending_outcome is not None:
            if self.pending_intent is None or self.retained_outcome is None:
                raise ValueError(
                    "pending outcome requires linked retained attempt records"
                )
            if (
                self.pending_outcome.occurrence_identity
                != self.pending_intent.occurrence_identity
                or self.pending_outcome.attempt_identity
                != self.pending_intent.attempt_identity
                or self.pending_outcome.intent_content_identity
                != self.pending_intent.intent_content_identity
                or self.retained_outcome.owner_reference
                != self.pending_outcome.owner_outcome_reference
                or self.retained_outcome.outcome.content_identity
                != self.pending_outcome.outcome_content_identity
                or self.retained_outcome.outcome.kind
                != self.pending_outcome.outcome_kind
            ):
                raise ValueError("retained outcome differs from pending link")
        if self.settlement is not None and self.pending_occurrence is not None:
            raise ValueError("settled replay state cannot retain pending work")


class WorkflowEffectfulReplay:
    """Validate effectful history by pure scheduling and deterministic refiring.

    Notes
    -----
    The replay boundary invokes no host ``prepare`` or ``start`` operation and
    performs no repository mutation. Owner loaders are query-only authorities
    for exact records already referenced by generic history.
    """

    _hosts: dict[str, TaskMethodHost]

    __slots__: tuple[str, ...] = ("_hosts",)

    def __init__(
        self, *, task_method_hosts: tuple[TaskMethodHost, ...]
    ) -> None:
        """Configure exact compiler-binding hosts for retained-record loading.

        Parameters
        ----------
        task_method_hosts
            Nominal hosts whose query-only loaders cover admitted bindings.

        Raises
        ------
        TypeError
            The host collection or a host property has the wrong nominal type.
        ValueError
            Host binding content identities repeat.
        """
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
            if not isinstance(host.owner_record_loader, OwnerRecordLoader):
                raise TypeError(
                    "host owner_record_loader must be OwnerRecordLoader"
                )
            if binding.content_identity in hosts:
                raise ValueError(
                    "task method host binding identities must be unique"
                )
            hosts[binding.content_identity] = host
        self._hosts = hosts

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate effectful replay semantics.

        Parameters
        ----------
        **kwargs
            Ignored subclass-construction arguments.

        Raises
        ------
        TypeError
            Always; replay validation is a closed Workflow policy.
        """
        del kwargs
        raise TypeError("WorkflowEffectfulReplay is not subclassable")

    def replay(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        initial_marking: CpnMarking,
        run_history: RunHistory,
    ) -> WorkflowEffectfulReplayState:
        """Validate one complete prefix without owner invocation or mutation.

        Parameters
        ----------
        plan
            Exact admitted effectful compiler plan.
        run_identity
            Exact caller-supplied Workflow run identity.
        initial_marking
            Exact caller-supplied initial CPN marking.
        run_history
            Complete retained generic history prefix.

        Returns
        -------
        WorkflowEffectfulReplayState
            Exact reconstructed marking, counters, and unresolved retained work.

        Raises
        ------
        TypeError
            A public argument or retained field has the wrong nominal type.
        ValueError
            Admission, scheduling, owner correlation, firing, or settlement
            differs from deterministic reconstruction.
        LookupError
            A history-linked owner record is not available to its owner loader.
        """
        if type(plan) is not WorkflowEffectfulPlan:
            raise TypeError("plan must be WorkflowEffectfulPlan")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(initial_marking) is not CpnMarking:
            raise TypeError("initial_marking must be CpnMarking")
        if type(run_history) is not RunHistory:
            raise TypeError("run_history must be RunHistory")
        if initial_marking.definition_name != plan.definition.name:
            raise ValueError("initial marking belongs to another definition")
        self._validate_host_coverage(plan=plan)
        admission: RunAdmitted = run_history.admission
        self._validate_admission(
            plan=plan,
            run_identity=run_identity,
            initial_marking=initial_marking,
            admission=admission,
        )

        marking: CpnMarking = initial_marking
        marking_revision: int = 0
        transition_count: int = 0
        occurrence_count: int = 0
        pending_occurrence: OccurrenceSelected | None = None
        pending_intent: IntentLinked | None = None
        pending_outcome: OutcomeLinked | None = None
        retained_intent: RetainedIntent | None = None
        retained_outcome: RetainedOutcome | None = None
        settlement: RunSettled | None = None

        event_index: int
        for event_index in range(1, len(run_history.events)):
            event_body: EventBody = run_history.events[event_index].body
            event_kind: EventKind = run_history.events[event_index].kind
            if event_kind is EventKind.ROUTING_COMMITTED:
                if type(event_body) is not RoutingCommitted:
                    raise TypeError(
                        "routing event body must be RoutingCommitted"
                    )
                decision: WorkflowEffectfulSchedulingDecision = self._schedule(
                    plan=plan,
                    marking=marking,
                )
                if type(decision) is not WorkflowEffectfulRoutingDecision:
                    raise ValueError(
                        "retained routing event is not schedulable"
                    )
                binding_key: BindingKey = BindingKey.from_state(
                    state=BindingState.from_binding(
                        binding=decision.selected_binding
                    )
                )
                if (
                    event_body.selection_result_identity
                    != decision.selection_result.identity
                    or event_body.transition_name
                    != decision.selected_binding.transition_name
                    or event_body.binding_key != binding_key
                    or event_body.predecessor_marking_identifier
                    != marking.identifier
                    or event_body.predecessor_marking_revision
                    != marking_revision
                ):
                    raise ValueError(
                        "routing event differs from scheduling evidence"
                    )
                firing: CpnFiringResult = self._fire(
                    plan=plan,
                    marking=marking,
                    decision=decision,
                )
                self._validate_committed_firing(
                    firing=firing,
                    represented_identity=event_body.firing_result_identity,
                    represented_successor=event_body.successor_marking,
                )
                successor: CpnMarking | None = firing.successor_marking
                if successor is None:
                    raise ValueError("routing success omitted its successor")
                marking = successor
                marking_revision = event_body.successor_marking_revision
                transition_count += 1
                continue
            if event_kind is EventKind.EFFECTFUL_OCCURRENCE_SELECTED:
                if type(event_body) is not OccurrenceSelected:
                    raise TypeError(
                        "occurrence event body must be OccurrenceSelected"
                    )
                task_decision: WorkflowEffectfulTaskDecision = (
                    self._scheduled_task(plan=plan, marking=marking)
                )
                selected_key: BindingKey = BindingKey.from_state(
                    state=BindingState.from_binding(
                        binding=task_decision.selected_binding
                    )
                )
                expected_occurrence: WorkflowOccurrenceIdentity
                expected_occurrence = selected_key.occurrence(
                    run=run_identity,
                    plan=plan.execution_plan.identity,
                    cpn=plan.execution_plan.compiled_cpn_definition.identity,
                    transition=(task_decision.selected_binding.transition_name),
                    marking=marking.identifier,
                    marking_revision=marking_revision,
                    ordinal=occurrence_count,
                )
                if (
                    event_body.occurrence_identity != expected_occurrence
                    or event_body.implementation_binding_content_identity
                    != task_decision.implementation_binding.content_identity
                    or event_body.transition_name
                    != task_decision.selected_binding.transition_name
                    or event_body.binding_key != selected_key
                    or event_body.predecessor_marking_identifier
                    != marking.identifier
                    or event_body.predecessor_marking_revision
                    != marking_revision
                    or event_body.occurrence_ordinal != occurrence_count
                ):
                    raise ValueError(
                        "occurrence selection differs from compiler scheduling"
                    )
                pending_occurrence = event_body
                pending_intent = None
                pending_outcome = None
                retained_intent = None
                retained_outcome = None
                occurrence_count += 1
                continue
            if event_kind is EventKind.EFFECTFUL_INTENT_LINKED:
                if type(event_body) is not IntentLinked:
                    raise TypeError("intent event body must be IntentLinked")
                if pending_occurrence is None:
                    raise ValueError("intent link lacks a pending occurrence")
                task_decision = self._scheduled_task(plan=plan, marking=marking)
                if task_decision.implementation_binding.content_identity != (
                    pending_occurrence.implementation_binding_content_identity
                ):
                    raise ValueError(
                        "pending occurrence binding is no longer selected"
                    )
                host: TaskMethodHost = self._host(
                    binding=task_decision.implementation_binding
                )
                loaded_intent: RetainedIntent = (
                    host.owner_record_loader.load_intent(
                        owner_reference=event_body.owner_intent_reference
                    )
                )
                self._validate_retained_intent(
                    binding=task_decision.implementation_binding,
                    occurrence=pending_occurrence,
                    link=event_body,
                    retained=loaded_intent,
                )
                pending_intent = event_body
                pending_outcome = None
                retained_intent = loaded_intent
                retained_outcome = None
                continue
            if event_kind is EventKind.EFFECTFUL_OUTCOME_LINKED:
                if type(event_body) is not OutcomeLinked:
                    raise TypeError("outcome event body must be OutcomeLinked")
                if pending_occurrence is None or retained_intent is None:
                    raise ValueError("outcome link lacks a retained intent")
                task_decision = self._scheduled_task(plan=plan, marking=marking)
                host = self._host(binding=task_decision.implementation_binding)
                loaded_outcome: RetainedOutcome = (
                    host.owner_record_loader.load_outcome(
                        owner_reference=event_body.owner_outcome_reference
                    )
                )
                validate_effectful_task_method_outcome(
                    binding=task_decision.implementation_binding,
                    intent=retained_intent.intent,
                    outcome=loaded_outcome.outcome,
                )
                if (
                    loaded_outcome.outcome.content_identity
                    != event_body.outcome_content_identity
                    or loaded_outcome.outcome.kind != event_body.outcome_kind
                    or loaded_outcome.outcome.intent_content_identity
                    != event_body.intent_content_identity
                    or loaded_outcome.outcome.occurrence_identifier
                    != event_body.occurrence_identity.value
                    or loaded_outcome.outcome.attempt_identifier
                    != event_body.attempt_identity.value
                ):
                    raise ValueError(
                        "retained outcome differs from generic link"
                    )
                pending_outcome = event_body
                retained_outcome = loaded_outcome
                continue
            if event_kind is EventKind.EFFECTFUL_SUCCESS_COMMITTED:
                if type(event_body) is not SuccessCommitted:
                    raise TypeError(
                        "success event body must be SuccessCommitted"
                    )
                if (
                    pending_occurrence is None
                    or pending_intent is None
                    or pending_outcome is None
                    or retained_intent is None
                    or retained_outcome is None
                ):
                    raise ValueError(
                        "success commit lacks linked retained records"
                    )
                task_decision = self._scheduled_task(plan=plan, marking=marking)
                admit_effectful_task_method_success(
                    binding=task_decision.implementation_binding,
                    intent=retained_intent.intent,
                    outcome=retained_outcome.outcome,
                )
                expected_admission_identity: str
                expected_admission_identity = (
                    # Keep the versioned identity producer visibly distinct
                    # from the owner-retained outcome identity it admits.
                    SuccessCommitted.derive_admission_identity(
                        implementation_binding_content_identity=(
                            task_decision.implementation_binding.content_identity
                        ),
                        occurrence_identity=(
                            pending_outcome.occurrence_identity
                        ),
                        attempt_identity=pending_outcome.attempt_identity,
                        outcome_content_identity=(
                            pending_outcome.outcome_content_identity
                        ),
                    )
                )
                if (
                    event_body.success_admission_identity
                    != expected_admission_identity
                    or event_body.occurrence_identity
                    != pending_outcome.occurrence_identity
                    or event_body.attempt_identity
                    != pending_outcome.attempt_identity
                    or event_body.outcome_content_identity
                    != pending_outcome.outcome_content_identity
                    or event_body.predecessor_marking_identifier
                    != marking.identifier
                    or event_body.predecessor_marking_revision
                    != marking_revision
                ):
                    raise ValueError(
                        "success commit differs from admitted outcome"
                    )
                firing = self._fire(
                    plan=plan,
                    marking=marking,
                    decision=task_decision,
                )
                self._validate_committed_firing(
                    firing=firing,
                    represented_identity=event_body.firing_result_identity,
                    represented_successor=event_body.successor_marking,
                )
                successor = firing.successor_marking
                if successor is None:
                    raise ValueError("effectful success omitted its successor")
                marking = successor
                marking_revision = event_body.successor_marking_revision
                transition_count += 1
                pending_occurrence = None
                pending_intent = None
                pending_outcome = None
                retained_intent = None
                retained_outcome = None
                continue
            if event_kind is not EventKind.RUN_SETTLED:
                raise TypeError("unsupported effectful history event kind")
            if type(event_body) is not RunSettled:
                raise TypeError("settlement event body must be RunSettled")
            self._validate_settlement(
                plan=plan,
                marking=marking,
                marking_revision=marking_revision,
                transition_count=transition_count,
                admission=admission,
                settlement=event_body,
            )
            settlement = event_body

        return WorkflowEffectfulReplayState(
            marking_state=CpnMarkingState(marking),
            marking_revision=marking_revision,
            transition_count=transition_count,
            occurrence_count=occurrence_count,
            pending_occurrence=pending_occurrence,
            pending_intent=pending_intent,
            pending_outcome=pending_outcome,
            retained_intent=retained_intent,
            retained_outcome=retained_outcome,
            settlement=settlement,
        )

    def _validate_host_coverage(self, *, plan: WorkflowEffectfulPlan) -> None:
        """Require exact host identity coverage of compiler-owned bindings.

        Parameters
        ----------
        plan
            Admitted effectful plan whose binding objects require loaders.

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

    def _validate_admission(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        run_identity: WorkflowRunIdentity,
        initial_marking: CpnMarking,
        admission: RunAdmitted,
    ) -> None:
        """Require retained run admission to equal caller authorities.

        Parameters
        ----------
        plan
            Admitted compiler-owned plan.
        run_identity
            Caller-owned run identity.
        initial_marking
            Caller-supplied initial canonical marking.
        admission
            Retained admission body to validate.

        Raises
        ------
        ValueError
            Retained admission differs from caller-owned authorities.
        """
        if (
            admission.run_identity != run_identity
            or admission.execution_plan_closure_identity
            != plan.execution_plan_closure.identity
            or admission.execution_plan_identity != plan.execution_plan.identity
            or admission.canonical_cpn_definition_identity
            != plan.execution_plan.compiled_cpn_definition.identity
            or admission.initial_marking != CpnMarkingState(initial_marking)
            or admission.initial_marking_revision != 0
            or admission.terminal_place_names != plan.terminal_place_names
        ):
            raise ValueError("run admission differs from caller authorities")

    def _schedule(
        self, *, plan: WorkflowEffectfulPlan, marking: CpnMarking
    ) -> WorkflowEffectfulSchedulingDecision:
        """Return one canonical effectful scheduling decision.

        Parameters
        ----------
        plan
            Admitted effectful plan.
        marking
            Reconstructed current marking.

        Returns
        -------
        WorkflowEffectfulSchedulingDecision
            Exact shared-kernel effectful decision.
        """
        return WorkflowEffectfulScheduler().execute(plan=plan, marking=marking)

    def _scheduled_task(
        self, *, plan: WorkflowEffectfulPlan, marking: CpnMarking
    ) -> WorkflowEffectfulTaskDecision:
        """Require one exact effectful Task decision for the current marking.

        Parameters
        ----------
        plan
            Admitted effectful plan.
        marking
            Reconstructed current marking.

        Returns
        -------
        WorkflowEffectfulTaskDecision
            Exact selected effectful Task decision.

        Raises
        ------
        ValueError
            The current marking does not select one effectful Task.
        """
        decision: WorkflowEffectfulSchedulingDecision = self._schedule(
            plan=plan, marking=marking
        )
        if type(decision) is not WorkflowEffectfulTaskDecision:
            raise ValueError(
                "retained effectful work is not currently selected"
            )
        return decision

    def _host(
        self, *, binding: WorkflowEffectfulTaskMethodImplementationBinding
    ) -> TaskMethodHost:
        """Return the exact host configured for one compiler binding.

        Parameters
        ----------
        binding
            Exact compiler-produced implementation binding.

        Returns
        -------
        TaskMethodHost
            Host configured for the same object identity.

        Raises
        ------
        ValueError
            No exact host exists for the binding object.
        """
        host: TaskMethodHost | None = self._hosts.get(binding.content_identity)
        if host is None or host.implementation_binding is not binding:
            raise ValueError("task method host differs from compiler binding")
        return host

    def _validate_retained_intent(
        self,
        *,
        binding: WorkflowEffectfulTaskMethodImplementationBinding,
        occurrence: OccurrenceSelected,
        link: IntentLinked,
        retained: RetainedIntent,
    ) -> None:
        """Reconstruct commitment, attempt, and SDK intent exactly.

        Parameters
        ----------
        binding
            Exact compiler-produced implementation binding.
        occurrence
            Retained selected occurrence.
        link
            Retained generic intent link.
        retained
            Owner-retained intent record loaded by reference.

        Raises
        ------
        ValueError
            Commitment, attempt, SDK intent, or retained identity diverges.
        """
        if retained.owner_reference != link.owner_intent_reference:
            raise ValueError(
                "retained intent reference differs from generic link"
            )
        witnesses: tuple[InputWitness, ...] = tuple(
            InputWitness.from_payload(payload=item)
            for item in retained.intent.inputs
        )
        expected_commitment: RequestCommitment = RequestCommitment.from_request(
            implementation=binding.content_identity,
            occurrence=occurrence.occurrence_identity,
            ordinal=link.attempt_ordinal,
            authorization=link.authorization_reference,
            inputs=witnesses,
        )
        expected_attempt: WorkflowAttemptIdentity = expected_commitment.attempt(
            occurrence=occurrence.occurrence_identity,
            implementation=binding.content_identity,
            ordinal=link.attempt_ordinal,
            authorization=link.authorization_reference,
        )
        expected_intent: EffectfulTaskMethodIntent = (
            construct_effectful_task_method_intent(
                binding=binding,
                occurrence_identifier=occurrence.occurrence_identity.value,
                attempt_identifier=expected_attempt.value,
                attempt_ordinal=link.attempt_ordinal,
                inputs=retained.intent.inputs,
            )
        )
        if (
            link.occurrence_identity != occurrence.occurrence_identity
            or link.implementation_binding_content_identity
            != binding.content_identity
            or link.request_commitment != expected_commitment
            or link.attempt_identity != expected_attempt
            or link.intent_content_identity != expected_intent.content_identity
            or retained.intent != expected_intent
        ):
            raise ValueError(
                "retained intent differs from its generic preimage"
            )

    def _fire(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        marking: CpnMarking,
        decision: WorkflowEffectfulRoutingDecision
        | WorkflowEffectfulTaskDecision,
    ) -> CpnFiringResult:
        """Deterministically fire one selected transition.

        Parameters
        ----------
        plan
            Admitted plan owning the canonical definition.
        marking
            Reconstructed predecessor marking.
        decision
            Exact selected routing or effectful Task decision.

        Returns
        -------
        CpnFiringResult
            Canonical deterministic firing result.

        Raises
        ------
        ValueError
            The selected EEA-3 transition requires external CPN output.
        """
        transition: CpnTransitionDefinition = next(
            item
            for item in plan.definition.transitions
            if item.name == decision.selected_binding.transition_name
        )
        if transition.external_output_variable_names:
            raise ValueError(
                "EEA-3 effectful execution does not admit external CPN outputs"
            )
        # EEA-3 validates owner outcomes separately; its admitted CPN slice
        # uses no owner-derived external assignment during deterministic fire.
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

    def _validate_committed_firing(
        self,
        *,
        firing: CpnFiringResult,
        represented_identity: CpnFiringResultContentIdentity,
        represented_successor: CpnMarkingState,
    ) -> None:
        """Require one successful firing to equal retained commit evidence.

        Parameters
        ----------
        firing
            Reconstructed canonical firing result.
        represented_identity
            Firing identity retained in generic history.
        represented_successor
            Successor marking retained in generic history.

        Raises
        ------
        ValueError
            Reconstructed firing or successor differs from retained evidence.
        """
        if firing.outcome is not CpnFiringOutcomeKind.SUCCESS:
            raise ValueError(
                "retained commit deterministically refires as failure"
            )
        successor: CpnMarking | None = firing.successor_marking
        if (
            firing.identity != represented_identity
            or successor is None
            or CpnMarkingState(successor) != represented_successor
        ):
            raise ValueError(
                "retained firing differs from deterministic refiring"
            )

    def _validate_settlement(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        marking: CpnMarking,
        marking_revision: int,
        transition_count: int,
        admission: RunAdmitted,
        settlement: RunSettled,
    ) -> None:
        """Require exact terminal classification.

        Parameters
        ----------
        plan
            Admitted plan defining terminal places.
        marking
            Reconstructed marking at settlement.
        marking_revision
            Reconstructed marking revision.
        transition_count
            Reconstructed committed transition count.
        admission
            Retained run admission and exact transition bound.
        settlement
            Retained settlement body to validate.

        Raises
        ------
        ValueError
            Settlement classification or counters are not exact.
        """
        decision: WorkflowEffectfulSchedulingDecision = self._schedule(
            plan=plan, marking=marking
        )
        expected_kind: SettlementKind
        if type(decision) is WorkflowEffectfulSettledDecision:
            by_name: dict[CpnPlaceName, tuple[CpnToken, ...]] = {
                place_marking.place_name: place_marking.tokens
                for place_marking in marking.places
            }
            if all(
                by_name[terminal_place_name]
                for terminal_place_name in plan.terminal_place_names
            ):
                expected_kind = SettlementKind.COMPLETED
            elif not any(place_tokens for place_tokens in by_name.values()):
                expected_kind = SettlementKind.QUIESCENT
            else:
                expected_kind = SettlementKind.DEADLOCKED
        elif type(decision) is WorkflowEffectfulSchedulingFailed:
            raise ValueError("settlement cannot hide scheduling failure")
        elif transition_count == admission.maximum_transition_count:
            expected_kind = SettlementKind.TRANSITION_LIMIT_REACHED
        else:
            raise ValueError(
                "settlement retained while a transition is admissible"
            )
        if (
            settlement.settlement_kind is not expected_kind
            or settlement.marking_identifier != marking.identifier
            or settlement.marking_revision != marking_revision
            or settlement.transition_count != transition_count
            or settlement.maximum_transition_count
            != admission.maximum_transition_count
        ):
            raise ValueError(
                "settlement differs from deterministic classification"
            )


__all__: tuple[str, ...] = ()
