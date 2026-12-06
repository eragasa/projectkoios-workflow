"""Shared immutable structural child Workflow run candidate records."""

from __future__ import annotations

from dataclasses import dataclass, field

from .._candidate_no_pickle import CandidateNoPickle
from ..definitions import WorkflowDefinition, WorkflowTaskPortKind
from ..identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildInputAdmissionIdentity,
    WorkflowChildRunConflictObservationIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunExportDeclarationIdentity,
    WorkflowChildRunRuntimeRelationIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowTaskPayloadContractIdentity,
    WorkflowTaskPortDeclarationIdentity,
)
from ..payloads import WorkflowDomainPayloadReference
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
class ChildRunAdmittedInput(CandidateNoPickle):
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
                admission_identity_value(
                    port_declaration_identity=self.port_declaration_identity,
                    role=self.role,
                    ordinal=self.ordinal,
                    kind=self.kind,
                    payload_reference_identity=self.payload_reference_identity,
                    payload_reference=self.payload_reference,
                    provenance_identity=self.provenance_identity,
                    admission_evidence_identity=self.admission_evidence_identity,
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunExportDeclaration(CandidateNoPickle):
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
                export_identity_value(
                    port_declaration_identity=self.port_declaration_identity,
                    role=self.role,
                    kind=self.kind,
                    payload_contract_identity=self.payload_contract_identity,
                    minimum_count=self.minimum_count,
                    maximum_count=self.maximum_count,
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunRuntimeRelation(CandidateNoPickle):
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
                relation_identity_value(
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
                    actual_child_run_identity=self.actual_child_run_identity,
                    actual_child_net_instance_identity=(
                        self.actual_child_net_instance_identity
                    ),
                    child_definition_revision_identity=(
                        self.child_definition_revision_identity
                    ),
                    child_execution_plan_identity=(self.child_execution_plan_identity),
                    child_subject_identity=self.child_subject_identity,
                    contract_version=self.contract_version,
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ChildRunConflictObservation(CandidateNoPickle):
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
                conflict_identity_value(
                    observed_child_run_identity=self.observed_child_run_identity,
                    observed_child_net_instance_identity=(
                        self.observed_child_net_instance_identity
                    ),
                    observed_definition_revision_identity=(
                        self.observed_definition_revision_identity
                    ),
                    observed_execution_plan_identity=(
                        self.observed_execution_plan_identity
                    ),
                    contract_version=self.contract_version,
                )
            ),
        )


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
    expected_definition_identity: WorkflowTaskDefinitionRevisionIdentity,
    expected_plan_identity: WorkflowExecutionPlanIdentity,
) -> bool:
    if any(
        (
            item.observed_definition_revision_identity is not None
            and item.observed_definition_revision_identity
            != expected_definition_identity
        )
        or (
            item.observed_execution_plan_identity is not None
            and item.observed_execution_plan_identity != expected_plan_identity
        )
        for item in conflicts
    ):
        return True
    exact_candidates = {
        (
            item.observed_child_run_identity,
            item.observed_child_net_instance_identity,
            item.observed_definition_revision_identity,
            item.observed_execution_plan_identity,
        )
        for item in conflicts
        if item.observed_child_run_identity is not None
        and item.observed_child_net_instance_identity is not None
        and item.observed_definition_revision_identity is not None
        and item.observed_execution_plan_identity is not None
    }
    return len(exact_candidates) > 1


__all__: tuple[str, ...] = ()
