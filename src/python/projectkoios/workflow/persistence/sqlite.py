"""Private local SQLite realization of opaque revision storage."""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from projectkoios.workflow.persistence import store

from ._sqlite_private import (
    SQLiteStoreFault as _StoreFault,
)
from ._sqlite_private import (
    canonical_database_path,
    connect_private_database,
    prepare_store_schema,
    rollback_quietly,
    validate_busy_timeout,
)
from .store import (
    Revision,
    RevisionCommit,
    RevisionCommitResult,
    RevisionCommitStatus,
    RevisionReadRequest,
    RevisionReadResult,
    RevisionReadStatus,
    RevisionSelector,
)

_FORMAT = "projectkoios.workflow.revision-store"
_FORMAT_VERSION = 1
_SCHEMA = (
    "CREATE TABLE store_format ("
    "identity TEXT NOT NULL, version INTEGER NOT NULL)",
    "CREATE TABLE revisions ("
    "stream_identity TEXT NOT NULL, revision_identity TEXT NOT NULL, "
    "predecessor_revision_identity TEXT, schema_identity TEXT NOT NULL, "
    "content_identity TEXT NOT NULL, payload BLOB NOT NULL, "
    "idempotency_identity TEXT NOT NULL UNIQUE, envelope_digest BLOB NOT NULL, "
    "PRIMARY KEY (stream_identity, revision_identity), "
    "FOREIGN KEY (stream_identity, predecessor_revision_identity) "
    "REFERENCES revisions (stream_identity, revision_identity))",
    "CREATE TABLE heads ("
    "stream_identity TEXT PRIMARY KEY NOT NULL, "
    "revision_identity TEXT NOT NULL, "
    "FOREIGN KEY (stream_identity, revision_identity) "
    "REFERENCES revisions (stream_identity, revision_identity))",
)
_TABLES = ("heads", "revisions", "store_format")
_SCHEMA_SQL_BY_TABLE = {
    "store_format": _SCHEMA[0],
    "revisions": _SCHEMA[1],
    "heads": _SCHEMA[2],
}


def _frame(value: bytes | None) -> bytes:
    if value is None:
        return b"\x00"
    return b"\x01" + len(value).to_bytes(8, "big") + value


def _text(value: str) -> bytes:
    return value.encode("utf-8", errors="strict")


def _digest(revision: Revision, idempotency_identity: str) -> bytes:
    digest = hashlib.sha256(b"projectkoios.workflow.revision-envelope:1\x00")
    for value in (
        revision.stream_identity,
        revision.revision_identity,
        revision.predecessor_revision_identity,
        revision.schema_identity,
        revision.content_identity,
        idempotency_identity,
    ):
        digest.update(_frame(None if value is None else _text(value)))
    digest.update(_frame(revision.payload))
    return digest.digest()


def _revision_from_row(
    row: tuple[object, ...], maximum: int
) -> tuple[Revision, str]:
    if len(row) != 8:
        raise _StoreFault("invalid_revision_shape")
    (
        stream,
        revision,
        predecessor,
        schema,
        content,
        payload,
        idempotency,
        digest,
    ) = row
    text_values = (stream, revision, schema, content, idempotency)
    if any(type(value) is not str or not value for value in text_values):
        raise _StoreFault("invalid_revision_identity")
    if predecessor is not None and (
        type(predecessor) is not str or not predecessor
    ):
        raise _StoreFault("invalid_predecessor_identity")
    if type(payload) is not bytes or type(digest) is not bytes:
        raise _StoreFault("invalid_revision_payload")
    if len(payload) > maximum:
        raise _StoreFault("payload_limit")
    try:
        result = Revision(
            cast(str, stream),
            cast(str, revision),
            predecessor,
            cast(str, schema),
            cast(str, content),
            payload,
        )
    except (TypeError, ValueError) as error:
        raise _StoreFault("invalid_revision") from error
    key = cast(str, idempotency)
    if digest != _digest(result, key):
        raise _StoreFault("envelope_digest_mismatch")
    return result, key


