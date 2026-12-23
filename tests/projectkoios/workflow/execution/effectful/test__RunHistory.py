"""Verify the generic effectful ``RunHistory`` contract.

The owner is the public ``RunHistory`` DataObject and its closed event stream.
These ordinary software tests cover canonical serialization, semantic-key and
ordering rejection, occurrence reuse, and failure-family separation. They do
not schedule a CPN, invoke an owner, or establish persistence durability.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import cast

import pytest
from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.firing.result.identity import (
    CpnFiringResultContentIdentity,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.selection.result.identity import (
    CpnSelectionResultContentIdentity,
)
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingDeserializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.execution.effectful import (
    AuthorizationReference,
    BindingKey,
    EventKind,
    FailureReference,
    HistoryEvent,
    HistoryKey,
    IntentLinked,
    OccurrenceSelected,
    OutcomeLinked,
    OwnerReference,
    RepositoryReference,
    RequestCommitment,
    RoutingCommitted,
    RunAdmitted,
    RunHistory,
    RunSettled,
    SettlementKind,
    SuccessCommitted,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodOutcomeKind,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
)


class TestRunHistory:
    """Own tests for one complete generic effectful history prefix.

    Private methods construct immutable representative records and append exact
    predecessor-linked events. Literal identities and deliberately corrupted
    mappings provide independent expectations; no fake owner execution occurs.
    """

    def _marking(self, *, value: str) -> CpnMarkingState:
        """Return one empty synthetic marking for this test owner.

        Parameters
        ----------
        value
            Literal marking identifier used by the calling test.

        Returns
        -------
        CpnMarkingState
            Immutable marking state for the synthetic ``workflow`` CPN.

        Notes
        -----
        The marking is setup data only and does not establish enablement,
        terminal classification, or firing correctness.
        """
        return CpnMarkingState(
            CpnMarking(
                identifier=CpnMarkingIdentifier(value),
                definition_name=CpnDefinitionName("workflow"),
                places=(),
            )
        )

    def _admission(self) -> tuple[RunAdmitted, BindingState]:
        """Return one admitted run and selected effectful binding state.

        Returns
        -------
        tuple
            Immutable admission and matching empty-variable binding used by the
            contained history tests.

        Notes
        -----
        The values are synthetic and do not represent compiler admission or
        owner authorization evidence.
        """
        admission: RunAdmitted = RunAdmitted(
            run_identity=WorkflowRunIdentity("run-1"),
            execution_plan_closure_identity=WorkflowExecutionPlanClosureIdentity(
                "projectkoios.workflow.execution-plan-closure:1:" + "1" * 64
            ),
            execution_plan_identity=WorkflowExecutionPlanIdentity(
                "projectkoios.workflow.execution-plan:1:" + "2" * 64
            ),
            canonical_cpn_definition_identity=WorkflowCanonicalCpnDefinitionIdentity(
                "projectkoios.workflow.canonical-cpn-definition:1:" + "3" * 64
            ),
            initial_marking=self._marking(value="marking-0"),
            initial_marking_revision=0,
            repository_reference=RepositoryReference(value="repository-1"),
            terminal_place_names=(CpnPlaceName("done"),),
            maximum_transition_count=1,
        )
        state: BindingState = BindingState.from_binding(
            binding=CpnBinding(
                transition_name=CpnTransitionName("effect"),
                variables=(),
            )
        )
        return admission, state

    def _event(
        self,
        *,
        history_key: HistoryKey,
        events: list[HistoryEvent],
        kind: EventKind,
        body: (
            RunAdmitted
            | OccurrenceSelected
            | IntentLinked
            | OutcomeLinked
            | SuccessCommitted
            | RunSettled
            | RoutingCommitted
        ),
    ) -> HistoryEvent:
        """Append one exact predecessor-linked event to test-owned state.

        Parameters
        ----------
        history_key
            Exact history stream key shared by the event sequence.
        events
            Test-local mutable assembly list; it is converted to an immutable
            tuple before ``RunHistory`` construction.
        kind
            Closed event kind matching ``body``.
        body
            Valid semantic body for the selected event kind.

        Returns
        -------
        HistoryEvent
            Newly appended immutable event.

        Notes
        -----
        This setup method performs no repository append or acknowledgement.
        """
        event: HistoryEvent = HistoryEvent(
            history_key=history_key,
            sequence=len(events),
            predecessor=None if not events else events[-1].key,
            kind=kind,
            body=body,
        )
        events.append(event)
        return event

    def _successful_history(self) -> RunHistory:
        """Return one fully linked successful and settled history.

        Returns
        -------
        RunHistory
            Admission, occurrence, intent, outcome, success, and settlement
            events with exact predecessor and correlation values.

        Notes
        -----
        The history is assembled directly from records; no scheduler, owner,
        repository, or replay engine is invoked.
        """
        admitted: RunAdmitted
        state: BindingState
        admitted, state = self._admission()
        history_key: HistoryKey = HistoryKey.from_run(run=admitted.run_identity)
        binding: BindingKey = BindingKey.from_state(state=state)
        occurrence: WorkflowOccurrenceIdentity = binding.occurrence(
            run=admitted.run_identity,
            plan=admitted.execution_plan_identity,
            cpn=admitted.canonical_cpn_definition_identity,
            transition=state.transition_name,
            marking=admitted.initial_marking.marking.identifier,
            marking_revision=0,
            ordinal=0,
        )
        authorization: AuthorizationReference = AuthorizationReference(
            value="authorization-1"
        )
        commitment: RequestCommitment = RequestCommitment.from_request(
            implementation="binding-1",
            occurrence=occurrence,
            ordinal=0,
            authorization=authorization,
            inputs=(),
        )
        attempt: WorkflowAttemptIdentity = commitment.attempt(
            occurrence=occurrence,
            implementation="binding-1",
            ordinal=0,
            authorization=authorization,
        )
        events: list[HistoryEvent] = []
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.RUN_ADMITTED,
            body=admitted,
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            body=OccurrenceSelected(
                occurrence_identity=occurrence,
                implementation_binding_content_identity="binding-1",
                transition_name=state.transition_name,
                binding_key=binding,
                predecessor_marking_identifier=admitted.initial_marking.marking.identifier,
                predecessor_marking_revision=0,
                occurrence_ordinal=0,
            ),
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_INTENT_LINKED,
            body=IntentLinked(
                occurrence_identity=occurrence,
                attempt_identity=attempt,
                implementation_binding_content_identity="binding-1",
                attempt_ordinal=0,
                authorization_reference=authorization,
                request_commitment=commitment,
                intent_content_identity="intent-1",
                owner_intent_reference=OwnerReference(value="owner-intent-1"),
            ),
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_OUTCOME_LINKED,
            body=OutcomeLinked(
                occurrence_identity=occurrence,
                attempt_identity=attempt,
                intent_content_identity="intent-1",
                outcome_content_identity="outcome-1",
                owner_outcome_reference=OwnerReference(value="owner-outcome-1"),
                outcome_kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
            ),
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_SUCCESS_COMMITTED,
            body=SuccessCommitted(
                occurrence_identity=occurrence,
                attempt_identity=attempt,
                outcome_content_identity="outcome-1",
                success_admission_identity=(
                    SuccessCommitted.derive_admission_identity(
                        implementation_binding_content_identity="binding-1",
                        occurrence_identity=occurrence,
                        attempt_identity=attempt,
                        outcome_content_identity="outcome-1",
                    )
                ),
                firing_result_identity=CpnFiringResultContentIdentity("4" * 64),
                predecessor_marking_identifier=admitted.initial_marking.marking.identifier,
                predecessor_marking_revision=0,
                successor_marking=self._marking(value="marking-1"),
                successor_marking_revision=1,
            ),
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.RUN_SETTLED,
            body=RunSettled(
                settlement_kind=SettlementKind.COMPLETED,
                marking_identifier=CpnMarkingIdentifier("marking-1"),
                marking_revision=1,
                transition_count=1,
                maximum_transition_count=1,
                failure_reference=None,
            ),
        )
        return RunHistory(
            history_key=history_key,
            repository_reference=admitted.repository_reference,
            events=tuple(events),
        )

    def test__serialization__core_round_trip_and_owner_separation(self) -> None:
        """Round-trip the complete history without owner payload material.

        ``RunHistory.to_json`` and ``RunHistory.from_json`` exercise the
        public Mothership serialization boundary. Exact equality and head-key
        preservation are required, while
        distinctive owner reference text remains available and forbidden
        payload, credential,
        and path indicators remain absent. This does not prove repository
        durability or owner-journal completeness.
        """
        history: RunHistory = self._successful_history()

        encoded: bytes = history.to_json()
        decoded: RunHistory = RunHistory.from_json(encoded)

        assert decoded == history
        assert decoded.head_key == history.events[-1].key
        assert b"owner-intent-1" in encoded
        assert b"payload_base64" not in encoded
        assert b"credential" not in encoded
        assert b"/tmp/" not in encoded

    def test__history_event_serialization__uses_core_boundary(self) -> None:
        """Round-trip one event through inherited Mothership JSON methods.

        The admission event exercises the event envelope and renamed durable
        admission fields without a Workflow-specific codec. Exact equality and
        literal wire names are the independent expectations. This test does not
        establish transport byte limits or repository durability.
        """
        event: HistoryEvent = self._successful_history().events[0]

        encoded: bytes = event.to_json()
        decoded: HistoryEvent = HistoryEvent.from_json(encoded)

        assert decoded == event
        assert b'"run_identity"' in encoded
        assert b'"repository_reference"' in encoded
        assert b'"maximum_transition_count"' in encoded

    def test__success_admission__rejects_identity_preimage_substitution(
        self,
    ) -> None:
        """Reject success admission detached from its exact retained chain.

        A valid prefix through the linked successful outcome is retained. The
        replacement success changes only its admission identity to a literal
        forged value, and reconstruction must reject that independent preimage
        mismatch before accepting a successor marking.
        """
        history: RunHistory = self._successful_history()
        success: SuccessCommitted = cast(
            SuccessCommitted, history.events[4].body
        )
        events: list[HistoryEvent] = list(history.events[:4])
        self._event(
            history_key=history.history_key,
            events=events,
            kind=EventKind.EFFECTFUL_SUCCESS_COMMITTED,
            body=replace(
                success,
                success_admission_identity="forged-success-admission",
            ),
        )

        with pytest.raises(
            ValueError,
            match="success admission identity differs from its preimage",
        ):
            RunHistory(
                history_key=history.history_key,
                repository_reference=history.repository_reference,
                events=tuple(events),
            )

    def test__transition_limit__rejects_new_occurrence_after_exact_limit(
        self,
    ) -> None:
        """Admit only settlement after the committed count reaches its limit.

        A valid successful history reaches transition count one under limit one.
        The terminal settlement is removed and replaced by a second otherwise
        valid occurrence selection. Construction must reject that event before
        any scheduler or owner boundary can observe it.
        """
        history: RunHistory = self._successful_history()
        admitted: RunAdmitted = history.admission
        selected: OccurrenceSelected = cast(
            OccurrenceSelected, history.events[1].body
        )
        success: SuccessCommitted = cast(
            SuccessCommitted, history.events[4].body
        )
        occurrence: WorkflowOccurrenceIdentity = (
            selected.binding_key.occurrence(
                run=admitted.run_identity,
                plan=admitted.execution_plan_identity,
                cpn=admitted.canonical_cpn_definition_identity,
                transition=selected.transition_name,
                marking=success.successor_marking.marking.identifier,
                marking_revision=success.successor_marking_revision,
                ordinal=1,
            )
        )
        # Replace only the valid settlement so the retained success remains
        # exact and the added occurrence isolates the post-limit prohibition.
        events: list[HistoryEvent] = list(history.events[:-1])
        self._event(
            history_key=history.history_key,
            events=events,
            kind=EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            body=OccurrenceSelected(
                occurrence_identity=occurrence,
                implementation_binding_content_identity=selected.implementation_binding_content_identity,
                transition_name=selected.transition_name,
                binding_key=selected.binding_key,
                predecessor_marking_identifier=success.successor_marking.marking.identifier,
                predecessor_marking_revision=success.successor_marking_revision,
                occurrence_ordinal=1,
            ),
        )

        with pytest.raises(ValueError, match="only settlement"):
            RunHistory(
                history_key=history.history_key,
                repository_reference=history.repository_reference,
                events=tuple(events),
            )

    def test__decoding__forged_event_key_rejected(self) -> None:
        """Reject a serialized event key that disagrees with event semantics.

        The test mutates only the final represented key after canonical
        encoding. The independent corruption oracle is the literal all-``f``
        digest.
        Acceptance requires fail-closed reconstruction before a trusted history
        exists. This does not exercise repository corruption classification.
        """
        history: RunHistory = self._successful_history()
        represented: dict[str, SerializableValue] = dict(
            TypedJsonMappingDeserializer().deserialize(wire=history.to_json())
        )
        events: list[SerializableValue] = list(
            cast(tuple[SerializableValue, ...], represented["events"])
        )
        final: dict[str, SerializableValue] = dict(
            cast(Mapping[str, SerializableValue], events[-1])
        )
        final["key"] = {"value": "f" * 64}
        events[-1] = final
        represented["events"] = tuple(events)

        with pytest.raises(ValueError, match="event key differs"):
            RunHistory.from_dict(represented)

    def test__attempt_order__noncontiguous_ordinal_rejected(self) -> None:
        """Reject an initial intent linked with attempt ordinal one.

        Admission and occurrence records are valid, but the first linked attempt
        deliberately uses ordinal one in both commitment and attempt identity.
        Acceptance requires the reconstructed history to reject the gap. This
        does not authorize or simulate any replacement dispatch.
        """
        admitted: RunAdmitted
        state: BindingState
        admitted, state = self._admission()
        history_key: HistoryKey = HistoryKey.from_run(run=admitted.run_identity)
        binding: BindingKey = BindingKey.from_state(state=state)
        occurrence: WorkflowOccurrenceIdentity = binding.occurrence(
            run=admitted.run_identity,
            plan=admitted.execution_plan_identity,
            cpn=admitted.canonical_cpn_definition_identity,
            transition=state.transition_name,
            marking=admitted.initial_marking.marking.identifier,
            marking_revision=0,
            ordinal=0,
        )
        authorization: AuthorizationReference = AuthorizationReference(
            value="authorization-2"
        )
        commitment: RequestCommitment = RequestCommitment.from_request(
            implementation="binding-1",
            occurrence=occurrence,
            ordinal=1,
            authorization=authorization,
            inputs=(),
        )
        attempt: WorkflowAttemptIdentity = commitment.attempt(
            occurrence=occurrence,
            implementation="binding-1",
            ordinal=1,
            authorization=authorization,
        )
        events: list[HistoryEvent] = []
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.RUN_ADMITTED,
            body=admitted,
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            body=OccurrenceSelected(
                occurrence_identity=occurrence,
                implementation_binding_content_identity="binding-1",
                transition_name=state.transition_name,
                binding_key=binding,
                predecessor_marking_identifier=admitted.initial_marking.marking.identifier,
                predecessor_marking_revision=0,
                occurrence_ordinal=0,
            ),
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_INTENT_LINKED,
            body=IntentLinked(
                occurrence_identity=occurrence,
                attempt_identity=attempt,
                implementation_binding_content_identity="binding-1",
                attempt_ordinal=1,
                authorization_reference=authorization,
                request_commitment=commitment,
                intent_content_identity="intent-2",
                owner_intent_reference=OwnerReference(value="owner-intent-2"),
            ),
        )

        with pytest.raises(
            ValueError, match="attempt ordinal is not contiguous"
        ):
            RunHistory(
                history_key=history_key,
                repository_reference=admitted.repository_reference,
                events=tuple(events),
            )

    def test__attempt_order__authorized_attempts_reuse_occurrence(self) -> None:
        """Retain one occurrence while linking two contiguous attempts.

        Two explicitly represented non-success outcomes use ordinals zero and
        one under the same occurrence. Acceptance requires one selected
        occurrence event and both intent links to preserve its identity. The
        test records authorization references but does not evaluate owner policy
        or authorize automatic redispatch.
        """
        admitted: RunAdmitted
        state: BindingState
        admitted, state = self._admission()
        history_key: HistoryKey = HistoryKey.from_run(run=admitted.run_identity)
        binding: BindingKey = BindingKey.from_state(state=state)
        occurrence: WorkflowOccurrenceIdentity = binding.occurrence(
            run=admitted.run_identity,
            plan=admitted.execution_plan_identity,
            cpn=admitted.canonical_cpn_definition_identity,
            transition=state.transition_name,
            marking=admitted.initial_marking.marking.identifier,
            marking_revision=0,
            ordinal=0,
        )
        events: list[HistoryEvent] = []
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.RUN_ADMITTED,
            body=admitted,
        )
        self._event(
            history_key=history_key,
            events=events,
            kind=EventKind.EFFECTFUL_OCCURRENCE_SELECTED,
            body=OccurrenceSelected(
                occurrence_identity=occurrence,
                implementation_binding_content_identity="binding-1",
                transition_name=state.transition_name,
                binding_key=binding,
                predecessor_marking_identifier=admitted.initial_marking.marking.identifier,
                predecessor_marking_revision=0,
                occurrence_ordinal=0,
            ),
        )
        kinds: tuple[EffectfulTaskMethodOutcomeKind, ...] = (
            EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
            EffectfulTaskMethodOutcomeKind.REJECTED_BEFORE_EFFECT,
        )
        ordinal: int
        kind: EffectfulTaskMethodOutcomeKind
        for ordinal, kind in enumerate(kinds):
            authorization: AuthorizationReference = AuthorizationReference(
                value=f"authorization-{ordinal}"
            )
            commitment: RequestCommitment = RequestCommitment.from_request(
                implementation="binding-1",
                occurrence=occurrence,
                ordinal=ordinal,
                authorization=authorization,
                inputs=(),
            )
            attempt: WorkflowAttemptIdentity = commitment.attempt(
                occurrence=occurrence,
                implementation="binding-1",
                ordinal=ordinal,
                authorization=authorization,
            )
            self._event(
                history_key=history_key,
                events=events,
                kind=EventKind.EFFECTFUL_INTENT_LINKED,
                body=IntentLinked(
                    occurrence_identity=occurrence,
                    attempt_identity=attempt,
                    implementation_binding_content_identity="binding-1",
                    attempt_ordinal=ordinal,
                    authorization_reference=authorization,
                    request_commitment=commitment,
                    intent_content_identity=f"intent-{ordinal}",
                    owner_intent_reference=OwnerReference(
                        value=f"owner-intent-{ordinal}"
                    ),
                ),
            )
            self._event(
                history_key=history_key,
                events=events,
                kind=EventKind.EFFECTFUL_OUTCOME_LINKED,
                body=OutcomeLinked(
                    occurrence_identity=occurrence,
                    attempt_identity=attempt,
                    intent_content_identity=f"intent-{ordinal}",
                    outcome_content_identity=f"outcome-{ordinal}",
                    owner_outcome_reference=OwnerReference(
                        value=f"owner-outcome-{ordinal}"
                    ),
                    outcome_kind=kind,
                ),
            )

        history: RunHistory = RunHistory(
            history_key=history_key,
            repository_reference=admitted.repository_reference,
            events=tuple(events),
        )

        selected: list[HistoryEvent] = [
            event
            for event in history.events
            if event.kind is EventKind.EFFECTFUL_OCCURRENCE_SELECTED
        ]
        assert len(selected) == 1
        assert all(
            isinstance(event.body, IntentLinked)
            and event.body.occurrence_identity == occurrence
            for event in history.events
            if event.kind is EventKind.EFFECTFUL_INTENT_LINKED
        )

    def test__failure_families__scheduling_is_not_owner_outcome(self) -> None:
        """Keep routing and deterministic scheduling failure evidence generic.

        Literal routing and settlement records are constructed without any SDK
        owner outcome. Acceptance requires the routing revision and generic
        failure reference to remain available under their own record types.
        This does not classify a live scheduler or repository failure.
        """
        admitted: RunAdmitted
        unused_state: BindingState
        admitted, unused_state = self._admission()
        del unused_state
        routing: RoutingCommitted = RoutingCommitted(
            selection_result_identity=CpnSelectionResultContentIdentity(
                "5" * 64
            ),
            firing_result_identity=CpnFiringResultContentIdentity("6" * 64),
            transition_name=CpnTransitionName("route"),
            binding_key=BindingKey.from_state(
                state=BindingState.from_binding(
                    binding=CpnBinding(
                        transition_name=CpnTransitionName("route"),
                        variables=(),
                    )
                )
            ),
            predecessor_marking_identifier=admitted.initial_marking.marking.identifier,
            predecessor_marking_revision=0,
            successor_marking=self._marking(value="marking-routed"),
            successor_marking_revision=1,
        )
        settled: RunSettled = RunSettled(
            settlement_kind=SettlementKind.DEADLOCKED,
            marking_identifier=CpnMarkingIdentifier("marking-routed"),
            marking_revision=1,
            transition_count=1,
            maximum_transition_count=1,
            failure_reference=FailureReference(value="scheduler-failure-1"),
        )

        assert routing.successor_marking_revision == 1
        assert settled.settlement_kind is SettlementKind.DEADLOCKED
        assert settled.failure_reference == FailureReference(
            value="scheduler-failure-1"
        )
