"""Query-only observation records and nominal observer port for child runs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import ClassVar, cast

from .._candidate_no_pickle import CandidateNoPickle
from ..identities import (
    WorkflowChildRegistryObserverAuthorityIdentity,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunObserveQueryIdentity,
    WorkflowChildRunObserveResultIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
)
from ._identity_values import observe_identity_value, query_identity_value
from ._port_sealing import _ChildPortMeta
from ._validation import (
    require_exact_type,
    require_optional_exact_type,
    validate_codes,
    validate_contract_version,
)
from .structure import (
    ChildRunConflictObservation,
    ChildRunRuntimeRelation,
    _conflicts_demonstrable,
    _validate_conflicts,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveQuery(CandidateNoPickle):
    """Carry one exact query-only child-registry observation request."""

    identity: WorkflowChildRunObserveQueryIdentity = field(init=False)
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    expected_child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    expected_child_execution_plan_identity: WorkflowExecutionPlanIdentity
    registry_observer_authority_identity: WorkflowChildRegistryObserverAuthorityIdentity
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    requested_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity | None
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.creation_request_identity,
            WorkflowChildRunCreationRequestIdentity,
            "creation_request_identity",
        )
        require_exact_type(
            self.preallocated_child_target_identity,
            WorkflowChildRunTargetIdentity,
            "preallocated_child_target_identity",
        )
        require_exact_type(
            self.expected_child_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "expected_child_definition_revision_identity",
        )
        require_exact_type(
            self.expected_child_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "expected_child_execution_plan_identity",
        )
        require_exact_type(
            self.registry_observer_authority_identity,
            WorkflowChildRegistryObserverAuthorityIdentity,
            "registry_observer_authority_identity",
        )
        require_exact_type(
            self.registry_source_identity,
            WorkflowChildRegistrySourceIdentity,
            "registry_source_identity",
        )
        require_optional_exact_type(
            self.requested_registry_snapshot_identity,
            WorkflowChildRegistrySnapshotIdentity,
            "requested_registry_snapshot_identity",
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunObserveQueryIdentity(
                query_identity_value(
                    creation_request_identity=self.creation_request_identity,
                    preallocated_child_target_identity=(
                        self.preallocated_child_target_identity
                    ),
                    expected_child_definition_revision_identity=(
                        self.expected_child_definition_revision_identity
                    ),
                    expected_child_execution_plan_identity=(
                        self.expected_child_execution_plan_identity
                    ),
                    registry_observer_authority_identity=(
                        self.registry_observer_authority_identity
                    ),
                    registry_source_identity=self.registry_source_identity,
                    requested_registry_snapshot_identity=(
                        self.requested_registry_snapshot_identity
                    ),
                    contract_version=self.contract_version,
                )
            ),
        )


_OBSERVE_RESULT_TYPES_READY = False


class ChildRunObserveResult(CandidateNoPickle, ABC):
    """Nominal closed base for query-only child observation outcomes."""

    __slots__ = ()
    identity: WorkflowChildRunObserveResultIdentity
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if _OBSERVE_RESULT_TYPES_READY:
            raise TypeError("child-run observe result variants are closed")

    @classmethod
    @abstractmethod
    def _variant(cls) -> str:
        """Return the exact private result discriminant."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObservedExactExisting(ChildRunObserveResult):
    identity: WorkflowChildRunObserveResultIdentity = field(init=False)
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    relation: ChildRunRuntimeRelation
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_OBSERVED_EXACT_EXISTING"

    def __post_init__(self) -> None:
        _validate_observe_common(self)
        require_exact_type(self.relation, ChildRunRuntimeRelation, "relation")
        _validate_observation_fields(self)
        _set_observe_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObservedAbsent(ChildRunObserveResult):
    identity: WorkflowChildRunObserveResultIdentity = field(init=False)
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_OBSERVED_ABSENT"

    def __post_init__(self) -> None:
        _validate_observe_common(self)
        _validate_observation_fields(self)
        _set_observe_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObservedConflict(ChildRunObserveResult):
    identity: WorkflowChildRunObserveResultIdentity = field(init=False)
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    conflicts: tuple[ChildRunConflictObservation, ...]
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_OBSERVED_CONFLICT"

    def __post_init__(self) -> None:
        _validate_observe_common(self)
        _validate_conflicts(self.conflicts)
        _validate_observation_fields(self)
        _set_observe_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveIndeterminate(ChildRunObserveResult):
    identity: WorkflowChildRunObserveResultIdentity = field(init=False)
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_OBSERVE_INDETERMINATE"

    def __post_init__(self) -> None:
        _validate_observe_common(self)
        _validate_observation_fields(self)
        _set_observe_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveError(ChildRunObserveResult):
    identity: WorkflowChildRunObserveResultIdentity = field(init=False)
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    failure_codes: tuple[str, ...]
    registry_source_identity: WorkflowChildRegistrySourceIdentity | None
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity | None
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity | None
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_OBSERVE_ERROR"

    def __post_init__(self) -> None:
        _validate_observe_common(self)
        validate_codes(self.failure_codes, "failure_codes")
        require_optional_exact_type(
            self.registry_source_identity,
            WorkflowChildRegistrySourceIdentity,
            "registry_source_identity",
        )
        require_optional_exact_type(
            self.observed_registry_snapshot_identity,
            WorkflowChildRegistrySnapshotIdentity,
            "observed_registry_snapshot_identity",
        )
        require_optional_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        present = (
            self.registry_source_identity is not None,
            self.observed_registry_snapshot_identity is not None,
            self.observation_reference_identity is not None,
        )
        if any(present) and not all(present):
            raise ValueError("observe error observation fields must be all or none")
        _set_observe_result_identity(self)


