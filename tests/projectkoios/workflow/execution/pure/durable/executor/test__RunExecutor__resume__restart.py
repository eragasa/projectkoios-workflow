"""Verify RunExecutor.resume after a caller stops with separate SQLite files.

Synthetic software checks only. They establish neither production authority
continuity nor physical durability, scientific validity or owner adoption.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import pathlib
from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure import executor, records
from projectkoios.workflow.execution.pure.durable import (
    events,
    firing,
    observations,
    replay,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk.task import payloads as task_payloads

from tests.projectkoios.workflow.execution.pure.durable import restart

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )


class TestRunExecutor:
    """Resume retained history through a new RunExecutor deployment."""

    @pytest.mark.parametrize(
        argnames="change",
        argvalues=[
            pytest.param("none", id="identical-repeat"),
            pytest.param("bytes", id="different-same-length-output"),
            pytest.param("reject", id="rejection-after-success"),
            pytest.param("raise", id="exception-after-success"),
            pytest.param("conflict", id="replacement-refused-by-authority"),
            pytest.param("payload", id="substituted-payload-locator"),
            pytest.param("artifact", id="substituted-artifact-locator"),
            pytest.param("binding", id="substituted-external-binding"),
        ],
    )
    def test__resume__lost_task_commit__retains_first_admission(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
        change: str,
    ) -> None:
        """Crash with the Task commit transaction open after durable admission.

        Parameters
        ----------
        replay_examples, tmp_path, change
            One output body in a separate file. The new process may see a
            different response from the owner or from the admission adapter,
            but neither can replace the original row or invent a settlement.
        """
        files, end = restart.RunFiles.payload_run(
            root=tmp_path, histories=replay_examples
        )
        files.interrupt(ordinal=2, before=True)
        pending: tuple[events.RunEvent, ...] = end.prefix[:2]
        assert files.prefix() == pending
        request: events.EventPayload = pending[-1].payload
        commit: events.EventPayload = end.prefix[2].payload
        assert type(request) is firing.TaskRequested
        assert type(commit) is events.TaskCommitted
        original: tuple[restart.ReceiptRow, ...] = files.ledger.rows()
        assert original == (
            (
                "compact-parity",
                request.context.occurrence_identity.value,
                request.to_json(),
                commit.firing_result.to_json(),
                commit.admitted_outputs.to_json(),
                b"{}",
            ),
        )
        run_bytes: bytes = files.path.read_bytes()
        ledger_bytes: bytes = files.ledger.path.read_bytes()
        live: restart.LiveRun = restart.LiveRun(files=files)
        if change == "bytes":
            live.active.owner.outputs = (
                dataclasses.replace(
                    files.outputs[0],
                    payload=b"[]",
                    payload_sha256=hashlib.sha256(data=b"[]").hexdigest(),
                ),
            )
        elif change in ("reject", "raise"):
            live.active.owner.response = change
        elif change == "conflict":
            # Change the proposal itself. The independent writer, not just
            # Workflow's check of the response, must refuse replacement.
            live.active.outputs = (
                dataclasses.replace(
                    files.retained[0], payload_identity="replacement"
                ),
            )
        elif change in ("payload", "artifact"):
            # Here the authority accepts the original row, but the adapter
            # substitutes a different locator on the way back.
            changed: task_payloads.WorkflowDomainPayloadReference = (
                dataclasses.replace(files.retained[0], payload_identity="other")
                if change == "payload"
                else dataclasses.replace(
                    files.retained[0], artifact_identity="other"
                )
            )
            live.active.projection = dataclasses.replace(
                commit.admitted_outputs, output_references=(changed,)
            )
            live.active.projection.validate_payload_metadata(
                result=commit.firing_result
            )
        elif change == "binding":
            route: events.EventPayload = (
                replay_examples.start(routing=True).route().head.payload
            )
            assert type(route) is events.RoutingCommitted
            assert route.selected_binding.variables
            live.active.projection = dataclasses.replace(
                commit.admitted_outputs,
                external_output_binding=dataclasses.replace(
                    commit.admitted_outputs.external_output_binding,
                    variables=route.selected_binding.variables,
                ),
            )
        result: observations.RunObservation = live.resume()
        expected: list[str] = [
            "load",
            "deployment",
            "deployment",
            "inputs",
            "lookup:found",
            "invoke",
        ]
        if change == "conflict":
            expected.append("admit")
        elif change not in ("bytes", "reject", "raise"):
            expected.extend(("admit", "repeat"))
        if change == "none":
            expected.extend(("task_committed", "run_settled"))
            assert type(result) is observations.WorkflowDurablePureSettled
            assert (
                result.settlement.result_kind
                is records.WorkflowPureResultKind.COMPLETED
            )
            assert result.state.marking == end.marking
            assert files.prefix() == end.prefix
        else:
            assert result == observations.WorkflowDurablePureError(
                run_id=end.head.run_id,
                reason=observations.RunErrorReason.RECOVERY,
            )
            assert files.prefix() == pending
            assert files.path.read_bytes() == run_bytes
        assert live.trace == expected
        (repeated,) = live.active.owner.requests
        assert repeated.identity == request.request_digest
        assert repeated.context == request.context
        assert repeated.binding_identity == request.binding_digest
        assert repeated.firer_identity == request.firer_id
        assert files.ledger.rows() == original
        assert files.ledger.path.read_bytes() == ledger_bytes

    def test__resume__busy_authority__does_not_infer_permission_from_row(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
    ) -> None:
        """An inconclusive authority response outweighs an ordinary row read.

        Parameters
        ----------
        replay_examples, tmp_path
            Stop the caller after admission. A second connection holds the
            authority's writer reservation, so the ledger cannot certify the
            visible receipt. No owner call or append may follow this lookup.
        """
        files, end = restart.RunFiles.payload_run(
            root=tmp_path, histories=replay_examples
        )
        files.interrupt(ordinal=2, before=True)
        prior: tuple[restart.ReceiptRow, ...] = files.ledger.rows()
        assert len(prior) == 1
        with contextlib.closing(thing=files.ledger.open()) as busy:
            busy.execute("BEGIN IMMEDIATE")
            assert files.ledger.rows() == prior
            live: restart.LiveRun = restart.LiveRun(files=files)
            assert (
                live.resume()
                == observations.WorkflowDurablePureIndeterminate(
                    run_id=end.head.run_id
                )
            )
            assert live.trace == [
                "load",
                "deployment",
                "deployment",
                "inputs",
                "lookup:indeterminate",
            ]
            assert files.prefix() == end.prefix[:2]
            busy.execute("ROLLBACK")
        recovered: restart.LiveRun = restart.LiveRun(files=files)
        assert (
            type(recovered.resume()) is observations.WorkflowDurablePureSettled
        )
        assert recovered.trace.count("lookup:found") == 1
        assert files.prefix() == end.prefix and files.ledger.rows() == prior

    @pytest.mark.parametrize(
        argnames=("response", "commit"),
        argvalues=[
            pytest.param("reject", True, id="delayed-commit-before-rejection"),
            pytest.param("raise", True, id="delayed-commit-before-exception"),
            pytest.param("reject", False, id="definitive-rollback"),
        ],
    )
    def test__resume__invisible_write__waits_for_authority_decision(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
        response: str,
        commit: bool,
    ) -> None:
        """A lost response and an empty read do not prove absence.

        Parameters
        ----------
        replay_examples, tmp_path, response, commit
            Hold the actual submission in the parent's transaction across
            child death. The only writer then either commits or rolls back.
            Rejecting or raising on repeat must not mask an earlier success.
        """
        files, end = restart.RunFiles.payload_run(
            root=tmp_path, histories=replay_examples
        )
        pending: tuple[events.RunEvent, ...] = end.prefix[:2]
        with contextlib.closing(thing=files.ledger.open()) as writer:
            files.interrupt(writer=writer)
            assert writer.in_transaction and files.ledger.rows() == ()
            submitted: tuple[restart.ReceiptRow, ...] = tuple(
                restart.ReceiptRow(*row)
                for row in writer.execute("SELECT * FROM receipts")
            )
            assert len(submitted) == 1 and submitted[0].body == b"{}"
            assert files.prefix() == pending
            before: bytes = files.path.read_bytes()
            uncertain: restart.LiveRun = restart.LiveRun(files=files)
            uncertain.active.owner.response = response
            assert (
                uncertain.resume()
                == observations.WorkflowDurablePureIndeterminate(
                    run_id=end.head.run_id
                )
            )
            assert uncertain.trace == [
                "load",
                "deployment",
                "deployment",
                "inputs",
                "lookup:indeterminate",
            ]
            assert not uncertain.active.owner.requests
            assert files.path.read_bytes() == before
            assert files.prefix() == pending and files.ledger.rows() == ()
            assert writer.in_transaction and writer.total_changes == 1
            writer.execute("COMMIT" if commit else "ROLLBACK")
        retry: restart.LiveRun = restart.LiveRun(files=files)
        retry.active.owner.response = response
        observed: observations.RunObservation = retry.resume()
        if commit:
            assert retry.trace == [
                "load",
                "deployment",
                "deployment",
                "inputs",
                "lookup:found",
                "invoke",
            ]
            assert observed == observations.WorkflowDurablePureError(
                run_id=end.head.run_id,
                reason=observations.RunErrorReason.RECOVERY,
            )
            assert (
                files.prefix() == pending and files.ledger.rows() == submitted
            )
            recovered: restart.LiveRun = restart.LiveRun(files=files)
            assert (
                type(recovered.resume())
                is observations.WorkflowDurablePureSettled
            )
            assert recovered.trace == [
                "load",
                "deployment",
                "deployment",
                "inputs",
                "lookup:found",
                "invoke",
                "admit",
                "repeat",
                "task_committed",
                "run_settled",
            ]
            assert (
                files.prefix() == end.prefix
                and files.ledger.rows() == submitted
            )
        else:
            assert retry.trace == [
                "load",
                "deployment",
                "deployment",
                "inputs",
                "lookup:absent",
                "invoke",
                "run_settled",
            ]
            assert type(observed) is observations.WorkflowDurablePureSettled
            assert (
                observed.settlement.result_kind
                is records.WorkflowPureResultKind.FAILED
            )
            assert observed.settlement.failure_code == "owner_rejected"
            assert observed.state.marking_revision == 0
            assert files.prefix() == (*pending, observed.head)
            assert files.ledger.rows() == ()

    def test__resume__committed_task__invokes_only_the_next_occurrence(
        self,
        *,
        replay_examples: examples.ReplayExamples,
        tmp_path: pathlib.Path,
    ) -> None:
        """Compare the next request and marking with the inline executor.

        Parameters
        ----------
        replay_examples, tmp_path
            Two routes followed by two occurrences at a four-transition limit.
            Exit after the first Task commit, before its caller gets the ack.
        """
        start: examples.ReplayExample = replay_examples.start(
            routing=True, copies=2
        )
        files: restart.RunFiles = restart.RunFiles.prepare(
            root=tmp_path, example=start
        )
        inline: records.WorkflowPureExecutionResult = (
            executor.WorkflowPureExecutor(
                task_runtimes=replay_examples.fixture.runtimes(
                    plan=start.plan.execution_plan
                ),
                maximum_transition_count=4,
            ).execute(
                plan=start.plan,
                run_identity=start.head.run_id,
                initial_marking=start.marking,
            )
        )
        first, second = inline.final_state.task_steps
        assert (first.ordinal, second.ordinal) == (0, 1)
        files.interrupt(ordinal=4)
        prefix: tuple[events.RunEvent, ...] = files.prefix()
        assert prefix == start.route().route().request().commit().prefix
        (original,) = files.ledger.rows()
        assert (
            original.occurrence
            == first.request.context.occurrence_identity.value
        )
        live: restart.LiveRun = restart.LiveRun(files=files)
        observed: observations.RunObservation = live.resume()
        assert live.trace == [
            "load",
            "deployment",
            "inputs",
            "task_requested",
            "invoke",
            "admit",
            "insert",
            "task_committed",
            "run_settled",
        ]
        (view,) = live.active.views
        assert (view.marking_revision, view.next_task_step_ordinal) == (3, 1)
        assert (
            view.marking
            == second.cpn_firing_result.firing_input.predecessor_marking
        )
        (called,) = live.active.owner.requests
        assert (
            type(called) is sdk.WorkflowFiringRequest
            and called == second.request
        )
        assert (
            called.context.occurrence_identity
            != first.request.context.occurrence_identity
        )
        # Historical inline wire commitment from the DPE-3B parity test,
        # not the SDK digest of the request's semantic fields.
        assert hashlib.sha256(data=called.to_json()).hexdigest() == (
            "ca2a38076d89f9c5b30a013434c5393777aeed2a434e72f80623edc5dc66e826"
        )
        assert type(observed) is observations.WorkflowDurablePureSettled
        assert (
            observed.settlement.result_kind
            is records.WorkflowPureResultKind.COMPLETED
        )
        assert observed.state.marking == inline.final_state.marking
        assert observed.state.marking_revision == 4
        prior, new = files.ledger.rows()
        assert (
            prior == original
            and new.occurrence == called.context.occurrence_identity.value
        )
        assert (
            replay.RunReplay(
                repository=restart.ObservedRuns(path=files.path, trace=[])
            ).replay(plan=start.plan, run_id=start.head.run_id)
            == observed
        )
