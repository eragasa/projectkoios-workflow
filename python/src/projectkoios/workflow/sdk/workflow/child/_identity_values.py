"""Private identity-value assembly for child Workflow run SDK records."""

from __future__ import annotations

import hashlib

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue

from ... import identities as sdk_ids
from ...cpn.names import CpnFragmentPortName
from ...task import identities as task_ids
from ...task.boundary import identities as boundary_ids
from ...task.payloads import WorkflowDomainPayloadReference
from .. import identities as workflow_ids

_PREFIXES = {
    "CHILD_INPUT_ADMISSION": "projectkoios.workflow.child-input-admission:1:",
    "CHILD_CREATOR_DEPLOYMENT_BINDING": (
        "projectkoios.workflow.child-creator-deployment-binding:1:"
    ),
    "CHILD_RUN_EXPORT_DECLARATION": (
        "projectkoios.workflow.child-run-export-declaration:1:"
    ),
    "CHILD_RUN_RUNTIME_RELATION": (
        "projectkoios.workflow.child-run-runtime-relation:1:"
    ),
    "CHILD_RUN_CONFLICT_OBSERVATION": (
        "projectkoios.workflow.child-run-conflict-observation:1:"
    ),
    "CHILD_RUN_CREATE_COMMAND": "projectkoios.workflow.child-run-create-command:1:",
    "CHILD_RUN_CREATED": "projectkoios.workflow.child-run-create-result:1:",
    "CHILD_RUN_CREATE_EXACT_EXISTING": (
        "projectkoios.workflow.child-run-create-result:1:"
    ),
    "CHILD_RUN_CREATE_CONFLICT": "projectkoios.workflow.child-run-create-result:1:",
    "CHILD_RUN_CREATE_REJECTED": "projectkoios.workflow.child-run-create-result:1:",
    "CHILD_RUN_CREATE_INDETERMINATE": (
        "projectkoios.workflow.child-run-create-result:1:"
    ),
    "CHILD_RUN_CREATE_ERROR": "projectkoios.workflow.child-run-create-result:1:",
    "CHILD_RUN_OBSERVE_QUERY": "projectkoios.workflow.child-run-observe-query:1:",
    "CHILD_RUN_OBSERVED_EXACT_EXISTING": (
        "projectkoios.workflow.child-run-observe-result:1:"
    ),
    "CHILD_RUN_OBSERVED_ABSENT": "projectkoios.workflow.child-run-observe-result:1:",
    "CHILD_RUN_OBSERVED_CONFLICT": (
        "projectkoios.workflow.child-run-observe-result:1:"
    ),
    "CHILD_RUN_OBSERVE_INDETERMINATE": (
        "projectkoios.workflow.child-run-observe-result:1:"
    ),
    "CHILD_RUN_OBSERVE_ERROR": "projectkoios.workflow.child-run-observe-result:1:",
}
_SERIALIZER = TypedJsonMappingSerializer()
type JsonObject = dict[str, SerializableValue]


def _identity(record_type: str, fields: JsonObject) -> str:
    canonical = _SERIALIZER.serialize({"record_type": record_type, **fields})
    return _PREFIXES[record_type] + hashlib.sha256(canonical).hexdigest()


def binding_identity_value(
    *,
    creator_implementation_identity: (
        workflow_ids.WorkflowChildCreatorImplementationIdentity
    ),
    creator_manifest_identity: sdk_ids.WorkflowIntegrationManifestIdentity,
    deployment_identity: workflow_ids.WorkflowDeploymentIdentity,
    worker_environment_identity: workflow_ids.WorkflowWorkerEnvironmentIdentity,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_CREATOR_DEPLOYMENT_BINDING",
        {
            "contract_version": contract_version,
            "creator_implementation_identity": creator_implementation_identity.value,
            "creator_manifest_identity": creator_manifest_identity.value,
            "deployment_identity": deployment_identity.value,
            "worker_environment_identity": worker_environment_identity.value,
        },
    )