@dataclass(frozen=True, slots=True)
class SQLiteAtomicRevisionStore(store.AtomicRevisionStore):
    """Retain opaque revisions atomically in an explicit private SQLite file."""

    database_path: Path
    busy_timeout_ms: int = 5_000
    max_payload_bytes: int = 1_048_576

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "database_path",
            canonical_database_path(self.database_path),
        )
        validate_busy_timeout(self.busy_timeout_ms)
        if type(self.max_payload_bytes) is not int:
            raise TypeError("max_payload_bytes must be a built-in int")
        if not 1 <= self.max_payload_bytes <= 2_147_483_647:
            raise ValueError("max_payload_bytes is outside its bound")

    def read(self, request: RevisionReadRequest) -> RevisionReadResult:
        """Read one revision without guessing through failures."""
        result, _ = self.read_with_idempotency_key(request=request)
        return result

    def read_with_idempotency_key(
        self, *, request: RevisionReadRequest
    ) -> tuple[RevisionReadResult, str | None]:
        """Read the revision and its store-global key from the same envelope.

        Parameters
        ----------
        request
            Latest head or exact historical revision in one stream.

        Returns
        -------
        tuple of RevisionReadResult and str or None
            Only FOUND includes a key. The envelope checksum covers the key;
            the caller still verifies its application-specific derivation.
            A retained stream with a missing, dangling or superseded head is
            CORRUPT. Explicit reads do not consult the head.

        Raises
        ------
        TypeError
            The request is not an exact revision read request.
        """
        if type(request) is not RevisionReadRequest:
            raise TypeError("request must be RevisionReadRequest")
        connection: sqlite3.Connection | None = None
        phase = "open"
        try:
            connection = self._connect()
            phase = "prepare"
            self._prepare(connection)
            phase = "observe"
            connection.execute("BEGIN")
            if request.selector is RevisionSelector.LATEST:
                revision_identity: str | None = self._head_revision_id(
                    connection=connection, stream=request.stream_identity
                )
                if revision_identity is None:
                    return self._read_result(request, RevisionReadStatus.ABSENT)
            else:
                assert request.revision_identity is not None
                revision_identity = request.revision_identity
            row = connection.execute(
                "SELECT stream_identity, revision_identity, "
                "predecessor_revision_identity, schema_identity, "
                "content_identity, payload, idempotency_identity, "
                "envelope_digest FROM revisions "
                "WHERE stream_identity = ? AND revision_identity = ?",
                (request.stream_identity, revision_identity),
            ).fetchone()
            if row is None:
                return self._read_result(request, RevisionReadStatus.ABSENT)
            return self._read_result(
                request,
                RevisionReadStatus.FOUND,
                found=_revision_from_row(tuple(row), self.max_payload_bytes),
            )
        except _StoreFault as error:
            status = (
                RevisionReadStatus.INCOMPATIBLE
                if error.code
                in {
                    "unrecognized_store_objects",
                    "unrecognized_store_schema",
                    "unsupported_store_version",
                }
                else RevisionReadStatus.CORRUPT
                if error.code
                in {
                    "dangling_head",
                    "envelope_digest_mismatch",
                    "invalid_head",
                    "invalid_predecessor_identity",
                    "invalid_revision",
                    "invalid_revision_identity",
                    "invalid_revision_payload",
                    "missing_head",
                    "non_tip_head",
                    "payload_limit",
                }
                else RevisionReadStatus.ERROR
            )
            return self._read_result(
                request,
                status,
                diagnostics=(error.code,),
            )
        except OSError, sqlite3.Error:
            status = (
                RevisionReadStatus.INDETERMINATE
                if phase == "observe"
                else RevisionReadStatus.ERROR
            )
            return self._read_result(
                request,
                status,
                diagnostics=(f"sqlite_{phase}_failed",),
            )
        finally:
            if connection is not None:
                connection.close()

    def commit(self, commit: RevisionCommit) -> RevisionCommitResult:
        """Compare and append one revision with exact idempotency replay."""
        if type(commit) is not RevisionCommit:
            raise TypeError("commit must be RevisionCommit")
        if len(commit.candidate.payload) > self.max_payload_bytes:
            return self._commit_result(
                commit,
                RevisionCommitStatus.ERROR,
                diagnostics=("payload_limit",),
            )
        connection: sqlite3.Connection | None = None
        phase = "open"
        transaction_open = False
        try:
            connection = self._connect()
            phase = "prepare"
            self._prepare(connection)
            phase = "compare"
            connection.execute("BEGIN IMMEDIATE")
            transaction_open = True
            # Neither an old receipt nor a new append may mask a broken head.
            observed_head: str | None = self._head_revision_id(
                connection=connection, stream=commit.candidate.stream_identity
            )
            replay = connection.execute(
                "SELECT stream_identity, revision_identity, "
                "predecessor_revision_identity, schema_identity, "
                "content_identity, payload, idempotency_identity, "
                "envelope_digest FROM revisions "
                "WHERE idempotency_identity = ?",
                (commit.idempotency_identity,),
            ).fetchone()
            if replay is not None:
                original, original_key = _revision_from_row(
                    tuple(replay), self.max_payload_bytes
                )
                if (
                    original == commit.candidate
                    and original_key == commit.idempotency_identity
                ):
                    connection.execute("ROLLBACK")
                    transaction_open = False
                    return self._commit_result(
                        commit,
                        RevisionCommitStatus.IDEMPOTENT,
                        revision=original,
                    )
                connection.execute("ROLLBACK")
                transaction_open = False
                return self._commit_result(
                    commit,
                    RevisionCommitStatus.CONFLICT,
                    diagnostics=("idempotency_collision",),
                )
            if observed_head != commit.expected_revision_identity:
                connection.execute("ROLLBACK")
                transaction_open = False
                return self._commit_result(
                    commit,
                    RevisionCommitStatus.CONFLICT,
                    diagnostics=("compare_and_append_conflict",),
                    observed=observed_head,
                )
            existing_revision = connection.execute(
                "SELECT 1 FROM revisions WHERE stream_identity = ? "
                "AND revision_identity = ?",
                (
                    commit.candidate.stream_identity,
                    commit.candidate.revision_identity,
                ),
            ).fetchone()
            if existing_revision is not None:
                connection.execute("ROLLBACK")
                transaction_open = False
                return self._commit_result(
                    commit,
                    RevisionCommitStatus.CONFLICT,
                    diagnostics=("revision_collision",),
                    observed=observed_head,
                )
            candidate = commit.candidate
            connection.execute(
                "INSERT INTO revisions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    candidate.stream_identity,
                    candidate.revision_identity,
                    candidate.predecessor_revision_identity,
                    candidate.schema_identity,
                    candidate.content_identity,
                    candidate.payload,
                    commit.idempotency_identity,
                    _digest(candidate, commit.idempotency_identity),
                ),
            )
            connection.execute(
                "INSERT INTO heads VALUES (?, ?) "
                "ON CONFLICT(stream_identity) DO UPDATE SET "
                "revision_identity = excluded.revision_identity",
                (candidate.stream_identity, candidate.revision_identity),
            )
            phase = "acknowledge"
            connection.execute("COMMIT")
            transaction_open = False
            return self._commit_result(
                commit,
                RevisionCommitStatus.COMMITTED,
                revision=candidate,
            )
        except _StoreFault as error:
            return self._commit_result(
                commit,
                RevisionCommitStatus.ERROR,
                diagnostics=(error.code,),
            )
        except OSError, sqlite3.Error:
            status = (
                RevisionCommitStatus.INDETERMINATE
                if phase == "acknowledge"
                else RevisionCommitStatus.ERROR
            )
            return self._commit_result(
                commit,
                status,
                diagnostics=(f"sqlite_{phase}_failed",),
            )
        finally:
            if connection is not None:
                if transaction_open:
                    rollback_quietly(connection)
                connection.close()

    @staticmethod
    def _head_revision_id(
        *, connection: sqlite3.Connection, stream: str
    ) -> str | None:
        """Check the stream pointer inside the caller's transaction.

        Parameters
        ----------
        connection, stream
            Active read or compare-and-append transaction and selected stream.

        Returns
        -------
        str or None
            Existing revision identifier, or None only for an empty stream.

        Raises
        ------
        _StoreFault
            The retained stream's head is missing, malformed, dangling or
            already has a successor in that stream.
        """
        head: tuple[object, object] | None = connection.execute(
            "SELECT h.revision_identity, r.revision_identity FROM heads AS h "
            "LEFT JOIN revisions AS r ON r.stream_identity = h.stream_identity "
            "AND r.revision_identity = h.revision_identity "
            "WHERE h.stream_identity = ?",
            (stream,),
        ).fetchone()
        if head is None:
            retained: tuple[int] | None = connection.execute(
                "SELECT 1 FROM revisions WHERE stream_identity = ? LIMIT 1",
                (stream,),
            ).fetchone()
            if retained is not None:
                raise _StoreFault("missing_head")
            return None
        revision_id, target = head
        if type(revision_id) is not str or not revision_id:
            raise _StoreFault("invalid_head")
        if target is None:
            raise _StoreFault("dangling_head")
        # A rewound pointer can satisfy the foreign key but expose old work.
        successor: tuple[int] | None = connection.execute(
            "SELECT 1 FROM revisions WHERE stream_identity = ? "
            "AND predecessor_revision_identity = ? LIMIT 1",
            (stream, revision_id),
        ).fetchone()
        if successor is not None:
            raise _StoreFault("non_tip_head")
        return revision_id

    def _connect(self) -> sqlite3.Connection:
        return connect_private_database(
            self.database_path,
            self.busy_timeout_ms,
        )

    @staticmethod
    def _prepare(connection: sqlite3.Connection) -> None:
        connection.execute("BEGIN IMMEDIATE")
        prepare_store_schema(
            connection,
            schema=_SCHEMA,
            tables=_TABLES,
            schema_sql_by_table=_SCHEMA_SQL_BY_TABLE,
            format_identity=_FORMAT,
            format_version=_FORMAT_VERSION,
        )
        connection.execute("COMMIT")

    @staticmethod
    def _read_result(
        request: RevisionReadRequest,
        status: RevisionReadStatus,
        *,
        found: tuple[Revision, str] | None = None,
        diagnostics: tuple[str, ...] = (),
    ) -> tuple[RevisionReadResult, str | None]:
        """Keep the verified row and its key together for FOUND only."""
        revision, key = found if found is not None else (None, None)
        result: RevisionReadResult = RevisionReadResult(
            status=status,
            request_identity=request.request_identity,
            stream_identity=request.stream_identity,
            diagnostics=diagnostics,
            revision=revision,
        )
        return result, key

    @staticmethod
    def _commit_result(
        commit: RevisionCommit,
        status: RevisionCommitStatus,
        *,
        revision: Revision | None = None,
        diagnostics: tuple[str, ...] = (),
        observed: str | None = None,
    ) -> RevisionCommitResult:
        return RevisionCommitResult(
            status,
            commit.candidate.stream_identity,
            commit.idempotency_identity,
            diagnostics,
            revision,
            observed,
        )
