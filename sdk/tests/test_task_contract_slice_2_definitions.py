from __future__ import annotations

import ast
import hashlib
import json
import sys
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, dataclass, fields
from pathlib import Path
from typing import cast

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow_sdk._task_definition_serialization import (
    validate_identity_preimage,
)
from projectkoios.workflow_sdk._task_definition_validation import (
    MAX_COMPOSITION_ITEMS,
    MAX_DEFINITION_DOCUMENT_BYTES,
    MAX_PORTS_OR_ROLES,
)
from projectkoios.workflow_sdk.definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowDefinitionClosure,
    WorkflowEffectfulTaskRoute,
    WorkflowExportMapping,
    WorkflowInputMapping,
    WorkflowPureTaskRoute,
    WorkflowTaskConnection,
    WorkflowTaskDefinition,
    WorkflowTaskInstanceDeclaration,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
    WorkflowTaskRouteKind,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowDefinitionClosureIdentity,
    WorkflowEffectLifecycleContractIdentity,
    WorkflowExportMappingIdentity,
    WorkflowInputMappingIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTaskActionContractIdentity,
    WorkflowTaskConnectionIdentity,
    WorkflowTaskDefinitionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInstanceIdentity,
    WorkflowTaskPortDeclarationIdentity,
    WorkflowTaskRouteIdentity,
)
from projectkoios.workflow_sdk.payloads import WorkflowTaskPayloadContract

_FIXTURE = Path(__file__).parent / "fixtures" / "workflow_sdk_0_2_slice_2_vectors.json"
_VERSION = "0.2.0a1"
_TYPED_JSON_SERIALIZER = TypedJsonMappingSerializer()


def _mothership_bytes(value: dict[str, object]) -> bytes:
    return _TYPED_JSON_SERIALIZER.serialize(
        cast(Mapping[str, SerializableValue], value)
    )


@dataclass(frozen=True)
class _Graph:
    input_port: WorkflowTaskPortDeclaration
    pure_route: WorkflowPureTaskRoute
    effectful_route: WorkflowEffectfulTaskRoute
    atomic: WorkflowAtomicTaskDefinition
    first_instance: WorkflowTaskInstanceDeclaration
    connection: WorkflowTaskConnection
    input_mapping: WorkflowInputMapping
    export_mapping: WorkflowExportMapping
    workflow: WorkflowDefinition
    closure: WorkflowDefinitionClosure


def _payload_contract() -> WorkflowTaskPayloadContract:
    return WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity("simulation"),
        payload_type_identity=WorkflowPayloadTypeIdentity("simulation-result"),
        schema_identity=WorkflowPayloadSchemaIdentity("simulation-result-v1"),
        codec_identity=WorkflowPayloadCodecIdentity("canonical-json"),
        representation_identity=WorkflowPayloadRepresentationIdentity(
            "inline-or-artifact"
        ),
        media_type="application/json",
        maximum_owner_byte_length=1048576,
        contract_version=_VERSION,
    )


def _port(role: str) -> WorkflowTaskPortDeclaration:
    return WorkflowTaskPortDeclaration(
        role=role,
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_payload_contract(),
        minimum_count=1,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )


