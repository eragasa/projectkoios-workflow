"""Admission decisions from scripted evidence, not real authority durability."""

from __future__ import annotations

import copy
import dataclasses
import hashlib
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    events,
    firing,
    observations,
    runtime,
)
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads
from projectkoios.workflow.sdk.workflow import identities

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )
    from tests.projectkoios.workflow.execution.pure.durable.executor import (
        conftest,
    )


class TestRunExecutor:
    """Distinguish prior success and credible absence from uncertainty."""

    @pytest.mark.parametrize(
        argnames="found",
        argvalues=[
            pytest.param(False, id="definitive-absence"),
            pytest.param(True, id="prior-admission"),
        ],
    )
    def test__resume__missing_result_digest__preserves_receipt_and_prefix(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        found: bool,
    ) -> None:
        """A malformed repeat cannot settle or replace an earlier success.

        Parameters
        ----------
        execution_cases, found
            Use the real pending request and optional independently authored
            receipt. Strip the digest only from the new owner response.
        """
        pending: examples.ReplayExample = (
            execution_cases.histories.start().request()
        )
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        request: events.EventPayload = pending.head.payload
        assert type(request) is firing.TaskRequested
        key: tuple[str, str] = (
            pending.head.run_id.value,
            request.context.occurrence_identity.value,
        )
        if found:
            commit: events.EventPayload = pending.commit().head.payload
            assert type(commit) is events.TaskCommitted
            case.adapter.receipts[key] = runtime.AdmissionReceipt(
                run_id=pending.head.run_id,
                request=request,
                result=commit.firing_result,
                admitted_outputs=commit.admitted_outputs,
            )
        prior: runtime.AdmissionReceipt | None = case.adapter.receipts.get(key)
        case.adapter.owner.response = "missing-result-digest"
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup",
            "invoke",
        ]
        assert not case.store.proposals and case.store.prefix == pending.prefix
        assert len(case.adapter.receipts) == int(found)
        assert case.adapter.receipts.get(key) is prior

    @pytest.mark.parametrize(
        argnames="found",
        argvalues=[
            pytest.param(False, id="definitive-absence"),
            pytest.param(True, id="retained-admission"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="field",
        argvalues=[
            pytest.param("output_references", id="missing-references"),
            pytest.param("external_output_binding", id="missing-binding"),
            pytest.param("variables", id="missing-assignments"),
        ],
    )
    def test__resume__damaged_admission_response__never_commits(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        field: str,
        found: bool,
    ) -> None:
        """Preserve a pending request and the intact original admission.

        Parameters
        ----------
        execution_cases, field, found
            The lookup is valid. Damage the returned projection only after
            the runtime has inserted or compared the exact first success.
        """
        pending: examples.ReplayExample = (
            execution_cases.histories.start().request()
        )
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        request: events.EventPayload = pending.head.payload
        commit: events.EventPayload = pending.commit().head.payload
        assert type(request) is firing.TaskRequested
        assert type(commit) is events.TaskCommitted
        key: tuple[str, str] = (
            pending.head.run_id.value,
            request.context.occurrence_identity.value,
        )
        prior: runtime.AdmissionReceipt = runtime.AdmissionReceipt(
            run_id=pending.head.run_id,
            request=request,
            result=commit.firing_result,
            admitted_outputs=commit.admitted_outputs,
        )
        if found:
            case.adapter.receipts[key] = prior
        case.adapter.missing_output_field = field
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup",
            "invoke",
            "admit",
        ]
        assert case.store.prefix == pending.prefix and not case.store.proposals
        assert case.adapter.receipts == {key: prior}
        if found:
            assert case.adapter.receipts[key] is prior

    @pytest.mark.parametrize(
        argnames="damage",
        argvalues=[
            pytest.param("null", id="found-without-receipt"),
            pytest.param("missing", id="missing-receipt-slot"),
            pytest.param("absent", id="absence-with-receipt"),
            pytest.param("uncertain", id="uncertainty-with-receipt"),
            pytest.param("string", id="string-instead-of-outcome"),
            pytest.param("digest", id="missing-summary-digest"),
            pytest.param("changed", id="substituted-summary-digest"),
            pytest.param("binding", id="missing-binding-assignments"),
        ],
    )
    def test__resume__damaged_lookup__never_replaces_prior_success(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        damage: str,
    ) -> None:
        """Validate returned evidence, not just its original constructor.

        Parameters
        ----------
        execution_cases, damage
            Stop after admission but before the commit sticks. A fresh adapter
            shares the ledger and damages only a copy of the lookup response.
            A second invocation would raise and risk a contradictory failure.
        """
        first: conftest.ExecutionCase = execution_cases.create()
        first.store.stop_at = 2
        pending: examples.ReplayExample = first.example.request()
        assert first.start() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.STORAGE,
        )
        assert first.store.prefix == pending.prefix
        ((key, prior),) = first.adapter.receipts.items()
        receipt: runtime.AdmissionReceipt = copy.deepcopy(x=prior)
        lookup: runtime.AdmissionLookup = runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.FOUND,
            receipt=receipt,
        )
        if damage == "null":
            object.__setattr__(lookup, "receipt", None)
        elif damage == "missing":
            object.__delattr__(lookup, "receipt")
        elif damage == "absent":
            object.__setattr__(
                lookup, "outcome", runtime.AdmissionLookupOutcome.ABSENT
            )
        elif damage == "uncertain":
            object.__setattr__(
                lookup, "outcome", runtime.AdmissionLookupOutcome.INDETERMINATE
            )
        elif damage == "string":
            object.__setattr__(lookup, "outcome", "indeterminate")
            object.__setattr__(lookup, "receipt", None)
        elif damage == "digest":
            object.__delattr__(receipt.result, "result_digest")
        elif damage == "changed":
            object.__setattr__(
                receipt.result,
                "result_digest",
                dataclasses.replace(
                    receipt.result.result_digest, value="f" * 64
                ),
            )
        else:
            object.__delattr__(
                receipt.admitted_outputs.external_output_binding, "variables"
            )
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = first.store.prefix
        case.adapter.receipts = first.adapter.receipts
        case.adapter.lookup = lookup
        case.adapter.owner.response = "raise"
        assert case.resume() == observations.ErrorObservation(
            run_id=pending.head.run_id,
            reason=observations.RunErrorReason.RECOVERY,
        )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup",
        ]
        assert not case.adapter.owner.requests and not case.store.proposals
        assert case.store.prefix == pending.prefix
        assert case.adapter.receipts == {key: prior}
        assert case.adapter.receipts[key] is prior

    def test__resume__outstanding_admission__waits_for_definitive_lookup(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
    ) -> None:
        """An unacknowledged write is not absence even with an empty ledger.

        Parameters
        ----------
        execution_cases
            Script an uncertain submission and lookup, then a definitive
            rollback. This checks caller decisions, not real cancellation.
        """
        case: conftest.ExecutionCase = execution_cases.create()
        case.adapter.refusal = runtime.AdmissionUnconfirmed()
        assert type(case.start()) is observations.IndeterminateObservation
        pending: examples.ReplayExample = case.example.request()
        assert case.store.prefix == pending.prefix
        assert not case.adapter.receipts
        case.adapter.owner.response = "raise"
        case.adapter.lookup = runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.INDETERMINATE
        )
        case.store.trace.clear()
        assert type(case.resume()) is observations.IndeterminateObservation
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup",
        ]
        assert case.store.prefix == pending.prefix
        case.adapter.lookup = runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.ABSENT
        )
        result: observations.RunObservation = case.resume()
        assert type(result) is observations.SettledObservation
        assert result.settlement.failure_code == "owner_invocation_error"
        original, repeated = case.adapter.owner.requests
        assert original == repeated
        assert case.store.prefix[:-1] == pending.prefix

    @pytest.mark.parametrize(
        argnames="problem",
        argvalues=[
            pytest.param("unknown", id="outstanding-write"),
            pytest.param("exception", id="lost-lookup-response"),
            pytest.param("error", id="authority-error"),
            pytest.param("other-run", id="receipt-for-another-run"),
            pytest.param("other-request", id="receipt-for-another-request"),
            pytest.param("transition", id="receipt-for-another-transition"),
        ],
    )
    def test__resume__inconclusive_lookup__never_reinvokes(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        problem: str,
    ) -> None:
        """Treat lost continuity as uncertainty and invalid evidence as error.

        Parameters
        ----------
        execution_cases, problem
            One pending request with no observed answer. A lookup never
            supplies permission to use a different occurrence or transition.
        """
        pending: examples.ReplayExample = (
            execution_cases.histories.start().request()
        )
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        if problem == "unknown":
            case.adapter.lookup = runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.INDETERMINATE
            )
        elif problem == "exception":
            case.adapter.lookup = TimeoutError()
        elif problem == "error":
            case.adapter.lookup = runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.ERROR
            )
        else:
            other: examples.ReplayExample = (
                execution_cases.histories.start(routing=True).route().request()
            )
            source: examples.ReplayExample = (
                other if problem == "other-request" else pending
            )
            request: events.EventPayload = source.head.payload
            committed: events.EventPayload = source.commit().head.payload
            alternative: events.EventPayload = other.commit().head.payload
            assert type(request) is firing.TaskRequested
            assert type(committed) is events.TaskCommitted
            assert type(alternative) is events.TaskCommitted
            case.adapter.lookup = runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.FOUND,
                receipt=runtime.AdmissionReceipt(
                    run_id=identities.WorkflowRunIdentity(value="other")
                    if problem == "other-run"
                    else pending.head.run_id,
                    request=request,
                    result=committed.firing_result,
                    admitted_outputs=alternative.admitted_outputs
                    if problem == "transition"
                    else committed.admitted_outputs,
                ),
            )
        result: observations.RunObservation = case.resume()
        if problem in ("unknown", "exception"):
            assert type(result) is observations.IndeterminateObservation
        else:
            assert result == observations.ErrorObservation(
                run_id=pending.head.run_id,
                reason=observations.RunErrorReason.RECOVERY,
            )
        assert case.store.trace == [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup",
        ]
        assert case.store.prefix == pending.prefix
        assert not case.adapter.receipts

    @pytest.mark.parametrize(
        argnames=("response", "code"),
        argvalues=[
            pytest.param("reject", "owner_rejected", id="rejection"),
            pytest.param("fail", "owner_failed", id="failure"),
            pytest.param("raise", "owner_invocation_error", id="exception"),
            pytest.param("refuse", "output_admission_error", id="refusal"),
        ],
    )
    @pytest.mark.parametrize(
        argnames="found",
        argvalues=[
            pytest.param(True, id="earlier-success"),
            pytest.param(False, id="definitive-absence"),
        ],
    )
    def test__resume__repeated_failure__cannot_replace_retained_success(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        response: str,
        code: str,
        found: bool,
    ) -> None:
        """Only definitive absence allows a repeat failure to settle.

        Parameters
        ----------
        execution_cases, response, code, found
            Supply the same pending request and owner behavior with and
            without prior admission. A refusal after FOUND is contradictory.
        """
        pending: examples.ReplayExample = execution_cases.histories.start(
            codes=True
        ).request()
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        request: events.EventPayload = pending.head.payload
        assert type(request) is firing.TaskRequested
        if found:
            commit: events.EventPayload = pending.commit().head.payload
            assert type(commit) is events.TaskCommitted
            case.adapter.receipts[
                (
                    pending.head.run_id.value,
                    request.context.occurrence_identity.value,
                )
            ] = runtime.AdmissionReceipt(
                run_id=pending.head.run_id,
                request=request,
                result=commit.firing_result,
                admitted_outputs=commit.admitted_outputs,
            )
        if response == "refuse":
            case.adapter.refusal = runtime.AdmissionRefused()
        else:
            case.adapter.owner.response = response
        result: observations.RunObservation = case.resume()
        assert case.store.trace[3:6] == ["inputs", "lookup", "invoke"]
        assert case.store.trace.count("admit") == int(response == "refuse")
        if found:
            assert result == observations.ErrorObservation(
                run_id=pending.head.run_id,
                reason=observations.RunErrorReason.RECOVERY,
            )
            assert case.store.prefix == pending.prefix
            assert not case.store.proposals
        else:
            assert type(result) is observations.SettledObservation
            assert (
                result.settlement.result_kind
                is records.WorkflowPureResultKind.FAILED
            )
            assert result.settlement.failure_code == code
            assert result.settlement.failure_details is not None
            assert (
                result.settlement.failure_details.request_event_digest
                == pending.head.digest
            )
            assert (
                result
                == dataclasses.replace(
                    pending, prefix=case.store.prefix
                ).observe()
            )

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("none", id="original-admission"),
            pytest.param("result", id="new-bytes-same-role-and-length"),
            pytest.param("payload", id="new-payload-locator"),
            pytest.param("artifact", id="new-artifact-locator"),
            pytest.param("binding", id="new-external-assignment"),
            pytest.param("conflict", id="atomic-comparison-conflict"),
            pytest.param("uncertain", id="unconfirmed-repeated-admission"),
            pytest.param("unexpected", id="unclassified-admission-exception"),
        ],
    )
    def test__resume__found__requires_original_result_and_projection(
        self,
        *,
        execution_cases: conftest.ExecutionCases,
        change: str,
    ) -> None:
        """Check the repeated result before admission, even with a receipt.

        Parameters
        ----------
        execution_cases, change
            A compiled single-output Task. Even metadata-equivalent changed
            locators and an alternate external binding cannot be substituted.
        """
        pending: examples.ReplayExample = execution_cases.histories.start(
            payload_result=True
        ).request()
        case: conftest.ExecutionCase = execution_cases.create(example=pending)
        case.store.prefix = pending.prefix
        output: payloads.WorkflowInlinePayload = (
            execution_cases.histories.fixture.output_payload()
        )
        reference: task_payloads.WorkflowDomainPayloadReference = (
            execution_cases.histories.fixture.output_reference(output=output)
        )
        expected: examples.ReplayExample = pending.commit(
            outputs=(output,), retained=(reference,)
        )
        commit: events.EventPayload = expected.head.payload
        request: events.EventPayload = pending.head.payload
        assert (
            type(commit) is events.TaskCommitted
            and type(request) is firing.TaskRequested
        )
        receipt: runtime.AdmissionReceipt = runtime.AdmissionReceipt(
            run_id=pending.head.run_id,
            request=request,
            result=commit.firing_result,
            admitted_outputs=commit.admitted_outputs,
        )
        key: tuple[str, str] = (
            receipt.run_id.value,
            request.context.occurrence_identity.value,
        )
        case.adapter.receipts[key] = receipt
        case.adapter.outputs = (reference,)
        case.adapter.owner.outputs = (output,)
        if change == "result":
            case.adapter.owner.outputs = (
                dataclasses.replace(
                    output,
                    payload=b"[]",
                    payload_sha256=hashlib.sha256(data=b"[]").hexdigest(),
                ),
            )
        elif change in ("payload", "artifact"):
            changed: task_payloads.WorkflowDomainPayloadReference = (
                dataclasses.replace(reference, payload_identity="alternate")
                if change == "payload"
                else dataclasses.replace(
                    reference, artifact_identity="alternate"
                )
            )
            case.adapter.projection = dataclasses.replace(
                commit.admitted_outputs, output_references=(changed,)
            )
            case.adapter.projection.validate_payload_metadata(
                result=receipt.result
            )
        elif change == "binding":
            route: events.EventPayload = (
                execution_cases.histories.start(routing=True)
                .route()
                .head.payload
            )
            assert type(route) is events.RoutingCommitted
            case.adapter.projection = dataclasses.replace(
                commit.admitted_outputs,
                external_output_binding=dataclasses.replace(
                    commit.admitted_outputs.external_output_binding,
                    variables=route.selected_binding.variables,
                ),
            )
        elif change == "conflict":
            case.adapter.refusal = runtime.AdmissionConflict()
        elif change == "uncertain":
            case.adapter.refusal = runtime.AdmissionUnconfirmed()
        elif change == "unexpected":
            case.adapter.refusal = RuntimeError()
        result: observations.RunObservation = case.resume()
        assert case.adapter.receipts == {key: receipt}
        assert case.store.trace[3:6] == ["inputs", "lookup", "invoke"]
        assert case.store.trace.count("admit") == int(change != "result")
        if change == "none":
            assert type(result) is observations.SettledObservation
            assert (
                case.store.prefix
                == expected.settle(
                    kind=records.WorkflowPureResultKind.COMPLETED
                ).prefix
            )
        else:
            assert case.store.prefix == pending.prefix
            assert not case.store.proposals
            if change in ("uncertain", "unexpected"):
                assert type(result) is observations.IndeterminateObservation
            else:
                assert result == observations.ErrorObservation(
                    run_id=pending.head.run_id,
                    reason=observations.RunErrorReason.RECOVERY,
                )
