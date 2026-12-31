"""Software verification of RunLoadResult mapping admission.

Synthetic event chains prove structural checks, not a successful read, replay,
owner invocation or scientific result.
"""

from __future__ import annotations

import dataclasses

import pytest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    failures,
    firing,
    header,
    repository,
)
from projectkoios.workflow.sdk import firing as sdk_firing
from projectkoios.workflow.sdk import identities
from projectkoios.workflow.sdk.workflow import identities as workflow_ids


class TestRunLoadResult:
    """Require a complete, linked prefix exclusively for loaded reads."""

    @pytest.mark.parametrize(
        argnames="length",
        argvalues=[
            pytest.param(1, id="admitted"),
            pytest.param(2, id="routed"),
            pytest.param(3, id="pending"),
            pytest.param(4, id="committed-at-limit"),
            pytest.param(5, id="completed-at-limit"),
        ],
    )
    def test__from_mapping__loaded__preserves_every_prefix(
        self, *, run_prefix: tuple[events.RunEvent, ...], length: int
    ) -> None:
        """Accept each possible head of the independent five-event chain.

        Parameters
        ----------
        run_prefix
            Ordered golden records including a pending task and settlement.
        length
            Exact count through the chosen head. Supply nested mappings rather
            than prevalidated objects and require the original nominal records.
        """
        expected: tuple[events.RunEvent, ...] = run_prefix[:length]
        result: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": tuple(event.to_dict() for event in expected),
                }
            )
        )
        assert result.outcome is repository.LoadOutcome.LOADED
        assert result.events == expected
        assert result.to_dict() == {"outcome": "loaded", "events": expected}

    @pytest.mark.parametrize(
        argnames="label",
        argvalues=[
            pytest.param("absent", id="no-stream"),
            pytest.param("incompatible", id="unsupported-profile"),
            pytest.param("corrupt", id="invalid-stream"),
            pytest.param("indeterminate", id="unresolved-read"),
            pytest.param("error", id="storage-error"),
        ],
    )
    def test__from_mapping__untrusted__requires_empty_tuple(
        self, *, label: str, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Pin empty-result bytes and prohibit partial history on a failed read.

        Parameters
        ----------
        label
            Each non-loaded wire label, including absence and uncertainty.
        run_prefix
            A valid admission alone must still be rejected for these labels.
        """
        result: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={"outcome": label, "events": ()}
            )
        )
        assert result.events == ()
        assert result.to_json() == (
            b'{\n  "events": {\n    "__projectkoios_type__": "tuple",\n'
            b'    "items": []\n  },\n  "outcome": "'
            + label.encode(encoding="ascii")
            + b'"\n}\n'
        )
        with pytest.raises(expected_exception=ValueError, match="untrusted"):
            repository.RunLoadResult.from_mapping(
                values={"outcome": label, "events": run_prefix[:1]}
            )
        with pytest.raises(expected_exception=ValueError, match="LOADED"):
            repository.RunLoadResult(
                outcome=result.outcome, events=run_prefix[:1]
            )

    @pytest.mark.parametrize(
        argnames=("values", "error"),
        argvalues=[
            pytest.param(
                {"outcome": "loaded", "events": ()},
                ValueError,
                id="empty-success",
            ),
            pytest.param(
                {"outcome": "conflict", "events": ()},
                ValueError,
                id="append-only",
            ),
            pytest.param(
                {"outcome": "absent"}, ValueError, id="missing-inventory"
            ),
            pytest.param(
                {"outcome": "error", "events": (), "message": "x"},
                ValueError,
                id="extra-field",
            ),
            pytest.param(
                {"outcome": True, "events": ()}, TypeError, id="boolean"
            ),
            pytest.param(
                {"outcome": "loaded", "events": []}, TypeError, id="list"
            ),
        ],
    )
    def test__from_mapping__invalid_shape__rejects_record(
        self,
        *,
        values: dict[str, typed_values.SerializableValue],
        error: type[Exception],
    ) -> None:
        """Require the exact two-field typed load contract.

        Parameters
        ----------
        values, error
            One invalid shape or status and its required failure class.
        """
        with pytest.raises(expected_exception=error):
            repository.RunLoadResult.from_mapping(values=values)

    def test__from_mapping__oversized_prefix__rejects_before_tail(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Check both hard and header-specific counts before bad children.

        Parameters
        ----------
        run_prefix
            Start declares two transitions, hence at most six events. The
            absolute cap is 200,002. Invalid nulls distinguish early rejection
            from attempted reconstruction at either limit.
        """
        with pytest.raises(expected_exception=ValueError, match="count bound"):
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (None,) * 200_003}
            )
        with pytest.raises(
            expected_exception=ValueError, match="admitted event bound"
        ):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (run_prefix[0],) + (None,) * 6,
                }
            )
        with pytest.raises(expected_exception=TypeError, match="RunEvent"):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (run_prefix[0],) + (None,) * 5,
                }
            )

    def test__from_mapping__foreign_or_missing_link__rejects_valid_envelopes(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Reject individually valid events that do not form one run.

        Parameters
        ----------
        run_prefix
            Original immutable vectors. Replacing fields recomputes each
            event's own digest, leaving only the link under test invalid.
        """
        start, route, request, _, _ = run_prefix
        with pytest.raises(expected_exception=ValueError, match="run_started"):
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (route,)}
            )
        invalid: events.RunEvent
        for invalid in (
            dataclasses.replace(
                route, run_id=workflow_ids.WorkflowRunIdentity(value="other")
            ),
            dataclasses.replace(
                route, run_header_digest=digests.RunHeaderDigest(value="1" * 64)
            ),
            dataclasses.replace(
                route,
                predecessor_event_digest=digests.EventDigest(value="2" * 64),
            ),
            dataclasses.replace(request, predecessor_event_digest=start.digest),
        ):
            with pytest.raises(
                expected_exception=ValueError, match="broken run"
            ):
                repository.RunLoadResult.from_mapping(
                    values={"outcome": "loaded", "events": (start, invalid)}
                )

    def test__from_mapping__budget__rejects_request_after_last_firing(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Enforce the run-specific limit even below its event count cap.

        Parameters
        ----------
        run_prefix
            Rebind the first three records to a one-transition header. The
            first route consumes the budget; the pending task cannot start.
        """
        start: events.RunEvent
        route: events.RunEvent
        request: events.RunEvent
        start, route, request, _, _ = run_prefix
        assert type(start.payload) is header.RunHeader
        admission: header.RunHeader = dataclasses.replace(
            start.payload, maximum_transition_count=1
        )
        start = dataclasses.replace(
            start, payload=admission, run_header_digest=admission.digest
        )
        route = dataclasses.replace(
            route,
            run_header_digest=admission.digest,
            predecessor_event_digest=start.digest,
        )
        request = dataclasses.replace(
            request,
            run_header_digest=admission.digest,
            predecessor_event_digest=route.digest,
        )
        with pytest.raises(
            expected_exception=ValueError, match="admitted limit"
        ):
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (start, route, request)}
            )

    def test__from_mapping__limit__requires_exhausted_budget(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Recognize limit exhaustion only at the admitted firing count.

        Parameters
        ----------
        run_prefix
            The two-transition run can report exhaustion after both commits,
            not after just the first. No scheduling or replay is inferred.
        """
        start, route, request, commit, settled = run_prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(settled.payload) is events.RunSettled
        limit: events.RunSettled = dataclasses.replace(
            settled.payload,
            result_kind=records.WorkflowPureResultKind.STEP_LIMIT_REACHED,
            failure_code="transition_limit_reached",
            failure_details=failures.ExecutionFailureDetails(
                phase=failures.FailurePhase.LIMIT,
                code="transition_limit_reached",
            ),
        )
        at_limit: events.RunEvent = dataclasses.replace(settled, payload=limit)
        result: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, request, commit, at_limit),
                }
            )
        )
        assert result.events[-1].payload == limit
        early: events.RunEvent = dataclasses.replace(
            settled,
            event_ordinal=2,
            marking_revision=1,
            committed_task_count=0,
            predecessor_event_digest=route.digest,
            payload=dataclasses.replace(
                limit,
                final_marking_identifier=route.payload.successor_marking_identifier,
            ),
        )
        with pytest.raises(
            expected_exception=ValueError, match="before exhaustion"
        ):
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (start, route, early)}
            )

    def test__from_mapping__exhaustion__distinguishes_selection_failures(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Respect the executor's budget check within the selection phase.

        Parameters
        ----------
        run_prefix
            The terminal revision equals the two-transition budget. An actual
            scheduling failure can still settle the run, but the executor's
            unsupported-decision fallback occurs only after the limit check.
        """
        start, route, request, commit, settled = run_prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(settled.payload) is events.RunSettled
        scheduling: failures.ExecutionFailureDetails
        scheduling = failures.ExecutionFailureDetails(
            phase=failures.FailurePhase.SELECTION,
            code="selection:selected_binding_missing",
            selection_digest=route.payload.selection_digest,
        )
        failed: events.RunSettled = dataclasses.replace(
            settled.payload,
            result_kind=records.WorkflowPureResultKind.FAILED,
            failure_code=scheduling.code,
            failure_details=scheduling,
        )
        terminal: events.RunEvent = dataclasses.replace(settled, payload=failed)
        result: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (*run_prefix[:-1], terminal),
                }
            )
        )
        assert result.events[-1].payload == failed

        fallback: failures.ExecutionFailureDetails = dataclasses.replace(
            scheduling, code="unsupported_scheduling_decision"
        )
        after_check: events.RunSettled = dataclasses.replace(
            failed, failure_code=fallback.code, failure_details=fallback
        )
        # The fallback is still legal before the budget is spent.
        earlier: events.RunEvent = dataclasses.replace(
            terminal,
            event_ordinal=2,
            marking_revision=1,
            committed_task_count=0,
            predecessor_event_digest=route.digest,
            payload=dataclasses.replace(
                after_check,
                final_marking_identifier=route.payload.successor_marking_identifier,
            ),
        )
        before: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (start, route, earlier)}
            )
        )
        assert before.events[-1] == earlier
        invalid: events.RunEvent = dataclasses.replace(
            settled, payload=after_check
        )
        with pytest.raises(
            expected_exception=ValueError, match="admitted limit"
        ):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, request, commit, invalid),
                }
            )

    def test__from_mapping__terminal__requires_final_unchanged_marking(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Reject a false terminal marking and work after settlement.

        Parameters
        ----------
        run_prefix
            The route reaches ``mark``, not the later task's ``end``. Relink
            a settlement directly after that route to test both invariants.
        """
        start, route, _, _, settled = run_prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(settled.payload) is events.RunSettled
        early: events.RunEvent = dataclasses.replace(
            settled,
            event_ordinal=2,
            marking_revision=1,
            committed_task_count=0,
            predecessor_event_digest=route.digest,
        )
        with pytest.raises(
            expected_exception=ValueError, match="retained marking"
        ):
            repository.RunLoadResult.from_mapping(
                values={"outcome": "loaded", "events": (start, route, early)}
            )
        early = dataclasses.replace(
            early,
            payload=dataclasses.replace(
                settled.payload,
                final_marking_identifier=route.payload.successor_marking_identifier,
            ),
        )
        later: events.RunEvent = dataclasses.replace(
            route,
            event_ordinal=3,
            marking_revision=3,
            predecessor_event_digest=early.digest,
        )
        with pytest.raises(expected_exception=ValueError, match="final event"):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, early, later),
                }
            )

    def test__from_mapping__commit__requires_the_original_sdk_request(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Reject a linked success from a different pure operation.

        Parameters
        ----------
        run_prefix
            Replace the pending request with a valid request for a different
            firer and relink both predecessor references. The original SDK
            result still belongs to the original request, not the replacement.
        """
        start, route, pending, commit, _ = run_prefix
        assert type(pending.payload) is firing.TaskRequested
        assert type(commit.payload) is events.TaskCommitted
        request: sdk_firing.WorkflowFiringRequest = (
            sdk_firing.WorkflowFiringRequest(
                context=pending.payload.context,
                binding_identity=pending.payload.binding_digest,
                firer_identity=identities.WorkflowFirerIdentity(value="other"),
                inputs=(),
            )
        )
        replacement: events.RunEvent = dataclasses.replace(
            pending,
            payload=firing.TaskRequested.from_request(
                task_step_ordinal=0,
                implementation_binding_id=pending.payload.implementation_binding_id,
                request=request,
            ),
        )
        relinked: events.RunEvent = dataclasses.replace(
            commit,
            predecessor_event_digest=replacement.digest,
            payload=dataclasses.replace(
                commit.payload, request_event_digest=replacement.digest
            ),
        )
        with pytest.raises(
            expected_exception=ValueError, match="request correlation"
        ):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, replacement, relinked),
                }
            )

    def test__from_mapping__counter_jump__rejects_false_settlement(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Require an adjacent transition, not just valid local ordinals.

        Parameters
        ----------
        run_prefix
            After two routes, exchange one marking revision for a task count
            at settlement. The ordinal remains three, but settlement cannot
            change either counter.
        """
        start, route, _, _, settled = run_prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(settled.payload) is events.RunSettled
        second: events.RunEvent = dataclasses.replace(
            route,
            event_ordinal=2,
            marking_revision=2,
            predecessor_event_digest=route.digest,
        )
        jump: events.RunEvent = dataclasses.replace(
            settled,
            event_ordinal=3,
            marking_revision=1,
            committed_task_count=1,
            predecessor_event_digest=second.digest,
            payload=dataclasses.replace(
                settled.payload,
                final_marking_identifier=route.payload.successor_marking_identifier,
            ),
        )
        with pytest.raises(
            expected_exception=ValueError, match="revision counters"
        ):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, second, jump),
                }
            )

    def test__from_mapping__pending_failure__binds_exact_attempt(
        self, *, run_prefix: tuple[events.RunEvent, ...]
    ) -> None:
        """Admit a failed invocation only for the pending attempt.

        Parameters
        ----------
        run_prefix
            Replace the success path with one failed settlement. A different
            attempt is invalid even with a correctly linked request digest.
        """
        start, route, request, _, settled = run_prefix
        assert type(route.payload) is events.RoutingCommitted
        assert type(request.payload) is firing.TaskRequested
        assert type(settled.payload) is events.RunSettled
        details: failures.ExecutionFailureDetails
        details = failures.ExecutionFailureDetails(
            phase=failures.FailurePhase.INVOCATION,
            code="owner_invocation_error",
            request_event_digest=request.digest,
            implementation_binding_id=request.payload.implementation_binding_id,
            occurrence_id=request.payload.context.occurrence_identity,
            attempt_id=request.payload.context.attempt_identity,
        )
        failure: events.RunSettled = dataclasses.replace(
            settled.payload,
            result_kind=records.WorkflowPureResultKind.FAILED,
            failure_code=details.code,
            failure_details=details,
            final_marking_identifier=route.payload.successor_marking_identifier,
        )
        terminal: events.RunEvent = dataclasses.replace(
            settled,
            payload=failure,
            event_ordinal=3,
            marking_revision=1,
            committed_task_count=0,
            predecessor_event_digest=request.digest,
        )
        result: repository.RunLoadResult = (
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, request, terminal),
                }
            )
        )
        assert result.events[-1].payload == failure
        changed: failures.ExecutionFailureDetails = dataclasses.replace(
            details,
            attempt_id=identities.WorkflowAttemptIdentity(value="other"),
        )
        other: events.RunEvent = dataclasses.replace(
            terminal,
            payload=dataclasses.replace(failure, failure_details=changed),
        )
        with pytest.raises(
            expected_exception=ValueError, match="pending request"
        ):
            repository.RunLoadResult.from_mapping(
                values={
                    "outcome": "loaded",
                    "events": (start, route, request, other),
                }
            )