def admission_identity_value(
    *,
    boundary_identity: (
        boundary_ids.TaskConstructorBoundaryIdentity
        | boundary_ids.TaskMethodBoundaryIdentity
    ),
    port_name: CpnFragmentPortName,
    role: str,
    ordinal: int,
    payload_reference_identity: task_ids.WorkflowDomainPayloadReferenceIdentity,
    payload_reference: WorkflowDomainPayloadReference,
    provenance_identity: workflow_ids.WorkflowAdmissionProvenanceIdentity,
    admission_evidence_identity: workflow_ids.WorkflowAdmissionEvidenceIdentity,
    contract_version: str,
) -> str:
    if payload_reference.identity != payload_reference_identity:
        raise ValueError("payload reference identity differs from reference")
    boundary_kind = (
        "CONSTRUCTOR"
        if type(boundary_identity) is boundary_ids.TaskConstructorBoundaryIdentity
        else "METHOD"
    )
    return _identity(
        "CHILD_INPUT_ADMISSION",
        {
            "admission_evidence_identity": admission_evidence_identity.value,
            "boundary_identity": boundary_identity.value,
            "boundary_kind": boundary_kind,
            "contract_version": contract_version,
            "ordinal": ordinal,
            "payload_reference_identity": payload_reference.identity.value,
            "port_name": port_name.value,
            "provenance_identity": provenance_identity.value,
            "role": role,
        },
    )


def export_identity_value(
    *,
    method_boundary_identity: boundary_ids.TaskMethodBoundaryIdentity,
    port_name: CpnFragmentPortName,
    payload_contract_identity: task_ids.WorkflowTaskPayloadContractIdentity,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_EXPORT_DECLARATION",
        {
            "contract_version": contract_version,
            "method_boundary_identity": method_boundary_identity.value,
            "payload_contract_identity": payload_contract_identity.value,
            "port_name": port_name.value,
        },
    )


def relation_identity_value(
    *,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    actual_child_run_identity: workflow_ids.WorkflowRunIdentity,
    actual_child_net_instance_identity: sdk_ids.WorkflowNetInstanceIdentity,
    child_workflow_identity: task_ids.TaskContentIdentity,
    child_execution_plan_identity: workflow_ids.WorkflowExecutionPlanIdentity,
    child_subject_identity: workflow_ids.WorkflowSubjectIdentity,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_RUNTIME_RELATION",
        {
            "actual_child_net_instance_identity": (
                actual_child_net_instance_identity.value
            ),
            "actual_child_run_identity": actual_child_run_identity.value,
            "child_workflow_identity": child_workflow_identity.value,
            "child_execution_plan_identity": child_execution_plan_identity.value,
            "child_subject_identity": child_subject_identity.value,
            "contract_version": contract_version,
            "creation_request_identity": creation_request_identity.value,
            "parent_task_invocation_identity": parent_task_invocation_identity.value,
            "parent_task_occurrence_identity": parent_task_occurrence_identity.value,
            "parent_workflow_run_identity": parent_workflow_run_identity.value,
            "preallocated_child_target_identity": (
                preallocated_child_target_identity.value
            ),
        },
    )


type _OptionalIdentity = (
    workflow_ids.WorkflowRunIdentity
    | sdk_ids.WorkflowNetInstanceIdentity
    | task_ids.TaskContentIdentity
    | workflow_ids.WorkflowExecutionPlanIdentity
    | workflow_ids.WorkflowChildRegistrySnapshotIdentity
    | workflow_ids.WorkflowRetainedObservationReferenceIdentity
    | workflow_ids.WorkflowChildRegistrySourceIdentity
    | None
)


def _optional_identity(value: _OptionalIdentity) -> str | None:
    return None if value is None else value.value


def conflict_identity_value(
    *,
    observed_child_run_identity: workflow_ids.WorkflowRunIdentity | None,
    observed_child_net_instance_identity: sdk_ids.WorkflowNetInstanceIdentity | None,
    observed_workflow_identity: task_ids.TaskContentIdentity | None,
    observed_execution_plan_identity: workflow_ids.WorkflowExecutionPlanIdentity | None,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_CONFLICT_OBSERVATION",
        {
            "contract_version": contract_version,
            "observed_child_net_instance_identity": _optional_identity(
                observed_child_net_instance_identity
            ),
            "observed_child_run_identity": _optional_identity(
                observed_child_run_identity
            ),
            "observed_workflow_identity": _optional_identity(
                observed_workflow_identity
            ),
            "observed_execution_plan_identity": _optional_identity(
                observed_execution_plan_identity
            ),
        },
    )


