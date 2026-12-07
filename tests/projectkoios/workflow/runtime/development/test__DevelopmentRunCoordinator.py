"""Verify the deterministic ``DevelopmentRunCoordinator`` vertical slice.

These class-owned tests provide software verification for durable dispatch,
result admission, restart, correction routing, human-gate separation, and
no-effect replay. They establish no Pi, Git, production-SNAKES, human
acceptance, release, or deployment claim.
"""

from __future__ import annotations

from pathlib import Path

from projectkoios.workflow.core.identities import WorkflowRunIdentity
from projectkoios.workflow.persistence.sqlite import SQLiteAtomicRevisionStore
from projectkoios.workflow.runtime.development.coordinator import (
    DevelopmentRunCoordinator,
    DevelopmentRunCoordinatorResult,
    DevelopmentRunCoordinatorStatus,
)
from projectkoios.workflow.runtime.development.effects import (
    DevelopmentEffectPort,
)
from projectkoios.workflow.runtime.development.engine import (
    SnakesDevelopmentCpnEngine,
)
from projectkoios.workflow.runtime.development.net import (
    DeterministicDevelopmentTaskNet,
)
from projectkoios.workflow.runtime.development.records import (
    DevelopmentEffectKind,
    DevelopmentEffectOutcome,
    DevelopmentEffectRequest,
    DevelopmentEffectResult,
    DevelopmentRunState,
    MothershipTaskReference,
)
from projectkoios.workflow.runtime.records import (
    WorkflowRuntimeEvent,
    WorkflowRuntimeEventIdentity,
    WorkflowRuntimeEventKind,
)
from projectkoios.workflow.runtime.repository import (
    WorkflowEventAppendResult,
    WorkflowEventAppendStatus,
    WorkflowRuntimeRepository,
)


