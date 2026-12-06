"""Private identity-value assembly for child Workflow run SDK records."""

from __future__ import annotations

from .. import identities
from ..definitions import WorkflowTaskPortKind
from ..payloads import WorkflowDomainPayloadReference
from ._identity_preimages import canonical_semantic_bytes, content_identity_value
from ._json import JsonObject


def _identity(record_type: str, fields: JsonObject) -> str:
    return content_identity_value(
        record_type,
        canonical_semantic_bytes(record_type, fields),
    )


def binding_identity_value(
    *,
    creator_implementation_identity: (
        identities.WorkflowChildCreatorImplementationIdentity
    ),
    creator_manifest_identity: identities.WorkflowIntegrationManifestIdentity,
    deployment_identity: identities.WorkflowDeploymentIdentity,
    worker_environment_identity: identities.WorkflowWorkerEnvironmentIdentity,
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
    port_declaration_identity: identities.WorkflowTaskPortDeclarationIdentity,
    role: str,
    ordinal: int,
    kind: WorkflowTaskPortKind,
    payload_reference_identity: identities.WorkflowDomainPayloadReferenceIdentity,
    payload_reference: WorkflowDomainPayloadReference,
    provenance_identity: identities.WorkflowAdmissionProvenanceIdentity,
    admission_evidence_identity: identities.WorkflowAdmissionEvidenceIdentity,
    contract_version: str,
) -> str:
    if payload_reference.identity != payload_reference_identity:
        raise ValueError("payload reference identity differs from reference")
    return _identity(
        "CHILD_INPUT_ADMISSION",
        {
            "admission_evidence_identity": admission_evidence_identity.value,
            "contract_version": contract_version,
            "kind": kind.value,
            "ordinal": ordinal,
            "payload_reference_identity": payload_reference.identity.value,
            "port_declaration_identity": port_declaration_identity.value,
            "provenance_identity": provenance_identity.value,
            "role": role,
        },
    )


def export_identity_value(
    *,
    port_declaration_identity: identities.WorkflowTaskPortDeclarationIdentity,
    role: str,
    kind: WorkflowTaskPortKind,
    payload_contract_identity: identities.WorkflowTaskPayloadContractIdentity,
    minimum_count: int,
    maximum_count: int,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_EXPORT_DECLARATION",
        {
            "contract_version": contract_version,
            "kind": kind.value,
            "maximum_count": maximum_count,
            "minimum_count": minimum_count,
            "payload_contract_identity": payload_contract_identity.value,
            "port_declaration_identity": port_declaration_identity.value,
            "role": role,
        },
    )


def relation_identity_value(
    *,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    actual_child_run_identity: identities.WorkflowRunIdentity,
    actual_child_net_instance_identity: identities.WorkflowNetInstanceIdentity,
    child_definition_revision_identity: (
        identities.WorkflowTaskDefinitionRevisionIdentity
    ),
    child_execution_plan_identity: identities.WorkflowExecutionPlanIdentity,
    child_subject_identity: identities.WorkflowSubjectIdentity,
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_RUNTIME_RELATION",
        {
            "actual_child_net_instance_identity": (
                actual_child_net_instance_identity.value
            ),
            "actual_child_run_identity": actual_child_run_identity.value,
            "child_definition_revision_identity": (
                child_definition_revision_identity.value
            ),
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
    identities.WorkflowRunIdentity
    | identities.WorkflowNetInstanceIdentity
    | identities.WorkflowTaskDefinitionRevisionIdentity
    | identities.WorkflowExecutionPlanIdentity
    | identities.WorkflowChildRegistrySnapshotIdentity
    | identities.WorkflowRetainedObservationReferenceIdentity
    | identities.WorkflowChildRegistrySourceIdentity
    | None
)


def _optional_identity(value: _OptionalIdentity) -> str | None:
    return None if value is None else value.value


def conflict_identity_value(
    *,
    observed_child_run_identity: identities.WorkflowRunIdentity | None,
    observed_child_net_instance_identity: identities.WorkflowNetInstanceIdentity | None,
    observed_definition_revision_identity: (
        identities.WorkflowTaskDefinitionRevisionIdentity | None
    ),
    observed_execution_plan_identity: identities.WorkflowExecutionPlanIdentity | None,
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
            "observed_definition_revision_identity": _optional_identity(
                observed_definition_revision_identity
            ),
            "observed_execution_plan_identity": _optional_identity(
                observed_execution_plan_identity
            ),
        },
    )


