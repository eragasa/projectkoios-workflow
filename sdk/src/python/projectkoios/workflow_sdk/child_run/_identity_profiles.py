"""Private identity profiles for child Workflow run SDK records."""

from __future__ import annotations

import hashlib

from .. import identities
from ..definitions import WorkflowTaskPortKind
from ..payloads import WorkflowDomainPayloadReference
from ._json import (
    MAX_CHILD_RUN_DOCUMENT_BYTES,
    JsonObject,
    dump_json,
    load_json,
)
from ._validation import (
    validate_candidate_contract_version,
    validate_nonnegative_int,
    validate_token,
)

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

_PREIMAGE_KEYS = {
    "CHILD_INPUT_ADMISSION": {
        "admission_evidence_identity",
        "contract_version",
        "kind",
        "ordinal",
        "payload_reference_identity",
        "port_declaration_identity",
        "provenance_identity",
        "record_type",
        "role",
    },
    "CHILD_CREATOR_DEPLOYMENT_BINDING": {
        "contract_version",
        "creator_implementation_identity",
        "creator_manifest_identity",
        "deployment_identity",
        "record_type",
        "worker_environment_identity",
    },
    "CHILD_RUN_EXPORT_DECLARATION": {
        "contract_version",
        "kind",
        "maximum_count",
        "minimum_count",
        "payload_contract_identity",
        "port_declaration_identity",
        "record_type",
        "role",
    },
    "CHILD_RUN_RUNTIME_RELATION": {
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
        "record_type",
    },
    "CHILD_RUN_CONFLICT_OBSERVATION": {
        "contract_version",
        "observed_child_net_instance_identity",
        "observed_child_run_identity",
        "observed_definition_revision_identity",
        "observed_execution_plan_identity",
        "record_type",
    },
    "CHILD_RUN_CREATE_COMMAND": {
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
        "record_type",
    },
    "CHILD_RUN_OBSERVE_QUERY": {
        "contract_version",
        "creation_request_identity",
        "expected_child_definition_revision_identity",
        "expected_child_execution_plan_identity",
        "preallocated_child_target_identity",
        "record_type",
        "registry_observer_authority_identity",
        "registry_source_identity",
        "requested_registry_snapshot_identity",
    },
}
_CREATE_COMMON_KEYS = {
    "command_identity",
    "contract_version",
    "creation_dispatch_identity",
    "creation_request_identity",
    "parent_task_invocation_identity",
    "parent_task_occurrence_identity",
    "parent_workflow_run_identity",
    "preallocated_child_target_identity",
    "record_type",
}
_PREIMAGE_KEYS.update(
    {
        "CHILD_RUN_CREATED": _CREATE_COMMON_KEYS
        | {"observation_reference_identity", "relation_identity"},
        "CHILD_RUN_CREATE_EXACT_EXISTING": _CREATE_COMMON_KEYS
        | {"observation_reference_identity", "relation_identity"},
        "CHILD_RUN_CREATE_CONFLICT": _CREATE_COMMON_KEYS
        | {"conflict_identities", "observation_reference_identity"},
        "CHILD_RUN_CREATE_REJECTED": _CREATE_COMMON_KEYS
        | {"observation_reference_identity", "reason_codes"},
        "CHILD_RUN_CREATE_INDETERMINATE": _CREATE_COMMON_KEYS
        | {"observation_reference_identity"},
        "CHILD_RUN_CREATE_ERROR": _CREATE_COMMON_KEYS
        | {"failure_codes", "observation_reference_identity"},
    }
)
_OBSERVE_COMMON_KEYS = {
    "contract_version",
    "creation_request_identity",
    "preallocated_child_target_identity",
    "query_identity",
    "record_type",
}
_OBSERVATION_KEYS = {
    "observation_reference_identity",
    "observed_registry_snapshot_identity",
    "registry_source_identity",
}
_PREIMAGE_KEYS.update(
    {
        "CHILD_RUN_OBSERVED_EXACT_EXISTING": _OBSERVE_COMMON_KEYS
        | _OBSERVATION_KEYS
        | {"relation_identity"},
        "CHILD_RUN_OBSERVED_ABSENT": _OBSERVE_COMMON_KEYS | _OBSERVATION_KEYS,
        "CHILD_RUN_OBSERVED_CONFLICT": _OBSERVE_COMMON_KEYS
        | _OBSERVATION_KEYS
        | {"conflict_identities"},
        "CHILD_RUN_OBSERVE_INDETERMINATE": (_OBSERVE_COMMON_KEYS | _OBSERVATION_KEYS),
        "CHILD_RUN_OBSERVE_ERROR": _OBSERVE_COMMON_KEYS
        | _OBSERVATION_KEYS
        | {"failure_codes"},
    }
)


