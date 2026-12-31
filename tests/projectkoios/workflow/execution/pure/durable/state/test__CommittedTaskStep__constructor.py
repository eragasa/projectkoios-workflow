"""Software verification of compact Task pairing, not replay or invocation."""

from __future__ import annotations

import dataclasses

import pytest
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    firing,
    state,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import identities as sdk_ids
from projectkoios.workflow.sdk.workflow import identities


class TestCommittedTaskStep:
    """Check adjacent envelope links independently of the SDK result link."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("kind", id="another-request-not-a-commit"),
            pytest.param("run", id="other-run-same-request"),
            pytest.param("header", id="changed-admission"),
            pytest.param("request", id="wrong-predecessor"),
            pytest.param("position", id="skipped-revision"),
        ],
    )
    def test__constructor__incompatible_pair__rejects_valid_envelopes(
        self, *, task_pair: tuple[events.RunEvent, events.RunEvent], change: str
    ) -> None:
        """Require the exact pair even when each event can stand alone.

        Parameters
        ----------
        task_pair
            Fixed request and commit at revisions one and two.
        change
            One mismatch constructed before the assertion, so a constructor
            failure in a nested record cannot satisfy the expected rejection.
        """
        request: events.RunEvent
        commit: events.RunEvent
        request, commit = task_pair
        match change:
            case "kind":
                commit = request
            case "run":
                commit = dataclasses.replace(
                    commit,
                    run_id=identities.WorkflowRunIdentity(value="elsewhere"),
                )
            case "header":
                commit = dataclasses.replace(
                    commit,
                    run_header_digest=digests.RunHeaderDigest(value="e" * 64),
                )
            case "request":
                request = dataclasses.replace(
                    request,
                    predecessor_event_digest=digests.EventDigest(
                        value="7" * 64
                    ),
                )
            case "position":
                commit = dataclasses.replace(
                    commit, marking_revision=3, event_ordinal=4
                )
        with pytest.raises(expected_exception=ValueError, match="Task"):
            state.CommittedTaskStep(request_event=request, commit_event=commit)

    def test__constructor__relinked_result__requires_sdk_correlation(
        self, *, task_pair: tuple[events.RunEvent, events.RunEvent]
    ) -> None:
        """A matching event digest cannot replace SDK request correlation.

        Parameters
        ----------
        task_pair
            Original compact vectors. Change the SDK request commitment and
            repair both event links but retain the original successful result.
        """
        request, commit = task_pair
        assert type(request.payload) is firing.TaskRequested
        assert type(commit.payload) is events.TaskCommitted
        other: sdk.WorkflowFiringRequest = sdk.WorkflowFiringRequest(
            context=request.payload.context,
            binding_identity=sdk_ids.WorkflowTransitionBindingIdentity(
                value="a" * 64
            ),
            firer_identity=request.payload.firer_id,
            inputs=(),
        )
        changed: events.RunEvent = dataclasses.replace(
            request,
            payload=firing.TaskRequested.from_request(
                task_step_ordinal=0,
                implementation_binding_id=request.payload.implementation_binding_id,
                request=other,
            ),
        )
        assert changed.payload != request.payload
        relinked: events.RunEvent = dataclasses.replace(
            commit,
            predecessor_event_digest=changed.digest,
            payload=dataclasses.replace(
                commit.payload, request_event_digest=changed.digest
            ),
        )
        with pytest.raises(
            expected_exception=ValueError, match="request correlation"
        ):
            state.CommittedTaskStep(
                request_event=changed, commit_event=relinked
            )
