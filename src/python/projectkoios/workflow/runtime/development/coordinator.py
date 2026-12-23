"""Single-writer coordinator for the deterministic development Task slice."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import final

from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.workflow.core.identities import (
    WorkflowOperationIdentity,
    WorkflowRunIdentity,
    WorkflowStateIdentity,
    stable_identity,
)
from projectkoios.workflow.execution._scheduling import (
    WorkflowSequentialSchedulingKernel,
    WorkflowSequentialSchedulingObservation,
    WorkflowSequentialSchedulingRouteKind,
    WorkflowSequentialSchedulingSelected,
)
from projectkoios.workflow.runtime.development.effects import (
    DevelopmentEffectPort,
)
from projectkoios.workflow.runtime.development.engine import (
    DevelopmentCpnEngine,
)
from projectkoios.workflow.runtime.development.net import (
    DeterministicDevelopmentTaskNet,
)
from projectkoios.workflow.runtime.development.records import (
    DevelopmentEffectKind,
    DevelopmentEffectOutcome,
    DevelopmentEffectRequest,
    DevelopmentEffectResult,
    DevelopmentFiringRecord,
    DevelopmentRunState,
    MothershipTaskReference,
)
from projectkoios.workflow.runtime.records import (
    WorkflowOccurrenceIdentity,
    WorkflowRuntimeEvent,
    WorkflowRuntimeEventKind,
    WorkflowRuntimeEvidenceReference,
    WorkflowRuntimeStateSnapshot,
)
from projectkoios.workflow.runtime.repository import (
    WorkflowEventAppendStatus,
    WorkflowHistoryLoadStatus,
    WorkflowRuntimeHistory,
    WorkflowRuntimeRepository,
)

_DEVELOPMENT_STATE_SCHEMA = "projectkoios.workflow.development-task-run-state:1"
_EVENT_IDEMPOTENCY_DOMAIN = "projectkoios.workflow.development-runtime-event:1"


class DevelopmentRunCoordinatorStatus(StrEnum):
    """Closed outcomes of one bounded coordinator operation."""

    STARTED = "started"
    START_IDEMPOTENT = "start_idempotent"
    DISPATCH_COMMITTED = "dispatch_committed"
    EFFECT_RESULT_REQUIRED = "effect_result_required"
    EFFECT_RESULT_RETAINED = "effect_result_retained"
    EFFECT_RESULT_ALREADY_RETAINED = "effect_result_already_retained"
    ADMISSION_COMMITTED = "admission_committed"
    HUMAN_DECISION_REQUIRED = "human_decision_required"
    NO_PENDING_EFFECT = "no_pending_effect"
    REPLAYED = "replayed"
    DIVERGED = "diverged"
    CONFLICT = "conflict"
    INVALID_EFFECT_RESULT = "invalid_effect_result"
    ABSENT = "absent"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class DevelopmentRunCoordinatorResult:
    """Immutable result of one coordinator invocation."""

    status: DevelopmentRunCoordinatorStatus
    diagnostics: tuple[str, ...]
    state: DevelopmentRunState | None = None
    request: DevelopmentEffectRequest | None = None
    result: DevelopmentEffectResult | None = None

    def __post_init__(self) -> None:
        """Validate exact optional result members."""
        if type(self.status) is not DevelopmentRunCoordinatorStatus:
            raise TypeError("status must be DevelopmentRunCoordinatorStatus")
        if type(self.diagnostics) is not tuple or any(
            type(item) is not str or not item for item in self.diagnostics
        ):
            raise TypeError("diagnostics must contain nonempty strings")
        if self.state is not None and (
            type(self.state) is not DevelopmentRunState
        ):
            raise TypeError("state must be DevelopmentRunState or None")
        if self.request is not None and (
            type(self.request) is not DevelopmentEffectRequest
        ):
            raise TypeError("request must be DevelopmentEffectRequest or None")
        if self.result is not None and (
            type(self.result) is not DevelopmentEffectResult
        ):
            raise TypeError("result must be DevelopmentEffectResult or None")


@dataclass(frozen=True, slots=True)
class _DevelopmentRunSnapshot:
    """One decoded development state and authoritative runtime history."""

    state: DevelopmentRunState
    history: WorkflowRuntimeHistory


@final
class DevelopmentRunCoordinator:
    """Commit one net mutation at a time around retained external effects."""

    __slots__ = ("_effects", "_engine", "_net", "_runtime_history")

    def __init__(
        self,
        *,
        net: DeterministicDevelopmentTaskNet,
        engine: DevelopmentCpnEngine,
        runtime_history: WorkflowRuntimeRepository,
        effects: DevelopmentEffectPort,
    ) -> None:
        """Bind exact collaborators for one single-writer coordinator."""
        if type(net) is not DeterministicDevelopmentTaskNet:
            raise TypeError("net must be DeterministicDevelopmentTaskNet")
        if not isinstance(engine, DevelopmentCpnEngine):
            raise TypeError("engine must implement DevelopmentCpnEngine")
        if not isinstance(runtime_history, WorkflowRuntimeRepository):
            raise TypeError("runtime_history must be WorkflowRuntimeRepository")
        if not isinstance(effects, DevelopmentEffectPort):
            raise TypeError("effects must implement DevelopmentEffectPort")
        self._net = net
        self._engine = engine
        self._runtime_history = runtime_history
        self._effects = effects

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent coordinator-policy substitution through inheritance."""
        del kwargs
        raise TypeError("DevelopmentRunCoordinator does not support subclasses")

    def start(
        self,
        *,
        task_reference: MothershipTaskReference,
        run_identity: WorkflowRunIdentity,
    ) -> DevelopmentRunCoordinatorResult:
        """Create one immutable initial development-run runtime event."""
        if type(task_reference) is not MothershipTaskReference:
            raise TypeError("task_reference must be MothershipTaskReference")
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        initial_marking = self._net.initial_marking(run_identity=run_identity)
        state = DevelopmentRunState(
            task_reference=task_reference,
            run_identity=run_identity,
            initial_marking=initial_marking,
            current_marking=initial_marking,
            requests=(),
            results=(),
            firings=(),
            revision=0,
        )
        loaded = self._runtime_history.load(run_identity.value)
        if loaded.status is WorkflowHistoryLoadStatus.LOADED:
            assert loaded.history is not None
            retained = self._decode_history(history=loaded.history)
            if isinstance(retained, DevelopmentRunCoordinatorResult):
                return retained
            if retained.state == state:
                return DevelopmentRunCoordinatorResult(
                    status=(DevelopmentRunCoordinatorStatus.START_IDEMPOTENT),
                    diagnostics=(),
                    state=retained.state,
                )
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.CONFLICT,
                diagnostics=("run_identity_collision",),
                state=retained.state,
            )
        if loaded.status is not WorkflowHistoryLoadStatus.ABSENT:
            return self._load_failure(
                status=loaded.status,
                diagnostics=loaded.diagnostics,
            )
        event = self._event(
            state=state,
            predecessor=None,
            kind=WorkflowRuntimeEventKind.RUN_STARTED,
            request=None,
            result=None,
            firing=None,
        )
        appended = self._runtime_history.append(
            event,
            expected_event_identity=None,
            idempotency_identity=stable_identity(
                _EVENT_IDEMPOTENCY_DOMAIN,
                event.identity.value,
            ),
        )
        if appended.status in {
            WorkflowEventAppendStatus.APPENDED,
            WorkflowEventAppendStatus.IDEMPOTENT,
        }:
            return DevelopmentRunCoordinatorResult(
                status=(
                    DevelopmentRunCoordinatorStatus.STARTED
                    if appended.status is WorkflowEventAppendStatus.APPENDED
                    else DevelopmentRunCoordinatorStatus.START_IDEMPOTENT
                ),
                diagnostics=(),
                state=state,
            )
        return self._append_failure(
            status=appended.status,
            diagnostics=appended.diagnostics,
        )

    def advance(
        self,
        *,
        run_identity: WorkflowRunIdentity,
    ) -> DevelopmentRunCoordinatorResult:
        """Commit one dispatch or admission firing, never an external effect."""
        loaded = self._load(run_identity=run_identity)
        if isinstance(loaded, DevelopmentRunCoordinatorResult):
            return loaded
        snapshot: _DevelopmentRunSnapshot = loaded
        state: DevelopmentRunState = snapshot.state
        phase, attempt = self._net.phase(marking=state.current_marking)
        if phase == "human_decision_required":
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.HUMAN_DECISION_REQUIRED,
                diagnostics=(),
                state=state,
            )
        if phase in {"implementation_ready", "review_ready"}:
            transition: str = {
                "implementation_ready": "dispatch_implementation",
                "review_ready": "dispatch_review",
            }[phase]
            successor, firing = self._fire(
                marking=state.current_marking,
                expected_transition=transition,
            )
            dispatch_request = DevelopmentEffectRequest(
                run_identity=state.run_identity,
                kind=(
                    DevelopmentEffectKind.IMPLEMENTATION
                    if phase == "implementation_ready"
                    else DevelopmentEffectKind.TECHNICAL_REVIEW
                ),
                attempt=attempt,
                dispatch_transition_name=firing.transition_name,
            )
            changed = replace(
                state,
                current_marking=successor,
                requests=(*state.requests, dispatch_request),
                firings=(*state.firings, firing),
                revision=state.revision + 1,
            )
            return self._append(
                predecessor=snapshot,
                state=changed,
                success=DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED,
                request=dispatch_request,
                result=None,
                firing=firing,
            )
        request: DevelopmentEffectRequest | None = (
            self._request_for_waiting_phase(
                state=state,
                phase=phase,
                attempt=attempt,
            )
        )
        if request is None:
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.ERROR,
                diagnostics=("waiting_phase_missing_request",),
                state=state,
            )
        result: DevelopmentEffectResult | None = state.result_for(
            request=request
        )
        if result is None:
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.EFFECT_RESULT_REQUIRED,
                diagnostics=(),
                state=state,
                request=request,
            )
        if not self._result_is_admissible(request=request, result=result):
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.INVALID_EFFECT_RESULT,
                diagnostics=("retained_effect_result_is_not_admissible",),
                state=state,
                request=request,
                result=result,
            )
        expected_transition: str = self._admission_transition(
            request=request,
            result=result,
        )
        successor, firing = self._fire(
            marking=state.current_marking,
            expected_transition=expected_transition,
        )
        changed = replace(
            state,
            current_marking=successor,
            firings=(*state.firings, firing),
            revision=state.revision + 1,
        )
        return self._append(
            predecessor=snapshot,
            state=changed,
            success=DevelopmentRunCoordinatorStatus.ADMISSION_COMMITTED,
            request=request,
            result=result,
            firing=firing,
        )

    def settle_effect(
        self,
        *,
        run_identity: WorkflowRunIdentity,
    ) -> DevelopmentRunCoordinatorResult:
        """Observe or dispatch one committed request and retain its result."""
        loaded = self._load(run_identity=run_identity)
        if isinstance(loaded, DevelopmentRunCoordinatorResult):
            return loaded
        snapshot: _DevelopmentRunSnapshot = loaded
        state: DevelopmentRunState = snapshot.state
        phase, attempt = self._net.phase(marking=state.current_marking)
        request: DevelopmentEffectRequest | None = (
            self._request_for_waiting_phase(
                state=state,
                phase=phase,
                attempt=attempt,
            )
        )
        if request is None:
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.NO_PENDING_EFFECT,
                diagnostics=(),
                state=state,
            )
        existing: DevelopmentEffectResult | None = state.result_for(
            request=request
        )
        if existing is not None:
            return DevelopmentRunCoordinatorResult(
                status=(
                    DevelopmentRunCoordinatorStatus.EFFECT_RESULT_ALREADY_RETAINED
                ),
                diagnostics=(),
                state=state,
                request=request,
                result=existing,
            )
        observed: DevelopmentEffectResult | None = self._effects.observe(
            request=request
        )
        result: DevelopmentEffectResult = (
            self._effects.dispatch(request=request)
            if observed is None
            else observed
        )
        if (
            type(result) is not DevelopmentEffectResult
            or result.request_identity != request.identity
            or not self._result_is_admissible(request=request, result=result)
        ):
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.INVALID_EFFECT_RESULT,
                diagnostics=("effect_port_returned_invalid_result",),
                state=state,
                request=request,
            )
        changed = replace(
            state,
            results=(*state.results, result),
            revision=state.revision + 1,
        )
        return self._append(
            predecessor=snapshot,
            state=changed,
            success=DevelopmentRunCoordinatorStatus.EFFECT_RESULT_RETAINED,
            request=request,
            result=result,
            firing=None,
        )

    def replay(
        self,
        *,
        run_identity: WorkflowRunIdentity,
    ) -> DevelopmentRunCoordinatorResult:
        """Re-fire retained canonical history without invoking effects."""
        loaded = self._load(
            run_identity=run_identity,
            validate_replay=False,
        )
        if isinstance(loaded, DevelopmentRunCoordinatorResult):
            return loaded
        state: DevelopmentRunState = loaded.state
        if not self._state_replays_exactly(state=state):
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.DIVERGED,
                diagnostics=("retained_state_diverged",),
                state=state,
            )
        return DevelopmentRunCoordinatorResult(
            status=DevelopmentRunCoordinatorStatus.REPLAYED,
            diagnostics=(),
            state=state,
        )

    def _load(
        self,
        *,
        run_identity: WorkflowRunIdentity,
        validate_replay: bool = True,
    ) -> _DevelopmentRunSnapshot | DevelopmentRunCoordinatorResult:
        """Load and verify one authoritative runtime history head."""
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(validate_replay) is not bool:
            raise TypeError("validate_replay must be bool")
        loaded = self._runtime_history.load(run_identity.value)
        if loaded.status is WorkflowHistoryLoadStatus.LOADED:
            assert loaded.history is not None
            decoded: _DevelopmentRunSnapshot | DevelopmentRunCoordinatorResult
            decoded = self._decode_history(history=loaded.history)
            if (
                validate_replay
                and isinstance(decoded, _DevelopmentRunSnapshot)
                and not self._state_replays_exactly(state=decoded.state)
            ):
                return DevelopmentRunCoordinatorResult(
                    status=DevelopmentRunCoordinatorStatus.ERROR,
                    diagnostics=("development_state_replay_invalid",),
                    state=decoded.state,
                )
            return decoded
        return self._load_failure(
            status=loaded.status,
            diagnostics=loaded.diagnostics,
        )

    def _state_replays_exactly(self, *, state: DevelopmentRunState) -> bool:
        """Return whether retained firings reconstruct the exact state head."""
        marking: CpnMarking = state.initial_marking
        try:
            for retained in state.firings:
                successor: CpnMarking
                firing: DevelopmentFiringRecord
                successor, firing = self._fire(
                    marking=marking,
                    expected_transition=retained.transition_name.value,
                )
                if (
                    firing != retained
                    or successor != retained.successor_marking
                ):
                    return False
                marking = successor
        except TypeError, ValueError, RuntimeError:
            return False
        return marking == state.current_marking

    @staticmethod
    def _decode_history(
        *,
        history: WorkflowRuntimeHistory,
    ) -> _DevelopmentRunSnapshot | DevelopmentRunCoordinatorResult:
        """Decode the complete development state retained by the head event."""
        head = history.head
        retained = head.retained_state
        if (
            retained is None
            or retained.schema_identity != _DEVELOPMENT_STATE_SCHEMA
        ):
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.ERROR,
                diagnostics=("development_state_snapshot_missing",),
            )
        try:
            state = DevelopmentRunState.from_json(retained.payload)
        except TypeError, ValueError, UnicodeDecodeError:
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.ERROR,
                diagnostics=("development_state_snapshot_invalid",),
            )
        if (
            state.run_identity.value != history.stream_identity
            or state.revision != head.core_revision
            or state.revision != head.ordinal
            or WorkflowStateIdentity(state.current_marking.identifier.value)
            != head.core_state_identity
        ):
            return DevelopmentRunCoordinatorResult(
                status=DevelopmentRunCoordinatorStatus.ERROR,
                diagnostics=("development_state_history_mismatch",),
            )
        return _DevelopmentRunSnapshot(state=state, history=history)

    def _append(
        self,
        *,
        predecessor: _DevelopmentRunSnapshot,
        state: DevelopmentRunState,
        success: DevelopmentRunCoordinatorStatus,
        request: DevelopmentEffectRequest | None,
        result: DevelopmentEffectResult | None,
        firing: DevelopmentFiringRecord | None,
    ) -> DevelopmentRunCoordinatorResult:
        """Append one state-bearing runtime event or return a closed failure."""
        kind = (
            WorkflowRuntimeEventKind.TRANSITION_RECORDED
            if firing is not None
            else WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED
        )
        event = self._event(
            state=state,
            predecessor=predecessor.history,
            kind=kind,
            request=request,
            result=result,
            firing=firing,
        )
        appended = self._runtime_history.append(
            event,
            expected_event_identity=predecessor.history.head.identity,
            idempotency_identity=stable_identity(
                _EVENT_IDEMPOTENCY_DOMAIN,
                event.identity.value,
            ),
        )
        if appended.status in {
            WorkflowEventAppendStatus.APPENDED,
            WorkflowEventAppendStatus.IDEMPOTENT,
        }:
            return DevelopmentRunCoordinatorResult(
                status=success,
                diagnostics=(),
                state=state,
                request=request,
                result=result,
            )
        return self._append_failure(
            status=appended.status,
            diagnostics=appended.diagnostics,
        )

    @staticmethod
    def _event(
        *,
        state: DevelopmentRunState,
        predecessor: WorkflowRuntimeHistory | None,
        kind: WorkflowRuntimeEventKind,
        request: DevelopmentEffectRequest | None,
        result: DevelopmentEffectResult | None,
        firing: DevelopmentFiringRecord | None,
    ) -> WorkflowRuntimeEvent:
        """Build one runtime event with a complete state snapshot."""
        predecessor_identity = (
            None if predecessor is None else predecessor.head.identity
        )
        occurrence: WorkflowOccurrenceIdentity | None = None
        if request is not None and firing is not None:
            occurrence = WorkflowOccurrenceIdentity.create(
                run_identity=state.run_identity,
                state_identity=WorkflowStateIdentity(
                    firing.predecessor_marking_identifier.value
                ),
                revision=state.revision - 1,
                request_identity=request.identity,
            )
        references = [
            WorkflowRuntimeEvidenceReference(
                "development-task-content",
                state.task_reference.canonical_sha256,
            ),
            WorkflowRuntimeEvidenceReference(
                "cpn-marking-content",
                stable_identity(
                    "projectkoios.workflow.development-marking-reference:1",
                    state.current_marking.identifier.value,
                ),
            ),
        ]
        if firing is not None:
            references.append(
                WorkflowRuntimeEvidenceReference(
                    "cpn-transition",
                    firing.transition_name.value,
                )
            )
        if result is not None:
            references.append(
                WorkflowRuntimeEvidenceReference(
                    "effect-result",
                    result.identity.value,
                )
            )
        reason = (
            "development_run_started"
            if predecessor is None
            else "development_transition_recorded"
            if firing is not None
            else "development_effect_result_retained"
        )
        return WorkflowRuntimeEvent.create(
            kind=kind,
            run_identity=state.run_identity,
            ordinal=state.revision,
            predecessor_event_identity=predecessor_identity,
            core_revision=state.revision,
            core_state_identity=WorkflowStateIdentity(
                state.current_marking.identifier.value
            ),
            occurrence_identity=occurrence,
            request_identity=(None if request is None else request.identity),
            operation_identity=(
                None
                if firing is None
                else WorkflowOperationIdentity(firing.transition_name.value)
            ),
            evidence_references=tuple(references),
            reason_codes=(reason,),
            retained_state=WorkflowRuntimeStateSnapshot.create(
                schema_identity=_DEVELOPMENT_STATE_SCHEMA,
                payload=state.to_json(),
            ),
        )

    def _fire(
        self,
        *,
        marking: CpnMarking,
        expected_transition: str,
    ) -> tuple[CpnMarking, DevelopmentFiringRecord]:
        """Fire the sole expected deterministic development binding.

        Parameters
        ----------
        marking
            Exact immutable marking observed through the shared kernel.
        expected_transition
            Literal development transition expected for this state step.

        Returns
        -------
        tuple[CpnMarking, DevelopmentFiringRecord]
            Successor marking and compact retained firing evidence.

        Raises
        ------
        RuntimeError
            Shared selection, SNAKES parity, or transition firing differs from
            the expected deterministic development step.

        Notes
        -----
        Canonical enablement, selection, and route classification come from the
        shared Workflow kernel. SNAKES remains the separately checked firing
        engine and no alternate scheduling truth is introduced.
        """
        observation: WorkflowSequentialSchedulingObservation = (
            WorkflowSequentialSchedulingKernel().execute(
                definition=self._net.definition,
                marking=marking,
                routing_transition_names=tuple(
                    item.name for item in self._net.definition.transitions
                ),
                pure_task_transition_names=(),
                effectful_task_transition_names=(),
                child_workflow_transition_names=(),
            )
        )
        if (
            type(observation) is not WorkflowSequentialSchedulingSelected
            or observation.route_kind
            is not WorkflowSequentialSchedulingRouteKind.ROUTING
            or observation.selected_binding.transition_name.value
            != expected_transition
        ):
            raise RuntimeError("unexpected deterministic development binding")
        enabled: tuple[CpnBinding, ...] = self._engine.enabled_bindings(
            definition=self._net.definition,
            marking=marking,
        )
        if observation.selected_binding not in enabled:
            raise RuntimeError("SNAKES did not enable the selected binding")
        firing_input: CpnFiringInput = CpnFiringInput(
            definition=self._net.definition,
            transition_name=observation.selected_binding.transition_name,
            predecessor_marking=marking,
            enablement_result=observation.enablement_result,
            selection_result=observation.selection_result,
            selected_binding=observation.selected_binding,
            directive_identity=None,
            external_output_binding=CpnBinding(
                transition_name=observation.selected_binding.transition_name,
                variables=(),
            ),
        )
        result: CpnFiringResult = self._engine.fire(firing_input=firing_input)
        if (
            result.outcome is not CpnFiringOutcomeKind.SUCCESS
            or result.successor_marking is None
        ):
            raise RuntimeError("development firing failed")
        firing: DevelopmentFiringRecord = DevelopmentFiringRecord(
            transition_name=observation.selected_binding.transition_name,
            predecessor_marking_identifier=marking.identifier,
            successor_marking=result.successor_marking,
        )
        return result.successor_marking, firing

    @staticmethod
    def _request_for_waiting_phase(
        *,
        state: DevelopmentRunState,
        phase: str,
        attempt: int,
    ) -> DevelopmentEffectRequest | None:
        """Return the exact request correlated to one waiting phase."""
        expected_kind: DevelopmentEffectKind | None = {
            "implementation_waiting": DevelopmentEffectKind.IMPLEMENTATION,
            "review_waiting": DevelopmentEffectKind.TECHNICAL_REVIEW,
        }.get(phase)
        if expected_kind is None:
            return None
        return next(
            (
                request
                for request in reversed(state.requests)
                if request.kind is expected_kind and request.attempt == attempt
            ),
            None,
        )

    @staticmethod
    def _result_is_admissible(
        *,
        request: DevelopmentEffectRequest,
        result: DevelopmentEffectResult,
    ) -> bool:
        """Return whether a result belongs to the deterministic route."""
        if result.request_identity != request.identity:
            return False
        if request.kind is DevelopmentEffectKind.IMPLEMENTATION:
            return result.outcome is DevelopmentEffectOutcome.COMPLETED
        expected: DevelopmentEffectOutcome = (
            DevelopmentEffectOutcome.CHANGES_REQUIRED
            if request.attempt == 1
            else DevelopmentEffectOutcome.NO_BLOCKING_FINDINGS
        )
        return result.outcome is expected

    @staticmethod
    def _admission_transition(
        *,
        request: DevelopmentEffectRequest,
        result: DevelopmentEffectResult,
    ) -> str:
        """Return the exact transition admitted by one retained result."""
        if request.kind is DevelopmentEffectKind.IMPLEMENTATION:
            return "admit_implementation"
        if result.outcome is DevelopmentEffectOutcome.CHANGES_REQUIRED:
            return "admit_review_changes_required"
        return "admit_review_no_blocking_findings"

    @staticmethod
    def _load_failure(
        *,
        status: WorkflowHistoryLoadStatus,
        diagnostics: tuple[str, ...],
    ) -> DevelopmentRunCoordinatorResult:
        """Map one runtime-history load outcome into coordinator vocabulary."""
        mapped = {
            WorkflowHistoryLoadStatus.ABSENT: (
                DevelopmentRunCoordinatorStatus.ABSENT
            ),
            WorkflowHistoryLoadStatus.LOADED: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowHistoryLoadStatus.INCOMPATIBLE: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowHistoryLoadStatus.CORRUPT: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowHistoryLoadStatus.INDETERMINATE: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowHistoryLoadStatus.ERROR: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
        }[status]
        return DevelopmentRunCoordinatorResult(
            status=mapped,
            diagnostics=diagnostics or ("runtime_history_load_failed",),
        )

    @staticmethod
    def _append_failure(
        *,
        status: WorkflowEventAppendStatus,
        diagnostics: tuple[str, ...],
    ) -> DevelopmentRunCoordinatorResult:
        """Map one runtime-event append outcome into coordinator vocabulary."""
        mapped = {
            WorkflowEventAppendStatus.CONFLICT: (
                DevelopmentRunCoordinatorStatus.CONFLICT
            ),
            WorkflowEventAppendStatus.APPENDED: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowEventAppendStatus.IDEMPOTENT: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowEventAppendStatus.INDETERMINATE: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
            WorkflowEventAppendStatus.ERROR: (
                DevelopmentRunCoordinatorStatus.ERROR
            ),
        }[status]
        return DevelopmentRunCoordinatorResult(
            status=mapped,
            diagnostics=diagnostics or ("runtime_event_append_failed",),
        )