def canonical_semantic_bytes(record_type: str, fields: JsonObject) -> bytes:
    """Encode exact identity-bearing semantic state with one discriminant."""
    if type(record_type) is not str or record_type not in _PREFIXES:
        raise ValueError("unsupported child-run record type")
    if type(fields) is not dict or any(type(key) is not str for key in fields):
        raise TypeError("fields must be one exact string-keyed object")
    if "identity" in fields or "record_type" in fields:
        raise ValueError("semantic fields must exclude identity and record_type")
    state = {"record_type": record_type, **fields}
    return dump_json(state)


def content_identity_value(record_type: str, semantic_bytes: bytes) -> str:
    """Derive the exact domain-prefixed identity for canonical semantic bytes."""
    if type(record_type) is not str or record_type not in _PREFIXES:
        raise ValueError("unsupported child-run record type")
    if type(semantic_bytes) is not bytes:
        raise TypeError("semantic_bytes must be built-in bytes")
    if not semantic_bytes or len(semantic_bytes) > MAX_CHILD_RUN_DOCUMENT_BYTES:
        raise ValueError("semantic_bytes violates the child-run document bound")
    return _PREFIXES[record_type] + hashlib.sha256(semantic_bytes).hexdigest()


def validate_child_run_identity_preimage(payload: bytes, *, profile: str) -> bytes:
    """Validate canonical shape and discriminant of one private identity preimage."""
    item = load_json(payload)
    if "identity" in item:
        raise ValueError("identity preimage must exclude identity")
    record_type = item.get("record_type")
    if type(record_type) is not str or record_type != profile:
        raise ValueError("identity-preimage profile differs from record_type")
    expected = _PREIMAGE_KEYS.get(record_type)
    if expected is None:
        raise ValueError("unsupported identity-preimage profile")
    actual = set(item)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(
            f"identity preimage keys differ; missing={missing}, extra={extra}"
        )
    _validate_preimage_fields(item)
    if dump_json(item) != payload:
        raise ValueError("payload is not the exact canonical encoding")
    return payload


