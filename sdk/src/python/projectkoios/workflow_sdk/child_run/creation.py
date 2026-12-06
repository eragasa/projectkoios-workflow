"""Creation records and nominal creator port for child Workflow runs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import InitVar, dataclass, field
from typing import ClassVar, cast

from .._candidate_no_pickle import CandidateNoPickle
from ..definitions import WorkflowDefinition
from ..identities import (
    WorkflowChildCreatorAuthorityIdentity,
    WorkflowChildCreatorDeploymentBindingIdentity,
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildRunCreateCommandIdentity,
    WorkflowChildRunCreateResultIdentity,
    WorkflowChildRunCreationDispatchIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowIntegrationManifestIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowWorkerEnvironmentIdentity,
)
from ._identity_values import (
    binding_identity_value,
    command_identity_value,
    create_conflict_identity_value,
    create_error_identity_value,
    create_indeterminate_identity_value,
    create_rejected_identity_value,
    created_identity_value,
)
from ._port_sealing import _ChildPortMeta
from ._validation import (
    require_exact_type,
    require_optional_exact_type,
    validate_codes,
    validate_contract_version,
)
from .structure import (
    ChildRunAdmittedInput,
    ChildRunConflictObservation,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
    _conflicts_demonstrable,
    _validate_admissions,
    _validate_conflicts,
    _validate_exports,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreatorDeploymentBinding(CandidateNoPickle):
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
                binding_identity_value(
                    creator_implementation_identity=(
                        self.creator_implementation_identity
                    ),
                    creator_manifest_identity=self.creator_manifest_identity,
                    deployment_identity=self.deployment_identity,
                    worker_environment_identity=self.worker_environment_identity,
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateCommand(CandidateNoPickle):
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
                command_identity_value(
                    creation_dispatch_identity=self.creation_dispatch_identity,
                    creation_request_identity=self.creation_request_identity,
                    parent_workflow_run_identity=self.parent_workflow_run_identity,
                    parent_task_invocation_identity=(
                        self.parent_task_invocation_identity
                    ),
                    parent_task_occurrence_identity=(
                        self.parent_task_occurrence_identity
                    ),
                    preallocated_child_target_identity=(
                        self.preallocated_child_target_identity
                    ),
                    child_definition_revision_identity=(
                        self.child_definition_revision_identity
                    ),
                    child_execution_plan_identity=(self.child_execution_plan_identity),
                    child_subject_identity=self.child_subject_identity,
                    admitted_input_identities=tuple(
                        item.identity for item in self.admitted_inputs
                    ),
                    export_declaration_identities=tuple(
                        item.identity for item in self.export_declarations
                    ),
                    creator_authority_identity=self.creator_authority_identity,
                    creator_manifest_identity=self.creator_manifest_identity,
                    creator_deployment_binding_identity=(
                        self.creator_deployment_binding_identity
                    ),
                    contract_version=self.contract_version,
                )
            ),
        )


_CREATE_RESULT_TYPES_READY = False


class ChildRunCreateResult(CandidateNoPickle, ABC):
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

type ChildRunCreateOutcome = (
    ChildRunCreated
    | ChildRunCreateExactExisting
    | ChildRunCreateConflict
    | ChildRunCreateRejected
    | ChildRunCreateIndeterminate
    | ChildRunCreateError
)
type _CreateResultValue = ChildRunCreateOutcome


def narrow_child_run_create_result(
    *, result: ChildRunCreateResult
) -> ChildRunCreateOutcome:
    """Narrow one exact creator return to the closed static outcome union."""
    if type(result) not in _CREATE_RESULT_TYPES:
        raise TypeError("unsupported child-run create result type")
    return cast(ChildRunCreateOutcome, result)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunCreateResults(CandidateNoPickle):
    """Construct exact create outcomes bound to one validated command."""

    command: ChildRunCreateCommand

    def __post_init__(self) -> None:
        require_exact_type(self.command, ChildRunCreateCommand, "command")

    def created(
        self,
        *,
        actual_child_run_identity: WorkflowRunIdentity,
        actual_child_net_instance_identity: WorkflowNetInstanceIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreated:
        require_exact_type(
            actual_child_run_identity,
            WorkflowRunIdentity,
            "actual_child_run_identity",
        )
        require_exact_type(
            actual_child_net_instance_identity,
            WorkflowNetInstanceIdentity,
            "actual_child_net_instance_identity",
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        relation = _create_runtime_relation(
            command=self.command,
            actual_child_run_identity=actual_child_run_identity,
            actual_child_net_instance_identity=actual_child_net_instance_identity,
        )
        return ChildRunCreated(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            relation=relation,
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )

    def exact_existing(
        self,
        *,
        actual_child_run_identity: WorkflowRunIdentity,
        actual_child_net_instance_identity: WorkflowNetInstanceIdentity,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateExactExisting:
        require_exact_type(
            actual_child_run_identity,
            WorkflowRunIdentity,
            "actual_child_run_identity",
        )
        require_exact_type(
            actual_child_net_instance_identity,
            WorkflowNetInstanceIdentity,
            "actual_child_net_instance_identity",
        )
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        relation = _create_runtime_relation(
            command=self.command,
            actual_child_run_identity=actual_child_run_identity,
            actual_child_net_instance_identity=actual_child_net_instance_identity,
        )
        return ChildRunCreateExactExisting(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            relation=relation,
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )

    def conflict(
        self,
        *,
        conflicts: tuple[ChildRunConflictObservation, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateConflict:
        _validate_conflicts(conflicts)
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        if not _conflicts_demonstrable(
            conflicts,
            expected_definition_identity=(
                self.command.child_definition_revision_identity
            ),
            expected_plan_identity=self.command.child_execution_plan_identity,
        ):
            raise ValueError("create conflicts are not demonstrable against command")
        return ChildRunCreateConflict(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            conflicts=conflicts,
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )

    def rejected(
        self,
        *,
        reason_codes: tuple[str, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateRejected:
        validate_codes(reason_codes, "reason_codes")
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunCreateRejected(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            reason_codes=reason_codes,
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )

    def indeterminate(
        self,
        *,
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateIndeterminate:
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunCreateIndeterminate(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )

    def error(self, *, failure_codes: tuple[str, ...]) -> ChildRunCreateError:
        validate_codes(failure_codes, "failure_codes")
        return ChildRunCreateError(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            failure_codes=failure_codes,
            observation_reference_identity=None,
            contract_version=self.command.contract_version,
        )

    def error_with_observation(
        self,
        *,
        failure_codes: tuple[str, ...],
        observation_reference_identity: WorkflowRetainedObservationReferenceIdentity,
    ) -> ChildRunCreateError:
        validate_codes(failure_codes, "failure_codes")
        require_exact_type(
            observation_reference_identity,
            WorkflowRetainedObservationReferenceIdentity,
            "observation_reference_identity",
        )
        return ChildRunCreateError(
            command_identity=self.command.identity,
            creation_dispatch_identity=self.command.creation_dispatch_identity,
            creation_request_identity=self.command.creation_request_identity,
            parent_workflow_run_identity=self.command.parent_workflow_run_identity,
            parent_task_invocation_identity=(
                self.command.parent_task_invocation_identity
            ),
            parent_task_occurrence_identity=(
                self.command.parent_task_occurrence_identity
            ),
            preallocated_child_target_identity=(
                self.command.preallocated_child_target_identity
            ),
            failure_codes=failure_codes,
            observation_reference_identity=observation_reference_identity,
            contract_version=self.command.contract_version,
        )


class ChildRunCreator(CandidateNoPickle, ABC, metaclass=_ChildPortMeta):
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


def _create_runtime_relation(
    *,
    command: ChildRunCreateCommand,
    actual_child_run_identity: WorkflowRunIdentity,
    actual_child_net_instance_identity: WorkflowNetInstanceIdentity,
) -> ChildRunRuntimeRelation:
    return ChildRunRuntimeRelation(
        creation_request_identity=command.creation_request_identity,
        parent_workflow_run_identity=command.parent_workflow_run_identity,
        parent_task_invocation_identity=command.parent_task_invocation_identity,
        parent_task_occurrence_identity=command.parent_task_occurrence_identity,
        preallocated_child_target_identity=command.preallocated_child_target_identity,
        actual_child_run_identity=actual_child_run_identity,
        actual_child_net_instance_identity=actual_child_net_instance_identity,
        child_definition_revision_identity=command.child_definition_revision_identity,
        child_execution_plan_identity=command.child_execution_plan_identity,
        child_subject_identity=command.child_subject_identity,
        contract_version=command.contract_version,
    )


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


def _set_create_result_identity(value: ChildRunCreateOutcome) -> None:
    if isinstance(value, (ChildRunCreated, ChildRunCreateExactExisting)):
        identity_value = created_identity_value(
            record_type=value._variant(),
            command_identity=value.command_identity,
            creation_dispatch_identity=value.creation_dispatch_identity,
            creation_request_identity=value.creation_request_identity,
            parent_workflow_run_identity=value.parent_workflow_run_identity,
            parent_task_invocation_identity=value.parent_task_invocation_identity,
            parent_task_occurrence_identity=value.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                value.preallocated_child_target_identity
            ),
            relation_identity=value.relation.identity,
            observation_reference_identity=value.observation_reference_identity,
            contract_version=value.contract_version,
        )
    elif type(value) is ChildRunCreateConflict:
        identity_value = create_conflict_identity_value(
            command_identity=value.command_identity,
            creation_dispatch_identity=value.creation_dispatch_identity,
            creation_request_identity=value.creation_request_identity,
            parent_workflow_run_identity=value.parent_workflow_run_identity,
            parent_task_invocation_identity=value.parent_task_invocation_identity,
            parent_task_occurrence_identity=value.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                value.preallocated_child_target_identity
            ),
            conflict_identities=tuple(item.identity for item in value.conflicts),
            observation_reference_identity=value.observation_reference_identity,
            contract_version=value.contract_version,
        )
    elif type(value) is ChildRunCreateRejected:
        identity_value = create_rejected_identity_value(
            command_identity=value.command_identity,
            creation_dispatch_identity=value.creation_dispatch_identity,
            creation_request_identity=value.creation_request_identity,
            parent_workflow_run_identity=value.parent_workflow_run_identity,
            parent_task_invocation_identity=value.parent_task_invocation_identity,
            parent_task_occurrence_identity=value.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                value.preallocated_child_target_identity
            ),
            reason_codes=value.reason_codes,
            observation_reference_identity=value.observation_reference_identity,
            contract_version=value.contract_version,
        )
    elif type(value) is ChildRunCreateIndeterminate:
        identity_value = create_indeterminate_identity_value(
            command_identity=value.command_identity,
            creation_dispatch_identity=value.creation_dispatch_identity,
            creation_request_identity=value.creation_request_identity,
            parent_workflow_run_identity=value.parent_workflow_run_identity,
            parent_task_invocation_identity=value.parent_task_invocation_identity,
            parent_task_occurrence_identity=value.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                value.preallocated_child_target_identity
            ),
            observation_reference_identity=value.observation_reference_identity,
            contract_version=value.contract_version,
        )
    else:
        assert type(value) is ChildRunCreateError
        identity_value = create_error_identity_value(
            command_identity=value.command_identity,
            creation_dispatch_identity=value.creation_dispatch_identity,
            creation_request_identity=value.creation_request_identity,
            parent_workflow_run_identity=value.parent_workflow_run_identity,
            parent_task_invocation_identity=value.parent_task_invocation_identity,
            parent_task_occurrence_identity=value.parent_task_occurrence_identity,
            preallocated_child_target_identity=(
                value.preallocated_child_target_identity
            ),
            failure_codes=value.failure_codes,
            observation_reference_identity=value.observation_reference_identity,
            contract_version=value.contract_version,
        )
    object.__setattr__(
        value,
        "identity",
        WorkflowChildRunCreateResultIdentity(identity_value),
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
        expected_definition_identity=command.child_definition_revision_identity,
        expected_plan_identity=command.child_execution_plan_identity,
    ):
        raise ValueError("create conflicts are not demonstrable against command")


__all__: tuple[str, ...] = ()