_OBSERVE_RESULT_TYPES = (
    ChildRunObservedExactExisting,
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObserveIndeterminate,
    ChildRunObserveError,
)
_OBSERVE_RESULT_TYPES_READY = True

type ChildRunObserveOutcome = (
    ChildRunObservedExactExisting
    | ChildRunObservedAbsent
    | ChildRunObservedConflict
    | ChildRunObserveIndeterminate
    | ChildRunObserveError
)
type _ObserveResultValue = ChildRunObserveOutcome


def narrow_child_run_observe_result(
    *, result: ChildRunObserveResult
) -> ChildRunObserveOutcome:
    """Narrow one exact observer return to the closed static outcome union."""
    if type(result) not in _OBSERVE_RESULT_TYPES:
        raise TypeError("unsupported child-run observe result type")
    return cast(ChildRunObserveOutcome, result)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveResults(CandidateNoPickle):
    """Construct exact observation outcomes bound to one validated query."""

    query: ChildRunObserveQuery

    def __post_init__(self) -> None:
        require_exact_type(self.query, ChildRunObserveQuery, "query")

    def exact_existing(
        self,
        *,
        relation: ChildRunRuntimeRelation,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedExactExisting:
        require_exact_type(relation, ChildRunRuntimeRelation, "relation")
        _validate_observed_snapshot(
            query=self.query,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _validate_relation_against_query(relation, self.query)
        return ChildRunObservedExactExisting(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            relation=relation,
            registry_source_identity=self.query.registry_source_identity,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.query.contract_version,
        )

    def absent(
        self,
        *,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedAbsent:
        _validate_observed_snapshot(
            query=self.query,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunObservedAbsent(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            registry_source_identity=self.query.registry_source_identity,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.query.contract_version,
        )

    def conflict(
        self,
        *,
        conflicts: tuple[ChildRunConflictObservation, ...],
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObservedConflict:
        _validate_conflicts(conflicts)
        _validate_observed_snapshot(
            query=self.query,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        if not _conflicts_demonstrable(
            conflicts,
            expected_definition_identity=(
                self.query.expected_child_definition_revision_identity
            ),
            expected_plan_identity=self.query.expected_child_execution_plan_identity,
        ):
            raise ValueError("observed conflicts are not demonstrable against query")
        return ChildRunObservedConflict(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            conflicts=conflicts,
            registry_source_identity=self.query.registry_source_identity,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.query.contract_version,
        )

    def indeterminate(
        self,
        *,
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObserveIndeterminate:
        _validate_observed_snapshot(
            query=self.query,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunObserveIndeterminate(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            registry_source_identity=self.query.registry_source_identity,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.query.contract_version,
        )

    def error(self, *, failure_codes: tuple[str, ...]) -> ChildRunObserveError:
        validate_codes(failure_codes, "failure_codes")
        return ChildRunObserveError(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            failure_codes=failure_codes,
            registry_source_identity=None,
            observed_registry_snapshot_identity=None,
            observation_reference_identity=None,
            contract_version=self.query.contract_version,
        )

    def error_with_observation(
        self,
        *,
        failure_codes: tuple[str, ...],
        observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunObserveError:
        validate_codes(failure_codes, "failure_codes")
        _validate_observed_snapshot(
            query=self.query,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunObserveError(
            query_identity=self.query.identity,
            creation_request_identity=self.query.creation_request_identity,
            preallocated_child_target_identity=(
                self.query.preallocated_child_target_identity
            ),
            failure_codes=failure_codes,
            registry_source_identity=self.query.registry_source_identity,
            observed_registry_snapshot_identity=(observed_registry_snapshot_identity),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.query.contract_version,
        )


class ChildRunRegistryObserver(CandidateNoPickle, ABC, metaclass=_ChildPortMeta):
    """Runtime-enforced query-only child-registry observation entry point."""

    __slots__ = ()
    _child_port_base: ClassVar[bool] = True
    _child_port_template: ClassVar[str] = "observe"
    _child_port_required: ClassVar[tuple[str, ...]] = ("_observe",)

    def observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
        """Validate, invoke once, and exactly correlate one observation."""
        require_exact_type(query, ChildRunObserveQuery, "query")
        result = self._observe(query=query)
        if type(result) not in _OBSERVE_RESULT_TYPES:
            raise TypeError("observer returned an unsupported result type")
        _validate_observe_correlation(query, result)
        return result

    @abstractmethod
    def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
        """Implement one owner query-only registry observation."""
        raise NotImplementedError


def _validate_observed_snapshot(
    *,
    query: ChildRunObserveQuery,
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity,
) -> None:
    require_exact_type(
        observed_registry_snapshot_identity,
        WorkflowChildRegistrySnapshotIdentity,
        "observed_registry_snapshot_identity",
    )
    if (
        query.requested_registry_snapshot_identity is not None
        and observed_registry_snapshot_identity
        != query.requested_registry_snapshot_identity
    ):
        raise ValueError("observed registry snapshot differs from requested snapshot")


def _validate_observe_common(value: ChildRunObserveResult) -> None:
    require_exact_type(
        value.query_identity,
        WorkflowChildRunObserveQueryIdentity,
        "query_identity",
    )
    require_exact_type(
        value.creation_request_identity,
        WorkflowChildRunCreationRequestIdentity,
        "creation_request_identity",
    )
    require_exact_type(
        value.preallocated_child_target_identity,
        WorkflowChildRunTargetIdentity,
        "preallocated_child_target_identity",
    )
    validate_contract_version(value.contract_version)


def _validate_observation_fields(
    value: ChildRunObservedExactExisting
    | ChildRunObservedAbsent
    | ChildRunObservedConflict
    | ChildRunObserveIndeterminate,
) -> None:
    require_exact_type(
        value.registry_source_identity,
        WorkflowChildRegistrySourceIdentity,
        "registry_source_identity",
    )
    require_exact_type(
        value.observed_registry_snapshot_identity,
        WorkflowChildRegistrySnapshotIdentity,
        "observed_registry_snapshot_identity",
    )
    require_exact_type(
        value.observation_reference_identity,
        WorkflowRetainedObservationReferenceIdentity,
        "observation_reference_identity",
    )


def _set_observe_result_identity(value: ChildRunObserveOutcome) -> None:
    relation_identity = (
        value.relation.identity
        if type(value) is ChildRunObservedExactExisting
        else None
    )
    conflict_identities = (
        tuple(item.identity for item in value.conflicts)
        if type(value) is ChildRunObservedConflict
        else ()
    )
    failure_codes = value.failure_codes if type(value) is ChildRunObserveError else ()
    object.__setattr__(
        value,
        "identity",
        WorkflowChildRunObserveResultIdentity(
            observe_identity_value(
                record_type=value._variant(),
                query_identity=value.query_identity,
                creation_request_identity=value.creation_request_identity,
                preallocated_child_target_identity=(
                    value.preallocated_child_target_identity
                ),
                relation_identity=relation_identity,
                conflict_identities=conflict_identities,
                failure_codes=failure_codes,
                registry_source_identity=value.registry_source_identity,
                observed_registry_snapshot_identity=(
                    value.observed_registry_snapshot_identity
                ),
                observation_reference_identity=(value.observation_reference_identity),
                contract_version=value.contract_version,
            )
        ),
    )


def _validate_relation_against_query(
    relation: ChildRunRuntimeRelation, query: ChildRunObserveQuery
) -> None:
    if (
        relation.creation_request_identity != query.creation_request_identity
        or relation.preallocated_child_target_identity
        != query.preallocated_child_target_identity
        or relation.child_definition_revision_identity
        != query.expected_child_definition_revision_identity
        or relation.child_execution_plan_identity
        != query.expected_child_execution_plan_identity
        or relation.contract_version != query.contract_version
    ):
        raise ValueError("child runtime relation differs from observe query")


def _validate_observe_correlation(
    query: ChildRunObserveQuery, result: ChildRunObserveResult
) -> None:
    if (
        result.query_identity != query.identity
        or result.creation_request_identity != query.creation_request_identity
        or result.preallocated_child_target_identity
        != query.preallocated_child_target_identity
        or result.contract_version != query.contract_version
    ):
        raise ValueError("observe result correlation differs from query")
    if type(result) is ChildRunObserveError:
        if result.registry_source_identity is None:
            return
        source = result.registry_source_identity
        snapshot = result.observed_registry_snapshot_identity
    else:
        assert isinstance(
            result,
            (
                ChildRunObservedExactExisting,
                ChildRunObservedAbsent,
                ChildRunObservedConflict,
                ChildRunObserveIndeterminate,
            ),
        )
        source = result.registry_source_identity
        snapshot = result.observed_registry_snapshot_identity
    if source != query.registry_source_identity:
        raise ValueError("observe result registry source differs from query")
    if (
        query.requested_registry_snapshot_identity is not None
        and snapshot != query.requested_registry_snapshot_identity
    ):
        raise ValueError("observed registry snapshot differs from requested snapshot")
    if type(result) is ChildRunObservedExactExisting:
        _validate_relation_against_query(result.relation, query)
    elif type(result) is ChildRunObservedConflict and not _conflicts_demonstrable(
        result.conflicts,
        expected_definition_identity=(
            query.expected_child_definition_revision_identity
        ),
        expected_plan_identity=query.expected_child_execution_plan_identity,
    ):
        raise ValueError("observed conflicts are not demonstrable against query")


# Private full-record codec support.

__all__: tuple[str, ...] = ()
