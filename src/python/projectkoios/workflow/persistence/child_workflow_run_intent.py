"""Durable revision-store adapter for workflow-backed Task intent."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256

from projectkoios.workflow.core.identities import stable_identity
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.runtime.child_workflow_run_intent import (
    ExperimentalWorkflowChildRunCreationPermit,
    ExperimentalWorkflowChildRunCreationPermitValidationResult,
    ExperimentalWorkflowChildRunCreationPermitValidationStatus,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowChildRunIntentJsonCodec,
    ExperimentalWorkflowChildRunIntentLoadResult,
    ExperimentalWorkflowChildRunIntentLoadStatus,
    ExperimentalWorkflowChildRunIntentRepository,
    ExperimentalWorkflowChildRunIntentRetentionResult,
    ExperimentalWorkflowChildRunIntentRetentionStatus,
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

_SCHEMA = "projectkoios.workflow.experimental-child-workflow-run-intent:1"
_STREAM_PREFIX = "projectkoios.workflow.child-workflow-run-intent:1:"
_REVISION_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-intent-revision:1"
)
_READ_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-intent-read:1"
)


@dataclass(frozen=True, slots=True)
class ExperimentalAtomicRevisionChildRunIntentRepository(
    ExperimentalWorkflowChildRunIntentRepository
):
    """Retain exact child Workflow run intent in an opaque revision store."""

    store: revisions.AtomicRevisionStore
    _operations: revisions.BoundRevisionOperations = field(
        init=False, repr=False, compare=False
    )
    codec: ExperimentalWorkflowChildRunIntentJsonCodec = field(
        default_factory=ExperimentalWorkflowChildRunIntentJsonCodec
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "_operations",
            revisions.AtomicRevisionStore.bind_operations(self=self.store),
        )
        if type(self.codec) is not ExperimentalWorkflowChildRunIntentJsonCodec:
            raise TypeError(
                "codec must be ExperimentalWorkflowChildRunIntentJsonCodec"
            )

    def retain(
        self, intent: ExperimentalWorkflowChildRunIntent
    ) -> ExperimentalWorkflowChildRunIntentRetentionResult:
        """Compare-and-append one exact initial intent revision."""
        if type(intent) is not ExperimentalWorkflowChildRunIntent:
            raise TypeError("intent must be ExperimentalWorkflowChildRunIntent")
        payload = self.codec.encode(intent)
        revision_identity = _revision_identity(intent.identity)
        candidate = Revision(
            stream_identity=_stream_identity(intent.identity),
            revision_identity=revision_identity,
            predecessor_revision_identity=None,
            schema_identity=_SCHEMA,
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        try:
            result: RevisionCommitResult = self._operations.commit(
                commit=RevisionCommit(
                    expected_revision_identity=None,
                    candidate=candidate,
                    idempotency_identity=intent.idempotency_identity.value,
                )
            )
        except OSError:
            return ExperimentalWorkflowChildRunIntentRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunIntentRetentionStatus.INDETERMINATE
                ),
                diagnostics=("store_commit_raised",),
            )
        if type(result) is not RevisionCommitResult:
            return ExperimentalWorkflowChildRunIntentRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunIntentRetentionStatus.INDETERMINATE
                ),
                diagnostics=("invalid_store_commit_result",),
            )
        status = {
            RevisionCommitStatus.COMMITTED: (
                ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED
            ),
            RevisionCommitStatus.IDEMPOTENT: (
                ExperimentalWorkflowChildRunIntentRetentionStatus.IDEMPOTENT
            ),
            RevisionCommitStatus.CONFLICT: (
                ExperimentalWorkflowChildRunIntentRetentionStatus.CONFLICT
            ),
            RevisionCommitStatus.INDETERMINATE: (
                ExperimentalWorkflowChildRunIntentRetentionStatus.INDETERMINATE
            ),
            RevisionCommitStatus.ERROR: (
                ExperimentalWorkflowChildRunIntentRetentionStatus.ERROR
            ),
        }[result.status]
        if status not in {
            ExperimentalWorkflowChildRunIntentRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunIntentRetentionStatus.IDEMPOTENT,
        }:
            return ExperimentalWorkflowChildRunIntentRetentionResult(
                status=status,
                diagnostics=result.diagnostics,
            )
        if result.revision != candidate:
            return ExperimentalWorkflowChildRunIntentRetentionResult(
                status=ExperimentalWorkflowChildRunIntentRetentionStatus.ERROR,
                diagnostics=("retained_revision_mismatch",),
            )
        permit = ExperimentalWorkflowChildRunCreationPermit(
            intent_identity=intent.identity,
            idempotency_identity=intent.idempotency_identity,
            retained_revision_identity=revision_identity,
        )
        return ExperimentalWorkflowChildRunIntentRetentionResult(
            status=status,
            diagnostics=(),
            permit=permit,
        )

    def load(
        self, intent_identity: ExperimentalWorkflowChildRunIntentIdentity
    ) -> ExperimentalWorkflowChildRunIntentLoadResult:
        """Load and validate one exact retained intent revision."""
        if (
            type(intent_identity)
            is not ExperimentalWorkflowChildRunIntentIdentity
        ):
            raise TypeError(
                "intent_identity must be "
                "ExperimentalWorkflowChildRunIntentIdentity"
            )
        stream_identity = _stream_identity(intent_identity)
        revision_identity = _revision_identity(intent_identity)
        try:
            result: RevisionReadResult = self._operations.read(
                request=RevisionReadRequest(
                    request_identity=stable_identity(
                        _READ_IDENTITY_DOMAIN,
                        intent_identity.value,
                        revision_identity,
                    ),
                    stream_identity=stream_identity,
                    selector=RevisionSelector.EXPLICIT,
                    revision_identity=revision_identity,
                )
            )
        except OSError:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.ERROR,
                diagnostics=("store_read_raised",),
            )
        if type(result) is not RevisionReadResult:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.ERROR,
                diagnostics=("invalid_store_read_result",),
            )
        if result.status is not RevisionReadStatus.FOUND:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status={
                    RevisionReadStatus.ABSENT: (
                        ExperimentalWorkflowChildRunIntentLoadStatus.ABSENT
                    ),
                    RevisionReadStatus.INCOMPATIBLE: (
                        ExperimentalWorkflowChildRunIntentLoadStatus.INCOMPATIBLE
                    ),
                    RevisionReadStatus.CORRUPT: (
                        ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT
                    ),
                    RevisionReadStatus.INDETERMINATE: (
                        ExperimentalWorkflowChildRunIntentLoadStatus.INDETERMINATE
                    ),
                    RevisionReadStatus.ERROR: (
                        ExperimentalWorkflowChildRunIntentLoadStatus.ERROR
                    ),
                }[result.status],
                diagnostics=result.diagnostics,
            )
        revision = result.revision
        if revision is None:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT,
                diagnostics=("found_revision_missing",),
            )
        if (
            revision.stream_identity != stream_identity
            or revision.revision_identity != revision_identity
            or revision.predecessor_revision_identity is not None
        ):
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT,
                diagnostics=("intent_revision_mismatch",),
            )
        if revision.schema_identity != _SCHEMA:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.INCOMPATIBLE,
                diagnostics=("unsupported_intent_schema",),
            )
        if sha256(revision.payload).hexdigest() != revision.content_identity:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT,
                diagnostics=("intent_content_mismatch",),
            )
        try:
            intent = self.codec.decode(revision.payload)
        except TypeError, ValueError:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT,
                diagnostics=("intent_decode_failed",),
            )
        if intent.identity != intent_identity:
            return ExperimentalWorkflowChildRunIntentLoadResult(
                status=ExperimentalWorkflowChildRunIntentLoadStatus.CORRUPT,
                diagnostics=("intent_identity_mismatch",),
            )
        return ExperimentalWorkflowChildRunIntentLoadResult(
            status=ExperimentalWorkflowChildRunIntentLoadStatus.FOUND,
            diagnostics=(),
            intent=intent,
        )

    def validate_permit(
        self, permit: ExperimentalWorkflowChildRunCreationPermit
    ) -> ExperimentalWorkflowChildRunCreationPermitValidationResult:
        """Revalidate permit identity and exact retained intent revision."""
        if type(permit) is not ExperimentalWorkflowChildRunCreationPermit:
            raise TypeError(
                "permit must be ExperimentalWorkflowChildRunCreationPermit"
            )
        expected_revision_identity = _revision_identity(permit.intent_identity)
        expected = ExperimentalWorkflowChildRunCreationPermit(
            intent_identity=permit.intent_identity,
            idempotency_identity=permit.idempotency_identity,
            retained_revision_identity=expected_revision_identity,
        )
        if permit != expected:
            return ExperimentalWorkflowChildRunCreationPermitValidationResult(
                status=ExperimentalWorkflowChildRunCreationPermitValidationStatus.REJECTED,
                diagnostics=("permit_revision_mismatch",),
            )
        loaded = self.load(permit.intent_identity)
        if (
            loaded.status
            is not ExperimentalWorkflowChildRunIntentLoadStatus.FOUND
        ):
            status_type = (
                ExperimentalWorkflowChildRunCreationPermitValidationStatus
            )
            load_status = ExperimentalWorkflowChildRunIntentLoadStatus
            return ExperimentalWorkflowChildRunCreationPermitValidationResult(
                status={
                    load_status.ABSENT: status_type.ABSENT,
                    load_status.INCOMPATIBLE: status_type.INCOMPATIBLE,
                    load_status.CORRUPT: status_type.CORRUPT,
                    load_status.INDETERMINATE: status_type.INDETERMINATE,
                    load_status.ERROR: status_type.ERROR,
                }[loaded.status],
                diagnostics=loaded.diagnostics,
            )
        intent = loaded.intent
        if intent is None:
            return ExperimentalWorkflowChildRunCreationPermitValidationResult(
                status=ExperimentalWorkflowChildRunCreationPermitValidationStatus.CORRUPT,
                diagnostics=("found_intent_missing",),
            )
        if intent.idempotency_identity != permit.idempotency_identity:
            return ExperimentalWorkflowChildRunCreationPermitValidationResult(
                status=ExperimentalWorkflowChildRunCreationPermitValidationStatus.REJECTED,
                diagnostics=("permit_idempotency_mismatch",),
            )
        return ExperimentalWorkflowChildRunCreationPermitValidationResult(
            status=ExperimentalWorkflowChildRunCreationPermitValidationStatus.VALID,
            diagnostics=(),
            intent=intent,
        )


def _stream_identity(
    intent_identity: ExperimentalWorkflowChildRunIntentIdentity,
) -> str:
    return f"{_STREAM_PREFIX}{intent_identity.value}"


def _revision_identity(
    intent_identity: ExperimentalWorkflowChildRunIntentIdentity,
) -> str:
    return stable_identity(_REVISION_IDENTITY_DOMAIN, intent_identity.value)


__all__ = ["ExperimentalAtomicRevisionChildRunIntentRepository"]
