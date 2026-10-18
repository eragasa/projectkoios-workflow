"""Narrow immutable child Workflow run DTOs and nominal owner ports."""

from __future__ import annotations

import inspect
from abc import ABC, ABCMeta, abstractmethod
from dataclasses import InitVar, dataclass, field
from types import FunctionType, MappingProxyType
from typing import (
    ClassVar,
    Literal,
    TypedDict,
    cast,
    overload,
)

from ._child_run_serialization import canonical_semantic_bytes, content_identity_value
from ._child_run_validation import (
    MAX_CHILD_CONFLICTS,
    MAX_CHILD_EXPORT_DECLARATIONS,
    MAX_CHILD_INPUT_ADMISSIONS,
    JsonObject,
    JsonValue,
    require_exact_tuple,
    require_exact_type,
    require_optional_exact_type,
    require_sorted,
    require_unique,
    validate_codes,
    validate_contract_version,
    validate_ordinal,
    validate_role,
)
from .definitions import WorkflowDefinition, WorkflowTaskPortKind
from .identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildCreatorAuthorityIdentity,
    WorkflowChildCreatorDeploymentBindingIdentity,
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildInputAdmissionIdentity,
    WorkflowChildRegistryObserverAuthorityIdentity,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowChildRunConflictObservationIdentity,
    WorkflowChildRunCreateCommandIdentity,
    WorkflowChildRunCreateResultIdentity,
    WorkflowChildRunCreationDispatchIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunExportDeclarationIdentity,
    WorkflowChildRunObserveQueryIdentity,
    WorkflowChildRunObserveResultIdentity,
    WorkflowChildRunRuntimeRelationIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDeploymentIdentity,
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowIntegrationManifestIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowTaskPayloadContractIdentity,
    WorkflowTaskPortDeclarationIdentity,
    WorkflowWorkerEnvironmentIdentity,
)
from .payloads import WorkflowDomainPayloadReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreatorDeploymentBinding:
    """Content-bind one creator implementation to its deployment context."""

    identity: WorkflowChildCreatorDeploymentBindingIdentity = field(init=False)
    creator_implementation_identity: WorkflowChildCreatorImplementationIdentity
    creator_manifest_identity: WorkflowIntegrationManifestIdentity
    deployment_identity: WorkflowDeploymentIdentity
    worker_environment_identity: WorkflowWorkerEnvironmentIdentity
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.creator_implementation_identity,
            WorkflowChildCreatorImplementationIdentity,
            "creator_implementation_identity",
        )
        require_exact_type(
            self.creator_manifest_identity,
            WorkflowIntegrationManifestIdentity,
            "creator_manifest_identity",
        )
        require_exact_type(
            self.deployment_identity,
            WorkflowDeploymentIdentity,
            "deployment_identity",
        )
        require_exact_type(
            self.worker_environment_identity,
            WorkflowWorkerEnvironmentIdentity,
            "worker_environment_identity",
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildCreatorDeploymentBindingIdentity(
                _identity(
                    "CHILD_CREATOR_DEPLOYMENT_BINDING",
                    _binding_fields(self),
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunAdmittedInput:
    """Retain one exact admitted six-field child input reference."""

    identity: WorkflowChildInputAdmissionIdentity = field(init=False)
    port_declaration_identity: WorkflowTaskPortDeclarationIdentity
    role: str
    ordinal: int
    kind: WorkflowTaskPortKind
    payload_reference_identity: WorkflowDomainPayloadReferenceIdentity
    payload_reference: WorkflowDomainPayloadReference
    provenance_identity: WorkflowAdmissionProvenanceIdentity
    admission_evidence_identity: WorkflowAdmissionEvidenceIdentity
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.port_declaration_identity,
            WorkflowTaskPortDeclarationIdentity,
            "port_declaration_identity",
        )
        require_exact_type(
            self.payload_reference_identity,
            WorkflowDomainPayloadReferenceIdentity,
            "payload_reference_identity",
        )
        require_exact_type(
            self.payload_reference,
            WorkflowDomainPayloadReference,
            "payload_reference",
        )
        require_exact_type(
            self.provenance_identity,
            WorkflowAdmissionProvenanceIdentity,
            "provenance_identity",
        )
        require_exact_type(
            self.admission_evidence_identity,
            WorkflowAdmissionEvidenceIdentity,
            "admission_evidence_identity",
        )
        validate_role(self.role)
        validate_ordinal(self.ordinal)
        require_exact_type(self.kind, WorkflowTaskPortKind, "kind")
        validate_contract_version(self.contract_version)
        if self.payload_reference.identity != self.payload_reference_identity:
            raise ValueError("payload reference identity differs from reference")
        object.__setattr__(
            self,
            "identity",
            WorkflowChildInputAdmissionIdentity(
                _identity("CHILD_INPUT_ADMISSION", _admission_fields(self))
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunExportDeclaration:
    """Declare one exact potential structural child output."""

    identity: WorkflowChildRunExportDeclarationIdentity = field(init=False)
    port_declaration_identity: WorkflowTaskPortDeclarationIdentity
    role: str
    kind: WorkflowTaskPortKind
    payload_contract_identity: WorkflowTaskPayloadContractIdentity
    minimum_count: int
    maximum_count: int
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.port_declaration_identity,
            WorkflowTaskPortDeclarationIdentity,
            "port_declaration_identity",
        )
        require_exact_type(
            self.payload_contract_identity,
            WorkflowTaskPayloadContractIdentity,
            "payload_contract_identity",
        )
        validate_role(self.role)
        require_exact_type(self.kind, WorkflowTaskPortKind, "kind")
        validate_ordinal(self.minimum_count, "minimum_count")
        validate_ordinal(self.maximum_count, "maximum_count")
        if self.maximum_count == 0 or self.minimum_count > self.maximum_count:
            raise ValueError("export declaration count bounds are invalid")
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunExportDeclarationIdentity(
                _identity("CHILD_RUN_EXPORT_DECLARATION", _export_fields(self))
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunRuntimeRelation:
    """Retain one exact structural relation to an actual child runtime."""

    identity: WorkflowChildRunRuntimeRelationIdentity = field(init=False)
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    actual_child_run_identity: WorkflowRunIdentity
    actual_child_net_instance_identity: WorkflowNetInstanceIdentity
    child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    child_subject_identity: WorkflowSubjectIdentity
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.creation_request_identity,
            WorkflowChildRunCreationRequestIdentity,
            "creation_request_identity",
        )
        require_exact_type(
            self.parent_workflow_run_identity,
            WorkflowRunIdentity,
            "parent_workflow_run_identity",
        )
        require_exact_type(
            self.parent_task_invocation_identity,
            WorkflowTaskInvocationIdentity,
            "parent_task_invocation_identity",
        )
        require_exact_type(
            self.parent_task_occurrence_identity,
            WorkflowTaskOccurrenceIdentity,
            "parent_task_occurrence_identity",
        )
        require_exact_type(
            self.preallocated_child_target_identity,
            WorkflowChildRunTargetIdentity,
            "preallocated_child_target_identity",
        )
        require_exact_type(
            self.actual_child_run_identity,
            WorkflowRunIdentity,
            "actual_child_run_identity",
        )
        require_exact_type(
            self.actual_child_net_instance_identity,
            WorkflowNetInstanceIdentity,
            "actual_child_net_instance_identity",
        )
        require_exact_type(
            self.child_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "child_definition_revision_identity",
        )
        require_exact_type(
            self.child_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "child_execution_plan_identity",
        )
        require_exact_type(
            self.child_subject_identity,
            WorkflowSubjectIdentity,
            "child_subject_identity",
        )
        validate_contract_version(self.contract_version)
        if self.parent_workflow_run_identity == self.actual_child_run_identity:
            raise ValueError("parent and actual child run identities must differ")
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunRuntimeRelationIdentity(
                _identity("CHILD_RUN_RUNTIME_RELATION", _relation_fields(self))
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunConflictObservation:
    """Retain one bounded partial observation relevant to a target conflict."""

    identity: WorkflowChildRunConflictObservationIdentity = field(init=False)
    observed_child_run_identity: WorkflowRunIdentity | None
    observed_child_net_instance_identity: WorkflowNetInstanceIdentity | None
    observed_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity | None
    observed_execution_plan_identity: WorkflowExecutionPlanIdentity | None
    contract_version: str

    def __post_init__(self) -> None:
        require_optional_exact_type(
            self.observed_child_run_identity,
            WorkflowRunIdentity,
            "observed_child_run_identity",
        )
        require_optional_exact_type(
            self.observed_child_net_instance_identity,
            WorkflowNetInstanceIdentity,
            "observed_child_net_instance_identity",
        )
        require_optional_exact_type(
            self.observed_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "observed_definition_revision_identity",
        )
        require_optional_exact_type(
            self.observed_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "observed_execution_plan_identity",
        )
        if all(
            value is None
            for value in (
                self.observed_child_run_identity,
                self.observed_child_net_instance_identity,
                self.observed_definition_revision_identity,
                self.observed_execution_plan_identity,
            )
        ):
            raise ValueError("conflict observation must contain at least one field")
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunConflictObservationIdentity(
                _identity("CHILD_RUN_CONFLICT_OBSERVATION", _conflict_fields(self))
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateCommand:
    """Carry one exact bounded command to a child-run creator."""

    identity: WorkflowChildRunCreateCommandIdentity = field(init=False)
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    child_subject_identity: WorkflowSubjectIdentity
    admitted_inputs: tuple[ChildRunAdmittedInput, ...]
    export_declarations: tuple[ChildRunExportDeclaration, ...]
    creator_authority_identity: WorkflowChildCreatorAuthorityIdentity
    creator_manifest_identity: WorkflowIntegrationManifestIdentity
    creator_deployment_binding_identity: WorkflowChildCreatorDeploymentBindingIdentity
    contract_version: str
    child_definition: InitVar[WorkflowDefinition]
    creator_deployment_binding: InitVar[ChildRunCreatorDeploymentBinding]

    def __post_init__(
        self,
        child_definition: WorkflowDefinition,
        creator_deployment_binding: ChildRunCreatorDeploymentBinding,
    ) -> None:
        require_exact_type(
            self.creation_dispatch_identity,
            WorkflowChildRunCreationDispatchIdentity,
            "creation_dispatch_identity",
        )
        require_exact_type(
            self.creation_request_identity,
            WorkflowChildRunCreationRequestIdentity,
            "creation_request_identity",
        )
        require_exact_type(
            self.parent_workflow_run_identity,
            WorkflowRunIdentity,
            "parent_workflow_run_identity",
        )
        require_exact_type(
            self.parent_task_invocation_identity,
            WorkflowTaskInvocationIdentity,
            "parent_task_invocation_identity",
        )
        require_exact_type(
            self.parent_task_occurrence_identity,
            WorkflowTaskOccurrenceIdentity,
            "parent_task_occurrence_identity",
        )
        require_exact_type(
            self.preallocated_child_target_identity,
            WorkflowChildRunTargetIdentity,
            "preallocated_child_target_identity",
        )
        require_exact_type(
            self.child_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "child_definition_revision_identity",
        )
        require_exact_type(
            self.child_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "child_execution_plan_identity",
        )
        require_exact_type(
            self.child_subject_identity,
            WorkflowSubjectIdentity,
            "child_subject_identity",
        )
        require_exact_type(
            self.creator_authority_identity,
            WorkflowChildCreatorAuthorityIdentity,
            "creator_authority_identity",
        )
        require_exact_type(
            self.creator_manifest_identity,
            WorkflowIntegrationManifestIdentity,
            "creator_manifest_identity",
        )
        require_exact_type(
            self.creator_deployment_binding_identity,
            WorkflowChildCreatorDeploymentBindingIdentity,
            "creator_deployment_binding_identity",
        )
        validate_contract_version(self.contract_version)
        definition = require_exact_type(
            child_definition, WorkflowDefinition, "child_definition"
        )
        binding = require_exact_type(
            creator_deployment_binding,
            ChildRunCreatorDeploymentBinding,
            "creator_deployment_binding",
        )
        if definition.revision_identity != self.child_definition_revision_identity:
            raise ValueError("child definition revision differs from command")
        if definition.contract_version != self.contract_version:
            raise ValueError("child definition contract version differs from command")
        if binding.contract_version != self.contract_version:
            raise ValueError("creator binding contract version differs from command")
        if binding.identity != self.creator_deployment_binding_identity:
            raise ValueError("creator deployment binding differs from command")
        if binding.creator_manifest_identity != self.creator_manifest_identity:
            raise ValueError("creator manifest differs from deployment binding")
        _validate_admissions(self.admitted_inputs, definition, self.contract_version)
        _validate_exports(self.export_declarations, definition, self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunCreateCommandIdentity(
                _identity("CHILD_RUN_CREATE_COMMAND", _command_fields(self))
            ),
        )


_CREATE_RESULT_TYPES_READY = False


class ChildRunCreateResult(ABC):
    """Nominal closed base for child-run create outcomes."""

    __slots__ = ()
    identity: WorkflowChildRunCreateResultIdentity
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if _CREATE_RESULT_TYPES_READY:
            raise TypeError("child-run create result variants are closed")

    @classmethod
    @abstractmethod
    def _variant(cls) -> str:
        """Return the exact private result discriminant."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreated(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    relation: ChildRunRuntimeRelation
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATED"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        require_exact_type(self.relation, ChildRunRuntimeRelation, "relation")
        require_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateExactExisting(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    relation: ChildRunRuntimeRelation
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATE_EXACT_EXISTING"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        require_exact_type(self.relation, ChildRunRuntimeRelation, "relation")
        require_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateConflict(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    conflicts: tuple[ChildRunConflictObservation, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATE_CONFLICT"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        _validate_conflicts(self.conflicts)
        require_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateRejected(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    reason_codes: tuple[str, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATE_REJECTED"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        validate_codes(self.reason_codes, "reason_codes")
        require_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateIndeterminate(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATE_INDETERMINATE"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        require_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateError(ChildRunCreateResult):
    identity: WorkflowChildRunCreateResultIdentity = field(init=False)
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    failure_codes: tuple[str, ...]
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity | None
    contract_version: str

    @classmethod
    def _variant(cls) -> str:
        return "CHILD_RUN_CREATE_ERROR"

    def __post_init__(self) -> None:
        _validate_create_common(self)
        validate_codes(self.failure_codes, "failure_codes")
        require_optional_exact_type(
            self.observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        _set_create_result_identity(self)


_CREATE_RESULT_TYPES = (
    ChildRunCreated,
    ChildRunCreateExactExisting,
    ChildRunCreateConflict,
    ChildRunCreateRejected,
    ChildRunCreateIndeterminate,
    ChildRunCreateError,
)
_CREATE_RESULT_TYPES_READY = True


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunObserveQuery:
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
                _identity("CHILD_RUN_OBSERVE_QUERY", _query_fields(self))
            ),
        )


_OBSERVE_RESULT_TYPES_READY = False


class ChildRunObserveResult(ABC):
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


def _validate_hook_shape(value: object, name: str, keyword: str) -> None:
    if type(value) is not FunctionType:
        raise TypeError(f"{name} must be an ordinary instance method")
    parameters = tuple(inspect.signature(value).parameters.values())
    if (
        len(parameters) != 2
        or parameters[0].name != "self"
        or parameters[0].kind is not inspect.Parameter.POSITIONAL_OR_KEYWORD
        or parameters[0].default is not inspect.Parameter.empty
        or parameters[1].name != keyword
        or parameters[1].kind is not inspect.Parameter.KEYWORD_ONLY
        or parameters[1].default is not inspect.Parameter.empty
    ):
        raise TypeError(f"{name} has an invalid method signature")


def _validate_binding_property_shape(value: object) -> None:
    if type(value) is not property:
        raise TypeError("deployment_binding must be an exact property")
    if value.fget is None or value.fset is not None or value.fdel is not None:
        raise TypeError("deployment_binding must be a read-only property")
    if type(value.fget) is not FunctionType:
        raise TypeError("deployment_binding getter must be an ordinary function")
    parameters = tuple(inspect.signature(value.fget).parameters.values())
    if (
        len(parameters) != 1
        or parameters[0].name != "self"
        or parameters[0].kind is not inspect.Parameter.POSITIONAL_OR_KEYWORD
        or parameters[0].default is not inspect.Parameter.empty
    ):
        raise TypeError("deployment_binding getter has an invalid signature")


class _ChildPortMeta(ABCMeta):
    """Admit one exact implementation namespace, then seal the class."""

    def __new__(
        mcls,
        name: str,
        bases: tuple[type[object], ...],
        namespace: dict[str, object],
        **kwargs: object,
    ) -> _ChildPortMeta:
        if any(bool(base.__dict__.get("_child_port_final", False)) for base in bases):
            raise TypeError("concrete child-run port classes are final")
        direct_bases = [
            base for base in bases if bool(base.__dict__.get("_child_port_base", False))
        ]
        if direct_bases:
            if len(direct_bases) != 1 or len(bases) != 1:
                raise TypeError("child-run ports require one direct nominal base")
            base = direct_bases[0]
            template = base.__dict__["_child_port_template"]
            required = base.__dict__["_child_port_required"]
            assert type(template) is str
            assert type(required) is tuple
            if template in namespace:
                raise TypeError("child-run port template method is final")
            allowed_names = {
                "__annotations__",
                "__doc__",
                "__firstlineno__",
                "__module__",
                "__qualname__",
                "__slots__",
                "__static_attributes__",
                *required,
            }
            if set(namespace) - allowed_names or not set(required) <= set(namespace):
                raise TypeError("concrete child-run port namespace differs")
            annotations = namespace.get("__annotations__", {})
            if type(annotations) is not dict or annotations:
                raise TypeError("concrete child-run port annotations must be empty")
            if namespace.get("__slots__") != ():
                raise TypeError("concrete child-run ports require __slots__ = ()")
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        if direct_bases:
            if inspect.isabstract(cls):
                raise TypeError("concrete child-run port retains abstract members")
            required_names = direct_bases[0].__dict__["_child_port_required"]
            assert type(required_names) is tuple
            for member in required_names:
                raw = cls.__dict__[member]
                if member == "deployment_binding":
                    _validate_binding_property_shape(raw)
                else:
                    parameter = "command" if member == "_create" else "query"
                    _validate_hook_shape(raw, member, parameter)
            type.__setattr__(cls, "_child_port_final", True)
        annotations = dict(getattr(cls, "__annotations__", {}))
        type.__setattr__(cls, "__annotations__", MappingProxyType(annotations))
        type.__setattr__(cls, "_child_port_sealed", True)
        return cls

    def __setattr__(cls, name: str, value: object) -> None:
        if bool(cls.__dict__.get("_child_port_sealed", False)):
            raise TypeError("child-run port classes are sealed")
        super().__setattr__(name, value)

    def __delattr__(cls, name: str) -> None:
        if bool(cls.__dict__.get("_child_port_sealed", False)):
            raise TypeError("child-run port classes are sealed")
        super().__delattr__(name)


class ChildRunCreator(ABC, metaclass=_ChildPortMeta):
    """Runtime-enforced entry point for one owner child-run creator."""

    __slots__ = ()
    _child_port_base: ClassVar[bool] = True
    _child_port_template: ClassVar[str] = "create"
    _child_port_required: ClassVar[tuple[str, ...]] = (
        "deployment_binding",
        "_create",
    )

    @property
    @abstractmethod
    def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
        """Return the exact immutable implementation/deployment binding."""
        raise NotImplementedError

    def create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateResult:
        """Validate, invoke once, and exactly correlate one creator result."""
        require_exact_type(command, ChildRunCreateCommand, "command")
        binding = self.deployment_binding
        require_exact_type(
            binding, ChildRunCreatorDeploymentBinding, "deployment_binding"
        )
        if binding.identity != command.creator_deployment_binding_identity:
            raise ValueError("creator binding differs from command")
        if binding.creator_manifest_identity != command.creator_manifest_identity:
            raise ValueError("creator manifest differs from command")
        result = self._create(command=command)
        if type(result) not in _CREATE_RESULT_TYPES:
            raise TypeError("creator returned an unsupported result type")
        _validate_create_correlation(command, result)
        return result

    @abstractmethod
    def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateResult:
        """Implement one owner child-run creation operation."""
        raise NotImplementedError


class ChildRunRegistryObserver(ABC, metaclass=_ChildPortMeta):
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


CreateResultValue = (
    ChildRunCreated
    | ChildRunCreateExactExisting
    | ChildRunCreateConflict
    | ChildRunCreateRejected
    | ChildRunCreateIndeterminate
    | ChildRunCreateError
)
ObserveResultValue = (
    ChildRunObservedExactExisting
    | ChildRunObservedAbsent
    | ChildRunObservedConflict
    | ChildRunObserveIndeterminate
    | ChildRunObserveError
)
ChildRunRecord = (
    ChildRunCreatorDeploymentBinding
    | ChildRunAdmittedInput
    | ChildRunExportDeclaration
    | ChildRunRuntimeRelation
    | ChildRunConflictObservation
    | ChildRunCreateCommand
    | CreateResultValue
    | ChildRunObserveQuery
    | ObserveResultValue
)


# Every shape is made closed at the untrusted boundary by its exact-key parser.
# TypedDict then preserves the concrete field types after that runtime proof.
class _PayloadReferenceJson(TypedDict):
    artifact_identity: str
    byte_size: int
    media_type: str
    payload_identity: str
    schema_identity: str
    sha256: str


class _BindingRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_CREATOR_DEPLOYMENT_BINDING"]
    contract_version: str
    creator_implementation_identity: str
    creator_manifest_identity: str
    deployment_identity: str
    worker_environment_identity: str


class _AdmissionRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_INPUT_ADMISSION"]
    admission_evidence_identity: str
    contract_version: str
    kind: str
    ordinal: int
    payload_reference: _PayloadReferenceJson
    payload_reference_identity: str
    port_declaration_identity: str
    provenance_identity: str
    role: str


class _ExportRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_RUN_EXPORT_DECLARATION"]
    contract_version: str
    kind: str
    maximum_count: int
    minimum_count: int
    payload_contract_identity: str
    port_declaration_identity: str
    role: str


class _RelationRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_RUN_RUNTIME_RELATION"]
    actual_child_net_instance_identity: str
    actual_child_run_identity: str
    child_definition_revision_identity: str
    child_execution_plan_identity: str
    child_subject_identity: str
    contract_version: str
    creation_request_identity: str
    parent_task_invocation_identity: str
    parent_task_occurrence_identity: str
    parent_workflow_run_identity: str
    preallocated_child_target_identity: str


class _ConflictRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_RUN_CONFLICT_OBSERVATION"]
    contract_version: str
    observed_child_net_instance_identity: str | None
    observed_child_run_identity: str | None
    observed_definition_revision_identity: str | None
    observed_execution_plan_identity: str | None


class _CommandRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_RUN_CREATE_COMMAND"]
    admitted_inputs: list[_AdmissionRecordJson]
    child_definition_revision_identity: str
    child_execution_plan_identity: str
    child_subject_identity: str
    contract_version: str
    creation_dispatch_identity: str
    creation_request_identity: str
    creator_authority_identity: str
    creator_deployment_binding_identity: str
    creator_manifest_identity: str
    export_declarations: list[_ExportRecordJson]
    parent_task_invocation_identity: str
    parent_task_occurrence_identity: str
    parent_workflow_run_identity: str
    preallocated_child_target_identity: str


class _QueryRecordJson(TypedDict):
    identity: str
    record_type: Literal["CHILD_RUN_OBSERVE_QUERY"]
    contract_version: str
    creation_request_identity: str
    expected_child_definition_revision_identity: str
    expected_child_execution_plan_identity: str
    preallocated_child_target_identity: str
    registry_observer_authority_identity: str
    registry_source_identity: str
    requested_registry_snapshot_identity: str | None


class _CreateResultCommonJson(TypedDict):
    identity: str
    command_identity: str
    contract_version: str
    creation_dispatch_identity: str
    creation_request_identity: str
    parent_task_invocation_identity: str
    parent_task_occurrence_identity: str
    parent_workflow_run_identity: str
    preallocated_child_target_identity: str


class _CreatedRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATED"]
    relation: _RelationRecordJson
    observation_reference_identity: str


class _CreateExactExistingRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATE_EXACT_EXISTING"]
    relation: _RelationRecordJson
    observation_reference_identity: str


class _CreateConflictRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATE_CONFLICT"]
    conflicts: list[_ConflictRecordJson]
    observation_reference_identity: str


class _CreateRejectedRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATE_REJECTED"]
    reason_codes: list[str]
    observation_reference_identity: str


class _CreateIndeterminateRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATE_INDETERMINATE"]
    observation_reference_identity: str


class _CreateErrorRecordJson(_CreateResultCommonJson):
    record_type: Literal["CHILD_RUN_CREATE_ERROR"]
    failure_codes: list[str]
    observation_reference_identity: str | None


type _CreateResultRecordJson = (
    _CreatedRecordJson
    | _CreateExactExistingRecordJson
    | _CreateConflictRecordJson
    | _CreateRejectedRecordJson
    | _CreateIndeterminateRecordJson
    | _CreateErrorRecordJson
)


class _ObserveResultCommonJson(TypedDict):
    identity: str
    contract_version: str
    creation_request_identity: str
    preallocated_child_target_identity: str
    query_identity: str


class _ObservedExactExistingRecordJson(_ObserveResultCommonJson):
    record_type: Literal["CHILD_RUN_OBSERVED_EXACT_EXISTING"]
    relation: _RelationRecordJson
    observation_reference_identity: str
    observed_registry_snapshot_identity: str
    registry_source_identity: str


class _ObservedAbsentRecordJson(_ObserveResultCommonJson):
    record_type: Literal["CHILD_RUN_OBSERVED_ABSENT"]
    observation_reference_identity: str
    observed_registry_snapshot_identity: str
    registry_source_identity: str


class _ObservedConflictRecordJson(_ObserveResultCommonJson):
    record_type: Literal["CHILD_RUN_OBSERVED_CONFLICT"]
    conflicts: list[_ConflictRecordJson]
    observation_reference_identity: str
    observed_registry_snapshot_identity: str
    registry_source_identity: str


class _ObserveIndeterminateRecordJson(_ObserveResultCommonJson):
    record_type: Literal["CHILD_RUN_OBSERVE_INDETERMINATE"]
    observation_reference_identity: str
    observed_registry_snapshot_identity: str
    registry_source_identity: str


class _ObserveErrorRecordJson(_ObserveResultCommonJson):
    record_type: Literal["CHILD_RUN_OBSERVE_ERROR"]
    failure_codes: list[str]
    observation_reference_identity: str | None
    observed_registry_snapshot_identity: str | None
    registry_source_identity: str | None


type _ObserveResultRecordJson = (
    _ObservedExactExistingRecordJson
    | _ObservedAbsentRecordJson
    | _ObservedConflictRecordJson
    | _ObserveIndeterminateRecordJson
    | _ObserveErrorRecordJson
)


@dataclass(frozen=True, slots=True)
class _IdentityDecodeContext:
    child_definition: WorkflowDefinition | None
    creator_deployment_binding: ChildRunCreatorDeploymentBinding | None


class _AbstractIdentityEncoder[RecordT, ShapeT](ABC):
    __slots__ = ()

    @abstractmethod
    def encode(self, value: RecordT) -> ShapeT:
        """Encode one exact identity-bearing record into its typed JSON shape."""
        raise NotImplementedError


class _AbstractIdentityDecoder[RecordT](ABC):
    __slots__ = ()

    @abstractmethod
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> RecordT:
        """Validate one untrusted JSON object and reconstruct one exact record."""
        raise NotImplementedError


def _identity(record_type: str, fields: JsonObject) -> str:
    semantic = canonical_semantic_bytes(record_type, fields)
    return content_identity_value(record_type, semantic)


def _binding_fields(value: ChildRunCreatorDeploymentBinding) -> JsonObject:
    return {
        "contract_version": value.contract_version,
        "creator_implementation_identity": value.creator_implementation_identity.value,
        "creator_manifest_identity": value.creator_manifest_identity.value,
        "deployment_identity": value.deployment_identity.value,
        "worker_environment_identity": value.worker_environment_identity.value,
    }


def _admission_fields(value: ChildRunAdmittedInput) -> JsonObject:
    return {
        "admission_evidence_identity": value.admission_evidence_identity.value,
        "contract_version": value.contract_version,
        "kind": value.kind.value,
        "ordinal": value.ordinal,
        "payload_reference_identity": value.payload_reference_identity.value,
        "port_declaration_identity": value.port_declaration_identity.value,
        "provenance_identity": value.provenance_identity.value,
        "role": value.role,
    }


def _export_fields(value: ChildRunExportDeclaration) -> JsonObject:
    return {
        "contract_version": value.contract_version,
        "kind": value.kind.value,
        "maximum_count": value.maximum_count,
        "minimum_count": value.minimum_count,
        "payload_contract_identity": value.payload_contract_identity.value,
        "port_declaration_identity": value.port_declaration_identity.value,
        "role": value.role,
    }


def _relation_fields(value: ChildRunRuntimeRelation) -> JsonObject:
    return {
        "actual_child_net_instance_identity": (
            value.actual_child_net_instance_identity.value
        ),
        "actual_child_run_identity": value.actual_child_run_identity.value,
        "child_definition_revision_identity": (
            value.child_definition_revision_identity.value
        ),
        "child_execution_plan_identity": value.child_execution_plan_identity.value,
        "child_subject_identity": value.child_subject_identity.value,
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "parent_task_invocation_identity": value.parent_task_invocation_identity.value,
        "parent_task_occurrence_identity": value.parent_task_occurrence_identity.value,
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


type _OptionalIdentity = (
    WorkflowRunIdentity
    | WorkflowNetInstanceIdentity
    | WorkflowTaskDefinitionRevisionIdentity
    | WorkflowExecutionPlanIdentity
    | WorkflowChildRegistrySnapshotIdentity
    | WorkflowRetainedObservationReferenceIdentity
    | WorkflowChildRegistrySourceIdentity
    | None
)


def _optional_identity(value: _OptionalIdentity) -> str | None:
    return None if value is None else value.value


def _conflict_fields(value: ChildRunConflictObservation) -> JsonObject:
    return {
        "contract_version": value.contract_version,
        "observed_child_net_instance_identity": _optional_identity(
            value.observed_child_net_instance_identity
        ),
        "observed_child_run_identity": _optional_identity(
            value.observed_child_run_identity
        ),
        "observed_definition_revision_identity": _optional_identity(
            value.observed_definition_revision_identity
        ),
        "observed_execution_plan_identity": _optional_identity(
            value.observed_execution_plan_identity
        ),
    }


def _command_fields(value: ChildRunCreateCommand) -> JsonObject:
    return {
        "admitted_input_identities": [
            item.identity.value for item in value.admitted_inputs
        ],
        "child_definition_revision_identity": (
            value.child_definition_revision_identity.value
        ),
        "child_execution_plan_identity": value.child_execution_plan_identity.value,
        "child_subject_identity": value.child_subject_identity.value,
        "contract_version": value.contract_version,
        "creation_dispatch_identity": value.creation_dispatch_identity.value,
        "creation_request_identity": value.creation_request_identity.value,
        "creator_authority_identity": value.creator_authority_identity.value,
        "creator_deployment_binding_identity": (
            value.creator_deployment_binding_identity.value
        ),
        "creator_manifest_identity": value.creator_manifest_identity.value,
        "export_declaration_identities": [
            item.identity.value for item in value.export_declarations
        ],
        "parent_task_invocation_identity": value.parent_task_invocation_identity.value,
        "parent_task_occurrence_identity": value.parent_task_occurrence_identity.value,
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


def _query_fields(value: ChildRunObserveQuery) -> JsonObject:
    return {
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "expected_child_definition_revision_identity": (
            value.expected_child_definition_revision_identity.value
        ),
        "expected_child_execution_plan_identity": (
            value.expected_child_execution_plan_identity.value
        ),
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
        "registry_observer_authority_identity": (
            value.registry_observer_authority_identity.value
        ),
        "registry_source_identity": value.registry_source_identity.value,
        "requested_registry_snapshot_identity": _optional_identity(
            value.requested_registry_snapshot_identity
        ),
    }


def _create_common_fields(value: ChildRunCreateResult) -> JsonObject:
    return {
        "command_identity": value.command_identity.value,
        "contract_version": value.contract_version,
        "creation_dispatch_identity": value.creation_dispatch_identity.value,
        "creation_request_identity": value.creation_request_identity.value,
        "parent_task_invocation_identity": value.parent_task_invocation_identity.value,
        "parent_task_occurrence_identity": value.parent_task_occurrence_identity.value,
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


def _create_result_fields(value: CreateResultValue) -> JsonObject:
    fields = _create_common_fields(value)
    if isinstance(value, (ChildRunCreated, ChildRunCreateExactExisting)):
        fields["relation_identity"] = value.relation.identity.value
        fields["observation_reference_identity"] = (
            value.observation_reference_identity.value
        )
    elif type(value) is ChildRunCreateConflict:
        fields["conflict_identities"] = [
            item.identity.value for item in value.conflicts
        ]
        fields["observation_reference_identity"] = (
            value.observation_reference_identity.value
        )
    elif type(value) is ChildRunCreateRejected:
        fields["reason_codes"] = list(value.reason_codes)
        fields["observation_reference_identity"] = (
            value.observation_reference_identity.value
        )
    elif type(value) is ChildRunCreateIndeterminate:
        fields["observation_reference_identity"] = (
            value.observation_reference_identity.value
        )
    else:
        assert type(value) is ChildRunCreateError
        fields["failure_codes"] = list(value.failure_codes)
        fields["observation_reference_identity"] = _optional_identity(
            value.observation_reference_identity
        )
    return fields


def _observe_common_fields(value: ChildRunObserveResult) -> JsonObject:
    return {
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
        "query_identity": value.query_identity.value,
    }


def _observe_result_fields(value: ObserveResultValue) -> JsonObject:
    fields = _observe_common_fields(value)
    if isinstance(value, ChildRunObservedExactExisting):
        fields["relation_identity"] = value.relation.identity.value
    elif isinstance(value, ChildRunObservedConflict):
        fields["conflict_identities"] = [
            item.identity.value for item in value.conflicts
        ]
    elif isinstance(value, ChildRunObserveError):
        fields["failure_codes"] = list(value.failure_codes)
    if isinstance(value, ChildRunObserveError):
        fields["registry_source_identity"] = _optional_identity(
            value.registry_source_identity
        )
        fields["observed_registry_snapshot_identity"] = _optional_identity(
            value.observed_registry_snapshot_identity
        )
        fields["observation_reference_identity"] = _optional_identity(
            value.observation_reference_identity
        )
    else:
        assert isinstance(
            value,
            (
                ChildRunObservedExactExisting,
                ChildRunObservedAbsent,
                ChildRunObservedConflict,
                ChildRunObserveIndeterminate,
            ),
        )
        fields["registry_source_identity"] = value.registry_source_identity.value
        fields["observed_registry_snapshot_identity"] = (
            value.observed_registry_snapshot_identity.value
        )
        fields["observation_reference_identity"] = (
            value.observation_reference_identity.value
        )
    return fields


def _validate_admissions(
    value: tuple[ChildRunAdmittedInput, ...],
    definition: WorkflowDefinition,
    contract_version: str,
) -> tuple[ChildRunAdmittedInput, ...]:
    admissions = require_exact_tuple(
        value,
        item_type=ChildRunAdmittedInput,
        label="admitted_inputs",
        maximum=MAX_CHILD_INPUT_ADMISSIONS,
    )
    require_unique(admissions, "admitted_inputs", key=lambda item: item.identity)
    require_unique(
        admissions,
        "admitted input targets",
        key=lambda item: (item.role, item.ordinal),
    )
    require_sorted(
        admissions,
        "admitted_inputs",
        key=lambda item: (
            item.role.encode("ascii"),
            item.ordinal,
            item.identity.value.encode("ascii"),
        ),
    )
    by_role: dict[str, list[ChildRunAdmittedInput]] = {
        port.role: [] for port in definition.input_ports
    }
    for item in admissions:
        if item.contract_version != contract_version:
            raise ValueError("admitted input contract version differs from command")
        matches = by_role.get(item.role)
        if matches is None:
            raise ValueError("admitted input references an unknown child input role")
        matches.append(item)
    for port in definition.input_ports:
        items = by_role[port.role]
        if not port.minimum_count <= len(items) <= port.maximum_count:
            raise ValueError("admitted input count differs from child input port")
        if [item.ordinal for item in items] != list(range(len(items))):
            raise ValueError("admitted input ordinals must be contiguous from zero")
        for item in items:
            if (
                item.port_declaration_identity != port.identity
                or item.kind is not port.kind
            ):
                raise ValueError("admitted input differs from child input port")
            reference = item.payload_reference
            if (
                reference.schema_identity != port.payload_contract.schema_identity
                or reference.media_type != port.payload_contract.media_type
            ):
                raise ValueError("admitted input payload metadata differs from port")
            if reference.byte_size > port.payload_contract.maximum_owner_byte_length:
                raise ValueError("admitted input exceeds child input port byte bound")
        references = [item.payload_reference_identity for item in items]
        if not port.allow_repeated_payload_reference and len(references) != len(
            set(references)
        ):
            raise ValueError("child input port forbids repeated payload references")
    return admissions


def _validate_exports(
    value: tuple[ChildRunExportDeclaration, ...],
    definition: WorkflowDefinition,
    contract_version: str,
) -> tuple[ChildRunExportDeclaration, ...]:
    exports = require_exact_tuple(
        value,
        item_type=ChildRunExportDeclaration,
        label="export_declarations",
        maximum=MAX_CHILD_EXPORT_DECLARATIONS,
    )
    require_unique(exports, "export_declarations", key=lambda item: item.identity)
    require_unique(exports, "export roles", key=lambda item: item.role)
    require_sorted(
        exports,
        "export_declarations",
        key=lambda item: (
            item.role.encode("ascii"),
            item.identity.value.encode("ascii"),
        ),
    )
    if len(exports) != len(definition.output_ports):
        raise ValueError("exports must cover every child output port")
    for declaration, port in zip(exports, definition.output_ports, strict=True):
        if declaration.contract_version != contract_version:
            raise ValueError("export contract version differs from command")
        if (
            declaration.port_declaration_identity != port.identity
            or declaration.role != port.role
            or declaration.kind is not port.kind
            or declaration.payload_contract_identity != port.payload_contract.identity
            or declaration.minimum_count != port.minimum_count
            or declaration.maximum_count != port.maximum_count
        ):
            raise ValueError("export declaration differs from child output port")
    return exports


def _validate_conflicts(
    value: tuple[ChildRunConflictObservation, ...],
) -> tuple[ChildRunConflictObservation, ...]:
    conflicts = require_exact_tuple(
        value,
        item_type=ChildRunConflictObservation,
        label="conflicts",
        maximum=MAX_CHILD_CONFLICTS,
        minimum=1,
    )
    require_unique(conflicts, "conflicts", key=lambda item: item.identity)
    require_sorted(
        conflicts,
        "conflicts",
        key=lambda item: item.identity.value.encode("ascii"),
    )
    return conflicts


def _validate_create_common(value: ChildRunCreateResult) -> None:
    require_exact_type(
        value.command_identity,
        WorkflowChildRunCreateCommandIdentity,
        "command_identity",
    )
    require_exact_type(
        value.creation_dispatch_identity,
        WorkflowChildRunCreationDispatchIdentity,
        "creation_dispatch_identity",
    )
    require_exact_type(
        value.creation_request_identity,
        WorkflowChildRunCreationRequestIdentity,
        "creation_request_identity",
    )
    require_exact_type(
        value.parent_workflow_run_identity,
        WorkflowRunIdentity,
        "parent_workflow_run_identity",
    )
    require_exact_type(
        value.parent_task_invocation_identity,
        WorkflowTaskInvocationIdentity,
        "parent_task_invocation_identity",
    )
    require_exact_type(
        value.parent_task_occurrence_identity,
        WorkflowTaskOccurrenceIdentity,
        "parent_task_occurrence_identity",
    )
    require_exact_type(
        value.preallocated_child_target_identity,
        WorkflowChildRunTargetIdentity,
        "preallocated_child_target_identity",
    )
    validate_contract_version(value.contract_version)


def _set_create_result_identity(value: CreateResultValue) -> None:
    object.__setattr__(
        value,
        "identity",
        WorkflowChildRunCreateResultIdentity(
            _identity(value._variant(), _create_result_fields(value))
        ),
    )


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


def _set_observe_result_identity(value: ObserveResultValue) -> None:
    object.__setattr__(
        value,
        "identity",
        WorkflowChildRunObserveResultIdentity(
            _identity(value._variant(), _observe_result_fields(value))
        ),
    )


def _validate_relation_against_command(
    relation: ChildRunRuntimeRelation, command: ChildRunCreateCommand
) -> None:
    if (
        relation.creation_request_identity != command.creation_request_identity
        or relation.parent_workflow_run_identity != command.parent_workflow_run_identity
        or relation.parent_task_invocation_identity
        != command.parent_task_invocation_identity
        or relation.parent_task_occurrence_identity
        != command.parent_task_occurrence_identity
        or relation.preallocated_child_target_identity
        != command.preallocated_child_target_identity
        or relation.child_definition_revision_identity
        != command.child_definition_revision_identity
        or relation.child_execution_plan_identity
        != command.child_execution_plan_identity
        or relation.child_subject_identity != command.child_subject_identity
        or relation.contract_version != command.contract_version
    ):
        raise ValueError("child runtime relation differs from create command")


def _conflicts_demonstrable(
    conflicts: tuple[ChildRunConflictObservation, ...],
    expected_definition: WorkflowTaskDefinitionRevisionIdentity,
    expected_plan: WorkflowExecutionPlanIdentity,
) -> bool:
    if any(
        (
            item.observed_definition_revision_identity is not None
            and item.observed_definition_revision_identity != expected_definition
        )
        or (
            item.observed_execution_plan_identity is not None
            and item.observed_execution_plan_identity != expected_plan
        )
        for item in conflicts
    ):
        return True
    exact_pairs: set[tuple[WorkflowRunIdentity, WorkflowNetInstanceIdentity]] = set()
    for item in conflicts:
        if (
            item.observed_child_run_identity is not None
            and item.observed_child_net_instance_identity is not None
            and item.observed_definition_revision_identity == expected_definition
            and item.observed_execution_plan_identity == expected_plan
        ):
            exact_pairs.add(
                (
                    item.observed_child_run_identity,
                    item.observed_child_net_instance_identity,
                )
            )
    return len(exact_pairs) >= 2


def _validate_create_correlation(
    command: ChildRunCreateCommand, result: ChildRunCreateResult
) -> None:
    if (
        result.command_identity != command.identity
        or result.creation_dispatch_identity != command.creation_dispatch_identity
        or result.creation_request_identity != command.creation_request_identity
        or result.parent_workflow_run_identity != command.parent_workflow_run_identity
        or result.parent_task_invocation_identity
        != command.parent_task_invocation_identity
        or result.parent_task_occurrence_identity
        != command.parent_task_occurrence_identity
        or result.preallocated_child_target_identity
        != command.preallocated_child_target_identity
        or result.contract_version != command.contract_version
    ):
        raise ValueError("create result correlation differs from command")
    if isinstance(result, (ChildRunCreated, ChildRunCreateExactExisting)):
        _validate_relation_against_command(result.relation, command)
    elif type(result) is ChildRunCreateConflict and not _conflicts_demonstrable(
        result.conflicts,
        command.child_definition_revision_identity,
        command.child_execution_plan_identity,
    ):
        raise ValueError("create conflicts are not demonstrable against command")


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
        query.expected_child_definition_revision_identity,
        query.expected_child_execution_plan_identity,
    ):
        raise ValueError("observed conflicts are not demonstrable against query")


# Private full-record codec support.
def _payload_reference_object(
    value: WorkflowDomainPayloadReference,
) -> _PayloadReferenceJson:
    return {
        "artifact_identity": value.artifact_identity,
        "byte_size": value.byte_size,
        "media_type": value.media_type,
        "payload_identity": value.payload_identity,
        "schema_identity": value.schema_identity.value,
        "sha256": value.sha256,
    }


def _binding_record_object(
    value: ChildRunCreatorDeploymentBinding,
) -> _BindingRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_CREATOR_DEPLOYMENT_BINDING",
        "contract_version": value.contract_version,
        "creator_implementation_identity": (
            value.creator_implementation_identity.value
        ),
        "creator_manifest_identity": value.creator_manifest_identity.value,
        "deployment_identity": value.deployment_identity.value,
        "worker_environment_identity": value.worker_environment_identity.value,
    }


def _admission_record_object(value: ChildRunAdmittedInput) -> _AdmissionRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_INPUT_ADMISSION",
        "admission_evidence_identity": value.admission_evidence_identity.value,
        "contract_version": value.contract_version,
        "kind": value.kind.value,
        "ordinal": value.ordinal,
        "payload_reference": _payload_reference_object(value.payload_reference),
        "payload_reference_identity": value.payload_reference_identity.value,
        "port_declaration_identity": value.port_declaration_identity.value,
        "provenance_identity": value.provenance_identity.value,
        "role": value.role,
    }


def _export_record_object(value: ChildRunExportDeclaration) -> _ExportRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_RUN_EXPORT_DECLARATION",
        "contract_version": value.contract_version,
        "kind": value.kind.value,
        "maximum_count": value.maximum_count,
        "minimum_count": value.minimum_count,
        "payload_contract_identity": value.payload_contract_identity.value,
        "port_declaration_identity": value.port_declaration_identity.value,
        "role": value.role,
    }


def _relation_record_object(value: ChildRunRuntimeRelation) -> _RelationRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_RUN_RUNTIME_RELATION",
        "actual_child_net_instance_identity": (
            value.actual_child_net_instance_identity.value
        ),
        "actual_child_run_identity": value.actual_child_run_identity.value,
        "child_definition_revision_identity": (
            value.child_definition_revision_identity.value
        ),
        "child_execution_plan_identity": value.child_execution_plan_identity.value,
        "child_subject_identity": value.child_subject_identity.value,
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "parent_task_invocation_identity": (
            value.parent_task_invocation_identity.value
        ),
        "parent_task_occurrence_identity": (
            value.parent_task_occurrence_identity.value
        ),
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


def _conflict_record_object(
    value: ChildRunConflictObservation,
) -> _ConflictRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_RUN_CONFLICT_OBSERVATION",
        "contract_version": value.contract_version,
        "observed_child_net_instance_identity": _optional_identity(
            value.observed_child_net_instance_identity
        ),
        "observed_child_run_identity": _optional_identity(
            value.observed_child_run_identity
        ),
        "observed_definition_revision_identity": _optional_identity(
            value.observed_definition_revision_identity
        ),
        "observed_execution_plan_identity": _optional_identity(
            value.observed_execution_plan_identity
        ),
    }


def _command_record_object(value: ChildRunCreateCommand) -> _CommandRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_RUN_CREATE_COMMAND",
        "admitted_inputs": [
            _admission_record_object(item) for item in value.admitted_inputs
        ],
        "child_definition_revision_identity": (
            value.child_definition_revision_identity.value
        ),
        "child_execution_plan_identity": value.child_execution_plan_identity.value,
        "child_subject_identity": value.child_subject_identity.value,
        "contract_version": value.contract_version,
        "creation_dispatch_identity": value.creation_dispatch_identity.value,
        "creation_request_identity": value.creation_request_identity.value,
        "creator_authority_identity": value.creator_authority_identity.value,
        "creator_deployment_binding_identity": (
            value.creator_deployment_binding_identity.value
        ),
        "creator_manifest_identity": value.creator_manifest_identity.value,
        "export_declarations": [
            _export_record_object(item) for item in value.export_declarations
        ],
        "parent_task_invocation_identity": (
            value.parent_task_invocation_identity.value
        ),
        "parent_task_occurrence_identity": (
            value.parent_task_occurrence_identity.value
        ),
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


def _query_record_object(value: ChildRunObserveQuery) -> _QueryRecordJson:
    return {
        "identity": value.identity.value,
        "record_type": "CHILD_RUN_OBSERVE_QUERY",
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "expected_child_definition_revision_identity": (
            value.expected_child_definition_revision_identity.value
        ),
        "expected_child_execution_plan_identity": (
            value.expected_child_execution_plan_identity.value
        ),
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
        "registry_observer_authority_identity": (
            value.registry_observer_authority_identity.value
        ),
        "registry_source_identity": value.registry_source_identity.value,
        "requested_registry_snapshot_identity": _optional_identity(
            value.requested_registry_snapshot_identity
        ),
    }


def _create_result_common_object(
    value: ChildRunCreateResult,
) -> _CreateResultCommonJson:
    return {
        "identity": value.identity.value,
        "command_identity": value.command_identity.value,
        "contract_version": value.contract_version,
        "creation_dispatch_identity": value.creation_dispatch_identity.value,
        "creation_request_identity": value.creation_request_identity.value,
        "parent_task_invocation_identity": (
            value.parent_task_invocation_identity.value
        ),
        "parent_task_occurrence_identity": (
            value.parent_task_occurrence_identity.value
        ),
        "parent_workflow_run_identity": value.parent_workflow_run_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
    }


def _create_result_record_object(
    value: CreateResultValue,
) -> _CreateResultRecordJson:
    common = _create_result_common_object(value)
    if type(value) is ChildRunCreated:
        return {
            **common,
            "record_type": "CHILD_RUN_CREATED",
            "relation": _relation_record_object(value.relation),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunCreateExactExisting:
        return {
            **common,
            "record_type": "CHILD_RUN_CREATE_EXACT_EXISTING",
            "relation": _relation_record_object(value.relation),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunCreateConflict:
        return {
            **common,
            "record_type": "CHILD_RUN_CREATE_CONFLICT",
            "conflicts": [_conflict_record_object(item) for item in value.conflicts],
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunCreateRejected:
        return {
            **common,
            "record_type": "CHILD_RUN_CREATE_REJECTED",
            "reason_codes": list(value.reason_codes),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunCreateIndeterminate:
        return {
            **common,
            "record_type": "CHILD_RUN_CREATE_INDETERMINATE",
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    assert type(value) is ChildRunCreateError
    return {
        **common,
        "record_type": "CHILD_RUN_CREATE_ERROR",
        "failure_codes": list(value.failure_codes),
        "observation_reference_identity": _optional_identity(
            value.observation_reference_identity
        ),
    }


def _observe_result_common_object(
    value: ChildRunObserveResult,
) -> _ObserveResultCommonJson:
    return {
        "identity": value.identity.value,
        "contract_version": value.contract_version,
        "creation_request_identity": value.creation_request_identity.value,
        "preallocated_child_target_identity": (
            value.preallocated_child_target_identity.value
        ),
        "query_identity": value.query_identity.value,
    }


def _observe_result_record_object(
    value: ObserveResultValue,
) -> _ObserveResultRecordJson:
    common = _observe_result_common_object(value)
    if type(value) is ChildRunObservedExactExisting:
        return {
            **common,
            "record_type": "CHILD_RUN_OBSERVED_EXACT_EXISTING",
            "relation": _relation_record_object(value.relation),
            "registry_source_identity": value.registry_source_identity.value,
            "observed_registry_snapshot_identity": (
                value.observed_registry_snapshot_identity.value
            ),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunObservedAbsent:
        return {
            **common,
            "record_type": "CHILD_RUN_OBSERVED_ABSENT",
            "registry_source_identity": value.registry_source_identity.value,
            "observed_registry_snapshot_identity": (
                value.observed_registry_snapshot_identity.value
            ),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunObservedConflict:
        return {
            **common,
            "record_type": "CHILD_RUN_OBSERVED_CONFLICT",
            "conflicts": [_conflict_record_object(item) for item in value.conflicts],
            "registry_source_identity": value.registry_source_identity.value,
            "observed_registry_snapshot_identity": (
                value.observed_registry_snapshot_identity.value
            ),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    if type(value) is ChildRunObserveIndeterminate:
        return {
            **common,
            "record_type": "CHILD_RUN_OBSERVE_INDETERMINATE",
            "registry_source_identity": value.registry_source_identity.value,
            "observed_registry_snapshot_identity": (
                value.observed_registry_snapshot_identity.value
            ),
            "observation_reference_identity": (
                value.observation_reference_identity.value
            ),
        }
    assert type(value) is ChildRunObserveError
    return {
        **common,
        "record_type": "CHILD_RUN_OBSERVE_ERROR",
        "failure_codes": list(value.failure_codes),
        "registry_source_identity": _optional_identity(value.registry_source_identity),
        "observed_registry_snapshot_identity": _optional_identity(
            value.observed_registry_snapshot_identity
        ),
        "observation_reference_identity": _optional_identity(
            value.observation_reference_identity
        ),
    }


class _BindingIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunCreatorDeploymentBinding, _BindingRecordJson]
):
    def encode(self, value: ChildRunCreatorDeploymentBinding) -> _BindingRecordJson:
        return _binding_record_object(value)


class _AdmissionIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunAdmittedInput, _AdmissionRecordJson]
):
    def encode(self, value: ChildRunAdmittedInput) -> _AdmissionRecordJson:
        return _admission_record_object(value)


class _ExportIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunExportDeclaration, _ExportRecordJson]
):
    def encode(self, value: ChildRunExportDeclaration) -> _ExportRecordJson:
        return _export_record_object(value)


class _RelationIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunRuntimeRelation, _RelationRecordJson]
):
    def encode(self, value: ChildRunRuntimeRelation) -> _RelationRecordJson:
        return _relation_record_object(value)


class _ConflictIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunConflictObservation, _ConflictRecordJson]
):
    def encode(self, value: ChildRunConflictObservation) -> _ConflictRecordJson:
        return _conflict_record_object(value)


class _CommandIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunCreateCommand, _CommandRecordJson]
):
    def encode(self, value: ChildRunCreateCommand) -> _CommandRecordJson:
        return _command_record_object(value)


class _QueryIdentityEncoder(
    _AbstractIdentityEncoder[ChildRunObserveQuery, _QueryRecordJson]
):
    def encode(self, value: ChildRunObserveQuery) -> _QueryRecordJson:
        return _query_record_object(value)


class _CreateResultIdentityEncoder(
    _AbstractIdentityEncoder[CreateResultValue, _CreateResultRecordJson]
):
    def encode(self, value: CreateResultValue) -> _CreateResultRecordJson:
        return _create_result_record_object(value)


class _ObserveResultIdentityEncoder(
    _AbstractIdentityEncoder[ObserveResultValue, _ObserveResultRecordJson]
):
    def encode(self, value: ObserveResultValue) -> _ObserveResultRecordJson:
        return _observe_result_record_object(value)


def _record_object(value: ChildRunRecord) -> JsonObject:
    if type(value) is ChildRunCreatorDeploymentBinding:
        return cast(JsonObject, _BindingIdentityEncoder().encode(value))
    if type(value) is ChildRunAdmittedInput:
        return cast(JsonObject, _AdmissionIdentityEncoder().encode(value))
    if type(value) is ChildRunExportDeclaration:
        return cast(JsonObject, _ExportIdentityEncoder().encode(value))
    if type(value) is ChildRunRuntimeRelation:
        return cast(JsonObject, _RelationIdentityEncoder().encode(value))
    if type(value) is ChildRunConflictObservation:
        return cast(JsonObject, _ConflictIdentityEncoder().encode(value))
    if type(value) is ChildRunCreateCommand:
        return cast(JsonObject, _CommandIdentityEncoder().encode(value))
    if type(value) is ChildRunObserveQuery:
        return cast(JsonObject, _QueryIdentityEncoder().encode(value))
    if type(value) in _CREATE_RESULT_TYPES:
        assert isinstance(
            value,
            (
                ChildRunCreated,
                ChildRunCreateExactExisting,
                ChildRunCreateConflict,
                ChildRunCreateRejected,
                ChildRunCreateIndeterminate,
                ChildRunCreateError,
            ),
        )
        return cast(JsonObject, _CreateResultIdentityEncoder().encode(value))
    if type(value) in _OBSERVE_RESULT_TYPES:
        assert isinstance(
            value,
            (
                ChildRunObservedExactExisting,
                ChildRunObservedAbsent,
                ChildRunObservedConflict,
                ChildRunObserveIndeterminate,
                ChildRunObserveError,
            ),
        )
        return cast(JsonObject, _ObserveResultIdentityEncoder().encode(value))
    raise TypeError("value is not an exact child-run record")


def _decode_record_object(
    item: JsonObject,
    *,
    child_definition: WorkflowDefinition | None,
    creator_deployment_binding: ChildRunCreatorDeploymentBinding | None,
) -> ChildRunRecord:
    if type(item) is not dict:
        raise TypeError("child-run record must be an object")
    record_type = _string(item, "record_type")
    identity = _string(item, "identity")
    value = _IdentityDecoderFactory.decode(
        record_type,
        item,
        _IdentityDecodeContext(
            child_definition=child_definition,
            creator_deployment_binding=creator_deployment_binding,
        ),
    )
    if value.identity.value != identity:
        raise ValueError("encoded identity differs from derived record identity")
    return value


def _parse_payload_reference_json(item: JsonObject) -> _PayloadReferenceJson:
    _closed(
        item,
        {
            "artifact_identity",
            "byte_size",
            "media_type",
            "payload_identity",
            "schema_identity",
            "sha256",
        },
    )
    return {
        "artifact_identity": _string(item, "artifact_identity"),
        "byte_size": _integer(item, "byte_size"),
        "media_type": _string(item, "media_type"),
        "payload_identity": _string(item, "payload_identity"),
        "schema_identity": _string(item, "schema_identity"),
        "sha256": _string(item, "sha256"),
    }


def _parse_binding_record_json(item: JsonObject) -> _BindingRecordJson:
    _closed(item, {"identity", "record_type", *set(_binding_fields_keys())})
    _require_record_type(item, "CHILD_CREATOR_DEPLOYMENT_BINDING")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_CREATOR_DEPLOYMENT_BINDING",
        "contract_version": _string(item, "contract_version"),
        "creator_implementation_identity": _string(
            item, "creator_implementation_identity"
        ),
        "creator_manifest_identity": _string(item, "creator_manifest_identity"),
        "deployment_identity": _string(item, "deployment_identity"),
        "worker_environment_identity": _string(item, "worker_environment_identity"),
    }


def _parse_admission_record_json(item: JsonObject) -> _AdmissionRecordJson:
    _closed(
        item,
        {
            "identity",
            "record_type",
            *set(_admission_fields_keys()),
            "payload_reference",
        },
    )
    _require_record_type(item, "CHILD_INPUT_ADMISSION")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_INPUT_ADMISSION",
        "admission_evidence_identity": _string(item, "admission_evidence_identity"),
        "contract_version": _string(item, "contract_version"),
        "kind": _string(item, "kind"),
        "ordinal": _integer(item, "ordinal"),
        "payload_reference": _parse_payload_reference_json(
            _json_object(item, "payload_reference")
        ),
        "payload_reference_identity": _string(item, "payload_reference_identity"),
        "port_declaration_identity": _string(item, "port_declaration_identity"),
        "provenance_identity": _string(item, "provenance_identity"),
        "role": _string(item, "role"),
    }


def _admission_from_json(item: _AdmissionRecordJson) -> ChildRunAdmittedInput:
    reference = _payload_reference_from_json(item["payload_reference"])
    value = ChildRunAdmittedInput(
        port_declaration_identity=WorkflowTaskPortDeclarationIdentity(
            item["port_declaration_identity"]
        ),
        role=item["role"],
        ordinal=item["ordinal"],
        kind=WorkflowTaskPortKind(item["kind"]),
        payload_reference_identity=WorkflowDomainPayloadReferenceIdentity(
            item["payload_reference_identity"]
        ),
        payload_reference=reference,
        provenance_identity=WorkflowAdmissionProvenanceIdentity(
            item["provenance_identity"]
        ),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity(
            item["admission_evidence_identity"]
        ),
        contract_version=item["contract_version"],
    )
    if value.identity.value != item["identity"]:
        raise ValueError("encoded identity differs from derived record identity")
    return value


def _parse_export_record_json(item: JsonObject) -> _ExportRecordJson:
    _closed(item, {"identity", "record_type", *set(_export_fields_keys())})
    _require_record_type(item, "CHILD_RUN_EXPORT_DECLARATION")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_RUN_EXPORT_DECLARATION",
        "contract_version": _string(item, "contract_version"),
        "kind": _string(item, "kind"),
        "maximum_count": _integer(item, "maximum_count"),
        "minimum_count": _integer(item, "minimum_count"),
        "payload_contract_identity": _string(item, "payload_contract_identity"),
        "port_declaration_identity": _string(item, "port_declaration_identity"),
        "role": _string(item, "role"),
    }


def _export_from_json(item: _ExportRecordJson) -> ChildRunExportDeclaration:
    value = ChildRunExportDeclaration(
        port_declaration_identity=WorkflowTaskPortDeclarationIdentity(
            item["port_declaration_identity"]
        ),
        role=item["role"],
        kind=WorkflowTaskPortKind(item["kind"]),
        payload_contract_identity=WorkflowTaskPayloadContractIdentity(
            item["payload_contract_identity"]
        ),
        minimum_count=item["minimum_count"],
        maximum_count=item["maximum_count"],
        contract_version=item["contract_version"],
    )
    if value.identity.value != item["identity"]:
        raise ValueError("encoded identity differs from derived record identity")
    return value


def _parse_relation_record_json(item: JsonObject) -> _RelationRecordJson:
    _closed(item, {"identity", "record_type", *set(_relation_fields_keys())})
    _require_record_type(item, "CHILD_RUN_RUNTIME_RELATION")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_RUN_RUNTIME_RELATION",
        "actual_child_net_instance_identity": _string(
            item, "actual_child_net_instance_identity"
        ),
        "actual_child_run_identity": _string(item, "actual_child_run_identity"),
        "child_definition_revision_identity": _string(
            item, "child_definition_revision_identity"
        ),
        "child_execution_plan_identity": _string(item, "child_execution_plan_identity"),
        "child_subject_identity": _string(item, "child_subject_identity"),
        "contract_version": _string(item, "contract_version"),
        "creation_request_identity": _string(item, "creation_request_identity"),
        "parent_task_invocation_identity": _string(
            item, "parent_task_invocation_identity"
        ),
        "parent_task_occurrence_identity": _string(
            item, "parent_task_occurrence_identity"
        ),
        "parent_workflow_run_identity": _string(item, "parent_workflow_run_identity"),
        "preallocated_child_target_identity": _string(
            item, "preallocated_child_target_identity"
        ),
    }


def _parse_conflict_record_json(item: JsonObject) -> _ConflictRecordJson:
    _closed(item, {"identity", "record_type", *set(_conflict_fields_keys())})
    _require_record_type(item, "CHILD_RUN_CONFLICT_OBSERVATION")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_RUN_CONFLICT_OBSERVATION",
        "contract_version": _string(item, "contract_version"),
        "observed_child_net_instance_identity": _optional_string(
            item, "observed_child_net_instance_identity"
        ),
        "observed_child_run_identity": _optional_string(
            item, "observed_child_run_identity"
        ),
        "observed_definition_revision_identity": _optional_string(
            item, "observed_definition_revision_identity"
        ),
        "observed_execution_plan_identity": _optional_string(
            item, "observed_execution_plan_identity"
        ),
    }


def _parse_command_record_json(item: JsonObject) -> _CommandRecordJson:
    keys = set(_command_fields_keys())
    keys.remove("admitted_input_identities")
    keys.remove("export_declaration_identities")
    _closed(
        item,
        {"identity", "record_type", *keys, "admitted_inputs", "export_declarations"},
    )
    _require_record_type(item, "CHILD_RUN_CREATE_COMMAND")
    admission_items = _bounded_array(
        item, "admitted_inputs", maximum=MAX_CHILD_INPUT_ADMISSIONS
    )
    export_items = _bounded_array(
        item, "export_declarations", maximum=MAX_CHILD_EXPORT_DECLARATIONS
    )
    admissions: list[_AdmissionRecordJson] = []
    for admission_item in admission_items:
        if type(admission_item) is not dict:
            raise TypeError("admitted_inputs must contain objects")
        admissions.append(_parse_admission_record_json(admission_item))
    exports: list[_ExportRecordJson] = []
    for export_item in export_items:
        if type(export_item) is not dict:
            raise TypeError("export_declarations must contain objects")
        exports.append(_parse_export_record_json(export_item))
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_RUN_CREATE_COMMAND",
        "admitted_inputs": admissions,
        "child_definition_revision_identity": _string(
            item, "child_definition_revision_identity"
        ),
        "child_execution_plan_identity": _string(item, "child_execution_plan_identity"),
        "child_subject_identity": _string(item, "child_subject_identity"),
        "contract_version": _string(item, "contract_version"),
        "creation_dispatch_identity": _string(item, "creation_dispatch_identity"),
        "creation_request_identity": _string(item, "creation_request_identity"),
        "creator_authority_identity": _string(item, "creator_authority_identity"),
        "creator_deployment_binding_identity": _string(
            item, "creator_deployment_binding_identity"
        ),
        "creator_manifest_identity": _string(item, "creator_manifest_identity"),
        "export_declarations": exports,
        "parent_task_invocation_identity": _string(
            item, "parent_task_invocation_identity"
        ),
        "parent_task_occurrence_identity": _string(
            item, "parent_task_occurrence_identity"
        ),
        "parent_workflow_run_identity": _string(item, "parent_workflow_run_identity"),
        "preallocated_child_target_identity": _string(
            item, "preallocated_child_target_identity"
        ),
    }


def _command_from_json(
    item: _CommandRecordJson,
    *,
    child_definition: WorkflowDefinition,
    creator_deployment_binding: ChildRunCreatorDeploymentBinding,
) -> ChildRunCreateCommand:
    admissions = tuple(
        _admission_from_json(admission) for admission in item["admitted_inputs"]
    )
    exports = tuple(_export_from_json(export) for export in item["export_declarations"])
    value = ChildRunCreateCommand(
        creation_dispatch_identity=WorkflowChildRunCreationDispatchIdentity(
            item["creation_dispatch_identity"]
        ),
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            item["creation_request_identity"]
        ),
        parent_workflow_run_identity=WorkflowRunIdentity(
            item["parent_workflow_run_identity"]
        ),
        parent_task_invocation_identity=WorkflowTaskInvocationIdentity(
            item["parent_task_invocation_identity"]
        ),
        parent_task_occurrence_identity=WorkflowTaskOccurrenceIdentity(
            item["parent_task_occurrence_identity"]
        ),
        preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
            item["preallocated_child_target_identity"]
        ),
        child_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            item["child_definition_revision_identity"]
        ),
        child_execution_plan_identity=WorkflowExecutionPlanIdentity(
            item["child_execution_plan_identity"]
        ),
        child_subject_identity=WorkflowSubjectIdentity(item["child_subject_identity"]),
        admitted_inputs=admissions,
        export_declarations=exports,
        creator_authority_identity=WorkflowChildCreatorAuthorityIdentity(
            item["creator_authority_identity"]
        ),
        creator_manifest_identity=WorkflowIntegrationManifestIdentity(
            item["creator_manifest_identity"]
        ),
        creator_deployment_binding_identity=(
            WorkflowChildCreatorDeploymentBindingIdentity(
                item["creator_deployment_binding_identity"]
            )
        ),
        contract_version=item["contract_version"],
        child_definition=child_definition,
        creator_deployment_binding=creator_deployment_binding,
    )
    if value.identity.value != item["identity"]:
        raise ValueError("encoded identity differs from derived record identity")
    return value


def _parse_query_record_json(item: JsonObject) -> _QueryRecordJson:
    _closed(item, {"identity", "record_type", *set(_query_fields_keys())})
    _require_record_type(item, "CHILD_RUN_OBSERVE_QUERY")
    return {
        "identity": _string(item, "identity"),
        "record_type": "CHILD_RUN_OBSERVE_QUERY",
        "contract_version": _string(item, "contract_version"),
        "creation_request_identity": _string(item, "creation_request_identity"),
        "expected_child_definition_revision_identity": _string(
            item, "expected_child_definition_revision_identity"
        ),
        "expected_child_execution_plan_identity": _string(
            item, "expected_child_execution_plan_identity"
        ),
        "preallocated_child_target_identity": _string(
            item, "preallocated_child_target_identity"
        ),
        "registry_observer_authority_identity": _string(
            item, "registry_observer_authority_identity"
        ),
        "registry_source_identity": _string(item, "registry_source_identity"),
        "requested_registry_snapshot_identity": _optional_string(
            item, "requested_registry_snapshot_identity"
        ),
    }


class _BindingIdentityDecoder(
    _AbstractIdentityDecoder[ChildRunCreatorDeploymentBinding]
):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunCreatorDeploymentBinding:
        binding = _parse_binding_record_json(item)
        return ChildRunCreatorDeploymentBinding(
            creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
                binding["creator_implementation_identity"]
            ),
            creator_manifest_identity=WorkflowIntegrationManifestIdentity(
                binding["creator_manifest_identity"]
            ),
            deployment_identity=WorkflowDeploymentIdentity(
                binding["deployment_identity"]
            ),
            worker_environment_identity=WorkflowWorkerEnvironmentIdentity(
                binding["worker_environment_identity"]
            ),
            contract_version=binding["contract_version"],
        )


class _AdmissionIdentityDecoder(_AbstractIdentityDecoder[ChildRunAdmittedInput]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunAdmittedInput:
        return _admission_from_json(_parse_admission_record_json(item))


class _ExportIdentityDecoder(_AbstractIdentityDecoder[ChildRunExportDeclaration]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunExportDeclaration:
        return _export_from_json(_parse_export_record_json(item))


class _RelationIdentityDecoder(_AbstractIdentityDecoder[ChildRunRuntimeRelation]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunRuntimeRelation:
        return _relation_from_json(_parse_relation_record_json(item))


class _ConflictIdentityDecoder(_AbstractIdentityDecoder[ChildRunConflictObservation]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunConflictObservation:
        return _conflict_from_json(_parse_conflict_record_json(item))


class _CommandIdentityDecoder(_AbstractIdentityDecoder[ChildRunCreateCommand]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunCreateCommand:
        if (
            context.child_definition is None
            or context.creator_deployment_binding is None
        ):
            raise ValueError("command reconstruction requires exact definition/binding")
        return _command_from_json(
            _parse_command_record_json(item),
            child_definition=context.child_definition,
            creator_deployment_binding=context.creator_deployment_binding,
        )


class _QueryIdentityDecoder(_AbstractIdentityDecoder[ChildRunObserveQuery]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunObserveQuery:
        query = _parse_query_record_json(item)
        requested = query["requested_registry_snapshot_identity"]
        return ChildRunObserveQuery(
            creation_request_identity=WorkflowChildRunCreationRequestIdentity(
                query["creation_request_identity"]
            ),
            preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
                query["preallocated_child_target_identity"]
            ),
            expected_child_definition_revision_identity=(
                WorkflowTaskDefinitionRevisionIdentity(
                    query["expected_child_definition_revision_identity"]
                )
            ),
            expected_child_execution_plan_identity=WorkflowExecutionPlanIdentity(
                query["expected_child_execution_plan_identity"]
            ),
            registry_observer_authority_identity=(
                WorkflowChildRegistryObserverAuthorityIdentity(
                    query["registry_observer_authority_identity"]
                )
            ),
            registry_source_identity=WorkflowChildRegistrySourceIdentity(
                query["registry_source_identity"]
            ),
            requested_registry_snapshot_identity=(
                None
                if requested is None
                else WorkflowChildRegistrySnapshotIdentity(requested)
            ),
            contract_version=query["contract_version"],
        )


class _CreateResultIdentityDecoder(_AbstractIdentityDecoder[CreateResultValue]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> CreateResultValue:
        return _decode_create_result(_string(item, "record_type"), item)


class _ObserveResultIdentityDecoder(_AbstractIdentityDecoder[ObserveResultValue]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ObserveResultValue:
        return _decode_observe_result(_string(item, "record_type"), item)


class _IdentityDecoderFactory:
    __slots__ = ()

    @staticmethod
    def decode(
        record_type: str,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> ChildRunRecord:
        match record_type:
            case "CHILD_CREATOR_DEPLOYMENT_BINDING":
                return _BindingIdentityDecoder().decode(item, context)
            case "CHILD_INPUT_ADMISSION":
                return _AdmissionIdentityDecoder().decode(item, context)
            case "CHILD_RUN_EXPORT_DECLARATION":
                return _ExportIdentityDecoder().decode(item, context)
            case "CHILD_RUN_RUNTIME_RELATION":
                return _RelationIdentityDecoder().decode(item, context)
            case "CHILD_RUN_CONFLICT_OBSERVATION":
                return _ConflictIdentityDecoder().decode(item, context)
            case "CHILD_RUN_CREATE_COMMAND":
                return _CommandIdentityDecoder().decode(item, context)
            case "CHILD_RUN_OBSERVE_QUERY":
                return _QueryIdentityDecoder().decode(item, context)
            case (
                "CHILD_RUN_CREATED"
                | "CHILD_RUN_CREATE_EXACT_EXISTING"
                | "CHILD_RUN_CREATE_CONFLICT"
                | "CHILD_RUN_CREATE_REJECTED"
                | "CHILD_RUN_CREATE_INDETERMINATE"
                | "CHILD_RUN_CREATE_ERROR"
            ):
                return _CreateResultIdentityDecoder().decode(item, context)
            case (
                "CHILD_RUN_OBSERVED_EXACT_EXISTING"
                | "CHILD_RUN_OBSERVED_ABSENT"
                | "CHILD_RUN_OBSERVED_CONFLICT"
                | "CHILD_RUN_OBSERVE_INDETERMINATE"
                | "CHILD_RUN_OBSERVE_ERROR"
            ):
                return _ObserveResultIdentityDecoder().decode(item, context)
            case _:
                raise ValueError("unsupported child-run record_type")


@dataclass(frozen=True, slots=True)
class _DecodedCreateCommon:
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str


@dataclass(frozen=True, slots=True)
class _DecodedObserveCommon:
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str


@dataclass(frozen=True, slots=True)
class _DecodedObservation:
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity


def _decode_create_common(item: JsonObject) -> _DecodedCreateCommon:
    return _DecodedCreateCommon(
        command_identity=WorkflowChildRunCreateCommandIdentity(
            _string(item, "command_identity")
        ),
        creation_dispatch_identity=WorkflowChildRunCreationDispatchIdentity(
            _string(item, "creation_dispatch_identity")
        ),
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            _string(item, "creation_request_identity")
        ),
        parent_workflow_run_identity=WorkflowRunIdentity(
            _string(item, "parent_workflow_run_identity")
        ),
        parent_task_invocation_identity=WorkflowTaskInvocationIdentity(
            _string(item, "parent_task_invocation_identity")
        ),
        parent_task_occurrence_identity=WorkflowTaskOccurrenceIdentity(
            _string(item, "parent_task_occurrence_identity")
        ),
        preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
            _string(item, "preallocated_child_target_identity")
        ),
        contract_version=_string(item, "contract_version"),
    )


def _decode_observe_common(item: JsonObject) -> _DecodedObserveCommon:
    return _DecodedObserveCommon(
        query_identity=WorkflowChildRunObserveQueryIdentity(
            _string(item, "query_identity")
        ),
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            _string(item, "creation_request_identity")
        ),
        preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
            _string(item, "preallocated_child_target_identity")
        ),
        contract_version=_string(item, "contract_version"),
    )


def _decode_observation(item: JsonObject) -> _DecodedObservation:
    return _DecodedObservation(
        registry_source_identity=WorkflowChildRegistrySourceIdentity(
            _string(item, "registry_source_identity")
        ),
        observed_registry_snapshot_identity=WorkflowChildRegistrySnapshotIdentity(
            _string(item, "observed_registry_snapshot_identity")
        ),
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            _string(item, "observation_reference_identity")
        ),
    )


def _decode_create_result(record_type: str, item: JsonObject) -> CreateResultValue:
    common_keys = set(_create_common_fields_keys()) | {"identity", "record_type"}
    observation_key = {"observation_reference_identity"}
    common = _decode_create_common(item)
    if record_type in {"CHILD_RUN_CREATED", "CHILD_RUN_CREATE_EXACT_EXISTING"}:
        _closed(item, common_keys | observation_key | {"relation"})
        relation = _decode_nested(
            _json_object(item, "relation"), "CHILD_RUN_RUNTIME_RELATION"
        )
        observation = WorkflowRetainedObservationReferenceIdentity(
            _string(item, "observation_reference_identity")
        )
        result_class = (
            ChildRunCreated
            if record_type == "CHILD_RUN_CREATED"
            else ChildRunCreateExactExisting
        )
        return result_class(
            command_identity=common.command_identity,
            creation_dispatch_identity=common.creation_dispatch_identity,
            creation_request_identity=common.creation_request_identity,
            parent_workflow_run_identity=common.parent_workflow_run_identity,
            parent_task_invocation_identity=common.parent_task_invocation_identity,
            parent_task_occurrence_identity=common.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            relation=relation,
            observation_reference_identity=observation,
            contract_version=common.contract_version,
        )
    if record_type == "CHILD_RUN_CREATE_CONFLICT":
        _closed(item, common_keys | observation_key | {"conflicts"})
        conflicts = tuple(
            _decode_nested(value, "CHILD_RUN_CONFLICT_OBSERVATION")
            for value in _bounded_array(
                item, "conflicts", minimum=1, maximum=MAX_CHILD_CONFLICTS
            )
        )
        return ChildRunCreateConflict(
            command_identity=common.command_identity,
            creation_dispatch_identity=common.creation_dispatch_identity,
            creation_request_identity=common.creation_request_identity,
            parent_workflow_run_identity=common.parent_workflow_run_identity,
            parent_task_invocation_identity=common.parent_task_invocation_identity,
            parent_task_occurrence_identity=common.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            conflicts=conflicts,
            observation_reference_identity=(
                WorkflowRetainedObservationReferenceIdentity(
                    _string(item, "observation_reference_identity")
                )
            ),
            contract_version=common.contract_version,
        )
    if record_type == "CHILD_RUN_CREATE_REJECTED":
        _closed(item, common_keys | observation_key | {"reason_codes"})
        return ChildRunCreateRejected(
            command_identity=common.command_identity,
            creation_dispatch_identity=common.creation_dispatch_identity,
            creation_request_identity=common.creation_request_identity,
            parent_workflow_run_identity=common.parent_workflow_run_identity,
            parent_task_invocation_identity=common.parent_task_invocation_identity,
            parent_task_occurrence_identity=common.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            reason_codes=_string_tuple(item, "reason_codes"),
            observation_reference_identity=(
                WorkflowRetainedObservationReferenceIdentity(
                    _string(item, "observation_reference_identity")
                )
            ),
            contract_version=common.contract_version,
        )
    if record_type == "CHILD_RUN_CREATE_INDETERMINATE":
        _closed(item, common_keys | observation_key)
        return ChildRunCreateIndeterminate(
            command_identity=common.command_identity,
            creation_dispatch_identity=common.creation_dispatch_identity,
            creation_request_identity=common.creation_request_identity,
            parent_workflow_run_identity=common.parent_workflow_run_identity,
            parent_task_invocation_identity=common.parent_task_invocation_identity,
            parent_task_occurrence_identity=common.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            observation_reference_identity=(
                WorkflowRetainedObservationReferenceIdentity(
                    _string(item, "observation_reference_identity")
                )
            ),
            contract_version=common.contract_version,
        )
    if record_type != "CHILD_RUN_CREATE_ERROR":
        raise ValueError("unsupported create-result record_type")
    _closed(item, common_keys | observation_key | {"failure_codes"})
    observation_value = _optional_string(item, "observation_reference_identity")
    return ChildRunCreateError(
        command_identity=common.command_identity,
        creation_dispatch_identity=common.creation_dispatch_identity,
        creation_request_identity=common.creation_request_identity,
        parent_workflow_run_identity=common.parent_workflow_run_identity,
        parent_task_invocation_identity=common.parent_task_invocation_identity,
        parent_task_occurrence_identity=common.parent_task_occurrence_identity,
        preallocated_child_target_identity=common.preallocated_child_target_identity,
        failure_codes=_string_tuple(item, "failure_codes"),
        observation_reference_identity=(
            None
            if observation_value is None
            else WorkflowRetainedObservationReferenceIdentity(observation_value)
        ),
        contract_version=common.contract_version,
    )


def _decode_observe_result(record_type: str, item: JsonObject) -> ObserveResultValue:
    common_keys = set(_observe_common_fields_keys()) | {"identity", "record_type"}
    observation_keys = {
        "registry_source_identity",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    }
    common = _decode_observe_common(item)
    if record_type == "CHILD_RUN_OBSERVE_ERROR":
        _closed(item, common_keys | observation_keys | {"failure_codes"})
        source_value = _optional_string(item, "registry_source_identity")
        snapshot_value = _optional_string(item, "observed_registry_snapshot_identity")
        observation_value = _optional_string(item, "observation_reference_identity")
        return ChildRunObserveError(
            query_identity=common.query_identity,
            creation_request_identity=common.creation_request_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            failure_codes=_string_tuple(item, "failure_codes"),
            registry_source_identity=(
                None
                if source_value is None
                else WorkflowChildRegistrySourceIdentity(source_value)
            ),
            observed_registry_snapshot_identity=(
                None
                if snapshot_value is None
                else WorkflowChildRegistrySnapshotIdentity(snapshot_value)
            ),
            observation_reference_identity=(
                None
                if observation_value is None
                else WorkflowRetainedObservationReferenceIdentity(observation_value)
            ),
            contract_version=common.contract_version,
        )
    observation = _decode_observation(item)
    if record_type == "CHILD_RUN_OBSERVED_EXACT_EXISTING":
        _closed(item, common_keys | observation_keys | {"relation"})
        return ChildRunObservedExactExisting(
            query_identity=common.query_identity,
            creation_request_identity=common.creation_request_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            relation=_decode_nested(
                _json_object(item, "relation"), "CHILD_RUN_RUNTIME_RELATION"
            ),
            registry_source_identity=observation.registry_source_identity,
            observed_registry_snapshot_identity=(
                observation.observed_registry_snapshot_identity
            ),
            observation_reference_identity=(observation.observation_reference_identity),
            contract_version=common.contract_version,
        )
    if record_type == "CHILD_RUN_OBSERVED_CONFLICT":
        _closed(item, common_keys | observation_keys | {"conflicts"})
        return ChildRunObservedConflict(
            query_identity=common.query_identity,
            creation_request_identity=common.creation_request_identity,
            preallocated_child_target_identity=(
                common.preallocated_child_target_identity
            ),
            conflicts=tuple(
                _decode_nested(value, "CHILD_RUN_CONFLICT_OBSERVATION")
                for value in _bounded_array(
                    item, "conflicts", minimum=1, maximum=MAX_CHILD_CONFLICTS
                )
            ),
            registry_source_identity=observation.registry_source_identity,
            observed_registry_snapshot_identity=(
                observation.observed_registry_snapshot_identity
            ),
            observation_reference_identity=(observation.observation_reference_identity),
            contract_version=common.contract_version,
        )
    result_class: type[ChildRunObservedAbsent | ChildRunObserveIndeterminate]
    if record_type == "CHILD_RUN_OBSERVED_ABSENT":
        result_class = ChildRunObservedAbsent
    elif record_type == "CHILD_RUN_OBSERVE_INDETERMINATE":
        result_class = ChildRunObserveIndeterminate
    else:
        raise ValueError("unsupported observe-result record_type")
    _closed(item, common_keys | observation_keys)
    return result_class(
        query_identity=common.query_identity,
        creation_request_identity=common.creation_request_identity,
        preallocated_child_target_identity=common.preallocated_child_target_identity,
        registry_source_identity=observation.registry_source_identity,
        observed_registry_snapshot_identity=(
            observation.observed_registry_snapshot_identity
        ),
        observation_reference_identity=observation.observation_reference_identity,
        contract_version=common.contract_version,
    )


def _relation_from_json(item: _RelationRecordJson) -> ChildRunRuntimeRelation:
    return ChildRunRuntimeRelation(
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            item["creation_request_identity"]
        ),
        parent_workflow_run_identity=WorkflowRunIdentity(
            item["parent_workflow_run_identity"]
        ),
        parent_task_invocation_identity=WorkflowTaskInvocationIdentity(
            item["parent_task_invocation_identity"]
        ),
        parent_task_occurrence_identity=WorkflowTaskOccurrenceIdentity(
            item["parent_task_occurrence_identity"]
        ),
        preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
            item["preallocated_child_target_identity"]
        ),
        actual_child_run_identity=WorkflowRunIdentity(
            item["actual_child_run_identity"]
        ),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity(
            item["actual_child_net_instance_identity"]
        ),
        child_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            item["child_definition_revision_identity"]
        ),
        child_execution_plan_identity=WorkflowExecutionPlanIdentity(
            item["child_execution_plan_identity"]
        ),
        child_subject_identity=WorkflowSubjectIdentity(item["child_subject_identity"]),
        contract_version=item["contract_version"],
    )


def _conflict_from_json(item: _ConflictRecordJson) -> ChildRunConflictObservation:
    run = item["observed_child_run_identity"]
    net = item["observed_child_net_instance_identity"]
    definition = item["observed_definition_revision_identity"]
    plan = item["observed_execution_plan_identity"]
    return ChildRunConflictObservation(
        observed_child_run_identity=None if run is None else WorkflowRunIdentity(run),
        observed_child_net_instance_identity=(
            None if net is None else WorkflowNetInstanceIdentity(net)
        ),
        observed_definition_revision_identity=(
            None
            if definition is None
            else WorkflowTaskDefinitionRevisionIdentity(definition)
        ),
        observed_execution_plan_identity=(
            None if plan is None else WorkflowExecutionPlanIdentity(plan)
        ),
        contract_version=item["contract_version"],
    )


def _payload_reference_from_json(
    item: _PayloadReferenceJson,
) -> WorkflowDomainPayloadReference:
    from .identities import WorkflowPayloadSchemaIdentity

    return WorkflowDomainPayloadReference(
        payload_identity=item["payload_identity"],
        schema_identity=WorkflowPayloadSchemaIdentity(item["schema_identity"]),
        media_type=item["media_type"],
        sha256=item["sha256"],
        byte_size=item["byte_size"],
        artifact_identity=item["artifact_identity"],
    )


type _NestedRecord = (
    ChildRunAdmittedInput
    | ChildRunExportDeclaration
    | ChildRunRuntimeRelation
    | ChildRunConflictObservation
)


@overload
def _decode_nested(
    value: JsonValue, expected_type: Literal["CHILD_INPUT_ADMISSION"]
) -> ChildRunAdmittedInput: ...


@overload
def _decode_nested(
    value: JsonValue, expected_type: Literal["CHILD_RUN_EXPORT_DECLARATION"]
) -> ChildRunExportDeclaration: ...


@overload
def _decode_nested(
    value: JsonValue, expected_type: Literal["CHILD_RUN_RUNTIME_RELATION"]
) -> ChildRunRuntimeRelation: ...


@overload
def _decode_nested(
    value: JsonValue, expected_type: Literal["CHILD_RUN_CONFLICT_OBSERVATION"]
) -> ChildRunConflictObservation: ...


def _decode_nested(value: JsonValue, expected_type: str) -> _NestedRecord:
    if type(value) is not dict:
        raise TypeError("nested child-run record must be an object")
    if value.get("record_type") != expected_type:
        raise ValueError("nested child-run record has wrong record_type")
    decoded = _decode_record_object(
        value,
        child_definition=None,
        creator_deployment_binding=None,
    )
    if type(decoded) not in {
        ChildRunAdmittedInput,
        ChildRunExportDeclaration,
        ChildRunRuntimeRelation,
        ChildRunConflictObservation,
    }:
        raise TypeError("nested child-run record has an unsupported type")
    return cast(_NestedRecord, decoded)


def _require_record_type(item: JsonObject, expected: str) -> None:
    if _string(item, "record_type") != expected:
        raise ValueError("nested child-run record has wrong record_type")


def _closed(item: JsonObject, expected: set[str]) -> None:
    actual = set(item)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(
            f"child-run record keys differ; missing={missing}, extra={extra}"
        )


def _string(item: JsonObject, field_name: str) -> str:
    value = item[field_name]
    if type(value) is not str:
        raise TypeError(f"{field_name} must be a string")
    return value


def _optional_string(item: JsonObject, field_name: str) -> str | None:
    value = item[field_name]
    if value is None:
        return None
    if type(value) is not str:
        raise TypeError(f"{field_name} must be a string or null")
    return value


def _integer(item: JsonObject, field_name: str) -> int:
    value = item[field_name]
    if type(value) is not int:
        raise TypeError(f"{field_name} must be an integer")
    return value


def _json_object(item: JsonObject, field_name: str) -> JsonObject:
    value = item[field_name]
    if type(value) is not dict:
        raise TypeError(f"{field_name} must be an object")
    return value


def _bounded_array(
    item: JsonObject,
    field_name: str,
    *,
    maximum: int,
    minimum: int = 0,
) -> list[JsonValue]:
    value = item[field_name]
    if type(value) is not list:
        raise TypeError(f"{field_name} must be an array")
    if not minimum <= len(value) <= maximum:
        raise ValueError(f"{field_name} must contain {minimum}..{maximum} entries")
    return value


def _string_tuple(item: JsonObject, field_name: str) -> tuple[str, ...]:
    values = _bounded_array(item, field_name, minimum=1, maximum=MAX_CHILD_CONFLICTS)
    if any(type(value) is not str for value in values):
        raise TypeError(f"{field_name} must contain strings")
    return tuple(cast(str, value) for value in values)


def _binding_fields_keys() -> tuple[str, ...]:
    return (
        "contract_version",
        "creator_implementation_identity",
        "creator_manifest_identity",
        "deployment_identity",
        "worker_environment_identity",
    )


def _admission_fields_keys() -> tuple[str, ...]:
    return (
        "admission_evidence_identity",
        "contract_version",
        "kind",
        "ordinal",
        "payload_reference_identity",
        "port_declaration_identity",
        "provenance_identity",
        "role",
    )


def _export_fields_keys() -> tuple[str, ...]:
    return (
        "contract_version",
        "kind",
        "maximum_count",
        "minimum_count",
        "payload_contract_identity",
        "port_declaration_identity",
        "role",
    )


def _relation_fields_keys() -> tuple[str, ...]:
    return (
        tuple(_relation_fields.__annotations__)
        if False
        else (
            "actual_child_net_instance_identity",
            "actual_child_run_identity",
            "child_definition_revision_identity",
            "child_execution_plan_identity",
            "child_subject_identity",
            "contract_version",
            "creation_request_identity",
            "parent_task_invocation_identity",
            "parent_task_occurrence_identity",
            "parent_workflow_run_identity",
            "preallocated_child_target_identity",
        )
    )


def _conflict_fields_keys() -> tuple[str, ...]:
    return (
        "contract_version",
        "observed_child_net_instance_identity",
        "observed_child_run_identity",
        "observed_definition_revision_identity",
        "observed_execution_plan_identity",
    )


def _command_fields_keys() -> tuple[str, ...]:
    return (
        "admitted_input_identities",
        "child_definition_revision_identity",
        "child_execution_plan_identity",
        "child_subject_identity",
        "contract_version",
        "creation_dispatch_identity",
        "creation_request_identity",
        "creator_authority_identity",
        "creator_deployment_binding_identity",
        "creator_manifest_identity",
        "export_declaration_identities",
        "parent_task_invocation_identity",
        "parent_task_occurrence_identity",
        "parent_workflow_run_identity",
        "preallocated_child_target_identity",
    )


def _query_fields_keys() -> tuple[str, ...]:
    return (
        "contract_version",
        "creation_request_identity",
        "expected_child_definition_revision_identity",
        "expected_child_execution_plan_identity",
        "preallocated_child_target_identity",
        "registry_observer_authority_identity",
        "registry_source_identity",
        "requested_registry_snapshot_identity",
    )


def _create_common_fields_keys() -> tuple[str, ...]:
    return (
        "command_identity",
        "contract_version",
        "creation_dispatch_identity",
        "creation_request_identity",
        "parent_task_invocation_identity",
        "parent_task_occurrence_identity",
        "parent_workflow_run_identity",
        "preallocated_child_target_identity",
    )


def _observe_common_fields_keys() -> tuple[str, ...]:
    return (
        "contract_version",
        "creation_request_identity",
        "preallocated_child_target_identity",
        "query_identity",
    )


__all__: tuple[str, ...] = ()