def _validate_preimage_fields(item: JsonObject) -> None:
    validate_candidate_contract_version(item["contract_version"])
    identity_fields = {
        "actual_child_net_instance_identity",
        "actual_child_run_identity",
        "admission_evidence_identity",
        "child_definition_revision_identity",
        "child_execution_plan_identity",
        "child_subject_identity",
        "command_identity",
        "creation_dispatch_identity",
        "creation_request_identity",
        "creator_authority_identity",
        "creator_deployment_binding_identity",
        "creator_implementation_identity",
        "creator_manifest_identity",
        "deployment_identity",
        "expected_child_definition_revision_identity",
        "expected_child_execution_plan_identity",
        "observation_reference_identity",
        "observed_child_net_instance_identity",
        "observed_child_run_identity",
        "observed_definition_revision_identity",
        "observed_execution_plan_identity",
        "observed_registry_snapshot_identity",
        "parent_task_invocation_identity",
        "parent_task_occurrence_identity",
        "parent_workflow_run_identity",
        "payload_contract_identity",
        "payload_reference_identity",
        "port_declaration_identity",
        "preallocated_child_target_identity",
        "provenance_identity",
        "query_identity",
        "registry_observer_authority_identity",
        "registry_source_identity",
        "relation_identity",
        "requested_registry_snapshot_identity",
        "worker_environment_identity",
    }
    optional_fields = {
        "observation_reference_identity",
        "observed_child_net_instance_identity",
        "observed_child_run_identity",
        "observed_definition_revision_identity",
        "observed_execution_plan_identity",
        "observed_registry_snapshot_identity",
        "registry_source_identity",
        "requested_registry_snapshot_identity",
    }
    for field_name in identity_fields:
        if field_name not in item:
            continue
        value = item[field_name]
        if value is None and field_name in optional_fields:
            continue
        if type(value) is not str:
            raise TypeError(f"{field_name} must be a string")
        _validate_identity_field(field_name, value)
    record_type = item["record_type"]
    assert type(record_type) is str
    nullable_by_profile = {
        "CHILD_RUN_CONFLICT_OBSERVATION": {
            "observed_child_net_instance_identity",
            "observed_child_run_identity",
            "observed_definition_revision_identity",
            "observed_execution_plan_identity",
        },
        "CHILD_RUN_CREATE_ERROR": {"observation_reference_identity"},
        "CHILD_RUN_OBSERVE_ERROR": {
            "observation_reference_identity",
            "observed_registry_snapshot_identity",
            "registry_source_identity",
        },
        "CHILD_RUN_OBSERVE_QUERY": {"requested_registry_snapshot_identity"},
    }
    allowed_nulls = nullable_by_profile.get(record_type, set())
    for field_name in optional_fields & set(item):
        if item[field_name] is None and field_name not in allowed_nulls:
            raise TypeError(f"{field_name} must not be null")
    for field_name in ("minimum_count", "maximum_count", "ordinal"):
        if field_name in item:
            validate_nonnegative_int(item[field_name], field_name)
    if "minimum_count" in item:
        minimum = item["minimum_count"]
        maximum = item["maximum_count"]
        assert type(minimum) is int and type(maximum) is int
        if maximum == 0 or minimum > maximum:
            raise ValueError("export declaration count bounds are invalid")
    if record_type == "CHILD_RUN_CONFLICT_OBSERVATION" and all(
        item[field_name] is None for field_name in allowed_nulls
    ):
        raise ValueError("conflict observation must contain at least one field")
    if record_type == "CHILD_RUN_OBSERVE_ERROR":
        present = tuple(item[field_name] is not None for field_name in allowed_nulls)
        if any(present) and not all(present):
            raise ValueError("observe error observation fields must be all or none")
    if (
        record_type == "CHILD_RUN_RUNTIME_RELATION"
        and item["parent_workflow_run_identity"] == item["actual_child_run_identity"]
    ):
        raise ValueError("parent and actual child run identities must differ")
    if "role" in item:
        validate_token(item["role"], "role")
    if "kind" in item and item["kind"] not in {"OWNER_VALUE", "EVIDENCE"}:
        raise ValueError("unsupported Task port kind")
    array_types = {
        "admitted_input_identities": (0, 4096, False),
        "conflict_identities": (1, 64, True),
        "export_declaration_identities": (0, 64, False),
    }
    for field_name, (minimum, maximum, ordered) in array_types.items():
        if field_name not in item:
            continue
        values = item[field_name]
        if type(values) is not list:
            raise TypeError(f"{field_name} must be an array")
        if not minimum <= len(values) <= maximum:
            raise ValueError(f"{field_name} must contain {minimum}..{maximum} entries")
        string_values: list[str] = []
        for value in values:
            if type(value) is not str:
                raise TypeError(f"{field_name} must contain strings")
            _validate_identity_array_item(field_name, value)
            string_values.append(value)
        if len(string_values) != len(set(string_values)):
            raise ValueError(f"{field_name} must be unique")
        if ordered and string_values != sorted(
            string_values, key=lambda value: value.encode("ascii")
        ):
            raise ValueError(f"{field_name} must be canonically ordered")
    for field_name in ("failure_codes", "reason_codes"):
        if field_name not in item:
            continue
        values = item[field_name]
        if type(values) is not list:
            raise TypeError(f"{field_name} must be an array")
        if not 1 <= len(values) <= 64:
            raise ValueError(f"{field_name} must contain 1..64 entries")
        string_values = []
        for value in values:
            if type(value) is not str:
                raise TypeError(f"{field_name} must contain strings")
            string_values.append(value)
        for value in string_values:
            validate_token(value, field_name)
        if string_values != sorted(
            set(string_values), key=lambda value: value.encode("ascii")
        ):
            raise ValueError(f"{field_name} must be unique and canonically ordered")


