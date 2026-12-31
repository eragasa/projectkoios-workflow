"""Atomic revision-store adapter for child Workflow run creation evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256

from projectkoios.workflow.core.identities import stable_identity
from projectkoios.workflow.persistence import store as revisions
from projectkoios.workflow.runtime.child_workflow_run_creation import (
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationAttemptJsonCodec,
    ExperimentalWorkflowChildRunCreationAttemptLoadResult,
    ExperimentalWorkflowChildRunCreationAttemptRetentionResult,
    ExperimentalWorkflowChildRunCreationLoadStatus,
    ExperimentalWorkflowChildRunCreationObservation,
    ExperimentalWorkflowChildRunCreationObservationJsonCodec,
    ExperimentalWorkflowChildRunCreationObservationLoadResult,
    ExperimentalWorkflowChildRunCreationObservationRetentionResult,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunCreationRepository,
    ExperimentalWorkflowChildRunCreationRetentionStatus,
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

_ATTEMPT_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-attempt:1"
)
_OBSERVATION_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "creation-observation:1"
)
_ATTEMPT_STREAM_PREFIX = (
    "projectkoios.workflow.child-workflow-run-creation-attempt:1:"
)
_OBSERVATION_STREAM_PREFIX = (
    "projectkoios.workflow.child-workflow-run-creation-observation:1:"
)
_ATTEMPT_REVISION_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "creation-attempt-revision:1"
)
_OBSERVATION_REVISION_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "creation-observation-revision:1"
)
_READ_IDENTITY_DOMAIN = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-read:1"
)
_ObservationCodec = ExperimentalWorkflowChildRunCreationObservationJsonCodec
_ObservationRetentionResult = (
    ExperimentalWorkflowChildRunCreationObservationRetentionResult
)


@dataclass(frozen=True, slots=True)
class ExperimentalAtomicRevisionChildRunCreationRepository(
    ExperimentalWorkflowChildRunCreationRepository
):
    """Retain immutable creation attempts and observations in opaque streams."""

    store: revisions.AtomicRevisionStore
    _operations: revisions.BoundRevisionOperations = field(
        init=False, repr=False, compare=False
    )
    attempt_codec: ExperimentalWorkflowChildRunCreationAttemptJsonCodec = field(
        default_factory=ExperimentalWorkflowChildRunCreationAttemptJsonCodec
    )
    observation_codec: _ObservationCodec = field(
        default_factory=ExperimentalWorkflowChildRunCreationObservationJsonCodec
    )

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "_operations",
            revisions.AtomicRevisionStore.bind_operations(self=self.store),
        )
        if (
            type(self.attempt_codec)
            is not ExperimentalWorkflowChildRunCreationAttemptJsonCodec
        ):
            raise TypeError(
                "attempt_codec must be "
                "ExperimentalWorkflowChildRunCreationAttemptJsonCodec"
            )
        if (
            type(self.observation_codec)
            is not ExperimentalWorkflowChildRunCreationObservationJsonCodec
        ):
            raise TypeError(
                "observation_codec must be "
                "ExperimentalWorkflowChildRunCreationObservationJsonCodec"
            )

    def retain_attempt(
        self, attempt: ExperimentalWorkflowChildRunCreationAttempt
    ) -> ExperimentalWorkflowChildRunCreationAttemptRetentionResult:
        """Retain one immutable operation record."""
        if type(attempt) is not ExperimentalWorkflowChildRunCreationAttempt:
            raise TypeError(
                "attempt must be ExperimentalWorkflowChildRunCreationAttempt"
            )
        payload = self.attempt_codec.encode(attempt)
        candidate = Revision(
            stream_identity=_attempt_stream(attempt.operation_identity),
            revision_identity=_attempt_revision(attempt.operation_identity),
            predecessor_revision_identity=None,
            schema_identity=_ATTEMPT_SCHEMA,
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        result = commit_initial(
            operations=self._operations,
            candidate=candidate,
            idempotency_identity=attempt.operation_identity.value,
        )
        status = _retention_status(result)
        if status not in {
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT,
        }:
            return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
                status=status,
                diagnostics=result.diagnostics,
            )
        if result.revision != candidate:
            return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
                status=ExperimentalWorkflowChildRunCreationRetentionStatus.ERROR,
                diagnostics=("retained_attempt_revision_mismatch",),
            )
        return ExperimentalWorkflowChildRunCreationAttemptRetentionResult(
            status=status,
            diagnostics=(),
            attempt=attempt,
        )

    def load_attempt(
        self,
        operation_identity: (
            ExperimentalWorkflowChildRunCreationOperationIdentity
        ),
    ) -> ExperimentalWorkflowChildRunCreationAttemptLoadResult:
        """Load one exact immutable operation stream."""
        if (
            type(operation_identity)
            is not ExperimentalWorkflowChildRunCreationOperationIdentity
        ):
            raise TypeError(
                "operation_identity must be "
                "ExperimentalWorkflowChildRunCreationOperationIdentity"
            )
        stream_identity = _attempt_stream(operation_identity)
        revision_identity = _attempt_revision(operation_identity)
        result = read_explicit(
            operations=self._operations,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            request_identity_domain=_READ_IDENTITY_DOMAIN,
        )
        if result.status is not RevisionReadStatus.FOUND:
            return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
                status=_load_status(result.status),
                diagnostics=result.diagnostics,
            )
        revision = result.revision
        if revision is None:
            return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("found_attempt_revision_missing",),
            )
        validation = validate_revision(
            revision,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            schema_identity=_ATTEMPT_SCHEMA,
            mismatch_diagnostic="creation_revision_mismatch",
            incompatible_diagnostic="unsupported_creation_schema",
            content_diagnostic="creation_content_mismatch",
        )
        if validation is not None:
            return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
                status=_load_status(validation[0]),
                diagnostics=validation[1],
            )
        try:
            attempt = self.attempt_codec.decode(revision.payload)
        except TypeError, ValueError:
            return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("attempt_decode_failed",),
            )
        if attempt.operation_identity != operation_identity:
            return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("attempt_operation_identity_mismatch",),
            )
        return ExperimentalWorkflowChildRunCreationAttemptLoadResult(
            status=ExperimentalWorkflowChildRunCreationLoadStatus.FOUND,
            diagnostics=(),
            attempt=attempt,
        )

    def retain_observation(
        self, observation: ExperimentalWorkflowChildRunCreationObservation
    ) -> ExperimentalWorkflowChildRunCreationObservationRetentionResult:
        """Retain the sole immutable observation for one attempt."""
        if (
            type(observation)
            is not ExperimentalWorkflowChildRunCreationObservation
        ):
            raise TypeError(
                "observation must be "
                "ExperimentalWorkflowChildRunCreationObservation"
            )
        payload = self.observation_codec.encode(observation)
        candidate = Revision(
            stream_identity=_observation_stream(observation.attempt_identity),
            revision_identity=_observation_revision(
                observation.attempt_identity
            ),
            predecessor_revision_identity=None,
            schema_identity=_OBSERVATION_SCHEMA,
            content_identity=sha256(payload).hexdigest(),
            payload=payload,
        )
        result = commit_initial(
            operations=self._operations,
            candidate=candidate,
            idempotency_identity=observation.attempt_identity.value,
        )
        status = _retention_status(result)
        if status not in {
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED,
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT,
        }:
            return (
                ExperimentalWorkflowChildRunCreationObservationRetentionResult(
                    status=status,
                    diagnostics=result.diagnostics,
                )
            )
        if result.revision != candidate:
            return _ObservationRetentionResult(
                status=(
                    ExperimentalWorkflowChildRunCreationRetentionStatus.ERROR
                ),
                diagnostics=("retained_observation_revision_mismatch",),
            )
        return ExperimentalWorkflowChildRunCreationObservationRetentionResult(
            status=status,
            diagnostics=(),
            observation=observation,
        )

    def load_observation(
        self,
        attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ) -> ExperimentalWorkflowChildRunCreationObservationLoadResult:
        """Load one exact immutable observation stream."""
        if (
            type(attempt_identity)
            is not ExperimentalWorkflowChildRunCreationAttemptIdentity
        ):
            raise TypeError(
                "attempt_identity must be "
                "ExperimentalWorkflowChildRunCreationAttemptIdentity"
            )
        stream_identity = _observation_stream(attempt_identity)
        revision_identity = _observation_revision(attempt_identity)
        result = read_explicit(
            operations=self._operations,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            request_identity_domain=_READ_IDENTITY_DOMAIN,
        )
        if result.status is not RevisionReadStatus.FOUND:
            return ExperimentalWorkflowChildRunCreationObservationLoadResult(
                status=_load_status(result.status),
                diagnostics=result.diagnostics,
            )
        revision = result.revision
        if revision is None:
            return ExperimentalWorkflowChildRunCreationObservationLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("found_observation_revision_missing",),
            )
        validation = validate_revision(
            revision,
            stream_identity=stream_identity,
            revision_identity=revision_identity,
            schema_identity=_OBSERVATION_SCHEMA,
            mismatch_diagnostic="creation_revision_mismatch",
            incompatible_diagnostic="unsupported_creation_schema",
            content_diagnostic="creation_content_mismatch",
        )
        if validation is not None:
            return ExperimentalWorkflowChildRunCreationObservationLoadResult(
                status=_load_status(validation[0]),
                diagnostics=validation[1],
            )
        try:
            observation = self.observation_codec.decode(revision.payload)
        except TypeError, ValueError:
            return ExperimentalWorkflowChildRunCreationObservationLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("observation_decode_failed",),
            )
        if observation.attempt_identity != attempt_identity:
            return ExperimentalWorkflowChildRunCreationObservationLoadResult(
                status=ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT,
                diagnostics=("observation_attempt_identity_mismatch",),
            )
        return ExperimentalWorkflowChildRunCreationObservationLoadResult(
            status=ExperimentalWorkflowChildRunCreationLoadStatus.FOUND,
            diagnostics=(),
            observation=observation,
        )


def _retention_status(
    result: ClosedCommitResult,
) -> ExperimentalWorkflowChildRunCreationRetentionStatus:
    return {
        RevisionCommitStatus.COMMITTED: (
            ExperimentalWorkflowChildRunCreationRetentionStatus.RETAINED
        ),
        RevisionCommitStatus.IDEMPOTENT: (
            ExperimentalWorkflowChildRunCreationRetentionStatus.IDEMPOTENT
        ),
        RevisionCommitStatus.CONFLICT: (
            ExperimentalWorkflowChildRunCreationRetentionStatus.CONFLICT
        ),
        RevisionCommitStatus.INDETERMINATE: (
            ExperimentalWorkflowChildRunCreationRetentionStatus.INDETERMINATE
        ),
        RevisionCommitStatus.ERROR: (
            ExperimentalWorkflowChildRunCreationRetentionStatus.ERROR
        ),
    }[result.status]


def _load_status(
    status: RevisionReadStatus,
) -> ExperimentalWorkflowChildRunCreationLoadStatus:
    return {
        RevisionReadStatus.ABSENT: (
            ExperimentalWorkflowChildRunCreationLoadStatus.ABSENT
        ),
        RevisionReadStatus.INCOMPATIBLE: (
            ExperimentalWorkflowChildRunCreationLoadStatus.INCOMPATIBLE
        ),
        RevisionReadStatus.CORRUPT: (
            ExperimentalWorkflowChildRunCreationLoadStatus.CORRUPT
        ),
        RevisionReadStatus.INDETERMINATE: (
            ExperimentalWorkflowChildRunCreationLoadStatus.INDETERMINATE
        ),
        RevisionReadStatus.ERROR: (
            ExperimentalWorkflowChildRunCreationLoadStatus.ERROR
        ),
    }[status]


def _attempt_stream(
    operation_identity: ExperimentalWorkflowChildRunCreationOperationIdentity,
) -> str:
    return f"{_ATTEMPT_STREAM_PREFIX}{operation_identity.value}"


def _attempt_revision(
    operation_identity: ExperimentalWorkflowChildRunCreationOperationIdentity,
) -> str:
    return stable_identity(_ATTEMPT_REVISION_DOMAIN, operation_identity.value)


def _observation_stream(
    attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
) -> str:
    return f"{_OBSERVATION_STREAM_PREFIX}{attempt_identity.value}"


def _observation_revision(
    attempt_identity: ExperimentalWorkflowChildRunCreationAttemptIdentity,
) -> str:
    return stable_identity(_OBSERVATION_REVISION_DOMAIN, attempt_identity.value)


__all__ = ["ExperimentalAtomicRevisionChildRunCreationRepository"]