class TestDevelopmentRunCoordinator:
    """Own end-to-end verification of one deterministic development run."""

    class _EffectPort(DevelopmentEffectPort):
        """Provide one idempotent external authority for test isolation."""

        def __init__(self, *, invalid_review: bool = False) -> None:
            """Create external state with optional invalid review output."""
            self.calls: int = 0
            self.observations: int = 0
            self.invalid_review: bool = invalid_review
            self.results: dict[str, DevelopmentEffectResult] = {}

        def observe(
            self,
            *,
            request: DevelopmentEffectRequest,
        ) -> DevelopmentEffectResult | None:
            """Return an externally settled result without executing again."""
            self.observations += 1
            return self.results.get(request.identity.value)

        def dispatch(
            self,
            *,
            request: DevelopmentEffectRequest,
        ) -> DevelopmentEffectResult:
            """Execute each exact effect identity at most once."""
            existing: DevelopmentEffectResult | None = self.results.get(
                request.identity.value
            )
            if existing is not None:
                return existing
            self.calls += 1
            outcome: DevelopmentEffectOutcome
            if request.kind is DevelopmentEffectKind.IMPLEMENTATION:
                outcome = DevelopmentEffectOutcome.COMPLETED
            elif self.invalid_review:
                outcome = DevelopmentEffectOutcome.COMPLETED
            elif request.attempt == 1:
                outcome = DevelopmentEffectOutcome.CHANGES_REQUIRED
            else:
                outcome = DevelopmentEffectOutcome.NO_BLOCKING_FINDINGS
            result = DevelopmentEffectResult(
                request_identity=request.identity,
                outcome=outcome,
            )
            self.results[request.identity.value] = result
            return result

    class _ConflictOnceRuntimeHistory(WorkflowRuntimeRepository):
        """Inject one conflict after external effect completion."""

        def __init__(self, store: SQLiteAtomicRevisionStore) -> None:
            """Bind the real store and arm one effect-result conflict."""
            super().__init__(store)
            self.reject_effect_result: bool = True

        def append(
            self,
            event: WorkflowRuntimeEvent,
            *,
            expected_event_identity: WorkflowRuntimeEventIdentity | None,
            idempotency_identity: str,
        ) -> WorkflowEventAppendResult:
            """Reject the first effect-result append, then delegate normally."""
            if (
                self.reject_effect_result
                and event.kind
                is WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED
            ):
                self.reject_effect_result = False
                return WorkflowEventAppendResult(
                    status=WorkflowEventAppendStatus.CONFLICT,
                    event=event,
                    diagnostics=("injected_effect_result_conflict",),
                )
            return super().append(
                event,
                expected_event_identity=expected_event_identity,
                idempotency_identity=idempotency_identity,
            )

    class _RejectingEffectPort(DevelopmentEffectPort):
        """Fail if replay attempts any external observation or dispatch."""

        def observe(
            self,
            *,
            request: DevelopmentEffectRequest,
        ) -> DevelopmentEffectResult | None:
            """Reject an external observation during replay."""
            del request
            raise AssertionError("replay invoked effect observation")

        def dispatch(
            self,
            *,
            request: DevelopmentEffectRequest,
        ) -> DevelopmentEffectResult:
            """Reject an external dispatch during replay."""
            del request
            raise AssertionError("replay invoked effect dispatch")

    @staticmethod
    def _task_reference() -> MothershipTaskReference:
        """Return the immutable synthetic Mothership Task reference.

        Returns
        -------
        MothershipTaskReference
            One exact content-bound task reference used by the owning tests.

        Notes
        -----
        The synthetic digest supplies local setup only and does not claim a real
        Mothership document or external source authority.
        """
        return MothershipTaskReference(
            document_identity="projectkoios.tasks.development-pilot",
            document_version="1.0.0",
            task_identity="implement-reviewed-slice",
            canonical_sha256="a" * 64,
        )

    @staticmethod
    def _runtime_history(
        *,
        database: Path,
    ) -> WorkflowRuntimeRepository:
        """Return one isolated SQLite-backed runtime history.

        Parameters
        ----------
        database
            Temporary database path owned by the calling test.

        Returns
        -------
        WorkflowRuntimeRepository
            The shared runtime history using opaque atomic revisions.
        """
        return WorkflowRuntimeRepository(
            store=SQLiteAtomicRevisionStore(database)
        )

    @staticmethod
    def _coordinator(
        *,
        runtime_history: WorkflowRuntimeRepository,
        effects: DevelopmentEffectPort,
    ) -> DevelopmentRunCoordinator:
        """Construct a fresh coordinator over retained runtime history.

        Parameters
        ----------
        runtime_history
            Durable runtime history shared across simulated process restarts.
        effects
            External effect authority retained outside Workflow state.

        Returns
        -------
        DevelopmentRunCoordinator
            A fresh single-writer coordinator with a fresh SNAKES façade.
        """
        return DevelopmentRunCoordinator(
            net=DeterministicDevelopmentTaskNet(),
            engine=SnakesDevelopmentCpnEngine(),
            runtime_history=runtime_history,
            effects=effects,
        )

    @classmethod
    def _complete_route(
        cls,
        *,
        runtime_history: WorkflowRuntimeRepository,
        effects: DevelopmentEffectPort,
        run_identity: WorkflowRunIdentity,
    ) -> DevelopmentRunState:
        """Complete deterministic setup for tests focused on terminal replay.

        Parameters
        ----------
        runtime_history
            Isolated durable runtime history receiving every boundary event.
        effects
            Deterministic external authority for implementation and review.
        run_identity
            Exact Workflow occurrence under test.

        Returns
        -------
        DevelopmentRunState
            The retained human-decision-required state.

        Notes
        -----
        Every operation uses a fresh coordinator to simulate restart. Status
        assertions keep setup failures visible; the helper owns no separate
        evidence claim.
        """
        started: DevelopmentRunCoordinatorResult = cls._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        ).start(
            task_reference=cls._task_reference(),
            run_identity=run_identity,
        )
        assert started.status is DevelopmentRunCoordinatorStatus.STARTED
        for _ in range(4):
            dispatched: DevelopmentRunCoordinatorResult = cls._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).advance(run_identity=run_identity)
            assert (
                dispatched.status
                is DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED
            )
            settled: DevelopmentRunCoordinatorResult = cls._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).settle_effect(run_identity=run_identity)
            assert (
                settled.status
                is DevelopmentRunCoordinatorStatus.EFFECT_RESULT_RETAINED
            )
            admitted: DevelopmentRunCoordinatorResult = cls._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).advance(run_identity=run_identity)
            assert (
                admitted.status
                is DevelopmentRunCoordinatorStatus.ADMISSION_COMMITTED
            )
        terminal: DevelopmentRunCoordinatorResult = cls._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        ).advance(run_identity=run_identity)
        assert (
            terminal.status
            is DevelopmentRunCoordinatorStatus.HUMAN_DECISION_REQUIRED
        )
        assert terminal.state is not None
        return terminal.state

    def test__start__is_idempotent_and_rejects_task_collision(
        self,
        tmp_path: Path,
    ) -> None:
        """Preserve one immutable Task reference for each run identity.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite runtime history.

        Repeating the exact start returns the retained state. Reusing the run
        identity with a different Task content digest must fail as a conflict.
        """
        runtime_history = self._runtime_history(
            database=tmp_path / "start.sqlite"
        )
        run_identity = WorkflowRunIdentity("development-run-start")
        coordinator = self._coordinator(
            runtime_history=runtime_history,
            effects=self._EffectPort(),
        )
        first = coordinator.start(
            task_reference=self._task_reference(),
            run_identity=run_identity,
        )
        repeated = coordinator.start(
            task_reference=self._task_reference(),
            run_identity=run_identity,
        )
        collision = coordinator.start(
            task_reference=MothershipTaskReference(
                document_identity="projectkoios.tasks.development-pilot",
                document_version="1.0.0",
                task_identity="implement-reviewed-slice",
                canonical_sha256="e" * 64,
            ),
            run_identity=run_identity,
        )

        assert first.status is DevelopmentRunCoordinatorStatus.STARTED
        assert repeated.status is (
            DevelopmentRunCoordinatorStatus.START_IDEMPOTENT
        )
        assert repeated.state == first.state
        assert collision.status is DevelopmentRunCoordinatorStatus.CONFLICT
        assert collision.state == first.state

    def test__route__restarts_and_stops_at_separate_human_gate(
        self,
        tmp_path: Path,
    ) -> None:
        """Run two implementation/review attempts through durable boundaries.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite runtime history.

        A fresh coordinator is used for every dispatch, settlement, and
        admission. Exact requests, results, firing counts, revisions, and final
        phase are independently expected. Repeated settlement must not execute
        an already retained effect. Passing does not establish real Pi or Git
        operation.
        """
        runtime_history = self._runtime_history(
            database=tmp_path / "development.sqlite"
        )
        effects = self._EffectPort()
        run_identity = WorkflowRunIdentity("development-run-001")
        started = self._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        ).start(
            task_reference=self._task_reference(),
            run_identity=run_identity,
        )
        assert started.status is DevelopmentRunCoordinatorStatus.STARTED

        for expected_calls in range(1, 5):
            dispatched = self._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).advance(run_identity=run_identity)
            assert (
                dispatched.status
                is DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED
            )

            settled = self._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).settle_effect(run_identity=run_identity)
            assert (
                settled.status
                is DevelopmentRunCoordinatorStatus.EFFECT_RESULT_RETAINED
            )
            assert effects.calls == expected_calls

            repeated = self._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).settle_effect(run_identity=run_identity)
            assert repeated.status is (
                DevelopmentRunCoordinatorStatus.EFFECT_RESULT_ALREADY_RETAINED
            )
            assert effects.calls == expected_calls

            admitted = self._coordinator(
                runtime_history=runtime_history,
                effects=effects,
            ).advance(run_identity=run_identity)
            assert (
                admitted.status
                is DevelopmentRunCoordinatorStatus.ADMISSION_COMMITTED
            )

        terminal = self._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        ).advance(run_identity=run_identity)
        assert (
            terminal.status
            is DevelopmentRunCoordinatorStatus.HUMAN_DECISION_REQUIRED
        )
        assert terminal.state is not None
        state = terminal.state
        assert effects.calls == 4
        assert state.revision == 12
        assert len(state.firings) == 8
        assert len(state.requests) == 4
        assert len(state.results) == 4
        assert tuple(request.kind for request in state.requests) == (
            DevelopmentEffectKind.IMPLEMENTATION,
            DevelopmentEffectKind.TECHNICAL_REVIEW,
            DevelopmentEffectKind.IMPLEMENTATION,
            DevelopmentEffectKind.TECHNICAL_REVIEW,
        )
        assert tuple(request.attempt for request in state.requests) == (
            1,
            1,
            2,
            2,
        )
        assert tuple(result.outcome for result in state.results) == (
            DevelopmentEffectOutcome.COMPLETED,
            DevelopmentEffectOutcome.CHANGES_REQUIRED,
            DevelopmentEffectOutcome.COMPLETED,
            DevelopmentEffectOutcome.NO_BLOCKING_FINDINGS,
        )
        occupied = tuple(
            place for place in state.current_marking.places if place.tokens
        )
        assert len(occupied) == 1
        assert occupied[0].place_identifier.value == ("human_decision_required")
        assert len(occupied[0].tokens) == 1
        assert occupied[0].tokens[0].value.value == 2
        loaded = runtime_history.load(run_identity.value)
        assert loaded.history is not None
        assert tuple(event.ordinal for event in loaded.history.events) == tuple(
            range(13)
        )
        assert tuple(event.kind for event in loaded.history.events) == (
            WorkflowRuntimeEventKind.RUN_STARTED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
            WorkflowRuntimeEventKind.EFFECT_RESULT_RETAINED,
            WorkflowRuntimeEventKind.TRANSITION_RECORDED,
        )
        assert all(
            event.retained_state is not None for event in loaded.history.events
        )
        head_state = loaded.history.head.retained_state
        assert head_state is not None
        assert DevelopmentRunState.from_json(head_state.payload) == state

    def test__replay__performs_no_external_effect(
        self,
        tmp_path: Path,
    ) -> None:
        """Replay retained firings without observing or dispatching effects.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite runtime history.

        The route is first retained with the deterministic port. Replay then
        uses a port that raises on every call. Exact retained-state equality is
        required. This proves process-local replay behavior only, not deployed
        operational recovery.
        """
        runtime_history = self._runtime_history(
            database=tmp_path / "replay.sqlite"
        )
        run_identity = WorkflowRunIdentity("development-run-replay")
        retained = self._complete_route(
            runtime_history=runtime_history,
            effects=self._EffectPort(),
            run_identity=run_identity,
        )

        replayed = self._coordinator(
            runtime_history=runtime_history,
            effects=self._RejectingEffectPort(),
        ).replay(run_identity=run_identity)

        assert replayed.status is DevelopmentRunCoordinatorStatus.REPLAYED
        assert replayed.state == retained

    def test__settle_effect__recovers_external_result_after_append_conflict(
        self,
        tmp_path: Path,
    ) -> None:
        """Recover a completed effect without dispatching it a second time.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite runtime history.

        Dispatch is committed first. The external effect completes, but the
        first result-event append receives an injected conflict. A fresh
        coordinator must observe the externally retained result, append it, and
        preserve exactly one external invocation.
        """
        runtime_history = self._ConflictOnceRuntimeHistory(
            SQLiteAtomicRevisionStore(tmp_path / "effect-conflict.sqlite")
        )
        effects = self._EffectPort()
        run_identity = WorkflowRunIdentity("development-effect-conflict")
        coordinator = self._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        )
        assert (
            coordinator.start(
                task_reference=self._task_reference(),
                run_identity=run_identity,
            ).status
            is DevelopmentRunCoordinatorStatus.STARTED
        )
        assert (
            coordinator.advance(run_identity=run_identity).status
            is DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED
        )

        conflicted = coordinator.settle_effect(run_identity=run_identity)
        recovered = self._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        ).settle_effect(run_identity=run_identity)

        assert conflicted.status is DevelopmentRunCoordinatorStatus.CONFLICT
        assert recovered.status is (
            DevelopmentRunCoordinatorStatus.EFFECT_RESULT_RETAINED
        )
        assert effects.calls == 1
        assert effects.observations == 2

    def test__settle_effect__rejects_mismatched_review_outcome(
        self,
        tmp_path: Path,
    ) -> None:
        """Reject an inadmissible technical-review result without mutation.

        Parameters
        ----------
        tmp_path
            Pytest-owned directory for the isolated SQLite runtime history.

        Attempt one is advanced through implementation and review dispatch. The
        external boundary returns `COMPLETED` instead of `CHANGES_REQUIRED`.
        The exact pre-settlement revision must remain current and admission must
        continue waiting for valid evidence. No human decision is inferred.
        """
        runtime_history = self._runtime_history(
            database=tmp_path / "invalid.sqlite"
        )
        effects = self._EffectPort(invalid_review=True)
        run_identity = WorkflowRunIdentity("development-run-invalid")
        coordinator = self._coordinator(
            runtime_history=runtime_history,
            effects=effects,
        )
        assert (
            coordinator.start(
                task_reference=self._task_reference(),
                run_identity=run_identity,
            ).status
            is DevelopmentRunCoordinatorStatus.STARTED
        )
        assert (
            coordinator.advance(run_identity=run_identity).status
            is DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED
        )
        assert (
            coordinator.settle_effect(run_identity=run_identity).status
            is DevelopmentRunCoordinatorStatus.EFFECT_RESULT_RETAINED
        )
        assert (
            coordinator.advance(run_identity=run_identity).status
            is DevelopmentRunCoordinatorStatus.ADMISSION_COMMITTED
        )
        review_dispatch = coordinator.advance(run_identity=run_identity)
        assert review_dispatch.status is (
            DevelopmentRunCoordinatorStatus.DISPATCH_COMMITTED
        )
        assert review_dispatch.state is not None
        revision_before = review_dispatch.state.revision

        rejected = coordinator.settle_effect(run_identity=run_identity)

        assert rejected.status is (
            DevelopmentRunCoordinatorStatus.INVALID_EFFECT_RESULT
        )
        loaded = runtime_history.load(run_identity.value)
        assert loaded.history is not None
        retained_state = loaded.history.head.retained_state
        assert retained_state is not None
        assert (
            DevelopmentRunState.from_json(retained_state.payload).revision
            == revision_before
        )
        assert coordinator.advance(run_identity=run_identity).status is (
            DevelopmentRunCoordinatorStatus.EFFECT_RESULT_REQUIRED
        )
