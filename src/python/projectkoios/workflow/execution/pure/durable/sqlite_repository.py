"""Bind canonical pure run events to private SQLite revisions.

The store owns atomicity and row integrity. This adapter checks the event
coordinates and the complete observed prefix, not scheduling or CPN replay.
"""

from __future__ import annotations

import hashlib
import sqlite3
from typing import final

from projectkoios.workflow.execution.pure.durable import (
    _codec,
    _hashing,
    digests,
    errors,
    events,
    repository,
)
from projectkoios.workflow.persistence import sqlite
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.sdk.workflow import identities

__all__ = ("SQLiteRunRepository",)

_SCHEMA = "projectkoios.workflow.durable-pure.event:1"
_APPEND_PREFIX = "projectkoios.workflow.durable-pure.append:1:"


@final
class SQLiteRunRepository(repository.RunRepository):
    """Store one canonical event per revision in a run-specific stream.

    Parameters
    ----------
    store
        Exact private SQLite store. Its payload capacity is also the event
        codec limit; configure at most 64 MiB, including the final newline.
    """

    __slots__ = ("_codec", "_store")

    def __init__(self, *, store: sqlite.SQLiteAtomicRevisionStore) -> None:
        """Bind one store and codec without opening the database.

        Parameters
        ----------
        store
            Concrete store that can return a verified idempotency key.

        Raises
        ------
        TypeError, ValueError
            A substitute store or unsupported event capacity was supplied.
        """
        if type(store) is not sqlite.SQLiteAtomicRevisionStore:
            raise TypeError("expected an exact SQLiteAtomicRevisionStore")
        self._store = store
        self._codec = _codec.RunEventCodec(
            maximum_event_bytes=store.max_payload_bytes
        )

    def _stream_key(self, *, run_id: identities.WorkflowRunIdentity) -> str:
        """Derive one stream per caller key, independent of admission details.

        Parameters
        ----------
        run_id
            Caller-issued run identifier, not an event digest.

        Returns
        -------
        str
            Versioned, purpose-specific key for compare-and-append and load.
        """
        digest: str = _hashing.DurableRecordHasher().compute_digest(
            domain="run-stream:1", fields={"run_identity": run_id.value}
        )
        return f"projectkoios.workflow.durable-pure.run:1:{digest}"

    def _append(
        self,
        *,
        event: events.RunEvent,
        expected_predecessor_digest: digests.EventDigest | None,
    ) -> repository.RunAppendResult:
        """Submit exactly one proposal, with no retry or implicit readback.

        Parameters
        ----------
        event, expected_predecessor_digest
            Locally valid proposal and predecessor checked by RunRepository.

        Returns
        -------
        RunAppendResult
            Only an exact acknowledgement carries the proposed event. A
            historical repeat need not still be the current stream head.
        """
        failure: repository.RunAppendResult = repository.RunAppendResult(
            outcome=repository.AppendOutcome.ERROR, event=None
        )
        try:
            wire: bytes = self._codec.encode(event=event)
        except TypeError, ValueError:
            return failure
        predecessor: str | None = (
            None
            if expected_predecessor_digest is None
            else expected_predecessor_digest.value
        )
        candidate: revisions.Revision = revisions.Revision(
            stream_identity=self._stream_key(run_id=event.run_id),
            revision_identity=event.digest.value,
            predecessor_revision_identity=predecessor,
            schema_identity=_SCHEMA,
            content_identity=hashlib.sha256(data=wire).hexdigest(),
            payload=wire,
        )
        proposal: revisions.RevisionCommit = revisions.RevisionCommit(
            expected_revision_identity=predecessor,
            candidate=candidate,
            idempotency_identity=_APPEND_PREFIX + event.digest.value,
        )
        try:
            result: revisions.RevisionCommitResult = self._store.commit(
                commit=proposal
            )
        except OSError, sqlite3.Error:
            # A lost acknowledgement cannot prove that the write rolled back.
            return repository.RunAppendResult(
                outcome=repository.AppendOutcome.INDETERMINATE, event=None
            )
        if (
            type(result) is not revisions.RevisionCommitResult
            or result.stream_identity != candidate.stream_identity
            or result.idempotency_identity != proposal.idempotency_identity
        ):
            return failure
        match result.status:
            case revisions.RevisionCommitStatus.COMMITTED:
                outcome: repository.AppendOutcome = (
                    repository.AppendOutcome.APPENDED
                )
            case revisions.RevisionCommitStatus.IDEMPOTENT:
                outcome = repository.AppendOutcome.IDEMPOTENT
            case revisions.RevisionCommitStatus.CONFLICT:
                outcome = repository.AppendOutcome.CONFLICT
            case revisions.RevisionCommitStatus.INDETERMINATE:
                outcome = repository.AppendOutcome.INDETERMINATE
            case revisions.RevisionCommitStatus.ERROR:
                return failure
        if result.revision is not None and result.revision != candidate:
            return failure
        return repository.RunAppendResult(
            outcome=outcome,
            event=event if result.revision is not None else None,
        )

    def _load(
        self, *, run_id: identities.WorkflowRunIdentity
    ) -> repository.RunLoadResult:
        """Walk back from one observed head, then validate in forward order.

        Parameters
        ----------
        run_id
            Exact requested run. Never follow links into another stream.

        Returns
        -------
        RunLoadResult
            A complete structural prefix or a closed outcome with no events.
        """
        stream: str = self._stream_key(run_id=run_id)
        newest_first: list[events.RunEvent] = []
        target: str | None = None
        # Bound reads before consulting the oldest event. Strictly decreasing
        # ordinals also reject cycles without a second index of the history.
        while len(newest_first) < events.MAX_EVENTS:
            request: revisions.RevisionReadRequest = (
                revisions.RevisionReadRequest(
                    request_identity=f"{stream}:read:{target or 'latest'}",
                    stream_identity=stream,
                    selector=revisions.RevisionSelector.LATEST
                    if target is None
                    else revisions.RevisionSelector.EXPLICIT,
                    revision_identity=target,
                )
            )
            try:
                result: revisions.RevisionReadResult
                key: str | None
                result, key = self._store.read_with_idempotency_key(
                    request=request
                )
            except OSError, sqlite3.Error:
                return repository.RunLoadResult(
                    outcome=repository.LoadOutcome.INDETERMINATE, events=()
                )
            if (
                type(result) is not revisions.RevisionReadResult
                or result.request_identity != request.request_identity
                or result.stream_identity != stream
            ):
                return repository.RunLoadResult(
                    outcome=repository.LoadOutcome.ERROR, events=()
                )
            if result.status is not revisions.RevisionReadStatus.FOUND:
                # A missing predecessor is a broken chain, not an absent run.
                if (
                    result.status is revisions.RevisionReadStatus.ABSENT
                    and target is not None
                ):
                    break
                return repository.RunLoadResult(
                    outcome=repository.LoadOutcome.from_wire(
                        wire=result.status.value
                    ),
                    events=(),
                )
            if result.revision is None or key is None:
                break
            try:
                event: events.RunEvent = self._decode_revision(
                    revision=result.revision,
                    key=key,
                    run_id=run_id,
                    target=target,
                )
                if (
                    newest_first
                    and event.event_ordinal + 1
                    != newest_first[-1].event_ordinal
                ):
                    break
                newest_first.append(event)
                target = result.revision.predecessor_revision_identity
                if target is None:
                    # RunLoadResult enforces the tighter header-specific bound,
                    # counters, request pairing and settlement invariants.
                    return repository.RunLoadResult(
                        outcome=repository.LoadOutcome.LOADED,
                        events=tuple(reversed(newest_first)),
                    )
            except errors.IncompatibleProfile:
                return repository.RunLoadResult(
                    outcome=repository.LoadOutcome.INCOMPATIBLE, events=()
                )
            except TypeError, ValueError:
                break
        return repository.RunLoadResult(
            outcome=repository.LoadOutcome.CORRUPT, events=()
        )

    def _decode_revision(
        self,
        *,
        revision: revisions.Revision,
        key: str,
        run_id: identities.WorkflowRunIdentity,
        target: str | None,
    ) -> events.RunEvent:
        """Verify storage coordinates against the canonical event and caller.

        Parameters
        ----------
        revision, key
            Opaque revision and key observed in the same verified store row.
        run_id, target
            Requested run and explicit predecessor, or None for the head.

        Returns
        -------
        RunEvent
            Exact decoded event for this revision.

        Raises
        ------
        errors.IncompatibleProfile
            The revision schema or nested contract is unsupported.
        ValueError
            The bytes, event or stored coordinates disagree.
        """
        if target is not None and revision.revision_identity != target:
            raise ValueError("store returned a different predecessor")
        if revision.schema_identity != _SCHEMA:
            raise errors.IncompatibleProfile("unsupported run event schema")
        if (
            hashlib.sha256(data=revision.payload).hexdigest()
            != revision.content_identity
        ):
            raise ValueError("revision content digest mismatch")
        event: events.RunEvent = self._codec.decode(wire=revision.payload)
        predecessor: digests.EventDigest | None = event.predecessor_event_digest
        if (
            event.run_id != run_id
            or event.digest.value != revision.revision_identity
            or (None if predecessor is None else predecessor.value)
            != revision.predecessor_revision_identity
            or key != _APPEND_PREFIX + event.digest.value
        ):
            raise ValueError("revision differs from the run event")
        return event
