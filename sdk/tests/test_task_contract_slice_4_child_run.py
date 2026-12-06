from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, fields, replace
from pathlib import Path
from typing import Any, TypedDict, cast

import projectkoios.workflow_sdk.child_run._codec._decoding as child_run_module
import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow_sdk.child_run._codec._decoding import (
    decode_child_run_record,
)
from projectkoios.workflow_sdk.child_run._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow_sdk.child_run._codec._records import ChildRunRecord
from projectkoios.workflow_sdk.child_run._identity_preimages import (
    canonical_semantic_bytes,
    content_identity_value,
    validate_child_run_identity_preimage,
)
from projectkoios.workflow_sdk.child_run._json import JsonObject, JsonValue
from projectkoios.workflow_sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateRejected,
    ChildRunCreateResult,
    ChildRunCreator,
    ChildRunCreatorDeploymentBinding,
)
from projectkoios.workflow_sdk.child_run.observation import (
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunRegistryObserver,
)
from projectkoios.workflow_sdk.child_run.structure import (
    ChildRunAdmittedInput,
    ChildRunConflictObservation,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
)
from projectkoios.workflow_sdk.definitions import (
    WorkflowDefinition,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildCreatorAuthorityIdentity,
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
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskDefinitionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowTaskPayloadContractIdentity,
    WorkflowWorkerEnvironmentIdentity,
)
from projectkoios.workflow_sdk.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)

_VERSION = "0.2.0a1"
_DIGEST = "a" * 64
_FIXTURE = Path(__file__).parent / "fixtures" / "workflow_sdk_0_2_slice_4_vectors.json"
_TYPED_JSON_SERIALIZER = TypedJsonMappingSerializer()


def _mothership_bytes(value: JsonObject) -> bytes:
    return _TYPED_JSON_SERIALIZER.serialize(
        cast(Mapping[str, SerializableValue], value)
    )


def _content(prefix: str, digest: str = _DIGEST) -> str:
    return prefix + digest


def _payload_contract(maximum: int = 100) -> WorkflowTaskPayloadContract:
    return WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity("simulation"),
        payload_type_identity=WorkflowPayloadTypeIdentity("simulation-result"),
        schema_identity=WorkflowPayloadSchemaIdentity("simulation-result-v1"),
        codec_identity=WorkflowPayloadCodecIdentity("canonical-json"),
        representation_identity=WorkflowPayloadRepresentationIdentity("artifact-ref"),
        media_type="application/json",
        maximum_owner_byte_length=maximum,
        contract_version=_VERSION,
    )


def _port(
    role: str,
    *,
    minimum: int = 1,
    maximum: int = 1,
    repeated: bool = False,
    kind: WorkflowTaskPortKind = WorkflowTaskPortKind.OWNER_VALUE,
    byte_bound: int = 100,
) -> WorkflowTaskPortDeclaration:
    return WorkflowTaskPortDeclaration(
        role=role,
        kind=kind,
        payload_contract=_payload_contract(byte_bound),
        minimum_count=minimum,
        maximum_count=maximum,
        allow_repeated_payload_reference=repeated,
        contract_version=_VERSION,
    )


class _CreateCommon(TypedDict):
    command_identity: WorkflowChildRunCreateCommandIdentity
    creation_dispatch_identity: WorkflowChildRunCreationDispatchIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    parent_workflow_run_identity: WorkflowRunIdentity
    parent_task_invocation_identity: WorkflowTaskInvocationIdentity
    parent_task_occurrence_identity: WorkflowTaskOccurrenceIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str


class _ObserveCommon(TypedDict):
    query_identity: WorkflowChildRunObserveQueryIdentity
    creation_request_identity: WorkflowChildRunCreationRequestIdentity
    preallocated_child_target_identity: WorkflowChildRunTargetIdentity
    contract_version: str


class _ObservationFields(TypedDict):
    registry_source_identity: WorkflowChildRegistrySourceIdentity
    observed_registry_snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity


@dataclass(frozen=True)
class _Fixture:
    definition: WorkflowDefinition
    binding: ChildRunCreatorDeploymentBinding
    admission: ChildRunAdmittedInput
    export: ChildRunExportDeclaration
    command: ChildRunCreateCommand
    relation: ChildRunRuntimeRelation
    query: ChildRunObserveQuery


def _fixture(
    *,
    input_maximum: int = 1,
    repeated: bool = False,
    reference_byte_size: int = 10,
) -> _Fixture:
    input_port = _port(
        "input", maximum=input_maximum, repeated=repeated, byte_bound=100
    )
    output_port = _port("output", minimum=0)
    definition = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("child-workflow"),
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    reference = WorkflowDomainPayloadReference(
        payload_identity="payload-1",
        schema_identity=input_port.payload_contract.schema_identity,
        media_type="application/json",
        sha256="b" * 64,
        byte_size=reference_byte_size,
        artifact_identity="artifact-1",
    )
    admission = ChildRunAdmittedInput(
        port_declaration_identity=input_port.identity,
        role="input",
        ordinal=0,
        kind=input_port.kind,
        payload_reference_identity=reference.identity,
        payload_reference=reference,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-1"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-1"),
        contract_version=_VERSION,
    )
    export = ChildRunExportDeclaration(
        port_declaration_identity=output_port.identity,
        role=output_port.role,
        kind=output_port.kind,
        payload_contract_identity=output_port.payload_contract.identity,
        minimum_count=output_port.minimum_count,
        maximum_count=output_port.maximum_count,
        contract_version=_VERSION,
    )
    binding = ChildRunCreatorDeploymentBinding(
        creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
            "creator-v1"
        ),
        creator_manifest_identity=WorkflowIntegrationManifestIdentity(_DIGEST),
        deployment_identity=WorkflowDeploymentIdentity("deployment-1"),
        worker_environment_identity=WorkflowWorkerEnvironmentIdentity("worker-1"),
        contract_version=_VERSION,
    )
    creation_request = WorkflowChildRunCreationRequestIdentity(
        _content("projectkoios.workflow.child-run-creation-request:1:")
    )
    target = WorkflowChildRunTargetIdentity(
        _content("projectkoios.workflow.child-run-target:1:")
    )
    invocation = WorkflowTaskInvocationIdentity(
        _content("projectkoios.workflow.task-invocation:1:")
    )
    occurrence = WorkflowTaskOccurrenceIdentity(
        _content("projectkoios.workflow.task-occurrence:1:")
    )
    plan = WorkflowExecutionPlanIdentity(
        _content("projectkoios.workflow.execution-plan:1:")
    )
    command = ChildRunCreateCommand(
        creation_dispatch_identity=WorkflowChildRunCreationDispatchIdentity(
            _content("projectkoios.workflow.child-run-creation-dispatch:1:")
        ),
        creation_request_identity=creation_request,
        parent_workflow_run_identity=WorkflowRunIdentity("parent-run"),
        parent_task_invocation_identity=invocation,
        parent_task_occurrence_identity=occurrence,
        preallocated_child_target_identity=target,
        child_definition_revision_identity=definition.revision_identity,
        child_execution_plan_identity=plan,
        child_subject_identity=WorkflowSubjectIdentity("subject-1"),
        admitted_inputs=(admission,),
        export_declarations=(export,),
        creator_authority_identity=WorkflowChildCreatorAuthorityIdentity("authority-1"),
        creator_manifest_identity=binding.creator_manifest_identity,
        creator_deployment_binding_identity=binding.identity,
        contract_version=_VERSION,
        child_definition=definition,
        creator_deployment_binding=binding,
    )
    relation = ChildRunRuntimeRelation(
        creation_request_identity=creation_request,
        parent_workflow_run_identity=command.parent_workflow_run_identity,
        parent_task_invocation_identity=invocation,
        parent_task_occurrence_identity=occurrence,
        preallocated_child_target_identity=target,
        actual_child_run_identity=WorkflowRunIdentity("child-run"),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity("child-net"),
        child_definition_revision_identity=definition.revision_identity,
        child_execution_plan_identity=plan,
        child_subject_identity=command.child_subject_identity,
        contract_version=_VERSION,
    )
    query = ChildRunObserveQuery(
        creation_request_identity=creation_request,
        preallocated_child_target_identity=target,
        expected_child_definition_revision_identity=definition.revision_identity,
        expected_child_execution_plan_identity=plan,
        registry_observer_authority_identity=(
            WorkflowChildRegistryObserverAuthorityIdentity("observer-authority")
        ),
        registry_source_identity=WorkflowChildRegistrySourceIdentity("registry-1"),
        requested_registry_snapshot_identity=WorkflowChildRegistrySnapshotIdentity(
            "snapshot-1"
        ),
        contract_version=_VERSION,
    )
    return _Fixture(definition, binding, admission, export, command, relation, query)


