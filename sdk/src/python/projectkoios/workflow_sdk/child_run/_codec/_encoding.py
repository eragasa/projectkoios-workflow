"""Private nominal encoders for exact child-run records."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import cast

from .._identity_profiles import _optional_identity
from .._json import JsonObject, dump_json
from ..creation import (
    _CREATE_RESULT_TYPES,
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreateResult,
    ChildRunCreatorDeploymentBinding,
    _CreateResultValue,
)
from ..observation import (
    _OBSERVE_RESULT_TYPES,
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
    ChildRunObserveResult,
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
    _CreateResultCommonJson,
    _CreateResultRecordJson,
    _ExportRecordJson,
    _ObserveResultCommonJson,
    _ObserveResultRecordJson,
    _PayloadReferenceJson,
    _QueryRecordJson,
    _RelationRecordJson,
)


class _AbstractIdentityEncoder[RecordT, ShapeT](ABC):
    __slots__ = ()

    @abstractmethod
    def encode(self, value: RecordT) -> ShapeT:
        """Encode one exact identity-bearing record into its typed JSON shape."""
        raise NotImplementedError


def _admitted_payload_reference_object(
    value: ChildRunAdmittedInput,
) -> _PayloadReferenceJson:
    reference = value.payload_reference
    return {
        "artifact_identity": reference.artifact_identity,
        "byte_size": reference.byte_size,
        "media_type": reference.media_type,
        "payload_identity": reference.payload_identity,
        "schema_identity": reference.schema_identity.value,
        "sha256": reference.sha256,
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
        "payload_reference": _admitted_payload_reference_object(value),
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
    value: _CreateResultValue,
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
    value: _ObserveResultValue,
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
    _AbstractIdentityEncoder[_CreateResultValue, _CreateResultRecordJson]
):
    def encode(self, value: _CreateResultValue) -> _CreateResultRecordJson:
        return _create_result_record_object(value)


class _ObserveResultIdentityEncoder(
    _AbstractIdentityEncoder[_ObserveResultValue, _ObserveResultRecordJson]
):
    def encode(self, value: _ObserveResultValue) -> _ObserveResultRecordJson:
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


def encode_child_run_record(value: ChildRunRecord) -> bytes:
    """Encode one exact validated child-run record as closed canonical JSON."""
    return dump_json(_record_object(value))


__all__: tuple[str, ...] = ()
