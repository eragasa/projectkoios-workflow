"""Persist child Workflow run dispatch and authoritative evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256

from projectkoios.workflow.core.identities import stable_identity
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.runtime.child_workflow_run_coordination import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec,
    ExperimentalWorkflowChildRunCoordinationLoadStatus,
    ExperimentalWorkflowChildRunCoordinationRepository,
    ExperimentalWorkflowChildRunCoordinationRetentionStatus,
    ExperimentalWorkflowChildRunCreationDispatch,
    ExperimentalWorkflowChildRunCreationDispatchJsonCodec,
    ExperimentalWorkflowChildRunDispatchLoadResult,
    ExperimentalWorkflowChildRunDispatchRetentionResult,
    ExperimentalWorkflowChildRunEvidenceLoadResult,
    ExperimentalWorkflowChildRunEvidenceRetentionResult,
)
from projectkoios.workflow.runtime.child_workflow_run_creation import (
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationRequestIdentity,
)

from ._child_workflow_run_atomic import (
    ClosedCommitResult,
    commit_initial,
    read_explicit,
    validate_revision,
)
from .store import (
    Revision,
    RevisionCommitStatus,
    RevisionReadStatus,
)

_DISPATCH_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-dispatch:1"
)
_EVIDENCE_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "coordination-evidence:1"
)
_DISPATCH_STREAM_PREFIX = (
    "projectkoios.workflow.child-workflow-run-creation-dispatch:1:"
)
_EVIDENCE_STREAM_PREFIX = (
    "projectkoios.workflow.child-workflow-run-coordination-evidence:1:"
)
_DISPATCH_REVISION_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-dispatch-revision:1"
)
_DISPATCH_IDEMPOTENCY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "dispatch-idempotency:1"
)
_EVIDENCE_REVISION_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-evidence-revision:1"
)
_EVIDENCE_IDEMPOTENCY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "evidence-idempotency:1"
)
_DispatchCodec = ExperimentalWorkflowChildRunCreationDispatchJsonCodec
_EvidenceCodec = ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec


@dataclass(frozen=True, slots=True)
class ExperimentalAtomicRevisionChildRunCoordinationRepository(
    ExperimentalWorkflowChildRunCoordinationRepository
):
    """Retain one dispatch per request and one evidence record per attempt."""

    store: revisions.AtomicRevisionStore
    _operations: revisions.BoundRevisionOperations = field(
        init=False, repr=False, compare=False
    )
    dispatch_codec: _DispatchCodec = field(default_factory=_DispatchCodec)
    evidence_codec: _EvidenceCodec = field(default_factory=_EvidenceCodec)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "_operations",
            revisions.AtomicRevisionStore.bind_operations(self=self.store),
        )
        if (
            type(self.dispatch_codec)
            is not ExperimentalWorkflowChildRunCreationDispatchJsonCodec
        ):
            raise TypeError("dispatch_codec has an invalid type")
        if (
            type(self.evidence_codec)
            is not ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec
        ):
            raise TypeError("evidence_codec has an invalid type")

    def retain_dispatch(
        self, dispatch: ExperimentalWorkflowChildRunCreationDispatch
    ) -> ExperimentalWorkflowChildRunDispatchRetentionResult:
        """Retain the sole immutable dispatch for one creation request."""
        if type(dispatch) is not ExperimentalWorkflowChildRunCreationDispatch:
            raise TypeError(
                "dispatch must be ExperimentalWorkflowChildRunCreationDispatch"
            )
        payload = self.dispatch_codec.encode(dispatch)
        candidate = Revision(
            stream_identity=_dispatch_stream(
                dispatch.creation_request_identity
            ),
            revision_identity=_dispatch_revision(
                dispatch.creation_request_identity
            ),
            predecessor_revision_identity=None,
            schema_identity=_DISPATCH_SCHEMA,
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        result = commit_initial(
            operations=self._operations,
            candidate=candidate,
            idempotency_identity=stable_identity(
                _DISPATCH_IDEMPOTENCY_DOMAIN,
                dispatch.creation_request_identity.value,
            ),
        )
        status = _retention_status(result)
        if status not in {
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT,
        }:
            return ExperimentalWorkflowChildRunDispatchRetentionResult(
                status=status,
                diagnostics=result.diagnostics,
            )
        if result.revision != candidate:
            return ExperimentalWorkflowChildRunDispatchRetentionResult(
                status=ExperimentalWorkflowChildRunCoordinationRetentionStatus.ERROR,
                diagnostics=("retained_dispatch_revision_mismatch",),
            )
        return ExperimentalWorkflowChildRunDispatchRetentionResult(
            status=status,
            diagnostics=(),
            dispatch=dispatch,
        )

    def load_dispatch(
        self,
        request_identity: ExperimentalWorkflowChildRunCreationRequestIdentity,
    ) -> ExperimentalWorkflowChildRunDispatchLoadResult:
        """Load one exact creation-request dispatch."""
        if (
            type(request_identity)
            is not ExperimentalWorkflowChildRunCreationRequestIdentity
        ):
            raise TypeError(
                "request_identity must be "
                "ExperimentalWorkflowChildRunCreationRequestIdentity"
            )
        stream_identity = _dispatch_stream(request_identity)
        revision_identity = _dispatch_revision(request_identity)
        result = read_explicit(
            operations=self._operations,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
        )
        if result.status is not RevisionReadStatus.FOUND:
            return ExperimentalWorkflowChildRunDispatchLoadResult(
                status=_load_status(result.status),
                diagnostics=result.diagnostics,
            )
        revision = result.revision
        if revision is None:
            return ExperimentalWorkflowChildRunDispatchLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("found_dispatch_revision_missing",),
            )
        invalid = validate_revision(
            revision,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            schema_identity=_DISPATCH_SCHEMA,
        )
        if invalid is not None:
            return ExperimentalWorkflowChildRunDispatchLoadResult(
                status=_load_status(invalid[0]),
                diagnostics=invalid[1],
            )
        try:
            dispatch = self.dispatch_codec.decode(revision.payload)
        except TypeError, ValueError:
            return ExperimentalWorkflowChildRunDispatchLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("dispatch_decode_failed",),
            )
        if dispatch.creation_request_identity != request_identity:
            return ExperimentalWorkflowChildRunDispatchLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("dispatch_request_mismatch",),
            )
        return ExperimentalWorkflowChildRunDispatchLoadResult(
            status=ExperimentalWorkflowChildRunCoordinationLoadStatus.FOUND,
            diagnostics=(),
            dispatch=dispatch,
        )

    def retain_evidence(
        self, evidence: ExperimentalWorkflowChildRunCoordinationEvidence
    ) -> ExperimentalWorkflowChildRunEvidenceRetentionResult:
        """Retain the sole authoritative evidence for one attempt."""
        if (
            type(evidence)
            is not ExperimentalWorkflowChildRunCoordinationEvidence
        ):
            raise TypeError(
                "evidence must be "
                "ExperimentalWorkflowChildRunCoordinationEvidence"
            )
        payload = self.evidence_codec.encode(evidence)
        candidate = Revision(
            stream_identity=_evidence_stream(evidence.attempt_identity),
            revision_identity=_evidence_revision(evidence.attempt_identity),
            predecessor_revision_identity=None,
            schema_identity=_EVIDENCE_SCHEMA,
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        result = commit_initial(
            operations=self._operations,
            candidate=candidate,
            idempotency_identity=stable_identity(
                _EVIDENCE_IDEMPOTENCY_DOMAIN,
                evidence.attempt_identity.value,
            ),
        )
        status = _retention_status(result)
        if status not in {
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT,
        }:
            return ExperimentalWorkflowChildRunEvidenceRetentionResult(
                status=status,
                diagnostics=result.diagnostics,
            )
        if result.revision != candidate:
            return ExperimentalWorkflowChildRunEvidenceRetentionResult(
                status=ExperimentalWorkflowChildRunCoordinationRetentionStatus.ERROR,
                diagnostics=("retained_evidence_revision_mismatch",),
            )
        return ExperimentalWorkflowChildRunEvidenceRetentionResult(
            status=status,
            diagnostics=(),
            evidence=evidence,
        )

    def load_evidence(
        self,
        attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunEvidenceLoadResult:
        """Load one exact attempt-evidence stream."""
        if (
            type(attempt_identity)
            is not ExperimentalWorkflowChildRunCreationAttemptIdentity
        ):
            raise TypeError(
                "attempt_identity must be "
                "ExperimentalWorkflowChildRunCreationAttemptIdentity"
            )
        stream_identity = _evidence_stream(attempt_identity)
        revision_identity = _evidence_revision(attempt_identity)
        result = read_explicit(
            operations=self._operations,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
        )
        if result.status is not RevisionReadStatus.FOUND:
            return ExperimentalWorkflowChildRunEvidenceLoadResult(
                status=_load_status(result.status),
                diagnostics=result.diagnostics,
            )
        revision = result.revision
        if revision is None:
            return ExperimentalWorkflowChildRunEvidenceLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("found_evidence_revision_missing",),
            )
        invalid = validate_revision(
            revision,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            schema_identity=_EVIDENCE_SCHEMA,
        )
        if invalid is not None:
            return ExperimentalWorkflowChildRunEvidenceLoadResult(
                status=_load_status(invalid[0]),
                diagnostics=invalid[1],
            )
        try:
            evidence = self.evidence_codec.decode(revision.payload)
        except TypeError, ValueError:
            return ExperimentalWorkflowChildRunEvidenceLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("evidence_decode_failed",),
            )
        if evidence.attempt_identity != attempt_identity:
            return ExperimentalWorkflowChildRunEvidenceLoadResult(
                status=ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT,
                diagnostics=("evidence_attempt_mismatch",),
            )
        return ExperimentalWorkflowChildRunEvidenceLoadResult(
            status=ExperimentalWorkflowChildRunCoordinationLoadStatus.FOUND,
            diagnostics=(),
            evidence=evidence,
        )


def _retention_status(
    result: ClosedCommitResult,
) -> ExperimentalWorkflowChildRunCoordinationRetentionStatus:
    return {
        RevisionCommitStatus.COMMITTED: (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.RETAINED
        ),
        RevisionCommitStatus.IDEMPOTENT: (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.IDEMPOTENT
        ),
        RevisionCommitStatus.CONFLICT: (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.CONFLICT
        ),
        RevisionCommitStatus.INDETERMINATE: (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.INDETERMINATE
        ),
        RevisionCommitStatus.ERROR: (
            ExperimentalWorkflowChildRunCoordinationRetentionStatus.ERROR
        ),
    }[result.status]


def _load_status(
    status: RevisionReadStatus,
) -> ExperimentalWorkflowChildRunCoordinationLoadStatus:
    return {
        RevisionReadStatus.ABSENT: (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.ABSENT
        ),
        RevisionReadStatus.INCOMPATIBLE: (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.INCOMPATIBLE
        ),
        RevisionReadStatus.CORRUPT: (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.CORRUPT
        ),
        RevisionReadStatus.INDETERMINATE: (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.INDETERMINATE
        ),
        RevisionReadStatus.ERROR: (
            ExperimentalWorkflowChildRunCoordinationLoadStatus.ERROR
        ),
    }[status]


def _dispatch_stream(
    identity: ExperimentalWorkflowChildRunCreationRequestIdentity,
) -> str:
    return f"{_DISPATCH_STREAM_PREFIX}{identity.value}"


def _dispatch_revision(
    identity: ExperimentalWorkflowChildRunCreationRequestIdentity,
) -> str:
    return stable_identity(_DISPATCH_REVISION_DOMAIN, identity.value)


def _evidence_stream(
    identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
) -> str:
    return f"{_EVIDENCE_STREAM_PREFIX}{identity.value}"


def _evidence_revision(
    identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
) -> str:
    return stable_identity(_EVIDENCE_REVISION_DOMAIN, identity.value)


__all__ = ["ExperimentalAtomicRevisionChildRunCoordinationRepository"]