def _graph() -> _Graph:
    input_port = _port("parameters")
    output_port = _port("result")
    pure_route = WorkflowPureTaskRoute(
        action_contract_identity=WorkflowTaskActionContractIdentity(
            "simulation.execute.v1"
        ),
        input_roles=("parameters",),
        output_roles=("result",),
        evidence_roles=(),
        contract_version=_VERSION,
    )
    effectful_route = WorkflowEffectfulTaskRoute(
        lifecycle_contract_identity=WorkflowEffectLifecycleContractIdentity(
            "ingestion.publish.v1"
        ),
        request_roles=("parameters",),
        result_roles=("result",),
        evidence_roles=(),
        contract_version=_VERSION,
    )
    atomic = WorkflowAtomicTaskDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("simulation.execute"),
        input_ports=(input_port,),
        output_ports=(output_port,),
        route=pure_route,
        contract_version=_VERSION,
    )
    workflow_identity = WorkflowTaskDefinitionIdentity("simulation.two-stage")
    first = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=workflow_identity,
        instance_ordinal=0,
        task_definition_revision_identity=atomic.revision_identity,
        contract_version=_VERSION,
    )
    second = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=workflow_identity,
        instance_ordinal=1,
        task_definition_revision_identity=atomic.revision_identity,
        contract_version=_VERSION,
    )
    connection = WorkflowTaskConnection(
        containing_definition_identity=workflow_identity,
        producer_task_instance_identity=first.identity,
        producer_output_role="result",
        producer_output_ordinal=0,
        consumer_task_instance_identity=second.identity,
        consumer_input_role="parameters",
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    input_mapping = WorkflowInputMapping(
        containing_definition_identity=workflow_identity,
        workflow_input_role="parameters",
        workflow_input_ordinal=0,
        consumer_task_instance_identity=first.identity,
        consumer_input_role="parameters",
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    export_mapping = WorkflowExportMapping(
        containing_definition_identity=workflow_identity,
        producer_task_instance_identity=second.identity,
        producer_output_role="result",
        producer_output_ordinal=0,
        workflow_output_role="result",
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    workflow = WorkflowDefinition(
        definition_identity=workflow_identity,
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(first, second),
        connections=(connection,),
        input_mappings=(input_mapping,),
        export_mappings=(export_mapping,),
        contract_version=_VERSION,
    )
    definitions: tuple[WorkflowTaskDefinition, ...] = tuple(
        sorted(
            (atomic, workflow),
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=workflow.revision_identity,
        definitions=definitions,
        contract_version=_VERSION,
    )
    return _Graph(
        input_port=input_port,
        pure_route=pure_route,
        effectful_route=effectful_route,
        atomic=atomic,
        first_instance=first,
        connection=connection,
        input_mapping=input_mapping,
        export_mapping=export_mapping,
        workflow=workflow,
        closure=closure,
    )


def _vectors() -> list[dict[str, str]]:
    document = cast(dict[str, object], json.loads(_FIXTURE.read_text()))
    return cast(list[dict[str, str]], document["vectors"])


def test_canonical_vectors_bind_all_identity_preimages() -> None:
    graph = _graph()
    actual = {
        "parameters_port": graph.input_port.identity.value,
        "pure_route": graph.pure_route.identity.value,
        "effectful_route": graph.effectful_route.identity.value,
        "atomic_definition": graph.atomic.revision_identity.value,
        "first_instance": graph.first_instance.identity.value,
        "connection": graph.connection.identity.value,
        "input_mapping": graph.input_mapping.identity.value,
        "export_mapping": graph.export_mapping.identity.value,
        "workflow_definition": graph.workflow.revision_identity.value,
        "definition_closure": graph.closure.identity.value,
    }
    for vector in _vectors():
        preimage = vector["preimage"].encode("utf-8")
        assert (
            validate_identity_preimage(preimage, profile=vector["profile"]) == preimage
        )
        assert vector["identity"].endswith(hashlib.sha256(preimage).hexdigest())
        assert actual[vector["name"]] == vector["identity"]


def test_definitions_are_exact_immutable_snapshots() -> None:
    graph = _graph()
    assert graph.atomic.route_kind is WorkflowTaskRouteKind.PURE_ATOMIC
    assert graph.workflow.task_instances[0] is graph.first_instance
    assert graph.closure.definitions == tuple(
        sorted(
            graph.closure.definitions,
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    with pytest.raises(FrozenInstanceError):
        graph.atomic.contract_version = "changed"  # type: ignore[misc]
    with pytest.raises((FrozenInstanceError, TypeError)):
        graph.workflow.task_instances += ()  # type: ignore[misc]


def test_definition_variants_are_closed() -> None:
    with pytest.raises(TypeError):

        class ExtraDefinition(WorkflowAtomicTaskDefinition):
            pass


def test_identity_classes_are_distinct_and_use_exact_profiles() -> None:
    nominal_types = (
        WorkflowTaskDefinitionIdentity,
        WorkflowTaskActionContractIdentity,
        WorkflowEffectLifecycleContractIdentity,
    )
    nominal_values = [identity_type("same") for identity_type in nominal_types]
    assert len(set(nominal_values)) == len(nominal_values)
    for identity_type in nominal_types:
        assert identity_type("a" * 512).value == "a" * 512
        for invalid in ("", " spaced", "../escape", "a/b", "a\\b", "é"):
            with pytest.raises((TypeError, ValueError)):
                identity_type(invalid)
        with pytest.raises(ValueError):
            identity_type("a" * 513)

    content_profiles = (
        (
            WorkflowTaskDefinitionRevisionIdentity,
            "projectkoios.workflow.task-definition-revision:1:",
        ),
        (WorkflowTaskInstanceIdentity, "projectkoios.workflow.task-instance:1:"),
        (WorkflowTaskConnectionIdentity, "projectkoios.workflow.task-connection:1:"),
        (WorkflowInputMappingIdentity, "projectkoios.workflow.input-mapping:1:"),
        (WorkflowExportMappingIdentity, "projectkoios.workflow.export-mapping:1:"),
        (
            WorkflowTaskPortDeclarationIdentity,
            "projectkoios.workflow.task-port-declaration:1:",
        ),
        (WorkflowTaskRouteIdentity, "projectkoios.workflow.task-route:1:"),
        (
            WorkflowDefinitionClosureIdentity,
            "projectkoios.workflow.definition-closure:1:",
        ),
    )
    for content_identity_type, prefix in content_profiles:
        assert content_identity_type(prefix + "a" * 64).value == prefix + "a" * 64
        for invalid in (prefix + "A" * 64, prefix + "a" * 63, "wrong:" + "a" * 64):
            with pytest.raises(ValueError):
                content_identity_type(invalid)


def test_definition_records_have_exact_fields_and_enum_members() -> None:
    expected_fields = {
        WorkflowTaskPortDeclaration: [
            "identity",
            "role",
            "kind",
            "payload_contract",
            "minimum_count",
            "maximum_count",
            "allow_repeated_payload_reference",
            "contract_version",
        ],
        WorkflowPureTaskRoute: [
            "identity",
            "action_contract_identity",
            "input_roles",
            "output_roles",
            "evidence_roles",
            "contract_version",
        ],
        WorkflowEffectfulTaskRoute: [
            "identity",
            "lifecycle_contract_identity",
            "request_roles",
            "result_roles",
            "evidence_roles",
            "contract_version",
        ],
        WorkflowTaskInstanceDeclaration: [
            "identity",
            "task_definition_revision_identity",
            "contract_version",
        ],
        WorkflowTaskConnection: [
            "identity",
            "producer_task_instance_identity",
            "producer_output_role",
            "producer_output_ordinal",
            "consumer_task_instance_identity",
            "consumer_input_role",
            "consumer_input_ordinal",
            "contract_version",
        ],
        WorkflowInputMapping: [
            "identity",
            "workflow_input_role",
            "workflow_input_ordinal",
            "consumer_task_instance_identity",
            "consumer_input_role",
            "consumer_input_ordinal",
            "contract_version",
        ],
        WorkflowExportMapping: [
            "identity",
            "producer_task_instance_identity",
            "producer_output_role",
            "producer_output_ordinal",
            "workflow_output_role",
            "workflow_output_ordinal",
            "contract_version",
        ],
        WorkflowAtomicTaskDefinition: [
            "definition_identity",
            "revision_identity",
            "input_ports",
            "output_ports",
            "route_kind",
            "route",
            "contract_version",
        ],
        WorkflowDefinition: [
            "definition_identity",
            "revision_identity",
            "input_ports",
            "output_ports",
            "task_instances",
            "connections",
            "input_mappings",
            "export_mappings",
            "contract_version",
        ],
        WorkflowDefinitionClosure: [
            "identity",
            "root_definition_revision_identity",
            "definitions",
            "contract_version",
        ],
    }
    for record_type, names in expected_fields.items():
        assert [item.name for item in fields(record_type)] == names
    assert [item.value for item in WorkflowTaskPortKind] == [
        "OWNER_VALUE",
        "EVIDENCE",
    ]
    assert [item.value for item in WorkflowTaskRouteKind] == [
        "PURE_ATOMIC",
        "EFFECTFUL_ATOMIC",
        "WORKFLOW_BACKED",
    ]


def test_scalar_tuple_and_nominal_validation_is_exact() -> None:
    contract = _payload_contract()
    values: dict[str, object] = {
        "role": "input",
        "kind": WorkflowTaskPortKind.OWNER_VALUE,
        "payload_contract": contract,
        "minimum_count": 0,
        "maximum_count": 1,
        "allow_repeated_payload_reference": False,
        "contract_version": _VERSION,
    }
    for field_name, invalid in (
        ("role", "bad role"),
        ("kind", "OWNER_VALUE"),
        ("payload_contract", object()),
        ("minimum_count", True),
        ("maximum_count", 0),
        ("allow_repeated_payload_reference", 0),
        ("contract_version", "0.2.0a2"),
    ):
        changed = dict(values)
        changed[field_name] = invalid
        with pytest.raises((TypeError, ValueError)):
            WorkflowTaskPortDeclaration(**changed)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        WorkflowTaskPortDeclaration(
            **{**values, "minimum_count": 2, "maximum_count": 1}  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError):
        WorkflowTaskPortDeclaration(
            **{**values, "maximum_count": 2**63}  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError):
        WorkflowTaskPortDeclaration(
            **{**values, "role": "r" * 129}  # type: ignore[arg-type]
        )
    with pytest.raises(TypeError):
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowTaskActionContractIdentity("action"),
            input_roles=["input"],  # type: ignore[arg-type]
            output_roles=(),
            evidence_roles=(),
            contract_version=_VERSION,
        )
    for roles in (("z", "a"), ("same", "same")):
        with pytest.raises(ValueError):
            WorkflowPureTaskRoute(
                action_contract_identity=WorkflowTaskActionContractIdentity("action"),
                input_roles=roles,
                output_roles=(),
                evidence_roles=(),
                contract_version=_VERSION,
            )
    with pytest.raises(ValueError):
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowTaskActionContractIdentity("action"),
            input_roles=tuple(f"r{index}" for index in range(MAX_PORTS_OR_ROLES + 1)),
            output_roles=(),
            evidence_roles=(),
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowEffectLifecycleContractIdentity("same"),  # type: ignore[arg-type]
            input_roles=(),
            output_roles=(),
            evidence_roles=(),
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        WorkflowEffectfulTaskRoute(
            lifecycle_contract_identity=WorkflowTaskActionContractIdentity("same"),  # type: ignore[arg-type]
            request_roles=(),
            result_roles=(),
            evidence_roles=(),
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        WorkflowTaskInstanceDeclaration(
            containing_definition_identity=WorkflowTaskActionContractIdentity("same"),  # type: ignore[arg-type]
            instance_ordinal=0,
            task_definition_revision_identity=_graph().atomic.revision_identity,
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        WorkflowTaskInstanceDeclaration(
            containing_definition_identity=WorkflowTaskDefinitionIdentity("same"),
            instance_ordinal=True,
            task_definition_revision_identity=_graph().atomic.revision_identity,
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError):
        WorkflowTaskInstanceDeclaration(
            containing_definition_identity=WorkflowTaskDefinitionIdentity("same"),
            instance_ordinal=2**63,
            task_definition_revision_identity=_graph().atomic.revision_identity,
            contract_version=_VERSION,
        )
    with pytest.raises(TypeError):
        WorkflowAtomicTaskDefinition(
            definition_identity=WorkflowTaskActionContractIdentity("same"),  # type: ignore[arg-type]
            input_ports=(),
            output_ports=(),
            route=WorkflowPureTaskRoute(
                action_contract_identity=WorkflowTaskActionContractIdentity("action"),
                input_roles=(),
                output_roles=(),
                evidence_roles=(),
                contract_version=_VERSION,
            ),
            contract_version=_VERSION,
        )


def test_atomic_definition_enforces_route_kind_and_complete_role_partition() -> None:
    input_port = _port("input")
    owner_port = _port("owner")
    evidence_port = WorkflowTaskPortDeclaration(
        role="evidence",
        kind=WorkflowTaskPortKind.EVIDENCE,
        payload_contract=_payload_contract(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    definition_identity = WorkflowTaskDefinitionIdentity("route-check")
    pure = WorkflowPureTaskRoute(
        action_contract_identity=WorkflowTaskActionContractIdentity("action"),
        input_roles=("input",),
        output_roles=("owner",),
        evidence_roles=("evidence",),
        contract_version=_VERSION,
    )
    definition = WorkflowAtomicTaskDefinition(
        definition_identity=definition_identity,
        input_ports=(input_port,),
        output_ports=(evidence_port, owner_port),
        route=pure,
        contract_version=_VERSION,
    )
    assert definition.route_kind is WorkflowTaskRouteKind.PURE_ATOMIC
    effectful = WorkflowEffectfulTaskRoute(
        lifecycle_contract_identity=WorkflowEffectLifecycleContractIdentity(
            "lifecycle"
        ),
        request_roles=("input",),
        result_roles=("owner",),
        evidence_roles=("evidence",),
        contract_version=_VERSION,
    )
    effect_definition = WorkflowAtomicTaskDefinition(
        definition_identity=definition_identity,
        input_ports=(input_port,),
        output_ports=(evidence_port, owner_port),
        route=effectful,
        contract_version=_VERSION,
    )
    assert effect_definition.route_kind is WorkflowTaskRouteKind.EFFECTFUL_ATOMIC
    bad_routes = (
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowTaskActionContractIdentity("action"),
            input_roles=(),
            output_roles=("owner",),
            evidence_roles=("evidence",),
            contract_version=_VERSION,
        ),
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowTaskActionContractIdentity("action"),
            input_roles=("input",),
            output_roles=("evidence", "owner"),
            evidence_roles=("evidence",),
            contract_version=_VERSION,
        ),
        WorkflowPureTaskRoute(
            action_contract_identity=WorkflowTaskActionContractIdentity("action"),
            input_roles=("input",),
            output_roles=("owner",),
            evidence_roles=(),
            contract_version=_VERSION,
        ),
    )
    for route in bad_routes:
        with pytest.raises(ValueError):
            WorkflowAtomicTaskDefinition(
                definition_identity=definition_identity,
                input_ports=(input_port,),
                output_ports=(evidence_port, owner_port),
                route=route,
                contract_version=_VERSION,
            )
    with pytest.raises(TypeError):
        WorkflowAtomicTaskDefinition(
            definition_identity=definition_identity,
            input_ports=(input_port,),
            output_ports=(evidence_port, owner_port),
            route=object(),  # type: ignore[arg-type]
            contract_version=_VERSION,
        )


def test_contextual_identity_order_and_local_reference_rules() -> None:
    graph = _graph()
    with pytest.raises(ValueError):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=tuple(reversed(graph.workflow.task_instances)),
            connections=graph.workflow.connections,
            input_mappings=graph.workflow.input_mappings,
            export_mappings=graph.workflow.export_mappings,
            contract_version=_VERSION,
        )
    wrong_instance = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=WorkflowTaskDefinitionIdentity("other"),
        instance_ordinal=0,
        task_definition_revision_identity=graph.atomic.revision_identity,
        contract_version=_VERSION,
    )
    with pytest.raises(ValueError):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=(wrong_instance,),
            connections=(),
            input_mappings=(),
            export_mappings=(),
            contract_version=_VERSION,
        )
    wrong_context_mapping = WorkflowInputMapping(
        containing_definition_identity=WorkflowTaskDefinitionIdentity("other"),
        workflow_input_role="parameters",
        workflow_input_ordinal=0,
        consumer_task_instance_identity=graph.first_instance.identity,
        consumer_input_role="parameters",
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    with pytest.raises(ValueError, match="containing definition"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=graph.workflow.task_instances,
            connections=graph.workflow.connections,
            input_mappings=(wrong_context_mapping,),
            export_mappings=graph.workflow.export_mappings,
            contract_version=_VERSION,
        )
    collision = WorkflowInputMapping(
        containing_definition_identity=graph.workflow.definition_identity,
        workflow_input_role="other",
        workflow_input_ordinal=0,
        consumer_task_instance_identity=(
            graph.connection.consumer_task_instance_identity
        ),
        consumer_input_role=graph.connection.consumer_input_role,
        consumer_input_ordinal=graph.connection.consumer_input_ordinal,
        contract_version=_VERSION,
    )
    mappings = tuple(
        sorted(
            (graph.input_mapping, collision),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="multiple sources"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=graph.workflow.task_instances,
            connections=graph.workflow.connections,
            input_mappings=mappings,
            export_mappings=graph.workflow.export_mappings,
            contract_version=_VERSION,
        )
    foreign = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=graph.workflow.definition_identity,
        instance_ordinal=2,
        task_definition_revision_identity=graph.atomic.revision_identity,
        contract_version=_VERSION,
    )
    missing_reference = WorkflowExportMapping(
        containing_definition_identity=graph.workflow.definition_identity,
        producer_task_instance_identity=foreign.identity,
        producer_output_role="result",
        producer_output_ordinal=0,
        workflow_output_role="missing",
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    with pytest.raises(ValueError, match="unknown Task instance"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=graph.workflow.task_instances,
            connections=graph.workflow.connections,
            input_mappings=graph.workflow.input_mappings,
            export_mappings=(missing_reference,),
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError, match="exceeds"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=(graph.first_instance,) * (MAX_COMPOSITION_ITEMS + 1),
            connections=(),
            input_mappings=(),
            export_mappings=(),
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError, match="exceeds"):
        WorkflowAtomicTaskDefinition(
            definition_identity=graph.atomic.definition_identity,
            input_ports=(graph.input_port,) * (MAX_PORTS_OR_ROLES + 1),
            output_ports=(),
            route=WorkflowPureTaskRoute(
                action_contract_identity=WorkflowTaskActionContractIdentity("empty"),
                input_roles=(),
                output_roles=(),
                evidence_roles=(),
                contract_version=_VERSION,
            ),
            contract_version=_VERSION,
        )


def test_source_endpoint_reuse_is_not_a_target_collision() -> None:
    graph = _graph()
    second_export = WorkflowExportMapping(
        containing_definition_identity=graph.workflow.definition_identity,
        producer_task_instance_identity=(
            graph.export_mapping.producer_task_instance_identity
        ),
        producer_output_role=graph.export_mapping.producer_output_role,
        producer_output_ordinal=graph.export_mapping.producer_output_ordinal,
        workflow_output_role="second",
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    exports = tuple(
        sorted(
            (graph.export_mapping, second_export),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    value = WorkflowDefinition(
        definition_identity=graph.workflow.definition_identity,
        input_ports=graph.workflow.input_ports,
        output_ports=graph.workflow.output_ports,
        task_instances=graph.workflow.task_instances,
        connections=graph.workflow.connections,
        input_mappings=graph.workflow.input_mappings,
        export_mappings=exports,
        contract_version=_VERSION,
    )
    assert value.export_mappings == exports
    with pytest.raises(ValueError, match="ordered"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=graph.workflow.task_instances,
            connections=graph.workflow.connections,
            input_mappings=graph.workflow.input_mappings,
            export_mappings=tuple(reversed(exports)),
            contract_version=_VERSION,
        )
    duplicate_target = WorkflowExportMapping(
        containing_definition_identity=graph.workflow.definition_identity,
        producer_task_instance_identity=(
            graph.connection.producer_task_instance_identity
        ),
        producer_output_role=graph.connection.producer_output_role,
        producer_output_ordinal=graph.connection.producer_output_ordinal,
        workflow_output_role=graph.export_mapping.workflow_output_role,
        workflow_output_ordinal=graph.export_mapping.workflow_output_ordinal,
        contract_version=_VERSION,
    )
    collided_exports = tuple(
        sorted(
            (graph.export_mapping, duplicate_target),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="multiple sources"):
        WorkflowDefinition(
            definition_identity=graph.workflow.definition_identity,
            input_ports=graph.workflow.input_ports,
            output_ports=graph.workflow.output_ports,
            task_instances=graph.workflow.task_instances,
            connections=graph.workflow.connections,
            input_mappings=graph.workflow.input_mappings,
            export_mappings=collided_exports,
            contract_version=_VERSION,
        )


def test_definition_closure_rejects_incomplete_extra_duplicate_order_and_cycle() -> (
    None
):
    graph = _graph()
    with pytest.raises(ValueError, match="incomplete"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=graph.workflow.revision_identity,
            definitions=(graph.workflow,),
            contract_version=_VERSION,
        )
    extra = WorkflowAtomicTaskDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("extra"),
        input_ports=graph.atomic.input_ports,
        output_ports=graph.atomic.output_ports,
        route=graph.atomic.route,
        contract_version=_VERSION,
    )
    extras: tuple[WorkflowTaskDefinition, ...] = tuple(
        sorted(
            (graph.atomic, extra),
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="extra"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=graph.atomic.revision_identity,
            definitions=extras,
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError, match="unique"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=graph.atomic.revision_identity,
            definitions=(graph.atomic, graph.atomic),
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError, match="ordered"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=graph.workflow.revision_identity,
            definitions=tuple(reversed(graph.closure.definitions)),
            contract_version=_VERSION,
        )
    object.__setattr__(
        graph.first_instance,
        "task_definition_revision_identity",
        graph.workflow.revision_identity,
    )
    with pytest.raises(ValueError, match="cycle"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=graph.workflow.revision_identity,
            definitions=graph.closure.definitions,
            contract_version=_VERSION,
        )


def test_definition_closure_handles_the_full_iterative_depth_bound() -> None:
    leaf = _graph().atomic
    chain: list[WorkflowTaskDefinition] = [leaf]
    child_revision = leaf.revision_identity
    for index in range(MAX_COMPOSITION_ITEMS - 1):
        definition_identity = WorkflowTaskDefinitionIdentity(f"deep.{index}")
        instance = WorkflowTaskInstanceDeclaration(
            containing_definition_identity=definition_identity,
            instance_ordinal=0,
            task_definition_revision_identity=child_revision,
            contract_version=_VERSION,
        )
        workflow = WorkflowDefinition(
            definition_identity=definition_identity,
            input_ports=(),
            output_ports=(),
            task_instances=(instance,),
            connections=(),
            input_mappings=(),
            export_mappings=(),
            contract_version=_VERSION,
        )
        chain.append(workflow)
        child_revision = workflow.revision_identity
    ordered = tuple(
        sorted(
            chain,
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=child_revision,
        definitions=ordered,
        contract_version=_VERSION,
    )
    assert len(closure.definitions) == MAX_COMPOSITION_ITEMS
    first_workflow = cast(WorkflowDefinition, chain[1])
    object.__setattr__(
        first_workflow.task_instances[0],
        "task_definition_revision_identity",
        child_revision,
    )
    with pytest.raises(ValueError, match="cycle"):
        WorkflowDefinitionClosure(
            root_definition_revision_identity=child_revision,
            definitions=ordered,
            contract_version=_VERSION,
        )


def test_every_identity_preimage_field_is_hash_significant_and_self_excluded() -> None:
    for vector in _vectors():
        original = cast(dict[str, object], json.loads(vector["preimage"]))
        assert "identity" not in original
        original_digest = hashlib.sha256(vector["preimage"].encode()).hexdigest()
        for field_name, value in original.items():
            mutated = dict(original)
            if type(value) is bool:
                mutated[field_name] = not value
            elif type(value) is int:
                mutated[field_name] = value + 1
            elif type(value) is str:
                mutated[field_name] = value + "x"
            elif type(value) is list:
                mutated[field_name] = [*value, "mutation"]
            else:
                raise AssertionError(f"unsupported fixture field: {field_name}")
            encoded = _mothership_bytes(mutated)
            assert hashlib.sha256(encoded).hexdigest() != original_digest


def test_private_preimage_validation_rejects_malformed_documents() -> None:
    port = next(item for item in _vectors() if item["profile"] == "port_declaration")
    document = cast(dict[str, object], json.loads(port["preimage"]))
    malformed: list[bytes] = [
        (port["preimage"] + "\n").encode(),
        b"\xef\xbb\xbf" + port["preimage"].encode(),
        b"\xff",
        b"{}",
        b'{"role":"first","role":"second"}',
    ]
    unknown = {**document, "identity": "caller-claimed"}
    missing = dict(document)
    del missing["role"]
    boolean_count = {**document, "minimum_count": True}
    float_count = {**document, "minimum_count": 1.0}
    for changed in (unknown, missing, boolean_count, float_count):
        malformed.append(
            json.dumps(changed, separators=(",", ":"), sort_keys=True).encode()
        )
    for payload in malformed:
        with pytest.raises((TypeError, ValueError, json.JSONDecodeError)):
            validate_identity_preimage(payload, profile="port_declaration")
    with pytest.raises(ValueError, match="unsupported"):
        validate_identity_preimage(port["preimage"].encode(), profile="unknown")
    with pytest.raises(ValueError, match="document bound"):
        validate_identity_preimage(
            b"x" * (MAX_DEFINITION_DOCUMENT_BYTES + 1),
            profile="port_declaration",
        )


def test_private_preimage_validation_enforces_depth_and_collection_bounds() -> None:
    nested: object = "leaf"
    for _ in range(17):
        nested = [nested]
    with pytest.raises(ValueError, match="depth"):
        validate_identity_preimage(
            json.dumps({"nested": nested}, separators=(",", ":")).encode(),
            profile="port_declaration",
        )
    route = cast(
        dict[str, object],
        json.loads(
            next(item for item in _vectors() if item["profile"] == "pure_route")[
                "preimage"
            ]
        ),
    )
    route["input_roles"] = [f"r{index}" for index in range(MAX_PORTS_OR_ROLES + 1)]
    with pytest.raises(ValueError, match="exceeds"):
        validate_identity_preimage(
            json.dumps(route, separators=(",", ":"), sort_keys=True).encode(),
            profile="pure_route",
        )
    closure = cast(
        dict[str, object],
        json.loads(
            next(
                item for item in _vectors() if item["profile"] == "definition_closure"
            )["preimage"]
        ),
    )
    prefix = "projectkoios.workflow.task-definition-revision:1:"
    closure["definition_revision_identities"] = [
        prefix + f"{index:064x}" for index in range(MAX_COMPOSITION_ITEMS + 1)
    ]
    with pytest.raises(ValueError, match="exceeds"):
        validate_identity_preimage(
            json.dumps(closure, separators=(",", ":"), sort_keys=True).encode(),
            profile="definition_closure",
        )
    canonical_closure = cast(
        dict[str, object],
        json.loads(
            next(
                item for item in _vectors() if item["profile"] == "definition_closure"
            )["preimage"]
        ),
    )
    revisions = cast(list[str], canonical_closure["definition_revision_identities"])
    canonical_closure["definition_revision_identities"] = list(reversed(revisions))
    with pytest.raises(ValueError, match="ordered"):
        validate_identity_preimage(
            json.dumps(
                canonical_closure,
                separators=(",", ":"),
                sort_keys=True,
            ).encode(),
            profile="definition_closure",
        )
    instance = cast(
        dict[str, object],
        json.loads(
            next(item for item in _vectors() if item["profile"] == "task_instance")[
                "preimage"
            ]
        ),
    )
    instance["instance_ordinal"] = True
    with pytest.raises(TypeError):
        validate_identity_preimage(
            json.dumps(instance, separators=(",", ":"), sort_keys=True).encode(),
            profile="task_instance",
        )


def test_new_module_imports_stay_inside_standard_library_and_sdk_boundary() -> None:
    package_root = (
        Path(__file__).parents[1] / "src" / "python" / "projectkoios" / "workflow_sdk"
    )
    module_names = {
        "_candidate_no_pickle",
        "_task_contract_serialization",
        "_task_contract_validation",
        "_task_definition_serialization",
        "_task_definition_validation",
        "_validation",
        "definitions",
        "identities",
        "payloads",
        "source",
    }
    checked = (
        "_candidate_no_pickle.py",
        "_task_definition_serialization.py",
        "_task_definition_validation.py",
        "definitions.py",
        "identities.py",
        "source.py",
    )
    for relative in checked:
        tree = ast.parse((package_root / relative).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.partition(".")[0] in sys.stdlib_module_names
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    assert node.level == 1
                    assert node.module in module_names
                elif node.module is not None:
                    assert node.module.partition(".")[
                        0
                    ] in sys.stdlib_module_names or node.module.startswith(
                        "projectkoios.serialization."
                    )
