"""Software verification of RunRepository compare-and-append.

A scripted adapter verifies proposal and acknowledgement correlation only;
these tests do not establish atomicity, durable writes or crash recovery.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

import pytest
from projectkoios.petrinet.cpn.binding import state
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    repository,
)
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable.repository import (
        conftest,
    )


class TestRunRepository:
    """Require exact proposals and acknowledgements without implicit retries."""

    @pytest.mark.parametrize(
        argnames=("position", "outcome"),
        argvalues=[
            pytest.param(0, repository.AppendOutcome.APPENDED, id="admission"),
            pytest.param(1, repository.AppendOutcome.APPENDED, id="successor"),
            pytest.param(
                1, repository.AppendOutcome.IDEMPOTENT, id="already-stored"
            ),
        ],
    )
    def test__append__matching_acknowledgement__forwards_exact_predecessor(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
        position: int,
        outcome: repository.AppendOutcome,
    ) -> None:
        """Allow an equivalent reconstructed record, not only the same instance.

        Parameters
        ----------
        probe
            Adapter recording a single compare-and-append proposal.
        run_prefix, position
            Original vectors and selected event. Derive the expected head from
            the prior record independently of the proposed successor's fields.
        outcome
            Newly appended or previously stored exact event.
        """
        event: events.RunEvent = run_prefix[position]
        expected: digests.EventDigest | None = (
            run_prefix[position - 1].digest if position else None
        )
        probe.append_result = repository.RunAppendResult(
            outcome=outcome,
            event=events.RunEvent.from_mapping(values=event.to_dict()),
        )
        result: repository.RunAppendResult = probe.append(
            event=event, expected_predecessor_digest=expected
        )
        assert result.event == event
        assert result.outcome is outcome
        assert result is not probe.append_result
        assert result.event is not probe.append_result.event
        assert probe.proposals == [(event, expected)]

    def test__append__unencodable_proposal__stops_before_storage(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Do not delegate an event whose commitment cannot be reconstructed.

        Parameters
        ----------
        probe, run_prefix
            Record storage calls after corrupting only the proposal digest,
            not its expected predecessor.
        """
        event: events.RunEvent = dataclasses.replace(run_prefix[1])
        object.__setattr__(event, "digest", digests.EventDigest(value="f" * 64))
        result: repository.RunAppendResult = probe.append(
            event=event, expected_predecessor_digest=run_prefix[0].digest
        )
        assert result.outcome is repository.AppendOutcome.ERROR
        assert result.event is None and probe.proposals == []

    def test__append__late_adapter_mutation__preserves_caller_and_receipt(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Keep the journal's event and previous head out of adapter custody.

        Parameters
        ----------
        probe, run_prefix
            Retain the adapter arguments after a valid acknowledgement,
            then damage both the binding and the compare coordinate.
        """
        event: events.RunEvent = run_prefix[1]
        predecessor: digests.EventDigest = run_prefix[0].digest
        submitted: bytes = event.to_json()
        previous: str = predecessor.value
        probe.append_result = repository.RunAppendResult(
            outcome=repository.AppendOutcome.APPENDED,
            event=events.RunEvent.from_json(wire=submitted),
        )
        result: repository.RunAppendResult = probe.append(
            event=event, expected_predecessor_digest=predecessor
        )
        retained: events.RunEvent = probe.proposals[0][0]
        coordinate: digests.EventDigest | None = probe.proposals[0][1]
        assert coordinate is not None
        assert type(retained.payload) is events.RoutingCommitted
        object.__setattr__(coordinate, "value", "f" * 64)
        object.__delattr__(retained.payload.selected_binding, "variables")
        assert predecessor.value == previous
        assert event.to_json() == submitted
        assert result.event is not None and result.event.to_json() == submitted

    @pytest.mark.parametrize(
        argnames=("position", "transition"),
        argvalues=[
            pytest.param(1, "move", id="selected-routing-binding"),
            pytest.param(3, "fire", id="external-task-binding"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(repository.AppendOutcome.APPENDED, id="new-write"),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT, id="exact-repeat"
            ),
        ],
    )
    def test__append__nonempty_binding__accepts_reconstructed_event(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
        position: int,
        transition: str,
        outcome: repository.AppendOutcome,
    ) -> None:
        """Require exact acknowledgement after rebuilding a typed assignment.

        Parameters
        ----------
        probe
            Scripted adapter returning a fresh record decoded from bytes.
        run_prefix, position, transition
            Synthetic commit and the transition whose binding is populated.
            This checks repository correlation, not CPN execution.
        outcome
            Each confirmed outcome must preserve the entire proposal.
        """
        binding: state.BindingState = state.BindingState.from_mapping(
            values={
                "transition": transition,
                "assignments": (
                    {"variable": "n", "kind": "integer", "value": 1},
                ),
            }
        )
        original: events.RunEvent = run_prefix[position]
        payload: events.RoutingCommitted | events.TaskCommitted
        if position == 1:
            assert type(original.payload) is events.RoutingCommitted
            payload = dataclasses.replace(
                original.payload, selected_binding=binding
            )
        else:
            assert type(original.payload) is events.TaskCommitted
            payload = dataclasses.replace(
                original.payload,
                admitted_outputs=dataclasses.replace(
                    original.payload.admitted_outputs,
                    external_output_binding=binding,
                ),
            )
        proposal: events.RunEvent = dataclasses.replace(
            original, payload=payload
        )
        probe.append_result = repository.RunAppendResult(
            outcome=outcome,
            event=events.RunEvent.from_json(wire=proposal.to_json()),
        )
        result: repository.RunAppendResult = probe.append(
            event=proposal,
            expected_predecessor_digest=run_prefix[position - 1].digest,
        )
        assert result.outcome is outcome
        assert result.event == proposal
        assert result.event is not proposal

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(repository.AppendOutcome.APPENDED, id="new-write"),
            pytest.param(
                repository.AppendOutcome.IDEMPOTENT, id="exact-repeat"
            ),
        ],
    )
    def test__append__substituted_success__rejects_foreign_event(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
        outcome: repository.AppendOutcome,
    ) -> None:
        """Reject a different event with the same ordinal and predecessor.

        Parameters
        ----------
        probe, outcome
            Adapter claiming either form of confirmed persistence.
        run_prefix
            Change only the caller on the second record. Matching its previous
            event digest alone is insufficient to acknowledge this proposal.
        """
        route: events.RunEvent = run_prefix[1]
        other: events.RunEvent = dataclasses.replace(
            route, run_id=identities.WorkflowRunIdentity(value="other")
        )
        probe.append_result = repository.RunAppendResult(
            outcome=outcome, event=other
        )
        with pytest.raises(
            expected_exception=ValueError, match="another event"
        ):
            probe.append(
                event=route, expected_predecessor_digest=run_prefix[0].digest
            )

    def test__append__wrong_head__rejects_before_storage(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Distinguish malformed proposals from adapter-reported conflicts.

        Parameters
        ----------
        probe
            No storage call is allowed for an inconsistent predecessor.
        run_prefix
            The start requires None and only its digest may precede the route.
        """
        start, route = run_prefix[:2]
        event: events.RunEvent
        head: digests.EventDigest | None
        for event, head in (
            (start, route.digest),
            (route, None),
            (route, route.digest),
        ):
            with pytest.raises(
                expected_exception=ValueError, match="expected predecessor"
            ):
                probe.append(event=event, expected_predecessor_digest=head)
        assert not probe.proposals

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(repository.AppendOutcome.CONFLICT, id="stale-head"),
            pytest.param(
                repository.AppendOutcome.INDETERMINATE,
                id="unknown-write-status",
            ),
            pytest.param(repository.AppendOutcome.ERROR, id="storage-error"),
        ],
    )
    def test__append__unconfirmed__does_not_retry_or_read_back(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
        outcome: repository.AppendOutcome,
    ) -> None:
        """Leave recovery decisions to the caller of one repository operation.

        Parameters
        ----------
        probe, outcome
            One closed non-success response and observable adapter calls.
        run_prefix
            Valid request with a known predecessor, not an owner invocation.
        """
        probe.append_result = repository.RunAppendResult(
            outcome=outcome, event=None
        )
        result: repository.RunAppendResult = probe.append(
            event=run_prefix[2],
            expected_predecessor_digest=run_prefix[1].digest,
        )
        assert result.outcome is outcome
        assert result.event is None
        assert probe.proposals == [(run_prefix[2], run_prefix[1].digest)]
        assert probe.loads == []

    def test__append__foreign_types__rejects_header_digest_and_null_response(
        self,
        *,
        probe: conftest.RepositoryProbe,
        run_prefix: tuple[events.RunEvent, ...],
    ) -> None:
        """Do not accept interchangeable SHA-256 strings or untyped responses.

        Parameters
        ----------
        probe
            Unconfigured adapter deliberately returning null if reached.
        run_prefix
            The first event and run header have different digest types.
        """
        start: events.RunEvent = run_prefix[0]
        with pytest.raises(expected_exception=TypeError, match="EventDigest"):
            probe.append(
                event=run_prefix[1],
                expected_predecessor_digest=start.run_header_digest,  # type: ignore[arg-type]
            )
        assert not probe.proposals
        with pytest.raises(
            expected_exception=TypeError, match="RunAppendResult"
        ):
            probe.append(event=start, expected_predecessor_digest=None)
        assert probe.proposals == [(start, None)]