def _validate_identity_field(field_name: str, value: str) -> None:
    match field_name:
        case (
            "actual_child_net_instance_identity"
            | "observed_child_net_instance_identity"
        ):
            identities.WorkflowNetInstanceIdentity(value)
        case (
            "actual_child_run_identity"
            | "observed_child_run_identity"
            | "parent_workflow_run_identity"
        ):
            identities.WorkflowRunIdentity(value)
        case "admission_evidence_identity":
            identities.WorkflowAdmissionEvidenceIdentity(value)
        case (
            "child_definition_revision_identity"
            | "expected_child_definition_revision_identity"
            | "observed_definition_revision_identity"
        ):
            identities.WorkflowTaskDefinitionRevisionIdentity(value)
        case (
            "child_execution_plan_identity"
            | "expected_child_execution_plan_identity"
            | "observed_execution_plan_identity"
        ):
            identities.WorkflowExecutionPlanIdentity(value)
        case "child_subject_identity":
            identities.WorkflowSubjectIdentity(value)
        case "command_identity":
            identities.WorkflowChildRunCreateCommandIdentity(value)
        case "creation_dispatch_identity":
            identities.WorkflowChildRunCreationDispatchIdentity(value)
        case "creation_request_identity":
            identities.WorkflowChildRunCreationRequestIdentity(value)
        case "creator_authority_identity":
            identities.WorkflowChildCreatorAuthorityIdentity(value)
        case "creator_deployment_binding_identity":
            identities.WorkflowChildCreatorDeploymentBindingIdentity(value)
        case "creator_implementation_identity":
            identities.WorkflowChildCreatorImplementationIdentity(value)
        case "creator_manifest_identity":
            identities.WorkflowIntegrationManifestIdentity(value)
        case "deployment_identity":
            identities.WorkflowDeploymentIdentity(value)
        case "observation_reference_identity":
            identities.WorkflowRetainedObservationReferenceIdentity(value)
        case (
            "observed_registry_snapshot_identity"
            | "requested_registry_snapshot_identity"
        ):
            identities.WorkflowChildRegistrySnapshotIdentity(value)
        case "parent_task_invocation_identity":
            identities.WorkflowTaskInvocationIdentity(value)
        case "parent_task_occurrence_identity":
            identities.WorkflowTaskOccurrenceIdentity(value)
        case "payload_contract_identity":
            identities.WorkflowTaskPayloadContractIdentity(value)
        case "payload_reference_identity":
            identities.WorkflowDomainPayloadReferenceIdentity(value)
        case "port_declaration_identity":
            identities.WorkflowTaskPortDeclarationIdentity(value)
        case "preallocated_child_target_identity":
            identities.WorkflowChildRunTargetIdentity(value)
        case "provenance_identity":
            identities.WorkflowAdmissionProvenanceIdentity(value)
        case "query_identity":
            identities.WorkflowChildRunObserveQueryIdentity(value)
        case "registry_observer_authority_identity":
            identities.WorkflowChildRegistryObserverAuthorityIdentity(value)
        case "registry_source_identity":
            identities.WorkflowChildRegistrySourceIdentity(value)
        case "relation_identity":
            identities.WorkflowChildRunRuntimeRelationIdentity(value)
        case "worker_environment_identity":
            identities.WorkflowWorkerEnvironmentIdentity(value)
        case _:
            raise ValueError("unsupported child-run identity field")


def _validate_identity_array_item(field_name: str, value: str) -> None:
    match field_name:
        case "admitted_input_identities":
            identities.WorkflowChildInputAdmissionIdentity(value)
        case "conflict_identities":
            identities.WorkflowChildRunConflictObservationIdentity(value)
        case "export_declaration_identities":
            identities.WorkflowChildRunExportDeclarationIdentity(value)
        case _:
            raise ValueError("unsupported child-run identity array")


def _identity(record_type: str, fields: JsonObject) -> str:
    return content_identity_value(
        record_type,
        canonical_semantic_bytes(record_type, fields),
    )


type _DerivedChildRunIdentity = (
    identities.WorkflowChildCreatorDeploymentBindingIdentity
    | identities.WorkflowChildInputAdmissionIdentity
    | identities.WorkflowChildRunConflictObservationIdentity
    | identities.WorkflowChildRunCreateCommandIdentity
    | identities.WorkflowChildRunCreateResultIdentity
    | identities.WorkflowChildRunExportDeclarationIdentity
    | identities.WorkflowChildRunObserveQueryIdentity
    | identities.WorkflowChildRunObserveResultIdentity
    | identities.WorkflowChildRunRuntimeRelationIdentity
)


class DerivedIdentityValidator:
    """Compare one untrusted encoded claim with one nominal derived identity."""

    __slots__ = ()

    def validate(
        self,
        *,
        encoded_identity: str,
        derived_identity: _DerivedChildRunIdentity,
    ) -> None:
        if derived_identity.value != encoded_identity:
            raise ValueError("encoded identity differs from derived record identity")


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
