"""Isolated process cuts and two independent SQLite files for recovery tests.

Only the test authority uses the receipts table. Its single writer must hold
SQLite's write reservation until the decision is final. There are no queued
writes outside that transaction. This is not a deployable authority, a lease,
a power-loss simulator, or evidence for concurrent Workflow execution.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import multiprocessing
import multiprocessing.connection
import multiprocessing.context
import multiprocessing.process
import os
import pathlib
import signal
import sqlite3
from typing import TYPE_CHECKING, NamedTuple
from unittest import mock

from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.workflow.compilation import (
    execution_plan_bindings as compiler,
)
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    digests,
    events,
    executor,
    firing,
    header,
    observations,
    references,
    repository,
    runtime,
    sqlite_repository,
    state,
)
from projectkoios.workflow.persistence import sqlite
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.task import payloads as task_payloads
from projectkoios.workflow.sdk.workflow import identities

from tests.projectkoios.workflow.execution.pure.durable.executor import (
    conftest as ports,
)

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import (
        conftest as examples,
    )


class ReceiptRow(NamedTuple):
    """One synthetic admission, including the body excluded from run events.

    The named tuple preserves the table's column order for SQLite's positional
    parameter binding and compares directly with a row returned by the driver.
    """

    run_id: str
    occurrence: str
    request: bytes
    result: bytes
    projection: bytes
    body: bytes


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ReceiptLedger:
    """Persist one immutable row per run and occurrence in a test-only file."""

    path: pathlib.Path

    def initialize(self) -> None:
        """Create the ledger once, never on recovery."""
        self.path.touch(mode=0o600, exist_ok=False)
        with contextlib.closing(thing=self.open()) as connection:
            connection.execute(
                "CREATE TABLE receipts (run TEXT, occurrence TEXT, "
                "request BLOB, result BLOB, projection BLOB, body BLOB, "
                "PRIMARY KEY (run, occurrence)) STRICT"
            )

    def open(self) -> sqlite3.Connection:
        """Open the existing authority without waiting for another writer.

        Returns
        -------
        sqlite3.Connection
            Caller-owned connection with explicit transaction control. A
            busy writer must be observable rather than silently waited out.
        """
        return sqlite3.connect(
            database=f"{self.path.as_uri()}?mode=rw",
            uri=True,
            timeout=0,
            isolation_level=None,
        )

    def rows(self) -> tuple[ReceiptRow, ...]:
        """Read committed rows from an independent, non-reserving connection.

        Returns
        -------
        tuple of ReceiptRow
            Visible admissions in insertion order. An empty read does not
            exclude outstanding writes.
        """
        with contextlib.closing(thing=self.open()) as connection:
            return tuple(
                ReceiptRow(*row)
                for row in connection.execute(
                    "SELECT * FROM receipts ORDER BY rowid"
                )
            )

    def _find(
        self,
        *,
        connection: sqlite3.Connection,
        run: str,
        occurrence: str,
    ) -> ReceiptRow | None:
        """Read the original projection under the caller's writer reservation.

        Parameters
        ----------
        connection, run, occurrence
            Already reserved transaction and the full synthetic key.

        Returns
        -------
        ReceiptRow or None
            The committed admission or a definitive absence in this fixture.
        """
        assert connection.in_transaction
        raw: tuple[str, str, bytes, bytes, bytes, bytes] | None = (
            connection.execute(
                "SELECT * FROM receipts WHERE run=? AND occurrence=?",
                (run, occurrence),
            ).fetchone()
        )
        return None if raw is None else ReceiptRow(*raw)

    def lookup(self, *, run: str, occurrence: str) -> runtime.AdmissionLookup:
        """Establish absence only while excluding the outstanding writer.

        Parameters
        ----------
        run, occurrence
            Exact key of the pending request.

        Returns
        -------
        AdmissionLookup
            A busy writer makes even an apparently empty ledger inconclusive.
        """
        with contextlib.closing(thing=self.open()) as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as error:
                if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                    raise
                return runtime.AdmissionLookup(
                    outcome=runtime.AdmissionLookupOutcome.INDETERMINATE
                )
            row: ReceiptRow | None = self._find(
                connection=connection,
                run=run,
                occurrence=occurrence,
            )
            connection.execute("ROLLBACK")
        if row is None:
            return runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.ABSENT
            )
        return runtime.AdmissionLookup(
            outcome=runtime.AdmissionLookupOutcome.FOUND,
            receipt=runtime.AdmissionReceipt(
                run_id=identities.WorkflowRunIdentity(value=row.run_id),
                request=firing.TaskRequested.from_json(wire=row.request),
                result=firing.FiringResultSummary.from_json(wire=row.result),
                admitted_outputs=references.AdmittedTaskOutputs.from_json(
                    wire=row.projection
                ),
            ),
        )

    def submit(
        self, *, connection: sqlite3.Connection, row: ReceiptRow
    ) -> None:
        """Compare or insert under reservation, leaving the decision open.

        Parameters
        ----------
        connection, row
            Authority-owned transaction and the caller's full proposal.

        Raises
        ------
        AdmissionConflict
            A repeat proposes any change, including different payload bytes.
        """
        connection.execute("BEGIN IMMEDIATE")
        prior: ReceiptRow | None = self._find(
            connection=connection,
            run=row.run_id,
            occurrence=row.occurrence,
        )
        if prior is None:
            connection.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?)", row)
        elif prior != row:
            raise runtime.AdmissionConflict()


class RetainedRuntime(ports.SyntheticRuntime):
    """Reuse the synthetic owner and inputs, never in-memory receipts."""

    def __init__(
        self,
        *,
        binding: compiler.WorkflowTaskImplementationBinding,
        trace: list[str],
        ledger: ReceiptLedger,
        sender: multiprocessing.connection.Connection | None,
    ) -> None:
        """Bind a fresh runtime to independent retention.

        Parameters
        ----------
        binding, trace, ledger, sender
            Compiler declaration, operation log, retained file and optional
            handoff to a writer that will outlive the submitting process.
        """
        super().__init__(binding=binding, trace=trace)
        self.ledger: ReceiptLedger = ledger
        self.sender: multiprocessing.connection.Connection | None = sender

    def lookup_admission(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
    ) -> runtime.AdmissionLookup:
        """Observe the independent authority rather than a runtime cache.

        Parameters
        ----------
        run_id, pending_request
            Exact retained occurrence.

        Returns
        -------
        AdmissionLookup
            Ledger observation including the result of writer exclusion.
        """
        answer: runtime.AdmissionLookup = self.ledger.lookup(
            run=run_id.value,
            occurrence=pending_request.context.occurrence_identity.value,
        )
        self.trace.append(f"lookup:{answer.outcome.value}")
        return answer

    def admit_success_idempotently(
        self,
        *,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
        request: sdk.WorkflowFiringRequest,
        result: sdk.WorkflowFiringSucceeded,
    ) -> references.AdmittedTaskOutputs:
        """Persist the actual request, result, projection and fixture body.

        Parameters
        ----------
        state, decision, request, result
            Current Task predecessor, selection, SDK input and response.

        Returns
        -------
        AdmittedTaskOutputs
            Exact first projection unless a response fault was requested.
        """
        self.trace.append("admit")
        projected: references.AdmittedTaskOutputs = (
            references.AdmittedTaskOutputs(
                output_references=self.outputs,
                evidence_references=(),
                external_output_binding=bindings.BindingState(
                    transition_name=decision.selected_binding.transition_name,
                    variables=(),
                ),
            )
        )
        compact: firing.TaskRequested = firing.TaskRequested.from_request(
            task_step_ordinal=state.next_task_step_ordinal,
            implementation_binding_id=decision.implementation_binding.identity,
            request=request,
        )
        assert len(result.outputs) <= 1 and not result.evidence
        row: ReceiptRow = ReceiptRow(
            run_id=state.run_id.value,
            occurrence=request.context.occurrence_identity.value,
            request=compact.to_json(),
            result=firing.FiringResultSummary.from_result(
                result=result
            ).to_json(),
            projection=projected.to_json(),
            body=result.outputs[0].payload if result.outputs else b"",
        )
        if self.sender is not None:
            self.sender.send(obj=row)
            # The parent kills this caller while holding the submitted write.
            self.sender.recv_bytes()
            raise AssertionError("unexpected authority acknowledgement")
        with contextlib.closing(thing=self.ledger.open()) as connection:
            self.ledger.submit(connection=connection, row=row)
            self.trace.append(
                "insert" if connection.total_changes else "repeat"
            )
            connection.execute("COMMIT")
        return self.projection if self.projection is not None else projected


class ObservedRuns(repository.RunRepository):
    """Log calls around a real SQLite repository; interrupt one exact append."""

    def __init__(self, *, path: pathlib.Path, trace: list[str]) -> None:
        """Open a fresh adapter.

        Parameters
        ----------
        path, trace
            Run database and shared cross-boundary operation log.
        """
        self.trace: list[str] = trace
        self.target: int | None = None
        self.fault: str = ""
        self.actual: sqlite_repository.SQLiteRunRepository = (
            sqlite_repository.SQLiteRunRepository(
                store=sqlite.SQLiteAtomicRevisionStore(database_path=path)
            )
        )

    def _load(
        self, *, run_id: identities.WorkflowRunIdentity
    ) -> repository.RunLoadResult:
        """Count every read including readback.

        Parameters
        ----------
        run_id
            Requested stream.

        Returns
        -------
        RunLoadResult
            Unmodified SQLite result.
        """
        self.trace.append("load")
        return self.actual.load(run_id=run_id)

    def _append(
        self,
        *,
        event: events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> repository.RunAppendResult:
        """Delegate the proposal and optionally interrupt its transaction.

        Parameters
        ----------
        event, expected_predecessor_digest
            Exact run envelope and compare coordinate.

        Returns
        -------
        RunAppendResult
            Real store classification, never a scripted acknowledgement.
        """
        self.trace.append(event.kind.value)
        if event.event_ordinal != self.target:
            return self.actual.append(
                event=event,
                expected_predecessor_digest=expected_predecessor_digest,
            )
        fault: str = self.fault
        trace: list[str] = self.trace
        self.target = None

        class InterruptedWrite(sqlite3.Connection):
            """Cut only a revision write, never schema preparation."""

            def execute(
                self, sql: str, parameters: object = (), /
            ) -> sqlite3.Cursor:
                """Intercept one driver operation inside the transaction.

                Parameters
                ----------
                sql, parameters
                    Driver statement and positional bindings.

                Returns
                -------
                sqlite3.Cursor
                    Real cursor unless the selected cut was reached.

                Raises
                ------
                sqlite3.OperationalError
                    Simulated statement or acknowledgement loss.
                """
                assert isinstance(parameters, tuple)
                if (
                    self.in_transaction
                    and sql.startswith("INSERT INTO heads")
                    and fault == "rollback"
                ):
                    trace.append("rollback")
                    raise sqlite3.OperationalError("interrupted head update")
                if (
                    self.in_transaction
                    and sql == "COMMIT"
                    and self.total_changes == 2
                ):
                    if fault in ("after", "exit-after"):
                        super().execute(sql, parameters)
                    if fault in ("exit-before", "exit-after"):
                        if multiprocessing.parent_process() is None:
                            raise AssertionError("process cut requires a child")
                        os._exit(status=73)
                    trace.append(fault)
                    raise sqlite3.OperationalError("unconfirmed commit")
                return super().execute(sql, parameters)

        with mock.patch.object(
            target=sqlite3,
            attribute="connect",
            new=functools.partial(sqlite3.connect, factory=InterruptedWrite),
        ):
            return self.actual.append(
                event=event,
                expected_predecessor_digest=expected_predecessor_digest,
            )


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunFiles:
    """Only immutable inputs and paths cross the process boundary."""

    path: pathlib.Path
    ledger: ReceiptLedger
    plan: records.WorkflowPurePlan
    admission: header.RunHeader
    outputs: tuple[payloads.WorkflowInlinePayload, ...]
    retained: tuple[task_payloads.WorkflowDomainPayloadReference, ...]

    @classmethod
    def prepare(
        cls,
        *,
        root: pathlib.Path,
        example: examples.ReplayExample,
        outputs: tuple[payloads.WorkflowInlinePayload, ...] = (),
        retained: tuple[task_payloads.WorkflowDomainPayloadReference, ...] = (),
    ) -> RunFiles:
        """Initialize private files once, without seeding any run events.

        Parameters
        ----------
        root, example, outputs, retained
            Temporary root, compiler inputs and optional single synthetic body
            with its independent reference.

        Returns
        -------
        RunFiles
            Reopenable inputs without a runtime or repository instance.
        """
        admission: events.EventPayload = example.prefix[0].payload
        assert type(admission) is header.RunHeader
        ledger: ReceiptLedger = ReceiptLedger(path=root / "authority.sqlite3")
        ledger.initialize()
        return cls(
            path=root / "private" / "runs.sqlite3",
            ledger=ledger,
            plan=example.plan,
            admission=admission,
            outputs=outputs,
            retained=retained,
        )

    @classmethod
    def payload_run(
        cls,
        *,
        root: pathlib.Path,
        histories: examples.ReplayExamples,
    ) -> tuple[RunFiles, examples.ReplayExample]:
        """Pair fresh files with an independently assembled success history.

        Parameters
        ----------
        root, histories
            Isolated directory and compiler-backed fixture with one output.

        Returns
        -------
        tuple
            Clean run files and expected events, never supplied to storage.
        """
        start: examples.ReplayExample = histories.start(
            payload_result=True, codes=True
        )
        output: payloads.WorkflowInlinePayload = (
            histories.fixture.output_payload()
        )
        files: RunFiles = cls.prepare(
            root=root,
            example=start,
            outputs=(output,),
            retained=(histories.fixture.output_reference(output=output),),
        )
        end: examples.ReplayExample = (
            start.request()
            .commit(outputs=files.outputs, retained=files.retained)
            .settle(kind=records.WorkflowPureResultKind.COMPLETED)
        )
        return files, end

    def prefix(self) -> tuple[events.RunEvent, ...]:
        """Read the complete retained prefix through a fresh SQLite adapter.

        Returns
        -------
        tuple of RunEvent
            Stored events from admission through the observed head.

        Raises
        ------
        AssertionError
            The test expected a retained run but could not load its history.
        """
        loaded: repository.RunLoadResult = ObservedRuns(
            path=self.path, trace=[]
        ).actual.load(run_id=self.admission.run_id)
        assert loaded.outcome is repository.LoadOutcome.LOADED
        return loaded.events

    def interrupt(
        self,
        *,
        ordinal: int | None = None,
        before: bool = False,
        writer: sqlite3.Connection | None = None,
    ) -> None:
        """Stop a spawned executor at a COMMIT or outstanding submission.

        Parameters
        ----------
        ordinal, before
            Zero-based event to interrupt just before or just after COMMIT.
        writer
            Instead, reserve an independent admission transaction in the
            parent and kill the waiting caller without sending any response.

        Raises
        ------
        TimeoutError
            The parent did not receive the admission submission in time.
        AssertionError
            The test selected neither or both cuts, the pending transaction
            was not established, or the child did not exit as expected.
        """
        assert (ordinal is None) != (writer is None)
        context: multiprocessing.context.SpawnContext = (
            multiprocessing.get_context(method="spawn")
        )
        receiver, sender = context.Pipe()
        process: multiprocessing.process.BaseProcess = context.Process(
            target=self._start_child,
            kwargs={
                "ordinal": ordinal,
                "before": before,
                "sender": sender if writer is not None else None,
            },
        )
        with receiver, sender:
            process.start()
            try:
                sender.close()
                if writer is not None:
                    if not receiver.poll(timeout=20):
                        raise TimeoutError("admission submission not received")
                    row: ReceiptRow = receiver.recv()
                    self.ledger.submit(connection=writer, row=row)
                    assert writer.in_transaction and writer.total_changes == 1
                    assert process.is_alive()
                    process.kill()
                process.join(timeout=20)
                assert process.exitcode == (
                    73 if writer is None else -signal.SIGKILL
                )
            finally:
                if process.is_alive():
                    process.kill()
                    process.join(timeout=10)
                process.close()

    def _start_child(
        self,
        *,
        ordinal: int | None,
        before: bool,
        sender: multiprocessing.connection.Connection | None,
    ) -> None:
        """Run only in a disposable subprocess.

        Parameters
        ----------
        ordinal, before, sender
            Selected store cut or handoff to the parent's admission writer.
        """
        live: LiveRun = LiveRun(files=self, sender=sender)
        live.store.target = ordinal
        live.store.fault = "exit-before" if before else "exit-after"
        raise AssertionError(live.start())


class LiveRun:
    """Construct fresh ports on each side of a restart."""

    def __init__(
        self,
        *,
        files: RunFiles,
        sender: multiprocessing.connection.Connection | None = None,
    ) -> None:
        """Make a deployment without cached events or admission evidence.

        Parameters
        ----------
        files, sender
            Independent retained paths and optional submission channel.
        """
        self.files: RunFiles = files
        self.trace: list[str] = []
        self.store: ObservedRuns = ObservedRuns(
            path=files.path, trace=self.trace
        )
        plan: records.WorkflowPurePlan = files.plan
        adapters: tuple[RetainedRuntime, ...] = tuple(
            RetainedRuntime(
                binding=binding,
                trace=self.trace,
                ledger=files.ledger,
                sender=sender,
            )
            for binding in plan.execution_plan.task_implementation_bindings
        )
        self.active: RetainedRuntime = next(
            item
            for item in adapters
            if len(adapters) == 1
            or item.binding.transition_name.value.endswith("/operation/run")
        )
        self.active.owner.outputs = files.outputs
        self.active.outputs = files.retained
        self.executor: executor.RunExecutor = executor.RunExecutor(
            repository=self.store, task_runtimes=adapters
        )

    def start(self) -> observations.RunObservation:
        """Start the supplied run with the original fixed budget.

        Returns
        -------
        RunObservation
            The executor's observation if the caller survives the selected
            interruption. A process exit yields no acknowledgement.
        """
        admission: header.RunHeader = self.files.admission
        return self.executor.start(
            plan=self.files.plan,
            run_id=admission.run_id,
            initial_marking=admission.initial_marking,
            maximum_transition_count=admission.maximum_transition_count,
        )

    def resume(self) -> observations.RunObservation:
        """Explicitly resume without replacing the marking or budget.

        Returns
        -------
        RunObservation
            The executor's response to one recovery attempt against the
            retained history and independent admission ledger.
        """
        return self.executor.resume(
            plan=self.files.plan, run_id=self.files.admission.run_id
        )