def command_identity_value(
    *,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    child_workflow_identity: task_ids.TaskContentIdentity,
    child_execution_plan_identity: workflow_ids.WorkflowExecutionPlanIdentity,
    child_subject_identity: workflow_ids.WorkflowSubjectIdentity,
    admitted_input_identities: tuple[
        workflow_ids.WorkflowChildInputAdmissionIdentity, ...
    ],
    export_declaration_identities: tuple[
        workflow_ids.WorkflowChildRunExportDeclarationIdentity, ...
    ],
    creator_authority_identity: workflow_ids.WorkflowChildCreatorAuthorityIdentity,
    creator_manifest_identity: sdk_ids.WorkflowIntegrationManifestIdentity,
    creator_deployment_binding_identity: (
        workflow_ids.WorkflowChildCreatorDeploymentBindingIdentity
    ),
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_CREATE_COMMAND",
        {
            "admitted_input_identities": tuple(
                item.value for item in admitted_input_identities
            ),
            "child_workflow_identity": child_workflow_identity.value,
            "child_execution_plan_identity": child_execution_plan_identity.value,
            "child_subject_identity": child_subject_identity.value,
            "contract_version": contract_version,
            "creation_dispatch_identity": creation_dispatch_identity.value,
            "creation_request_identity": creation_request_identity.value,
            "creator_authority_identity": creator_authority_identity.value,
            "creator_deployment_binding_identity": (
                creator_deployment_binding_identity.value
            ),
            "creator_manifest_identity": creator_manifest_identity.value,
            "export_declaration_identities": tuple(
                item.value for item in export_declaration_identities
            ),
            "parent_task_invocation_identity": parent_task_invocation_identity.value,
            "parent_task_occurrence_identity": parent_task_occurrence_identity.value,
            "parent_workflow_run_identity": parent_workflow_run_identity.value,
            "preallocated_child_target_identity": (
                preallocated_child_target_identity.value
            ),
        },
    )


def query_identity_value(
    *,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    expected_child_workflow_identity: task_ids.TaskContentIdentity,
    expected_child_execution_plan_identity: workflow_ids.WorkflowExecutionPlanIdentity,
    registry_observer_authority_identity: (
        workflow_ids.WorkflowChildRegistryObserverAuthorityIdentity
    ),
    registry_source_identity: workflow_ids.WorkflowChildRegistrySourceIdentity,
    requested_registry_snapshot_identity: (
        workflow_ids.WorkflowChildRegistrySnapshotIdentity | None
    ),
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_OBSERVE_QUERY",
        {
            "contract_version": contract_version,
            "creation_request_identity": creation_request_identity.value,
            "expected_child_workflow_identity": (
                expected_child_workflow_identity.value
            ),
            "expected_child_execution_plan_identity": (
                expected_child_execution_plan_identity.value
            ),
            "preallocated_child_target_identity": (
                preallocated_child_target_identity.value
            ),
            "registry_observer_authority_identity": (
                registry_observer_authority_identity.value
            ),
            "registry_source_identity": registry_source_identity.value,
            "requested_registry_snapshot_identity": _optional_identity(
                requested_registry_snapshot_identity
            ),
        },
    )


def _create_common_fields(
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    contract_version: str,
) -> JsonObject:
    return {
        "command_identity": command_identity.value,
        "contract_version": contract_version,
        "creation_dispatch_identity": creation_dispatch_identity.value,
        "creation_request_identity": creation_request_identity.value,
        "parent_task_invocation_identity": parent_task_invocation_identity.value,
        "parent_task_occurrence_identity": parent_task_occurrence_identity.value,
        "parent_workflow_run_identity": parent_workflow_run_identity.value,
        "preallocated_child_target_identity": preallocated_child_target_identity.value,
    }


def _create_identity(
    record_type: str,
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    contract_version: str,
    variant_fields: JsonObject,
) -> str:
    fields = _create_common_fields(
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
    )
    fields.update(variant_fields)
    return _identity(record_type, fields)


def created_identity_value(
    *,
    record_type: str,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    relation_identity: workflow_ids.WorkflowChildRunRuntimeRelationIdentity,
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity
    ),
    contract_version: str,
) -> str:
    if record_type not in {"CHILD_RUN_CREATED", "CHILD_RUN_CREATE_EXACT_EXISTING"}:
        raise ValueError("unsupported child-run created result type")
    return _create_identity(
        record_type,
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields={
            "observation_reference_identity": observation_reference_identity.value,
            "relation_identity": relation_identity.value,
        },
    )


def create_conflict_identity_value(
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    conflict_identities: tuple[
        workflow_ids.WorkflowChildRunConflictObservationIdentity, ...
    ],
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity
    ),
    contract_version: str,
) -> str:
    return _create_identity(
        "CHILD_RUN_CREATE_CONFLICT",
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields={
            "conflict_identities": [item.value for item in conflict_identities],
            "observation_reference_identity": observation_reference_identity.value,
        },
    )