def command_identity_value(
    *,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    child_definition_revision_identity: (
        identities.WorkflowTaskDefinitionRevisionIdentity
    ),
    child_execution_plan_identity: identities.WorkflowExecutionPlanIdentity,
    child_subject_identity: identities.WorkflowSubjectIdentity,
    admitted_input_identities: tuple[
        identities.WorkflowChildInputAdmissionIdentity, ...
    ],
    export_declaration_identities: tuple[
        identities.WorkflowChildRunExportDeclarationIdentity, ...
    ],
    creator_authority_identity: identities.WorkflowChildCreatorAuthorityIdentity,
    creator_manifest_identity: identities.WorkflowIntegrationManifestIdentity,
    creator_deployment_binding_identity: (
        identities.WorkflowChildCreatorDeploymentBindingIdentity
    ),
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_CREATE_COMMAND",
        {
            "admitted_input_identities": [
                item.value for item in admitted_input_identities
            ],
            "child_definition_revision_identity": (
                child_definition_revision_identity.value
            ),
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
            "export_declaration_identities": [
                item.value for item in export_declaration_identities
            ],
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
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    expected_child_definition_revision_identity: (
        identities.WorkflowTaskDefinitionRevisionIdentity
    ),
    expected_child_execution_plan_identity: identities.WorkflowExecutionPlanIdentity,
    registry_observer_authority_identity: (
        identities.WorkflowChildRegistryObserverAuthorityIdentity
    ),
    registry_source_identity: identities.WorkflowChildRegistrySourceIdentity,
    requested_registry_snapshot_identity: (
        identities.WorkflowChildRegistrySnapshotIdentity | None
    ),
    contract_version: str,
) -> str:
    return _identity(
        "CHILD_RUN_OBSERVE_QUERY",
        {
            "contract_version": contract_version,
            "creation_request_identity": creation_request_identity.value,
            "expected_child_definition_revision_identity": (
                expected_child_definition_revision_identity.value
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    relation_identity: identities.WorkflowChildRunRuntimeRelationIdentity,
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    conflict_identities: tuple[
        identities.WorkflowChildRunConflictObservationIdentity, ...
    ],
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    reason_codes: tuple[str, ...],
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity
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
    command_identity: identities.WorkflowChildRunCreateCommandIdentity,
    creation_dispatch_identity: identities.WorkflowChildRunCreationDispatchIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    parent_workflow_run_identity: identities.WorkflowRunIdentity,
    parent_task_invocation_identity: identities.WorkflowTaskInvocationIdentity,
    parent_task_occurrence_identity: identities.WorkflowTaskOccurrenceIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    failure_codes: tuple[str, ...],
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity | None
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
    query_identity: identities.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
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
    query_identity: identities.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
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
    query_identity: identities.WorkflowChildRunObserveQueryIdentity,
    creation_request_identity: identities.WorkflowChildRunCreationRequestIdentity,
    preallocated_child_target_identity: identities.WorkflowChildRunTargetIdentity,
    relation_identity: identities.WorkflowChildRunRuntimeRelationIdentity | None,
    conflict_identities: tuple[
        identities.WorkflowChildRunConflictObservationIdentity, ...
    ],
    failure_codes: tuple[str, ...],
    registry_source_identity: identities.WorkflowChildRegistrySourceIdentity | None,
    observed_registry_snapshot_identity: (
        identities.WorkflowChildRegistrySnapshotIdentity | None
    ),
    observation_reference_identity: (
        identities.WorkflowRetainedObservationReferenceIdentity | None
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
