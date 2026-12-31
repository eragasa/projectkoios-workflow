"""Private closed helpers for immutable child Workflow run revision streams."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from projectkoios.workflow.core.identities import stable_identity
from projectkoios.workflow.persistence import store as revisions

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

_READ_IDENTITY_DOMAIN = "projectkoios.workflow.child-workflow-run-read:1"


@dataclass(frozen=True, slots=True)
class ClosedCommitResult:
    """Closed subset of one opaque-store commit result."""

    status: RevisionCommitStatus
    diagnostics: tuple[str, ...]
    revision: Revision | None = None


@dataclass(frozen=True, slots=True)
class ClosedReadResult:
    """Closed subset of one opaque-store read result."""

    status: RevisionReadStatus
    diagnostics: tuple[str, ...]
    revision: Revision | None = None


def commit_initial(
    operations: revisions.BoundRevisionOperations,
    candidate: Revision,
    idempotency_identity: str,
) -> ClosedCommitResult:
    """Commit one immutable initial revision and close backend exceptions."""
    try:
        result: RevisionCommitResult = operations.commit(
            commit=RevisionCommit(
                expected_revision_identity=None,
                candidate=candidate,
                idempotency_identity=idempotency_identity,
            )
        )
    except OSError:
        return ClosedCommitResult(
            status=RevisionCommitStatus.INDETERMINATE,
            diagnostics=("store_commit_raised",),
        )
    if type(result) is not RevisionCommitResult:
        return ClosedCommitResult(
            status=RevisionCommitStatus.INDETERMINATE,
            diagnostics=("invalid_store_commit_result",),
        )
    return ClosedCommitResult(
        status=result.status,
        diagnostics=result.diagnostics,
        revision=result.revision,
    )


def read_explicit(
    operations: revisions.BoundRevisionOperations,
    stream_identity: str,
    revision_identity: str,
    *,
    request_identity_domain: str = _READ_IDENTITY_DOMAIN,
) -> ClosedReadResult:
    """Read one exact revision and close backend exceptions."""
    try:
        result: RevisionReadResult = operations.read(
            request=RevisionReadRequest(
                request_identity=stable_identity(
                    request_identity_domain,
                    stream_identity,
                    revision_identity,
                ),
                stream_identity=stream_identity,
                selector=RevisionSelector.EXPLICIT,
                revision_identity=revision_identity,
            )
        )
    except OSError:
        return ClosedReadResult(
            status=RevisionReadStatus.ERROR,
            diagnostics=("store_read_raised",),
        )
    if type(result) is not RevisionReadResult:
        return ClosedReadResult(
            status=RevisionReadStatus.ERROR,
            diagnostics=("invalid_store_read_result",),
        )
    return ClosedReadResult(
        status=result.status,
        diagnostics=result.diagnostics,
        revision=result.revision,
    )


def validate_revision(
    revision: Revision,
    *,
    stream_identity: str,
    revision_identity: str,
    schema_identity: str,
    mismatch_diagnostic: str = "revision_mismatch",
    incompatible_diagnostic: str = "unsupported_schema",
    content_diagnostic: str = "content_mismatch",
) -> tuple[RevisionReadStatus, tuple[str, ...]] | None:
    """Validate exact immutable revision coordinates and content."""
    if (
        revision.stream_identity != stream_identity
        or revision.revision_identity != revision_identity
        or revision.predecessor_revision_identity is not None
    ):
        return RevisionReadStatus.CORRUPT, (mismatch_diagnostic,)
    if revision.schema_identity != schema_identity:
        return RevisionReadStatus.INCOMPATIBLE, (incompatible_diagnostic,)
    if sha256(revision.payload).hexdigest() != revision.content_identity:
        return RevisionReadStatus.CORRUPT, (content_diagnostic,)
    return None