def _create_common(fixture: _Fixture) -> _CreateCommon:
    command = fixture.command
    return {
        "command_identity": command.identity,
        "creation_dispatch_identity": command.creation_dispatch_identity,
        "creation_request_identity": command.creation_request_identity,
        "parent_workflow_run_identity": command.parent_workflow_run_identity,
        "parent_task_invocation_identity": command.parent_task_invocation_identity,
        "parent_task_occurrence_identity": command.parent_task_occurrence_identity,
        "preallocated_child_target_identity": (
            command.preallocated_child_target_identity
        ),
        "contract_version": _VERSION,
    }


def _observe_common(fixture: _Fixture) -> _ObserveCommon:
    query = fixture.query
    return {
        "query_identity": query.identity,
        "creation_request_identity": query.creation_request_identity,
        "preallocated_child_target_identity": query.preallocated_child_target_identity,
        "contract_version": _VERSION,
    }


def _observation_fields(fixture: _Fixture) -> _ObservationFields:
    return {
        "registry_source_identity": fixture.query.registry_source_identity,
        "observed_registry_snapshot_identity": cast(
            WorkflowChildRegistrySnapshotIdentity,
            fixture.query.requested_registry_snapshot_identity,
        ),
        "observation_reference_identity": WorkflowRetainedObservationReferenceIdentity(
            "observation-1"
        ),
    }


