"""Private terminal concrete record unions for child-run codecs."""

from __future__ import annotations

from typing import cast

from ..creation import (
    _CREATE_RESULT_TYPES,
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreatorDeploymentBinding,
)
from ..observation import (
    _OBSERVE_RESULT_TYPES,
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
)
from ..structure import (
    ChildRunAdmittedInput,
    ChildRunConflictObservation,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
)

type _ChildRunCreateRecord = (
    ChildRunCreated
    | ChildRunCreateExactExisting
    | ChildRunCreateConflict
    | ChildRunCreateRejected
    | ChildRunCreateIndeterminate
    | ChildRunCreateError
)
type _ChildRunObserveRecord = (
    ChildRunObservedExactExisting
    | ChildRunObservedAbsent
    | ChildRunObservedConflict
    | ChildRunObserveIndeterminate
    | ChildRunObserveError
)
type ChildRunRecord = (
    ChildRunCreatorDeploymentBinding
    | ChildRunAdmittedInput
    | ChildRunExportDeclaration
    | ChildRunRuntimeRelation
    | ChildRunConflictObservation
    | ChildRunCreateCommand
    | _ChildRunCreateRecord
    | ChildRunObserveQuery
    | _ChildRunObserveRecord
)

_CHILD_RUN_RECORD_TYPES = (
    ChildRunCreatorDeploymentBinding,
    ChildRunAdmittedInput,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
    ChildRunConflictObservation,
    ChildRunCreateCommand,
    *_CREATE_RESULT_TYPES,
    ChildRunObserveQuery,
    *_OBSERVE_RESULT_TYPES,
)


def require_child_run_record(value: object) -> ChildRunRecord:
    """Narrow one exact concrete record for private codec dispatch."""
    if type(value) not in _CHILD_RUN_RECORD_TYPES:
        raise TypeError("unsupported child-run record type")
    return cast(ChildRunRecord, value)


__all__: tuple[str, ...] = ()
