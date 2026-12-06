"""Private exact record-specific JSON shapes for child-run codecs."""

from __future__ import annotations

from typing import Literal, TypedDict

from .._json import JsonObject, JsonValue

type _RawRecordJson = JsonObject
type _RawRecordJsonValue = JsonValue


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


__all__: tuple[str, ...] = ()
