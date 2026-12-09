"""Shared immutable structural child Workflow run candidate records."""

from __future__ import annotations

from dataclasses import dataclass, field

from ...cpn.names import CpnFragmentPortName
from ...identities import WorkflowNetInstanceIdentity
from ...task.boundary.contracts import TaskPayloadResultContract
from ...task.boundary.identities import (
    TaskConstructorBoundaryIdentity,
    TaskMethodBoundaryIdentity,
)
from ...task.boundary.records import TaskArgumentPort
from ...task.identities import (
    TaskContentIdentity,
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowTaskPayloadContractIdentity,
)
from ...task.payloads import WorkflowDomainPayloadReference
from ...task.source import Workflow
from ..identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildInputAdmissionIdentity,
    WorkflowChildRunConflictObservationIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunExportDeclarationIdentity,
    WorkflowChildRunRuntimeRelationIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
)
from ._identity_values import (
    admission_identity_value,
    conflict_identity_value,
    export_identity_value,
    relation_identity_value,
)
from ._validation import (
    MAX_CHILD_CONFLICTS,
    MAX_CHILD_EXPORT_DECLARATIONS,
    MAX_CHILD_INPUT_ADMISSIONS,
    require_exact_tuple,
    require_exact_type,
    require_optional_exact_type,
    require_sorted,
    require_unique,
    validate_contract_version,
    validate_ordinal,
    validate_role,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunAdmittedInput:
    """Retain one exact admitted child boundary-argument binding."""

    identity: WorkflowChildInputAdmissionIdentity = field(init=False)
    boundary_identity: TaskConstructorBoundaryIdentity | TaskMethodBoundaryIdentity
    port_name: CpnFragmentPortName
    role: str
    ordinal: int
    payload_reference_identity: WorkflowDomainPayloadReferenceIdentity
    payload_reference: WorkflowDomainPayloadReference
    provenance_identity: WorkflowAdmissionProvenanceIdentity
    admission_evidence_identity: WorkflowAdmissionEvidenceIdentity
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.boundary_identity) not in {
            TaskConstructorBoundaryIdentity,
            TaskMethodBoundaryIdentity,
        }:
            raise TypeError(
                "boundary_identity must be an exact constructor or method "
                "boundary identity"
            )
        require_exact_type(self.port_name, CpnFragmentPortName, "port_name")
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
        validate_contract_version(self.contract_version)
        if self.payload_reference.identity != self.payload_reference_identity:
            raise ValueError("payload reference identity differs from reference")
        object.__setattr__(
            self,
            "identity",
            WorkflowChildInputAdmissionIdentity(
                admission_identity_value(
                    boundary_identity=self.boundary_identity,
                    port_name=self.port_name,
                    role=self.role,
                    ordinal=self.ordinal,
                    payload_reference_identity=self.payload_reference_identity,
                    payload_reference=self.payload_reference,
                    provenance_identity=self.provenance_identity,
                    admission_evidence_identity=(self.admission_evidence_identity),
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunExportDeclaration:
    """Declare one exact payload-valued child method exit port."""

    identity: WorkflowChildRunExportDeclarationIdentity = field(init=False)
    method_boundary_identity: TaskMethodBoundaryIdentity
    port_name: CpnFragmentPortName
    payload_contract_identity: WorkflowTaskPayloadContractIdentity
    contract_version: str

    def __post_init__(self) -> None:
        require_exact_type(
            self.method_boundary_identity,
            TaskMethodBoundaryIdentity,
            "method_boundary_identity",
        )
        require_exact_type(self.port_name, CpnFragmentPortName, "port_name")
        require_exact_type(
            self.payload_contract_identity,
            WorkflowTaskPayloadContractIdentity,
            "payload_contract_identity",
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunExportDeclarationIdentity(
                export_identity_value(
                    method_boundary_identity=self.method_boundary_identity,
                    port_name=self.port_name,
                    payload_contract_identity=self.payload_contract_identity,
                    contract_version=self.contract_version,
                )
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
    child_workflow_identity: TaskContentIdentity
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    child_subject_identity: WorkflowSubjectIdentity
    contract_version: str

    def __post_init__(self) -> None:
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.creation_request_identity,
                WorkflowChildRunCreationRequestIdentity,
                "creation_request_identity",
            ),
            (
                self.parent_workflow_run_identity,
                WorkflowRunIdentity,
                "parent_workflow_run_identity",
            ),
            (
                self.parent_task_invocation_identity,
                WorkflowTaskInvocationIdentity,
                "parent_task_invocation_identity",
            ),
            (
                self.parent_task_occurrence_identity,
                WorkflowTaskOccurrenceIdentity,
                "parent_task_occurrence_identity",
            ),
            (
                self.preallocated_child_target_identity,
                WorkflowChildRunTargetIdentity,
                "preallocated_child_target_identity",
            ),
            (
                self.actual_child_run_identity,
                WorkflowRunIdentity,
                "actual_child_run_identity",
            ),
            (
                self.actual_child_net_instance_identity,
                WorkflowNetInstanceIdentity,
                "actual_child_net_instance_identity",
            ),
            (
                self.child_workflow_identity,
                TaskContentIdentity,
                "child_workflow_identity",
            ),
            (
                self.child_execution_plan_identity,
                WorkflowExecutionPlanIdentity,
                "child_execution_plan_identity",
            ),
            (
                self.child_subject_identity,
                WorkflowSubjectIdentity,
                "child_subject_identity",
            ),
        )
        for value, expected, label in checks:
            require_exact_type(value, expected, label)
        validate_contract_version(self.contract_version)
        if self.parent_workflow_run_identity == self.actual_child_run_identity:
            raise ValueError("parent and actual child run identities must differ")
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunRuntimeRelationIdentity(
                relation_identity_value(
                    creation_request_identity=self.creation_request_identity,
                    parent_workflow_run_identity=(self.parent_workflow_run_identity),
                    parent_task_invocation_identity=(
                        self.parent_task_invocation_identity
                    ),
                    parent_task_occurrence_identity=(
                        self.parent_task_occurrence_identity
                    ),
                    preallocated_child_target_identity=(
                        self.preallocated_child_target_identity
                    ),
                    actual_child_run_identity=self.actual_child_run_identity,
                    actual_child_net_instance_identity=(
                        self.actual_child_net_instance_identity
                    ),
                    child_workflow_identity=self.child_workflow_identity,
                    child_execution_plan_identity=(self.child_execution_plan_identity),
                    child_subject_identity=self.child_subject_identity,
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunConflictObservation:
    """Retain one bounded partial observation relevant to a target conflict."""

    identity: WorkflowChildRunConflictObservationIdentity = field(init=False)
    observed_child_run_identity: WorkflowRunIdentity | None
    observed_child_net_instance_identity: WorkflowNetInstanceIdentity | None
    observed_workflow_identity: TaskContentIdentity | None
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
            self.observed_workflow_identity,
            TaskContentIdentity,
            "observed_workflow_identity",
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
                self.observed_workflow_identity,
                self.observed_execution_plan_identity,
            )
        ):
            raise ValueError("conflict observation must contain at least one field")
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildRunConflictObservationIdentity(
                conflict_identity_value(
                    observed_child_run_identity=(self.observed_child_run_identity),
                    observed_child_net_instance_identity=(
                        self.observed_child_net_instance_identity
                    ),
                    observed_workflow_identity=self.observed_workflow_identity,
                    observed_execution_plan_identity=(
                        self.observed_execution_plan_identity
                    ),
                    contract_version=self.contract_version,
                )
            ),
        )


def _validate_admissions(
    value: tuple[ChildRunAdmittedInput, ...],
    workflow: Workflow,
    contract_version: str,
) -> tuple[ChildRunAdmittedInput, ...]:
    """Validate exact payload-argument admissions against a Workflow."""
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
        key=lambda item: (
            item.boundary_identity,
            item.port_name,
            item.ordinal,
        ),
    )
    require_sorted(
        admissions,
        "admitted_inputs",
        key=lambda item: (
            item.boundary_identity.value.encode("ascii"),
            item.ordinal,
            item.port_name.value.encode("ascii"),
            item.identity.value.encode("ascii"),
        ),
    )
    expected: list[
        tuple[
            TaskConstructorBoundaryIdentity | TaskMethodBoundaryIdentity,
            TaskArgumentPort,
        ]
    ] = [
        (workflow.constructor_boundary.identity, argument)
        for argument in workflow.constructor_boundary.arguments
    ]
    expected.extend(
        (boundary.identity, argument)
        for boundary in workflow.method_boundaries
        for argument in boundary.arguments
    )
    expected.sort(
        key=lambda item: (
            item[0].value,
            item[1].ordinal,
            item[1].port_name.value,
        )
    )
    if len(admissions) != len(expected):
        raise ValueError("admitted inputs must cover every payload argument")
    for admission, (boundary_identity, argument) in zip(
        admissions, expected, strict=True
    ):
        if admission.contract_version != contract_version:
            raise ValueError("admitted input contract version differs from command")
        if (
            admission.boundary_identity != boundary_identity
            or admission.port_name != argument.port_name
            or admission.role != argument.role
            or admission.ordinal != argument.ordinal
        ):
            raise ValueError("admitted input differs from boundary argument")
        reference = admission.payload_reference
        contract = argument.payload_contract
        if (
            reference.schema_identity != contract.schema_identity
            or reference.media_type != contract.media_type
        ):
            raise ValueError("admitted input payload metadata differs from port")
        if reference.byte_size > contract.maximum_owner_byte_length:
            raise ValueError("admitted input exceeds boundary byte bound")
    return admissions


def _workflow_payload_exports(
    workflow: Workflow,
) -> tuple[
    tuple[
        TaskMethodBoundaryIdentity,
        CpnFragmentPortName,
        WorkflowTaskPayloadContractIdentity,
    ],
    ...,
]:
    """Return every payload-valued method exit in canonical boundary order."""
    result: list[
        tuple[
            TaskMethodBoundaryIdentity,
            CpnFragmentPortName,
            WorkflowTaskPayloadContractIdentity,
        ]
    ] = []
    for boundary in workflow.method_boundaries:
        contract = boundary.result.contract
        if type(contract) is TaskPayloadResultContract:
            result.append(
                (
                    boundary.identity,
                    boundary.result.port_name,
                    contract.payload_contract.identity,
                )
            )
        result.extend(
            (
                boundary.identity,
                error.port_name,
                error.contract.payload_contract.identity,
            )
            for error in boundary.errors
        )
    return tuple(
        sorted(
            result,
            key=lambda item: (item[0].value, item[1].value),
        )
    )


def _validate_exports(
    value: tuple[ChildRunExportDeclaration, ...],
    workflow: Workflow,
    contract_version: str,
) -> tuple[ChildRunExportDeclaration, ...]:
    """Validate exact payload-valued method exits against a Workflow."""
    exports = require_exact_tuple(
        value,
        item_type=ChildRunExportDeclaration,
        label="export_declarations",
        maximum=MAX_CHILD_EXPORT_DECLARATIONS,
    )
    require_unique(exports, "export_declarations", key=lambda item: item.identity)
    require_unique(
        exports,
        "export ports",
        key=lambda item: (item.method_boundary_identity, item.port_name),
    )
    require_sorted(
        exports,
        "export_declarations",
        key=lambda item: (
            item.method_boundary_identity.value.encode("ascii"),
            item.port_name.value.encode("ascii"),
            item.identity.value.encode("ascii"),
        ),
    )
    expected = _workflow_payload_exports(workflow)
    if len(exports) != len(expected):
        raise ValueError("exports must cover every payload-valued method exit")
    for declaration, expected_port in zip(exports, expected, strict=True):
        if declaration.contract_version != contract_version:
            raise ValueError("export contract version differs from command")
        if (
            declaration.method_boundary_identity,
            declaration.port_name,
            declaration.payload_contract_identity,
        ) != expected_port:
            raise ValueError("export declaration differs from method exit")
    return exports


def _validate_conflicts(
    value: tuple[ChildRunConflictObservation, ...],
) -> tuple[ChildRunConflictObservation, ...]:
    """Validate a bounded canonical non-empty conflict set."""
    conflicts = require_exact_tuple(
        value,
        item_type=ChildRunConflictObservation,
        label="conflicts",
        minimum=1,
        maximum=MAX_CHILD_CONFLICTS,
    )
    require_unique(conflicts, "conflicts", key=lambda item: item.identity)
    require_sorted(
        conflicts,
        "conflicts",
        key=lambda item: item.identity.value.encode("ascii"),
    )
    return conflicts


def _conflicts_demonstrable(
    conflicts: tuple[ChildRunConflictObservation, ...],
    *,
    expected_workflow_identity: TaskContentIdentity,
    expected_plan_identity: WorkflowExecutionPlanIdentity,
) -> bool:
    """Return whether retained observations demonstrate semantic conflict."""
    if any(
        (
            item.observed_workflow_identity is not None
            and item.observed_workflow_identity != expected_workflow_identity
        )
        or (
            item.observed_execution_plan_identity is not None
            and item.observed_execution_plan_identity != expected_plan_identity
        )
        for item in conflicts
    ):
        return True
    runtime_pairs = {
        (
            item.observed_child_run_identity,
            item.observed_child_net_instance_identity,
        )
        for item in conflicts
        if item.observed_child_run_identity is not None
        and item.observed_child_net_instance_identity is not None
    }
    return len(runtime_pairs) > 1
