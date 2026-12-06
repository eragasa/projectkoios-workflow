"""Private exact parsers and nominal decoders for child-run records."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, cast, overload

from ...definitions import WorkflowDefinition, WorkflowTaskPortKind
from ...identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildCreatorAuthorityIdentity,
    WorkflowChildCreatorDeploymentBindingIdentity,
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildRegistryObserverAuthorityIdentity,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowChildRunCreateCommandIdentity,
    WorkflowChildRunCreationDispatchIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunObserveQueryIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDeploymentIdentity,
    WorkflowDomainPayloadReferenceIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowIntegrationManifestIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowPayloadSchemaIdentity,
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
from ...payloads import WorkflowDomainPayloadReference
from .._identity_preimages import DerivedIdentityValidator
from .._json import JsonObject, JsonValue, dump_json, load_json
from .._validation import (
    MAX_CHILD_CONFLICTS,
    MAX_CHILD_EXPORT_DECLARATIONS,
    MAX_CHILD_INPUT_ADMISSIONS,
)
from ..creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreatorDeploymentBinding,
    _CreateResultValue,
)
from ..observation import (
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
    _ObserveResultValue,
)
from ..structure import (
    ChildRunAdmittedInput,
    ChildRunConflictObservation,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
)
from ._records import ChildRunRecord
from ._types import (
    _AdmissionRecordJson,
    _BindingRecordJson,
    _CommandRecordJson,
    _ConflictRecordJson,
    _ExportRecordJson,
    _PayloadReferenceJson,
    _QueryRecordJson,
    _RelationRecordJson,
)


@dataclass(frozen=True, slots=True)
class _IdentityDecodeContext:
    child_definition: WorkflowDefinition | None
    creator_deployment_binding: ChildRunCreatorDeploymentBinding | None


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
    DerivedIdentityValidator().validate(
        encoded_identity=identity,
        derived_identity=value.identity,
    )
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


class _CreateResultIdentityDecoder(_AbstractIdentityDecoder[_CreateResultValue]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> _CreateResultValue:
        return _decode_create_result(_string(item, "record_type"), item)


class _ObserveResultIdentityDecoder(_AbstractIdentityDecoder[_ObserveResultValue]):
    def decode(
        self,
        item: JsonObject,
        context: _IdentityDecodeContext,
    ) -> _ObserveResultValue:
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


def _decode_create_result(record_type: str, item: JsonObject) -> _CreateResultValue:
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


def _decode_observe_result(record_type: str, item: JsonObject) -> _ObserveResultValue:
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


def decode_child_run_record(
    payload: bytes,
    *,
    child_definition: WorkflowDefinition | None = None,
    creator_deployment_binding: ChildRunCreatorDeploymentBinding | None = None,
) -> ChildRunRecord:
    """Decode one exact child-run record without lookup or ambient defaults."""
    item = load_json(payload)
    value = _decode_record_object(
        item,
        child_definition=child_definition,
        creator_deployment_binding=creator_deployment_binding,
    )
    if dump_json(item) != payload:
        raise ValueError("payload is not the exact canonical encoding")
    return value


__all__: tuple[str, ...] = ()