def _all_profile_records(fixture: _Fixture) -> tuple[ChildRunRecord, ...]:
    observation = WorkflowRetainedObservationReferenceIdentity("observation-1")
    observation_fields = _observation_fields(fixture)
    mismatch = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _content("projectkoios.workflow.task-definition-revision:1:", "c" * 64)
        ),
        observed_execution_plan_identity=None,
        contract_version=_VERSION,
    )
    return (
        fixture.binding,
        fixture.admission,
        fixture.export,
        fixture.relation,
        mismatch,
        fixture.command,
        fixture.query,
        ChildRunCreated(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateExactExisting(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateConflict(
            **_create_common(fixture),
            conflicts=(mismatch,),
            observation_reference_identity=observation,
        ),
        ChildRunCreateRejected(
            **_create_common(fixture),
            reason_codes=("POLICY",),
            observation_reference_identity=observation,
        ),
        ChildRunCreateIndeterminate(
            **_create_common(fixture), observation_reference_identity=observation
        ),
        ChildRunCreateError(
            **_create_common(fixture),
            failure_codes=("OWNER_FAILURE",),
            observation_reference_identity=None,
        ),
        ChildRunObservedExactExisting(
            **_observe_common(fixture),
            relation=fixture.relation,
            **observation_fields,
        ),
        ChildRunObservedAbsent(**_observe_common(fixture), **observation_fields),
        ChildRunObservedConflict(
            **_observe_common(fixture),
            conflicts=(mismatch,),
            **observation_fields,
        ),
        ChildRunObserveIndeterminate(**_observe_common(fixture), **observation_fields),
        ChildRunObserveError(
            **_observe_common(fixture),
            failure_codes=("REGISTRY_FAILURE",),
            registry_source_identity=None,
            observed_registry_snapshot_identity=None,
            observation_reference_identity=None,
        ),
    )


def _identity_preimage(value: ChildRunRecord) -> tuple[str, JsonObject, bytes]:
    item = cast(JsonObject, json.loads(encode_child_run_record(value)))
    item.pop("identity")
    profile = cast(str, item["record_type"])
    if profile == "CHILD_INPUT_ADMISSION":
        item.pop("payload_reference")
    elif profile == "CHILD_RUN_CREATE_COMMAND":
        admitted = cast(list[JsonObject], item.pop("admitted_inputs"))
        exports = cast(list[JsonObject], item.pop("export_declarations"))
        item["admitted_input_identities"] = [
            cast(str, nested["identity"]) for nested in admitted
        ]
        item["export_declaration_identities"] = [
            cast(str, nested["identity"]) for nested in exports
        ]
    elif profile in {
        "CHILD_RUN_CREATED",
        "CHILD_RUN_CREATE_EXACT_EXISTING",
        "CHILD_RUN_OBSERVED_EXACT_EXISTING",
    }:
        relation = cast(JsonObject, item.pop("relation"))
        item["relation_identity"] = cast(str, relation["identity"])
    elif profile in {
        "CHILD_RUN_CREATE_CONFLICT",
        "CHILD_RUN_OBSERVED_CONFLICT",
    }:
        conflicts = cast(list[JsonObject], item.pop("conflicts"))
        item["conflict_identities"] = [
            cast(str, nested["identity"]) for nested in conflicts
        ]
    preimage = _mothership_bytes(item)
    return profile, item, preimage


def _round_trip(value: ChildRunRecord, fixture: _Fixture) -> ChildRunRecord:
    encoded = encode_child_run_record(value)
    decoded = decode_child_run_record(
        encoded,
        child_definition=fixture.definition,
        creator_deployment_binding=fixture.binding,
    )
    assert type(decoded) is type(value)
    assert decoded == value
    assert encode_child_run_record(decoded) == encoded
    return decoded


def test_canonical_fixture_binds_exact_records() -> None:
    fixture = _fixture()
    document = cast(JsonObject, json.loads(_FIXTURE.read_text()))
    vectors = cast(list[dict[str, str]], document["vectors"])
    actual: dict[str, ChildRunRecord] = {
        "creator_deployment_binding": fixture.binding,
        "admitted_input": fixture.admission,
        "export_declaration": fixture.export,
        "create_command": fixture.command,
        "runtime_relation": fixture.relation,
        "observe_query": fixture.query,
    }
    for vector in vectors:
        value = actual[vector["name"]]
        assert value.identity.value == vector["identity"]
        assert encode_child_run_record(value) == vector["record"].encode()


def test_every_identity_preimage_profile_is_closed_canonical_and_field_total() -> None:
    fixture = _fixture()
    profiles: set[str] = set()
    for value in _all_profile_records(fixture):
        profile, item, preimage = _identity_preimage(value)
        profiles.add(profile)
        assert (
            validate_child_run_identity_preimage(preimage, profile=profile) == preimage
        )
        assert (
            content_identity_value(profile, preimage) == cast(Any, value).identity.value
        )
        malformed = dict(item)
        malformed["unknown"] = 1
        with pytest.raises(ValueError, match="keys differ"):
            validate_child_run_identity_preimage(
                json.dumps(
                    malformed,
                    ensure_ascii=True,
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode(),
                profile=profile,
            )
        with pytest.raises(ValueError, match="canonical"):
            validate_child_run_identity_preimage(
                json.dumps(item, ensure_ascii=True, indent=2).encode(),
                profile=profile,
            )
        semantic = {key: item[key] for key in item if key != "record_type"}
        original_identity = cast(Any, value).identity.value
        for field_name, original in semantic.items():
            changed: JsonObject = dict(semantic)
            if type(original) is str:
                changed[field_name] = original + "x"
            elif type(original) is int:
                changed[field_name] = original + 1
            elif type(original) is list:
                changed[field_name] = [*original, "mutation"]
            elif original is None:
                changed[field_name] = "mutation"
            else:
                raise AssertionError(f"unsupported semantic field {field_name}")
            altered = canonical_semantic_bytes(profile, changed)
            assert content_identity_value(profile, altered) != original_identity
    assert len(profiles) == 18


def test_identity_preimages_reprove_intrinsic_variant_invariants() -> None:
    fixture = _fixture()
    records = {
        profile: (item, preimage)
        for profile, item, preimage in (
            _identity_preimage(value) for value in _all_profile_records(fixture)
        )
    }

    relation = dict(records["CHILD_RUN_RUNTIME_RELATION"][0])
    relation["actual_child_run_identity"] = relation["parent_workflow_run_identity"]
    relation_bytes = json.dumps(
        relation, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode()
    with pytest.raises(ValueError, match="must differ"):
        validate_child_run_identity_preimage(
            relation_bytes, profile="CHILD_RUN_RUNTIME_RELATION"
        )

    for profile in (
        "CHILD_RUN_CREATE_CONFLICT",
        "CHILD_RUN_OBSERVED_CONFLICT",
    ):
        conflict = dict(records[profile][0])
        conflict["conflict_identities"] = []
        conflict_bytes = json.dumps(
            conflict, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode()
        with pytest.raises(ValueError, match="1..64"):
            validate_child_run_identity_preimage(conflict_bytes, profile=profile)

    conflict_observation = dict(records["CHILD_RUN_CONFLICT_OBSERVATION"][0])
    for field_name in (
        "observed_child_net_instance_identity",
        "observed_child_run_identity",
        "observed_definition_revision_identity",
        "observed_execution_plan_identity",
    ):
        conflict_observation[field_name] = None
    conflict_observation_bytes = json.dumps(
        conflict_observation,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    with pytest.raises(ValueError, match="at least one"):
        validate_child_run_identity_preimage(
            conflict_observation_bytes,
            profile="CHILD_RUN_CONFLICT_OBSERVATION",
        )

    observe_error = dict(records["CHILD_RUN_OBSERVE_ERROR"][0])
    observe_error["registry_source_identity"] = "registry-1"
    observe_error_bytes = json.dumps(
        observe_error, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode()
    with pytest.raises(ValueError, match="all or none"):
        validate_child_run_identity_preimage(
            observe_error_bytes, profile="CHILD_RUN_OBSERVE_ERROR"
        )


def test_records_have_exact_fields_and_derived_identities() -> None:
    fixture = _fixture()
    expected = {
        ChildRunCreatorDeploymentBinding: [
            "identity",
            "creator_implementation_identity",
            "creator_manifest_identity",
            "deployment_identity",
            "worker_environment_identity",
            "contract_version",
        ],
        ChildRunAdmittedInput: [
            "identity",
            "port_declaration_identity",
            "role",
            "ordinal",
            "kind",
            "payload_reference_identity",
            "payload_reference",
            "provenance_identity",
            "admission_evidence_identity",
            "contract_version",
        ],
        ChildRunExportDeclaration: [
            "identity",
            "port_declaration_identity",
            "role",
            "kind",
            "payload_contract_identity",
            "minimum_count",
            "maximum_count",
            "contract_version",
        ],
        ChildRunCreateCommand: [
            "identity",
            "creation_dispatch_identity",
            "creation_request_identity",
            "parent_workflow_run_identity",
            "parent_task_invocation_identity",
            "parent_task_occurrence_identity",
            "preallocated_child_target_identity",
            "child_definition_revision_identity",
            "child_execution_plan_identity",
            "child_subject_identity",
            "admitted_inputs",
            "export_declarations",
            "creator_authority_identity",
            "creator_manifest_identity",
            "creator_deployment_binding_identity",
            "contract_version",
        ],
    }
    for record_type, names in expected.items():
        assert [item.name for item in fields(record_type)] == names
    assert fixture.admission.identity.value.startswith(
        "projectkoios.workflow.child-input-admission:1:"
    )
    assert fixture.command.identity.value.startswith(
        "projectkoios.workflow.child-run-create-command:1:"
    )
    for value in (
        fixture.binding,
        fixture.admission,
        fixture.export,
        fixture.command,
        fixture.relation,
        fixture.query,
    ):
        _round_trip(value, fixture)

    admission_values = {
        item.name: getattr(fixture.admission, item.name)
        for item in fields(ChildRunAdmittedInput)
        if item.init
    }
    with pytest.raises(TypeError, match="identity"):
        cast(Any, ChildRunAdmittedInput)(
            identity=fixture.admission.identity,
            **admission_values,
        )


def test_command_requires_definition_anchored_exact_admissions_and_exports() -> None:
    fixture = _fixture()
    command_values = {
        item.name: getattr(fixture.command, item.name)
        for item in fields(ChildRunCreateCommand)
        if item.init
    }
    command_values.pop("identity", None)

    with pytest.raises(ValueError, match="revision"):
        ChildRunCreateCommand(
            **command_values,
            child_definition=WorkflowDefinition(
                definition_identity=WorkflowTaskDefinitionIdentity("other"),
                input_ports=fixture.definition.input_ports,
                output_ports=fixture.definition.output_ports,
                task_instances=(),
                connections=(),
                input_mappings=(),
                export_mappings=(),
                contract_version=_VERSION,
            ),
            creator_deployment_binding=fixture.binding,
        )
    with pytest.raises(ValueError, match="cover"):
        ChildRunCreateCommand(
            **{**command_values, "export_declarations": ()},
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    wrong_kind = replace(fixture.admission, kind=WorkflowTaskPortKind.EVIDENCE)
    with pytest.raises(ValueError, match="input port"):
        ChildRunCreateCommand(
            **{**command_values, "admitted_inputs": (wrong_kind,)},
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    oversized_reference = replace(
        fixture.admission.payload_reference,
        byte_size=101,
    )
    oversized_admission = replace(
        fixture.admission,
        payload_reference=oversized_reference,
        payload_reference_identity=oversized_reference.identity,
    )
    with pytest.raises(ValueError, match="byte bound"):
        ChildRunCreateCommand(
            **{**command_values, "admitted_inputs": (oversized_admission,)},
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )


def test_admission_and_export_substitution_matrix_is_rejected() -> None:
    fixture = _fixture()
    command = fixture.command
    with pytest.raises(ValueError, match="count"):
        replace(
            command,
            admitted_inputs=(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    wrong_role = replace(fixture.admission, role="unknown")
    with pytest.raises(ValueError, match="unknown"):
        replace(
            command,
            admitted_inputs=(wrong_role,),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    wrong_port = replace(
        fixture.admission,
        port_declaration_identity=fixture.definition.output_ports[0].identity,
    )
    with pytest.raises(ValueError, match="input port"):
        replace(
            command,
            admitted_inputs=(wrong_port,),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    for changed_reference in (
        replace(
            fixture.admission.payload_reference,
            schema_identity=WorkflowPayloadSchemaIdentity("wrong-schema"),
        ),
        replace(
            fixture.admission.payload_reference,
            media_type="application/vnd.wrong+json",
        ),
    ):
        changed_admission = replace(
            fixture.admission,
            payload_reference=changed_reference,
            payload_reference_identity=changed_reference.identity,
        )
        with pytest.raises(ValueError, match="metadata"):
            replace(
                command,
                admitted_inputs=(changed_admission,),
                child_definition=fixture.definition,
                creator_deployment_binding=fixture.binding,
            )
    with pytest.raises(ValueError, match="reference"):
        replace(
            fixture.admission,
            payload_reference_identity=WorkflowDomainPayloadReferenceIdentity(
                _content("projectkoios.workflow.payload-reference:1:", "e" * 64)
            ),
        )

    wrong_export_role = replace(fixture.export, role="wrong-output")
    wrong_export_port = replace(
        fixture.export,
        port_declaration_identity=fixture.definition.input_ports[0].identity,
    )
    wrong_export_kind = replace(fixture.export, kind=WorkflowTaskPortKind.EVIDENCE)
    wrong_export_contract = replace(
        fixture.export,
        payload_contract_identity=WorkflowTaskPayloadContractIdentity(
            _content("projectkoios.workflow.task-payload-contract:1:", "e" * 64)
        ),
    )
    wrong_export_count = replace(fixture.export, maximum_count=2)
    for changed_export in (
        wrong_export_role,
        wrong_export_port,
        wrong_export_kind,
        wrong_export_contract,
        wrong_export_count,
    ):
        with pytest.raises(ValueError, match="export"):
            replace(
                command,
                export_declarations=(changed_export,),
                child_definition=fixture.definition,
                creator_deployment_binding=fixture.binding,
            )


def test_repetition_policy_and_contiguous_ordinals_are_exact() -> None:
    fixture = _fixture(input_maximum=2, repeated=False)
    second = replace(
        fixture.admission,
        ordinal=1,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-2"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-2"),
    )
    values = {
        item.name: getattr(fixture.command, item.name)
        for item in fields(ChildRunCreateCommand)
        if item.init and item.name not in {"identity"}
    }
    with pytest.raises(ValueError, match="forbids repeated"):
        ChildRunCreateCommand(
            **{**values, "admitted_inputs": (fixture.admission, second)},
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    repeated = _fixture(input_maximum=2, repeated=True)
    second_allowed = replace(
        repeated.admission,
        ordinal=1,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-2"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-2"),
    )
    accepted = replace(
        repeated.command,
        admitted_inputs=(repeated.admission, second_allowed),
        child_definition=repeated.definition,
        creator_deployment_binding=repeated.binding,
    )
    assert len(accepted.admitted_inputs) == 2
    third_reference = replace(
        repeated.admission.payload_reference,
        payload_identity="payload-3",
        sha256="3" * 64,
        artifact_identity="artifact-3",
    )
    third = replace(
        repeated.admission,
        ordinal=2,
        payload_reference=third_reference,
        payload_reference_identity=third_reference.identity,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-3"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-3"),
    )
    with pytest.raises(ValueError, match="count"):
        replace(
            repeated.command,
            admitted_inputs=(repeated.admission, second_allowed, third),
            child_definition=repeated.definition,
            creator_deployment_binding=repeated.binding,
        )
    with pytest.raises(ValueError, match="ordered"):
        replace(
            repeated.command,
            admitted_inputs=(second_allowed, repeated.admission),
            child_definition=repeated.definition,
            creator_deployment_binding=repeated.binding,
        )
    with pytest.raises(ValueError, match="contiguous"):
        replace(
            repeated.command,
            admitted_inputs=(replace(repeated.admission, ordinal=1),),
            child_definition=repeated.definition,
            creator_deployment_binding=repeated.binding,
        )


def test_admission_aggregate_bound_accepts_4096_and_rejects_4097() -> None:
    fixture = _fixture(input_maximum=4096)
    admissions = []
    for ordinal in range(4096):
        reference = replace(
            fixture.admission.payload_reference,
            payload_identity=f"payload-{ordinal}",
            artifact_identity=f"artifact-{ordinal}",
        )
        admissions.append(
            ChildRunAdmittedInput(
                port_declaration_identity=(fixture.admission.port_declaration_identity),
                role="input",
                ordinal=ordinal,
                kind=fixture.admission.kind,
                payload_reference_identity=reference.identity,
                payload_reference=reference,
                provenance_identity=WorkflowAdmissionProvenanceIdentity(
                    f"provenance-{ordinal}"
                ),
                admission_evidence_identity=WorkflowAdmissionEvidenceIdentity(
                    f"admission-{ordinal}"
                ),
                contract_version=_VERSION,
            )
        )
    exact = replace(
        fixture.command,
        admitted_inputs=tuple(admissions),
        child_definition=fixture.definition,
        creator_deployment_binding=fixture.binding,
    )
    assert len(exact.admitted_inputs) == 4096
    _round_trip(exact, fixture)
    extra_reference = replace(
        fixture.admission.payload_reference,
        payload_identity="payload-extra",
        artifact_identity="artifact-extra",
    )
    extra = replace(
        fixture.admission,
        ordinal=4096,
        payload_reference=extra_reference,
        payload_reference_identity=extra_reference.identity,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-extra"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity(
            "admission-extra"
        ),
    )
    with pytest.raises(ValueError, match="0..4096"):
        replace(
            fixture.command,
            admitted_inputs=(*admissions, extra),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )


def test_admission_export_positive_fanout_kind_and_exact_bounds() -> None:
    fixture = _fixture(reference_byte_size=100)
    assert fixture.admission.payload_reference.byte_size == 100
    assert [item.name for item in fields(WorkflowDomainPayloadReference)] == [
        "payload_identity",
        "schema_identity",
        "media_type",
        "sha256",
        "byte_size",
        "artifact_identity",
    ]
    _round_trip(fixture.command, fixture)

    input_ports = (_port("input-a"), _port("input-b"))
    fanout_definition = replace(fixture.definition, input_ports=input_ports)
    shared_reference = WorkflowDomainPayloadReference(
        payload_identity="shared-payload",
        schema_identity=input_ports[0].payload_contract.schema_identity,
        media_type=input_ports[0].payload_contract.media_type,
        sha256="d" * 64,
        byte_size=10,
        artifact_identity="shared-artifact",
    )
    fanout_admissions = tuple(
        ChildRunAdmittedInput(
            port_declaration_identity=port.identity,
            role=port.role,
            ordinal=0,
            kind=port.kind,
            payload_reference_identity=shared_reference.identity,
            payload_reference=shared_reference,
            provenance_identity=WorkflowAdmissionProvenanceIdentity(
                f"provenance-{index}"
            ),
            admission_evidence_identity=WorkflowAdmissionEvidenceIdentity(
                f"admission-{index}"
            ),
            contract_version=_VERSION,
        )
        for index, port in enumerate(input_ports)
    )
    fanout_command = replace(
        fixture.command,
        child_definition_revision_identity=fanout_definition.revision_identity,
        admitted_inputs=fanout_admissions,
        child_definition=fanout_definition,
        creator_deployment_binding=fixture.binding,
    )
    assert {
        item.payload_reference_identity for item in fanout_command.admitted_inputs
    } == {shared_reference.identity}

    evidence_input = _port("evidence-input", kind=WorkflowTaskPortKind.EVIDENCE)
    evidence_output = _port(
        "evidence-output", minimum=0, kind=WorkflowTaskPortKind.EVIDENCE
    )
    evidence_definition = replace(
        fixture.definition,
        input_ports=(evidence_input,),
        output_ports=(evidence_output,),
    )
    evidence_reference = replace(
        fixture.admission.payload_reference,
        schema_identity=evidence_input.payload_contract.schema_identity,
        media_type=evidence_input.payload_contract.media_type,
    )
    evidence_admission = ChildRunAdmittedInput(
        port_declaration_identity=evidence_input.identity,
        role=evidence_input.role,
        ordinal=0,
        kind=WorkflowTaskPortKind.EVIDENCE,
        payload_reference_identity=evidence_reference.identity,
        payload_reference=evidence_reference,
        provenance_identity=fixture.admission.provenance_identity,
        admission_evidence_identity=fixture.admission.admission_evidence_identity,
        contract_version=_VERSION,
    )
    evidence_export = ChildRunExportDeclaration(
        port_declaration_identity=evidence_output.identity,
        role=evidence_output.role,
        kind=WorkflowTaskPortKind.EVIDENCE,
        payload_contract_identity=evidence_output.payload_contract.identity,
        minimum_count=evidence_output.minimum_count,
        maximum_count=evidence_output.maximum_count,
        contract_version=_VERSION,
    )
    evidence_command = replace(
        fixture.command,
        child_definition_revision_identity=evidence_definition.revision_identity,
        admitted_inputs=(evidence_admission,),
        export_declarations=(evidence_export,),
        child_definition=evidence_definition,
        creator_deployment_binding=fixture.binding,
    )
    assert evidence_command.admitted_inputs[0].kind is WorkflowTaskPortKind.EVIDENCE
    assert evidence_command.export_declarations[0].kind is WorkflowTaskPortKind.EVIDENCE

    output_ports = tuple(_port(f"output-{index:02d}", minimum=0) for index in range(64))
    sixty_four_definition = replace(fixture.definition, output_ports=output_ports)
    sixty_four_exports = tuple(
        ChildRunExportDeclaration(
            port_declaration_identity=port.identity,
            role=port.role,
            kind=port.kind,
            payload_contract_identity=port.payload_contract.identity,
            minimum_count=port.minimum_count,
            maximum_count=port.maximum_count,
            contract_version=_VERSION,
        )
        for port in output_ports
    )
    sixty_four_command = replace(
        fixture.command,
        child_definition_revision_identity=sixty_four_definition.revision_identity,
        export_declarations=sixty_four_exports,
        child_definition=sixty_four_definition,
        creator_deployment_binding=fixture.binding,
    )
    encoded = encode_child_run_record(sixty_four_command)
    assert (
        decode_child_run_record(
            encoded,
            child_definition=sixty_four_definition,
            creator_deployment_binding=fixture.binding,
        )
        == sixty_four_command
    )
    with pytest.raises(ValueError, match="0..64"):
        replace(
            fixture.command,
            export_declarations=(fixture.export,) * 65,
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )


def test_admission_export_duplicate_order_and_contract_version_matrix() -> None:
    fixture = _fixture(input_maximum=2, repeated=True)
    second_reference = replace(
        fixture.admission.payload_reference,
        payload_identity="payload-2",
        sha256="c" * 64,
        artifact_identity="artifact-2",
    )
    duplicate_target = replace(
        fixture.admission,
        payload_reference_identity=second_reference.identity,
        payload_reference=second_reference,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-2"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-2"),
    )
    with pytest.raises(ValueError, match="targets"):
        replace(
            fixture.command,
            admitted_inputs=(fixture.admission, duplicate_target),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )

    output_ports = (_port("output-a", minimum=0), _port("output-b", minimum=0))
    definition = replace(fixture.definition, output_ports=output_ports)
    exports = tuple(
        ChildRunExportDeclaration(
            port_declaration_identity=port.identity,
            role=port.role,
            kind=port.kind,
            payload_contract_identity=port.payload_contract.identity,
            minimum_count=port.minimum_count,
            maximum_count=port.maximum_count,
            contract_version=_VERSION,
        )
        for port in output_ports
    )
    with pytest.raises(ValueError, match="unique"):
        replace(
            fixture.command,
            child_definition_revision_identity=definition.revision_identity,
            export_declarations=(exports[0], exports[0]),
            child_definition=definition,
            creator_deployment_binding=fixture.binding,
        )
    with pytest.raises(ValueError, match="ordered"):
        replace(
            fixture.command,
            child_definition_revision_identity=definition.revision_identity,
            export_declarations=tuple(reversed(exports)),
            child_definition=definition,
            creator_deployment_binding=fixture.binding,
        )

    for value in (
        fixture.binding,
        fixture.admission,
        fixture.export,
        fixture.query,
        ChildRunCreated(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
                "observation-1"
            ),
        ),
    ):
        with pytest.raises(ValueError, match="contract version"):
            replace(value, contract_version="0.1.0a1")
    with pytest.raises(ValueError, match="contract version"):
        replace(
            fixture.command,
            contract_version="0.1.0a1",
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )


def test_all_create_result_variants_round_trip() -> None:
    fixture = _fixture()
    observation = WorkflowRetainedObservationReferenceIdentity("observation-1")
    mismatch = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _content("projectkoios.workflow.task-definition-revision:1:", "c" * 64)
        ),
        observed_execution_plan_identity=None,
        contract_version=_VERSION,
    )
    variants = (
        ChildRunCreated(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateExactExisting(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateConflict(
            **_create_common(fixture),
            conflicts=(mismatch,),
            observation_reference_identity=observation,
        ),
        ChildRunCreateRejected(
            **_create_common(fixture),
            reason_codes=("POLICY",),
            observation_reference_identity=observation,
        ),
        ChildRunCreateIndeterminate(
            **_create_common(fixture), observation_reference_identity=observation
        ),
        ChildRunCreateError(
            **_create_common(fixture),
            failure_codes=("OWNER_FAILURE",),
            observation_reference_identity=None,
        ),
    )
    assert len({item.identity for item in variants}) == len(variants)
    for value in variants:
        _round_trip(value, fixture)


def test_all_observe_result_variants_round_trip() -> None:
    fixture = _fixture()
    observation = _observation_fields(fixture)
    mismatch = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=None,
        observed_execution_plan_identity=WorkflowExecutionPlanIdentity(
            _content("projectkoios.workflow.execution-plan:1:", "d" * 64)
        ),
        contract_version=_VERSION,
    )
    variants = (
        ChildRunObservedExactExisting(
            **_observe_common(fixture),
            relation=fixture.relation,
            **observation,
        ),
        ChildRunObservedAbsent(**_observe_common(fixture), **observation),
        ChildRunObservedConflict(
            **_observe_common(fixture), conflicts=(mismatch,), **observation
        ),
        ChildRunObserveIndeterminate(**_observe_common(fixture), **observation),
        ChildRunObserveError(
            **_observe_common(fixture),
            failure_codes=("REGISTRY_FAILURE",),
            registry_source_identity=None,
            observed_registry_snapshot_identity=None,
            observation_reference_identity=None,
        ),
    )
    assert len({item.identity for item in variants}) == len(variants)
    for value in variants:
        _round_trip(value, fixture)


def test_conflict_uniqueness_order_count_and_demonstrability_matrix() -> None:
    fixture = _fixture()
    conflicts = tuple(
        sorted(
            (
                ChildRunConflictObservation(
                    observed_child_run_identity=None,
                    observed_child_net_instance_identity=None,
                    observed_definition_revision_identity=(
                        WorkflowTaskDefinitionRevisionIdentity(
                            _content(
                                "projectkoios.workflow.task-definition-revision:1:",
                                f"{index + 1:064x}",
                            )
                        )
                    ),
                    observed_execution_plan_identity=None,
                    contract_version=_VERSION,
                )
                for index in range(64)
            ),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    observation = WorkflowRetainedObservationReferenceIdentity("observation-1")
    exact_bound = ChildRunCreateConflict(
        **_create_common(fixture),
        conflicts=conflicts,
        observation_reference_identity=observation,
    )
    _round_trip(exact_bound, fixture)
    with pytest.raises(ValueError, match="1..64"):
        replace(exact_bound, conflicts=(*conflicts, conflicts[0]))
    with pytest.raises(ValueError, match="unique"):
        replace(exact_bound, conflicts=(conflicts[0], conflicts[0]))
    with pytest.raises(ValueError, match="ordered"):
        replace(exact_bound, conflicts=tuple(reversed(conflicts[:2])))

    mismatch = conflicts[0]
    demonstrable = ChildRunCreateConflict(
        **_create_common(fixture),
        conflicts=(mismatch,),
        observation_reference_identity=observation,
    )

    class MismatchCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateConflict:
            return demonstrable

    assert MismatchCreator().create(command=fixture.command) is demonstrable

    one_exact = ChildRunConflictObservation(
        observed_child_run_identity=fixture.relation.actual_child_run_identity,
        observed_child_net_instance_identity=(
            fixture.relation.actual_child_net_instance_identity
        ),
        observed_definition_revision_identity=fixture.definition.revision_identity,
        observed_execution_plan_identity=fixture.command.child_execution_plan_identity,
        contract_version=_VERSION,
    )
    nondemonstrable = replace(demonstrable, conflicts=(one_exact,))

    class ExactCandidateCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateConflict:
            return nondemonstrable

    with pytest.raises(ValueError, match="not demonstrable"):
        ExactCandidateCreator().create(command=fixture.command)

    second_exact = replace(
        one_exact,
        observed_child_run_identity=WorkflowRunIdentity("child-run-2"),
        observed_child_net_instance_identity=WorkflowNetInstanceIdentity("child-net-2"),
    )
    multiplicity = replace(
        demonstrable,
        conflicts=tuple(
            sorted(
                (one_exact, second_exact),
                key=lambda item: item.identity.value.encode("ascii"),
            )
        ),
    )

    class MultiplicityCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateConflict:
            return multiplicity

    assert MultiplicityCreator().create(command=fixture.command) is multiplicity


def test_reason_failure_code_and_observation_reference_shape_matrix() -> None:
    fixture = _fixture()
    observation = WorkflowRetainedObservationReferenceIdentity("observation-1")
    exact_codes = tuple(f"CODE{index:02d}" for index in range(64))

    def rejected(codes: tuple[str, ...]) -> ChildRunCreateRejected:
        return ChildRunCreateRejected(
            **_create_common(fixture),
            reason_codes=codes,
            observation_reference_identity=observation,
        )

    def create_error(codes: tuple[str, ...]) -> ChildRunCreateError:
        return ChildRunCreateError(
            **_create_common(fixture),
            failure_codes=codes,
            observation_reference_identity=None,
        )

    def observe_error(codes: tuple[str, ...]) -> ChildRunObserveError:
        return ChildRunObserveError(
            **_observe_common(fixture),
            failure_codes=codes,
            registry_source_identity=None,
            observed_registry_snapshot_identity=None,
            observation_reference_identity=None,
        )

    for constructor in (rejected, create_error, observe_error):
        _round_trip(constructor(exact_codes), fixture)
        for invalid, message in (
            ((), "1..64"),
            ((*exact_codes, "CODE64"), "1..64"),
            (("DUP", "DUP"), "unique"),
            (("B", "A"), "ordered"),
            (("bad code",), "token grammar"),
        ):
            with pytest.raises(ValueError, match=message):
                constructor(invalid)

    create_error_with_observation = ChildRunCreateError(
        **_create_common(fixture),
        failure_codes=("FAILURE",),
        observation_reference_identity=observation,
    )
    _round_trip(create_error_with_observation, fixture)
    observe_error_with_observation = ChildRunObserveError(
        **_observe_common(fixture),
        failure_codes=("FAILURE",),
        **_observation_fields(fixture),
    )
    _round_trip(observe_error_with_observation, fixture)

    required_observation_results = (
        ChildRunCreated(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateExactExisting(
            **_create_common(fixture),
            relation=fixture.relation,
            observation_reference_identity=observation,
        ),
        ChildRunCreateRejected(
            **_create_common(fixture),
            reason_codes=("REJECTED",),
            observation_reference_identity=observation,
        ),
        ChildRunCreateIndeterminate(
            **_create_common(fixture),
            observation_reference_identity=observation,
        ),
    )
    for result in required_observation_results:
        with pytest.raises(TypeError, match="observation_reference_identity"):
            replace(
                result,
                observation_reference_identity=cast(Any, None),
            )


def test_creator_binding_and_deployment_substitutions_reject_before_hook() -> None:
    fixture = _fixture()
    substituted_bindings = (
        replace(
            fixture.binding,
            creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
                "creator-v2"
            ),
        ),
        replace(
            fixture.binding,
            creator_manifest_identity=WorkflowIntegrationManifestIdentity("e" * 64),
        ),
        replace(
            fixture.binding,
            deployment_identity=WorkflowDeploymentIdentity("deployment-2"),
        ),
        replace(
            fixture.binding,
            worker_environment_identity=WorkflowWorkerEnvironmentIdentity("worker-2"),
        ),
    )

    def assert_pre_hook_rejection(
        substituted: ChildRunCreatorDeploymentBinding,
    ) -> None:
        calls: list[ChildRunCreateCommand] = []

        class SubstitutedCreator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return substituted

            def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
                calls.append(command)
                raise AssertionError("hook must not run")

        with pytest.raises(ValueError, match="binding differs"):
            SubstitutedCreator().create(command=fixture.command)
        assert calls == []

    for substituted in substituted_bindings:
        with pytest.raises(ValueError, match="deployment binding"):
            replace(
                fixture.command,
                creator_deployment_binding=substituted,
                child_definition=fixture.definition,
            )
        assert_pre_hook_rejection(substituted)

    changed_manifest = substituted_bindings[1]
    with pytest.raises(ValueError, match="manifest"):
        replace(
            fixture.command,
            creator_deployment_binding_identity=changed_manifest.identity,
            creator_deployment_binding=changed_manifest,
            child_definition=fixture.definition,
        )
    with pytest.raises(ValueError, match="manifest"):
        replace(
            fixture.command,
            creator_manifest_identity=WorkflowIntegrationManifestIdentity("f" * 64),
            creator_deployment_binding=fixture.binding,
            child_definition=fixture.definition,
        )


def test_creator_revalidates_every_common_and_relation_correlation_field() -> None:
    fixture = _fixture()
    observation = WorkflowRetainedObservationReferenceIdentity("observation-1")
    valid = ChildRunCreated(
        **_create_common(fixture),
        relation=fixture.relation,
        observation_reference_identity=observation,
    )
    common_substitutions: dict[str, Any] = {
        "command_identity": WorkflowChildRunCreateCommandIdentity(
            _content("projectkoios.workflow.child-run-create-command:1:", "1" * 64)
        ),
        "creation_dispatch_identity": WorkflowChildRunCreationDispatchIdentity(
            _content("projectkoios.workflow.child-run-creation-dispatch:1:", "2" * 64)
        ),
        "creation_request_identity": WorkflowChildRunCreationRequestIdentity(
            _content("projectkoios.workflow.child-run-creation-request:1:", "3" * 64)
        ),
        "parent_workflow_run_identity": WorkflowRunIdentity("other-parent"),
        "parent_task_invocation_identity": WorkflowTaskInvocationIdentity(
            _content("projectkoios.workflow.task-invocation:1:", "4" * 64)
        ),
        "parent_task_occurrence_identity": WorkflowTaskOccurrenceIdentity(
            _content("projectkoios.workflow.task-occurrence:1:", "5" * 64)
        ),
        "preallocated_child_target_identity": WorkflowChildRunTargetIdentity(
            _content("projectkoios.workflow.child-run-target:1:", "6" * 64)
        ),
    }
    bad_common_results = [
        replace(valid, **{field_name: replacement})
        for field_name, replacement in common_substitutions.items()
    ]
    bad_contract = replace(valid)
    object.__setattr__(bad_contract, "contract_version", "0.1.0a1")
    bad_common_results.append(bad_contract)

    def assert_common_rejected(bad_result: ChildRunCreated) -> None:
        class CommonMismatchCreator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
                return bad_result

        with pytest.raises(ValueError, match="correlation"):
            CommonMismatchCreator().create(command=fixture.command)

    for bad_result in bad_common_results:
        assert_common_rejected(bad_result)

    relation_substitutions: dict[str, Any] = {
        "creation_request_identity": common_substitutions["creation_request_identity"],
        "parent_workflow_run_identity": WorkflowRunIdentity("other-parent"),
        "parent_task_invocation_identity": common_substitutions[
            "parent_task_invocation_identity"
        ],
        "parent_task_occurrence_identity": common_substitutions[
            "parent_task_occurrence_identity"
        ],
        "preallocated_child_target_identity": common_substitutions[
            "preallocated_child_target_identity"
        ],
        "child_definition_revision_identity": WorkflowTaskDefinitionRevisionIdentity(
            _content("projectkoios.workflow.task-definition-revision:1:", "7" * 64)
        ),
        "child_execution_plan_identity": WorkflowExecutionPlanIdentity(
            _content("projectkoios.workflow.execution-plan:1:", "8" * 64)
        ),
        "child_subject_identity": WorkflowSubjectIdentity("other-subject"),
    }
    bad_relations = [
        replace(fixture.relation, **{field_name: replacement})
        for field_name, replacement in relation_substitutions.items()
    ]
    bad_relation_contract = replace(fixture.relation)
    object.__setattr__(bad_relation_contract, "contract_version", "0.1.0a1")
    bad_relations.append(bad_relation_contract)

    def assert_relation_rejected(relation_result: ChildRunCreateResult) -> None:
        class RelationMismatchCreator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(
                self, *, command: ChildRunCreateCommand
            ) -> ChildRunCreateResult:
                return relation_result

        with pytest.raises(ValueError, match="relation differs"):
            RelationMismatchCreator().create(command=fixture.command)

    for result_type in (ChildRunCreated, ChildRunCreateExactExisting):
        for bad_relation in bad_relations:
            assert_relation_rejected(
                result_type(
                    **_create_common(fixture),
                    relation=bad_relation,
                    observation_reference_identity=observation,
                )
            )


def test_creator_template_invokes_once_and_correlates_exactly() -> None:
    fixture = _fixture()
    calls: list[ChildRunCreateCommand] = []
    binding_reads: list[None] = []
    expected = ChildRunCreated(
        **_create_common(fixture),
        relation=fixture.relation,
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            "observation-1"
        ),
    )

    class Creator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            binding_reads.append(None)
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
            calls.append(command)
            return expected

    creator = Creator()
    assert creator.create(command=fixture.command) is expected
    assert calls == [fixture.command]
    assert binding_reads == [None]
    with pytest.raises(TypeError):
        creator.create(command=object())  # type: ignore[arg-type]
    assert calls == [fixture.command]

    bad = replace(
        expected,
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            _content("projectkoios.workflow.child-run-creation-request:1:", "e" * 64)
        ),
    )

    class BadCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
            return bad

    with pytest.raises(ValueError, match="correlation"):
        BadCreator().create(command=fixture.command)

    class RaisingCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
            raise RuntimeError("owner failure")

    with pytest.raises(RuntimeError, match="owner failure"):
        RaisingCreator().create(command=fixture.command)

    class WrongFamilyCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> Any:
            return ChildRunObservedAbsent(
                **_observe_common(fixture), **_observation_fields(fixture)
            )

    with pytest.raises(TypeError, match="unsupported"):
        WrongFamilyCreator().create(command=fixture.command)


def test_observer_revalidates_query_source_snapshot_and_relation_matrix() -> None:
    fixture = _fixture()
    observation = _observation_fields(fixture)
    valid = ChildRunObservedAbsent(**_observe_common(fixture), **observation)

    common_substitutions: dict[str, Any] = {
        "query_identity": WorkflowChildRunObserveQueryIdentity(
            _content("projectkoios.workflow.child-run-observe-query:1:", "1" * 64)
        ),
        "creation_request_identity": WorkflowChildRunCreationRequestIdentity(
            _content("projectkoios.workflow.child-run-creation-request:1:", "2" * 64)
        ),
        "preallocated_child_target_identity": WorkflowChildRunTargetIdentity(
            _content("projectkoios.workflow.child-run-target:1:", "3" * 64)
        ),
    }
    failures: list[tuple[ChildRunObserveResult, str]] = [
        (replace(valid, **{field_name: replacement}), "correlation")
        for field_name, replacement in common_substitutions.items()
    ]
    bad_contract = replace(valid)
    object.__setattr__(bad_contract, "contract_version", "0.1.0a1")
    failures.append((bad_contract, "correlation"))
    failures.extend(
        (
            (
                replace(
                    valid,
                    registry_source_identity=WorkflowChildRegistrySourceIdentity(
                        "registry-2"
                    ),
                ),
                "source",
            ),
            (
                replace(
                    valid,
                    observed_registry_snapshot_identity=(
                        WorkflowChildRegistrySnapshotIdentity("snapshot-2")
                    ),
                ),
                "snapshot",
            ),
        )
    )

    def assert_observation_rejected(
        bad_result: ChildRunObserveResult, message: str
    ) -> None:
        class CorrelationObserver(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
                return bad_result

        with pytest.raises(ValueError, match=message):
            CorrelationObserver().observe(query=fixture.query)

    for bad_result, message in failures:
        assert_observation_rejected(bad_result, message)

    query_without_snapshot = replace(
        fixture.query, requested_registry_snapshot_identity=None
    )
    unpinned = ChildRunObservedAbsent(
        query_identity=query_without_snapshot.identity,
        creation_request_identity=query_without_snapshot.creation_request_identity,
        preallocated_child_target_identity=(
            query_without_snapshot.preallocated_child_target_identity
        ),
        registry_source_identity=query_without_snapshot.registry_source_identity,
        observed_registry_snapshot_identity=WorkflowChildRegistrySnapshotIdentity(
            "snapshot-any"
        ),
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            "observation-any"
        ),
        contract_version=_VERSION,
    )

    class UnpinnedObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedAbsent:
            return unpinned

    assert UnpinnedObserver().observe(query=query_without_snapshot) is unpinned

    relation_substitutions: dict[str, Any] = {
        "creation_request_identity": common_substitutions["creation_request_identity"],
        "preallocated_child_target_identity": common_substitutions[
            "preallocated_child_target_identity"
        ],
        "child_definition_revision_identity": WorkflowTaskDefinitionRevisionIdentity(
            _content("projectkoios.workflow.task-definition-revision:1:", "4" * 64)
        ),
        "child_execution_plan_identity": WorkflowExecutionPlanIdentity(
            _content("projectkoios.workflow.execution-plan:1:", "5" * 64)
        ),
    }
    bad_relations = [
        replace(fixture.relation, **{field_name: replacement})
        for field_name, replacement in relation_substitutions.items()
    ]
    bad_relation_contract = replace(fixture.relation)
    object.__setattr__(bad_relation_contract, "contract_version", "0.1.0a1")
    bad_relations.append(bad_relation_contract)

    def assert_relation_rejected(bad_exact: ChildRunObservedExactExisting) -> None:
        class RelationObserver(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(
                self, *, query: ChildRunObserveQuery
            ) -> ChildRunObservedExactExisting:
                return bad_exact

        with pytest.raises(ValueError, match="relation differs"):
            RelationObserver().observe(query=fixture.query)

    for bad_relation in bad_relations:
        assert_relation_rejected(
            ChildRunObservedExactExisting(
                **_observe_common(fixture),
                relation=bad_relation,
                **observation,
            )
        )

    with pytest.raises(TypeError, match="observed_registry_snapshot_identity"):
        ChildRunObservedAbsent(
            **_observe_common(fixture),
            registry_source_identity=fixture.query.registry_source_identity,
            observed_registry_snapshot_identity=None,  # type: ignore[arg-type]
            observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
                "observation-1"
            ),
        )
    query_fields = {item.name for item in fields(ChildRunObserveQuery)}
    assert query_fields.isdisjoint(
        {
            "creator_deployment_binding_identity",
            "creator_manifest_identity",
            "parent_workflow_run_identity",
            "parent_task_invocation_identity",
            "parent_task_occurrence_identity",
            "repository",
            "persistence",
        }
    )


def test_observer_template_snapshot_relation_and_conflict_rules() -> None:
    fixture = _fixture()
    exact = ChildRunObservedExactExisting(
        **_observe_common(fixture),
        relation=fixture.relation,
        **_observation_fields(fixture),
    )

    class Observer(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(
            self, *, query: ChildRunObserveQuery
        ) -> ChildRunObservedExactExisting:
            return exact

    assert Observer().observe(query=fixture.query) is exact

    plan_mismatch = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=None,
        observed_execution_plan_identity=WorkflowExecutionPlanIdentity(
            _content("projectkoios.workflow.execution-plan:1:", "9" * 64)
        ),
        contract_version=_VERSION,
    )
    demonstrable_plan_conflict = ChildRunObservedConflict(
        **_observe_common(fixture),
        conflicts=(plan_mismatch,),
        **_observation_fields(fixture),
    )

    class PlanMismatchObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedConflict:
            return demonstrable_plan_conflict

    assert (
        PlanMismatchObserver().observe(query=fixture.query)
        is demonstrable_plan_conflict
    )

    one_exact = ChildRunConflictObservation(
        observed_child_run_identity=fixture.relation.actual_child_run_identity,
        observed_child_net_instance_identity=(
            fixture.relation.actual_child_net_instance_identity
        ),
        observed_definition_revision_identity=(fixture.definition.revision_identity),
        observed_execution_plan_identity=fixture.command.child_execution_plan_identity,
        contract_version=_VERSION,
    )
    conflict = ChildRunObservedConflict(
        **_observe_common(fixture),
        conflicts=(one_exact,),
        **_observation_fields(fixture),
    )

    class BadObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedConflict:
            return conflict

    with pytest.raises(ValueError, match="not demonstrable"):
        BadObserver().observe(query=fixture.query)

    second_exact = replace(
        one_exact,
        observed_child_run_identity=WorkflowRunIdentity("child-run-2"),
        observed_child_net_instance_identity=WorkflowNetInstanceIdentity("child-net-2"),
    )
    multiplicity = replace(
        conflict,
        conflicts=tuple(
            sorted((one_exact, second_exact), key=lambda item: item.identity.value)
        ),
    )

    class MultiplicityObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedConflict:
            return multiplicity

    assert MultiplicityObserver().observe(query=fixture.query) is multiplicity


def test_ports_reject_untrusted_inputs_and_unsupported_hook_returns() -> None:
    fixture = _fixture()
    created = ChildRunCreated(
        **_create_common(fixture),
        relation=fixture.relation,
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            "observation-1"
        ),
    )
    observed = ChildRunObservedAbsent(
        **_observe_common(fixture), **_observation_fields(fixture)
    )
    creator_calls: list[ChildRunCreateCommand] = []
    observer_calls: list[ChildRunObserveQuery] = []

    class Creator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreated:
            creator_calls.append(command)
            return created

    class Observer(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedAbsent:
            observer_calls.append(query)
            return observed

    class Descriptor:
        def __get__(self, instance: Any, owner: Any) -> Any:
            return instance, owner

    untrusted_inputs: tuple[Any, ...] = (
        {},
        [],
        lambda: None,
        json,
        ChildRunCreateCommand,
        property(lambda self: None),
        Descriptor(),
        object(),
    )
    creator = Creator()
    observer = Observer()
    for untrusted in untrusted_inputs:
        with pytest.raises(TypeError):
            creator.create(command=untrusted)
        with pytest.raises(TypeError):
            observer.observe(query=untrusted)
    assert creator_calls == []
    assert observer_calls == []

    class CreateLookalike:
        command_identity = fixture.command.identity
        creation_request_identity = fixture.command.creation_request_identity

    class ObserveLookalike:
        query_identity = fixture.query.identity
        creation_request_identity = fixture.query.creation_request_identity

    def assert_creator_return_rejected(returned: Any) -> None:
        class ReturningCreator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return returned

        with pytest.raises(TypeError, match="unsupported"):
            ReturningCreator().create(command=fixture.command)

    unsupported_create_returns: tuple[Any, ...] = (
        {},
        [],
        lambda: None,
        ChildRunCreated,
        CreateLookalike(),
        object(),
        observed,
    )
    for returned in unsupported_create_returns:
        assert_creator_return_rejected(returned)

    unsupported_observe_returns: tuple[Any, ...] = (
        {},
        [],
        lambda: None,
        ChildRunObservedAbsent,
        ObserveLookalike(),
        object(),
        created,
    )

    def assert_observer_return_rejected(returned: Any) -> None:
        class ReturningObserver(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(self, *, query: ChildRunObserveQuery) -> Any:
                return returned

        with pytest.raises(TypeError, match="unsupported"):
            ReturningObserver().observe(query=fixture.query)

    for returned in unsupported_observe_returns:
        assert_observer_return_rejected(returned)


def test_observer_hook_invocation_count_and_exception_propagation() -> None:
    fixture = _fixture()
    observed = ChildRunObservedAbsent(
        **_observe_common(fixture), **_observation_fields(fixture)
    )
    calls: list[ChildRunObserveQuery] = []

    class CountingObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedAbsent:
            calls.append(query)
            return observed

    assert CountingObserver().observe(query=fixture.query) is observed
    assert calls == [fixture.query]

    class RaisingObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObservedAbsent:
            calls.append(query)
            raise RuntimeError("observer failure")

    with pytest.raises(RuntimeError, match="observer failure"):
        RaisingObserver().observe(query=fixture.query)
    assert calls == [fixture.query, fixture.query]


def test_port_classes_and_result_variants_are_sealed() -> None:
    fixture = _fixture()

    with pytest.raises(TypeError, match="template"):

        class OverrideTemplate(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="namespace"):

        class MissingBinding(ChildRunCreator):
            __slots__ = ()

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="namespace"):

        class DunderBypass(ChildRunCreator):
            __slots__ = ()

            def __getattribute__(self, name: str) -> object:
                return object.__getattribute__(self, name)

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="namespace"):

        class ExtraNamespace(ChildRunCreator):
            __slots__ = ()
            extra = "not admitted"

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="slots"):

        class DictionarySlot(ChildRunCreator):
            __slots__ = ("__dict__",)

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    class Mixin:
        __slots__ = ()

    with pytest.raises(TypeError, match="direct nominal base"):

        class MultipleInheritance(ChildRunCreator, Mixin):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="ordinary instance method"):

        class StaticHook(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return fixture.binding

            @staticmethod
            def _create(*, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="ordinary instance method"):

        class ClassHook(ChildRunRegistryObserver):
            __slots__ = ()

            @classmethod
            def _observe(cls, *, query: ChildRunObserveQuery) -> Any:
                return query

    with pytest.raises(TypeError, match="signature"):

        class VarargHook(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(self, *args: object, **kwargs: object) -> Any:
                return args, kwargs

    with pytest.raises(TypeError, match="exact property"):

        class DescriptorBinding(ChildRunCreator):
            __slots__ = ()

            deployment_binding = cast(Any, object())

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    with pytest.raises(TypeError, match="read-only"):

        class WritableBinding(ChildRunCreator):
            __slots__ = ()

            deployment_binding = property(
                lambda self: fixture.binding,
                lambda self, value: None,
            )

            def _create(self, *, command: ChildRunCreateCommand) -> Any:
                return command

    class SealedCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> Any:
            raise RuntimeError

    class IndependentCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return fixture.binding

        def _create(self, *, command: ChildRunCreateCommand) -> Any:
            raise RuntimeError

    assert id(IndependentCreator) != id(SealedCreator)

    with pytest.raises(TypeError, match="final"):

        class SecondLevel(SealedCreator):
            __slots__ = ()

    with pytest.raises(TypeError, match="sealed"):
        SealedCreator._create = lambda self, command: command  # type: ignore[method-assign,misc]
    with pytest.raises(TypeError, match="sealed"):
        del SealedCreator._create
    with pytest.raises(TypeError, match="sealed"):
        SealedCreator.deployment_binding = property(  # type: ignore[assignment]
            lambda self: fixture.binding
        )
    with pytest.raises(TypeError, match="sealed"):
        del SealedCreator.deployment_binding
    with pytest.raises(TypeError, match="sealed"):
        SealedCreator.__slots__ = ("extra",)  # type: ignore[assignment]
    with pytest.raises(TypeError, match="sealed"):
        del SealedCreator.__slots__
    with pytest.raises(TypeError):
        SealedCreator.__annotations__["extra"] = object

    def attrs_like_decorator(
        port_type: type[ChildRunCreator],
    ) -> type[ChildRunCreator]:
        port_type.attrs_field = "injected"
        return port_type

    with pytest.raises(TypeError, match="sealed"):
        attrs_like_decorator(SealedCreator)
    with pytest.raises(TypeError, match="sealed"):
        dataclass(SealedCreator)
    with pytest.raises(TypeError):

        class ExtraCreateResult(ChildRunCreated):
            pass

    with pytest.raises(TypeError):

        class ExtraObserveResult(ChildRunObservedAbsent):
            pass


def test_codec_rejects_noncanonical_unknown_duplicate_and_missing_context() -> None:
    fixture = _fixture()
    encoded = encode_child_run_record(fixture.command)
    with pytest.raises(ValueError, match="requires exact"):
        decode_child_run_record(encoded)
    parsed = cast(JsonObject, json.loads(encoded))
    canonical_parsed = dict(parsed)
    missing = dict(parsed)
    missing.pop("contract_version")
    with pytest.raises(ValueError, match="keys differ"):
        decode_child_run_record(
            json.dumps(missing, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    wrong_type = dict(parsed)
    wrong_type["identity"] = True
    with pytest.raises(TypeError, match="identity"):
        decode_child_run_record(
            json.dumps(wrong_type, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    parsed["unknown"] = 1
    with pytest.raises(ValueError, match="keys differ"):
        decode_child_run_record(
            json.dumps(parsed, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    with pytest.raises(ValueError, match="duplicate"):
        decode_child_run_record(b'{"identity":"x","identity":"y"}')
    with pytest.raises(ValueError, match="BOM"):
        decode_child_run_record(b"\xef\xbb\xbf{}")
    with pytest.raises(ValueError, match="valid UTF-8"):
        decode_child_run_record(b"\xff")
    with pytest.raises(json.JSONDecodeError):
        decode_child_run_record(b"{")
    with pytest.raises(ValueError, match="canonical"):
        decode_child_run_record(
            json.dumps(canonical_parsed, sort_keys=False, indent=2).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    floating = cast(JsonObject, json.loads(encoded))
    floating_admission = cast(list[JsonObject], floating["admitted_inputs"])[0]
    floating_admission["ordinal"] = 0.5
    with pytest.raises(TypeError, match="floating-point"):
        decode_child_run_record(
            json.dumps(floating, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    wrong_nested = cast(JsonObject, json.loads(encoded))
    nested_admission = cast(list[JsonObject], wrong_nested["admitted_inputs"])[0]
    nested_admission["record_type"] = "CHILD_RUN_EXPORT_DECLARATION"
    with pytest.raises(ValueError, match="wrong record_type"):
        decode_child_run_record(
            json.dumps(wrong_nested, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    deep: object = "leaf"
    for _ in range(17):
        deep = [deep]
    with pytest.raises(ValueError, match="depth"):
        decode_child_run_record(
            json.dumps({"nested": deep}, separators=(",", ":")).encode()
        )
    with pytest.raises(ValueError, match="byte bound"):
        decode_child_run_record(b" " * (32 * 1024 * 1024 + 1))


def test_codec_preflights_all_collection_bounds_before_nested_expansion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _fixture()
    original_admission = child_run_module._parse_admission_record_json
    original_export = child_run_module._parse_export_record_json
    original_conflict = child_run_module._parse_conflict_record_json
    calls: list[str] = []

    def counted_admission(value: JsonObject) -> Any:
        calls.append("admission")
        return original_admission(value)

    def counted_export(value: JsonObject) -> Any:
        calls.append("export")
        return original_export(value)

    def counted_conflict(value: JsonObject) -> Any:
        calls.append("conflict")
        return original_conflict(value)

    monkeypatch.setattr(
        child_run_module, "_parse_admission_record_json", counted_admission
    )
    monkeypatch.setattr(child_run_module, "_parse_export_record_json", counted_export)
    monkeypatch.setattr(
        child_run_module, "_parse_conflict_record_json", counted_conflict
    )
    command = cast(JsonObject, json.loads(encode_child_run_record(fixture.command)))
    admission = cast(list[JsonValue], command["admitted_inputs"])[0]
    command["admitted_inputs"] = [admission] * 4097
    with pytest.raises(ValueError, match="0..4096"):
        decode_child_run_record(
            json.dumps(command, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    assert calls == []

    command = cast(JsonObject, json.loads(encode_child_run_record(fixture.command)))
    export = cast(list[JsonValue], command["export_declarations"])[0]
    command["export_declarations"] = [export] * 65
    with pytest.raises(ValueError, match="0..64"):
        decode_child_run_record(
            json.dumps(command, sort_keys=True, separators=(",", ":")).encode(),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    assert calls == []

    mismatch = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _content("projectkoios.workflow.task-definition-revision:1:", "c" * 64)
        ),
        observed_execution_plan_identity=None,
        contract_version=_VERSION,
    )
    conflict = ChildRunCreateConflict(
        **_create_common(fixture),
        conflicts=(mismatch,),
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            "observation-1"
        ),
    )
    conflict_document = cast(JsonObject, json.loads(encode_child_run_record(conflict)))
    nested = cast(list[JsonValue], conflict_document["conflicts"])[0]
    conflict_document["conflicts"] = [nested] * 65
    with pytest.raises(ValueError, match="1..64"):
        decode_child_run_record(
            json.dumps(
                conflict_document, sort_keys=True, separators=(",", ":")
            ).encode()
        )
    assert calls == []

    rejected = ChildRunCreateRejected(
        **_create_common(fixture),
        reason_codes=("POLICY",),
        observation_reference_identity=WorkflowRetainedObservationReferenceIdentity(
            "observation-1"
        ),
    )
    rejected_document = cast(JsonObject, json.loads(encode_child_run_record(rejected)))
    rejected_document["reason_codes"] = [f"CODE{index}" for index in range(65)]
    with pytest.raises(ValueError, match="1..64"):
        decode_child_run_record(
            json.dumps(
                rejected_document, sort_keys=True, separators=(",", ":")
            ).encode()
        )


def test_nominal_substitution_and_optional_observation_shapes_fail() -> None:
    fixture = _fixture()

    class AdmissionSubclass(ChildRunAdmittedInput):
        pass

    admission_values = {
        item.name: getattr(fixture.admission, item.name)
        for item in fields(ChildRunAdmittedInput)
        if item.init
    }
    subclass = AdmissionSubclass(**admission_values)
    with pytest.raises(TypeError, match="item type"):
        replace(
            fixture.command,
            admitted_inputs=(subclass,),
            child_definition=fixture.definition,
            creator_deployment_binding=fixture.binding,
        )
    substituted_collections: tuple[Any, ...] = ({}, [], [fixture.admission])
    for substituted_collection in substituted_collections:
        with pytest.raises(TypeError, match="tuple"):
            replace(
                fixture.command,
                admitted_inputs=cast(Any, substituted_collection),
                child_definition=fixture.definition,
                creator_deployment_binding=fixture.binding,
            )
    with pytest.raises(TypeError):
        replace(
            fixture.relation,
            child_subject_identity=WorkflowRunIdentity("same"),  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="must differ"):
        replace(
            fixture.relation,
            actual_child_run_identity=fixture.relation.parent_workflow_run_identity,
        )
    with pytest.raises(ValueError, match="all or none"):
        ChildRunObserveError(
            **_observe_common(fixture),
            failure_codes=("FAILURE",),
            registry_source_identity=fixture.query.registry_source_identity,
            observed_registry_snapshot_identity=None,
            observation_reference_identity=None,
        )
    with pytest.raises(ValueError, match="at least one"):
        ChildRunConflictObservation(
            observed_child_run_identity=None,
            observed_child_net_instance_identity=None,
            observed_definition_revision_identity=None,
            observed_execution_plan_identity=None,
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        ChildRunAdmittedInput(
            port_declaration_identity=fixture.admission.port_declaration_identity,
            role="input",
            ordinal=True,
            kind=fixture.admission.kind,
            payload_reference_identity=fixture.admission.payload_reference_identity,
            payload_reference=fixture.admission.payload_reference,
            provenance_identity=fixture.admission.provenance_identity,
            admission_evidence_identity=fixture.admission.admission_evidence_identity,
            contract_version=_VERSION,
        )