def create_rejected_identity_value(
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    reason_codes: tuple[str, ...],
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity
    ),
    contract_version: str,
) -> str:
    return _create_identity(
        "CHILD_RUN_CREATE_REJECTED",
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields={
            "observation_reference_identity": observation_reference_identity.value,
            "reason_codes": list(reason_codes),
        },
    )


def create_indeterminate_identity_value(
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity
    ),
    contract_version: str,
) -> str:
    return _create_identity(
        "CHILD_RUN_CREATE_INDETERMINATE",
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields={
            "observation_reference_identity": observation_reference_identity.value
        },
    )


def create_error_identity_value(
    *,
    command_identity: workflow_ids.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: workflow_ids.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: workflow_ids.WorkflowRunIdentity,
    parent_task_invocation_identity: workflow_ids.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: workflow_ids.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    failure_codes: tuple[str, ...],
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity | None
    ),
    contract_version: str,
) -> str:
    return _create_identity(
        "CHILD_RUN_CREATE_ERROR",
        command_identity=command_identity,
        creation_dispatch_identity=creation_dispatch_identity,
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=parent_workflow_run_identity,
        parent_task_invocation_identity=parent_task_invocation_identity,
        parent_task_occurrence_identity=parent_task_occurrence_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields={
            "failure_codes": list(failure_codes),
            "observation_reference_identity": _optional_identity(
                observation_reference_identity
            ),
        },
    )


def _observe_common_fields(
    *,
    query_identity: workflow_ids.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    contract_version: str,
) -> JsonObject:
    return {
        "contract_version": contract_version,
        "creation_request_identity": creation_request_identity.value,
        "preallocated_child_target_identity": preallocated_child_target_identity.value,
        "query_identity": query_identity.value,
    }


def _observe_identity(
    record_type: str,
    *,
    query_identity: workflow_ids.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    contract_version: str,
    variant_fields: JsonObject,
) -> str:
    fields = _observe_common_fields(
        query_identity=query_identity,
        creation_request_identity=creation_request_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
    )
    fields.update(variant_fields)
    return _identity(record_type, fields)


def observe_identity_value(
    *,
    record_type: str,
    query_identity: workflow_ids.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: workflow_ids.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: workflow_ids.WorkflowChildRunTargetIdentity,
    relation_identity: workflow_ids.WorkflowChildRunRuntimeRelationIdentity | None,
    conflict_identities: tuple[
        workflow_ids.WorkflowChildRunConflictObservationIdentity, ...
    ],
    failure_codes: tuple[str, ...],
    registry_source_identity: workflow_ids.WorkflowChildRegistrySourceIdentity | None,
    observed_registry_snapshot_identity: (
        workflow_ids.WorkflowChildRegistrySnapshotIdentity | None
    ),
    observation_reference_identity: (
        workflow_ids.WorkflowRetainedObservationReferenceIdentity | None
    ),
    contract_version: str,
) -> str:
    fields: JsonObject = {
        "registry_source_identity": _optional_identity(registry_source_identity),
        "observed_registry_snapshot_identity": _optional_identity(
            observed_registry_snapshot_identity
        ),
        "observation_reference_identity": _optional_identity(
            observation_reference_identity
        ),
    }
    if record_type == "CHILD_RUN_OBSERVED_EXACT_EXISTING":
        if relation_identity is None:
            raise TypeError("relation_identity must not be null")
        fields["relation_identity"] = relation_identity.value
    elif record_type == "CHILD_RUN_OBSERVED_CONFLICT":
        fields["conflict_identities"] = [item.value for item in conflict_identities]
    elif record_type == "CHILD_RUN_OBSERVE_ERROR":
        fields["failure_codes"] = list(failure_codes)
    elif record_type not in {
        "CHILD_RUN_OBSERVED_ABSENT",
        "CHILD_RUN_OBSERVE_INDETERMINATE",
    }:
        raise ValueError("unsupported child-run observe result type")
    return _observe_identity(
        record_type,
        query_identity=query_identity,
        creation_request_identity=creation_request_identity,
        preallocated_child_target_identity=preallocated_child_target_identity,
        contract_version=contract_version,
        variant_fields=fields,
    )


__all__: tuple[str, ...] = ()
