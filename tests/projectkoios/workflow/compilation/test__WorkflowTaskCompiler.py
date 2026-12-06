from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, fields, replace
from pathlib import Path

import pytest
from projectkoios.workflow.compilation import (
    _task_workflow_plan_serialization as plan_serialization,
)
from projectkoios.workflow.compilation import (
    _task_workflow_plan_validation as plan_validation,
)
from projectkoios.workflow.compilation import (
    task_workflow_compiler as compiler_module,
)
from projectkoios.workflow.compilation.task_workflow_compiler import (
    WorkflowTaskPlanCompiler,
    _validate_pure_compatibility,
)
from projectkoios.workflow.compilation.task_workflow_plan import (
    WorkflowCompilerDescriptor,
    WorkflowCpnExecutionProfile,
    WorkflowExecutionPlanClosure,
    WorkflowPureTaskImplementationSelection,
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
)
from projectkoios.workflow_sdk.firing import (
    WorkflowFirerDescriptor,
    WorkflowFiringBounds,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowCompilerIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowEffectLifecycleContractIdentity,
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowIntegrationIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTaskActionContractIdentity,
    WorkflowTaskDefinitionIdentity,
)
from projectkoios.workflow_sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow_sdk.payloads import (
    WorkflowPayloadContract,
    WorkflowTaskPayloadContract,
)

_VERSION = "0.2.0a1"
_ALPHA = "0.1.0a1"


@dataclass(frozen=True)
class _Fixture:
    closure: WorkflowDefinitionClosure
    selections: tuple[WorkflowPureTaskImplementationSelection, ...]
    profile: WorkflowCpnExecutionProfile
    compiler: WorkflowCompilerDescriptor
    workflow: WorkflowDefinition


def _task_payload() -> WorkflowTaskPayloadContract:
    return WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity("simulation"),
        payload_type_identity=WorkflowPayloadTypeIdentity("simulation-result"),
        schema_identity=WorkflowPayloadSchemaIdentity("simulation-result-v1"),
        codec_identity=WorkflowPayloadCodecIdentity("canonical-json"),
        representation_identity=WorkflowPayloadRepresentationIdentity("inline"),
        media_type="application/json",
        maximum_owner_byte_length=1024,
        contract_version=_VERSION,
    )


def _port(
    role: str,
    kind: WorkflowTaskPortKind = WorkflowTaskPortKind.OWNER_VALUE,
    *,
    minimum_count: int = 1,
) -> WorkflowTaskPortDeclaration:
    return WorkflowTaskPortDeclaration(
        role=role,
        kind=kind,
        payload_contract=_task_payload(),
        minimum_count=minimum_count,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )


def _alpha_contract(role: str) -> WorkflowPayloadContract:
    task = _task_payload()
    return WorkflowPayloadContract(
        role=role,
        owner_identity=task.owner_identity,
        payload_type_identity=task.payload_type_identity,
        schema_identity=task.schema_identity,
        codec_identity=task.codec_identity,
        representation_identity=task.representation_identity,
        media_type=task.media_type,
        maximum_byte_length=2048,
    )


def _profile() -> WorkflowCpnExecutionProfile:
    values = {
        name: WorkflowCpnProfileComponentIdentity(f"cpn.{name}")
        for name in (
            "value_model_identity",
            "control_record_representation_identity",
            "expression_grammar_identity",
            "payload_reference_representation_identity",
            "definition_representation_identity",
            "definition_decoder_identity",
            "marking_representation_identity",
            "transition_binding_representation_identity",
            "directive_representation_identity",
            "result_representation_identity",
            "definition_validator_identity",
            "marking_validator_identity",
            "control_record_schema_validator_identity",
            "expression_evaluator_identity",
            "constructor_evaluator_identity",
            "enabled_binding_enumerator_identity",
            "enabled_binding_ordering_identity",
            "binding_selector_identity",
            "external_output_validator_identity",
            "transition_firer_identity",
        )
    }
    return WorkflowCpnExecutionProfile(
        semantic_version="1.0.0",
        contract_version=_VERSION,
        **values,
    )


def _fixture(
    *,
    workflow_input_kind: WorkflowTaskPortKind = (
        WorkflowTaskPortKind.OWNER_VALUE
    ),
    atomic_input_kind: WorkflowTaskPortKind = WorkflowTaskPortKind.OWNER_VALUE,
    atomic_output_kind: WorkflowTaskPortKind = WorkflowTaskPortKind.OWNER_VALUE,
    workflow_output_kind: WorkflowTaskPortKind = (
        WorkflowTaskPortKind.OWNER_VALUE
    ),
) -> _Fixture:
    input_port = _port("parameters", atomic_input_kind)
    output_minimum = (
        0 if atomic_output_kind is WorkflowTaskPortKind.EVIDENCE else 1
    )
    output_port = _port(
        "result", atomic_output_kind, minimum_count=output_minimum
    )
    workflow_input_port = _port("parameters", workflow_input_kind)
    workflow_output_port = _port(
        "result",
        workflow_output_kind,
        minimum_count=(
            0 if workflow_output_kind is WorkflowTaskPortKind.EVIDENCE else 1
        ),
    )
    route = WorkflowPureTaskRoute(
        action_contract_identity=WorkflowTaskActionContractIdentity(
            "simulate.v1"
        ),
        input_roles=("parameters",),
        output_roles=(
            ("result",)
            if atomic_output_kind is WorkflowTaskPortKind.OWNER_VALUE
            else ()
        ),
        evidence_roles=(
            ("result",)
            if atomic_output_kind is WorkflowTaskPortKind.EVIDENCE
            else ()
        ),
        contract_version=_VERSION,
    )
    atomic = WorkflowAtomicTaskDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("simulate"),
        input_ports=(input_port,),
        output_ports=(output_port,),
        route=route,
        contract_version=_VERSION,
    )
    workflow_identity = WorkflowTaskDefinitionIdentity("two-stage")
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
        input_ports=(workflow_input_port,),
        output_ports=(workflow_output_port,),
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
    descriptor = WorkflowFirerDescriptor(
        identity=WorkflowFirerIdentity("simulate"),
        implementation_identity=WorkflowFirerImplementationIdentity(
            "simulate.impl.v1"
        ),
        input_contracts=(_alpha_contract("parameters"),),
        output_contracts=(
            (_alpha_contract("result"),)
            if atomic_output_kind is WorkflowTaskPortKind.OWNER_VALUE
            else ()
        ),
        evidence_contracts=(
            (_alpha_contract("result"),)
            if atomic_output_kind is WorkflowTaskPortKind.EVIDENCE
            else ()
        ),
        bounds=WorkflowFiringBounds(
            maximum_input_count=1,
            maximum_output_count=(
                1
                if atomic_output_kind is WorkflowTaskPortKind.OWNER_VALUE
                else 0
            ),
            maximum_evidence_count=(
                1 if atomic_output_kind is WorkflowTaskPortKind.EVIDENCE else 0
            ),
            maximum_input_bytes=2048,
            maximum_output_bytes=2048,
            maximum_total_bytes=2048,
            maximum_reason_count=0,
        ),
        sdk_contract_version=_ALPHA,
    )
    manifest = WorkflowIntegrationManifest(
        integration_identity=WorkflowIntegrationIdentity("simulation"),
        package_name="simulation-owner",
        package_version="1.0.0",
        distribution_sha256="1" * 64,
        sdk_contract_version=_ALPHA,
        firer_descriptors=(descriptor,),
    )
    selections = tuple(
        sorted(
            (
                WorkflowPureTaskImplementationSelection(
                    task_instance_identity=instance.identity,
                    firer_descriptor=descriptor,
                    integration_manifest=manifest,
                )
                for instance in workflow.task_instances
            ),
            key=lambda item: item.task_instance_identity.value.encode("ascii"),
        )
    )
    return _Fixture(
        closure=closure,
        selections=selections,
        profile=_profile(),
        compiler=WorkflowCompilerDescriptor(
            compiler_identity=WorkflowCompilerIdentity("workflow.compiler"),
            compiler_version="1.0.0",
            compiler_distribution_sha256="2" * 64,
            contract_version=_VERSION,
        ),
        workflow=workflow,
    )


def _compile(fixture: _Fixture):
    return WorkflowTaskPlanCompiler.compile(
        definition_closure=fixture.closure,
        implementation_selections=fixture.selections,
        cpn_execution_profile=fixture.profile,
        compiler_descriptor=fixture.compiler,
    )


def test_pure_composite_compilation_is_deterministic_and_closed() -> None:
    fixture = _fixture()
    first = _compile(fixture)
    second = _compile(_fixture())
    assert first == second
    assert first.identity == second.identity
    assert len(first.plans) == 1
    plan = first.plans[0]
    assert (
        plan.workflow_definition_revision_identity
        == fixture.workflow.revision_identity
    )
    assert len(plan.task_implementation_bindings) == 2
    assert not plan.child_plan_bindings
    assert len(plan.source_mappings) == 2
    assert len(plan.result_mappings) == 2


def test_canonical_cpn_contains_all_five_arc_kinds_in_total_order() -> None:
    plan = _compile(_fixture()).plans[0]
    payload = plan_serialization.validate_canonical_flat_cpn_bytes(
        plan.canonical_cpn_definition.canonical_bytes
    )
    document = json.loads(payload)
    assert [arc["arc_kind"] for arc in document["arcs"]] == [
        "WORKFLOW_INPUT_MAPPING",
        "TASK_ROUTE_INPUT",
        "TASK_ROUTE_INPUT",
        "TASK_ROUTE_OUTPUT",
        "TASK_ROUTE_OUTPUT",
        "TASK_CONNECTION",
        "WORKFLOW_EXPORT_MAPPING",
    ]
    assert len(document["places"]) == 6
    assert len(document["transitions"]) == 2


def test_evidence_input_kind_is_retained_in_payload_colors() -> None:
    fixture = _fixture(
        workflow_input_kind=WorkflowTaskPortKind.EVIDENCE,
        atomic_input_kind=WorkflowTaskPortKind.EVIDENCE,
        atomic_output_kind=WorkflowTaskPortKind.EVIDENCE,
        workflow_output_kind=WorkflowTaskPortKind.EVIDENCE,
    )
    plan = _compile(fixture).plans[0]
    input_port_ids = {
        fixture.workflow.input_ports[0].identity,
        next(
            definition
            for definition in fixture.closure.definitions
            if type(definition) is WorkflowAtomicTaskDefinition
        )
        .input_ports[0]
        .identity,
    }
    assert {
        binding.port_kind
        for binding in plan.payload_color_bindings
        if binding.port_declaration_identity in input_port_ids
    } == {WorkflowTaskPortKind.EVIDENCE}


@pytest.mark.parametrize(
    "fixture",
    (
        _fixture(
            workflow_input_kind=WorkflowTaskPortKind.OWNER_VALUE,
            atomic_input_kind=WorkflowTaskPortKind.EVIDENCE,
        ),
        _fixture(
            workflow_input_kind=WorkflowTaskPortKind.EVIDENCE,
            atomic_input_kind=WorkflowTaskPortKind.EVIDENCE,
        ),
        _fixture(
            workflow_input_kind=WorkflowTaskPortKind.EVIDENCE,
            atomic_input_kind=WorkflowTaskPortKind.EVIDENCE,
            atomic_output_kind=WorkflowTaskPortKind.EVIDENCE,
            workflow_output_kind=WorkflowTaskPortKind.OWNER_VALUE,
        ),
    ),
    ids=("input-mapping", "connection", "export-mapping"),
)
def test_mapping_families_reject_port_kind_substitution(
    fixture: _Fixture,
) -> None:
    with pytest.raises(ValueError, match="port kinds differ"):
        _compile(fixture)


@pytest.mark.parametrize(
    "kind",
    (WorkflowTaskPortKind.OWNER_VALUE, WorkflowTaskPortKind.EVIDENCE),
)
def test_same_port_declaration_can_be_both_workflow_boundaries(
    kind: WorkflowTaskPortKind,
) -> None:
    base = _fixture(
        workflow_input_kind=kind,
        atomic_input_kind=kind,
        atomic_output_kind=kind,
        workflow_output_kind=kind,
    )
    shared_port = base.workflow.input_ports[0]
    original_export = base.workflow.export_mappings[0]
    export = WorkflowExportMapping(
        containing_definition_identity=base.workflow.definition_identity,
        producer_task_instance_identity=(
            original_export.producer_task_instance_identity
        ),
        producer_output_role=original_export.producer_output_role,
        producer_output_ordinal=original_export.producer_output_ordinal,
        workflow_output_role=shared_port.role,
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    workflow = WorkflowDefinition(
        definition_identity=base.workflow.definition_identity,
        input_ports=(shared_port,),
        output_ports=(shared_port,),
        task_instances=base.workflow.task_instances,
        connections=base.workflow.connections,
        input_mappings=base.workflow.input_mappings,
        export_mappings=(export,),
        contract_version=_VERSION,
    )
    definitions = tuple(
        sorted(
            (
                *(
                    definition
                    for definition in base.closure.definitions
                    if type(definition) is WorkflowAtomicTaskDefinition
                ),
                workflow,
            ),
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    fixture = replace(
        base,
        workflow=workflow,
        closure=WorkflowDefinitionClosure(
            root_definition_revision_identity=workflow.revision_identity,
            definitions=definitions,
            contract_version=_VERSION,
        ),
    )
    plan = _compile(fixture).plans[0]
    document = json.loads(plan.canonical_cpn_definition.canonical_bytes)
    assert {
        place["place_kind"]
        for place in document["places"]
        if place["port_declaration_identity"] == shared_port.identity.value
    } >= {"WORKFLOW_INPUT", "WORKFLOW_OUTPUT"}


def _repeat_reference_fixture(family: str, *, allow: bool) -> _Fixture:
    base = _fixture()
    child_input = WorkflowTaskPortDeclaration(
        role="input",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_task_payload(),
        minimum_count=2 if family == "input" else 0,
        maximum_count=2,
        allow_repeated_payload_reference=allow,
        contract_version=_VERSION,
    )
    child_output = WorkflowTaskPortDeclaration(
        role="output",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_task_payload(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    child = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity(
            f"repeat.child.{family}.{allow}"
        ),
        input_ports=(child_input,),
        output_ports=(child_output,),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    parent_identity = WorkflowTaskDefinitionIdentity(
        f"repeat.parent.{family}.{allow}"
    )
    first = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=parent_identity,
        instance_ordinal=0,
        task_definition_revision_identity=child.revision_identity,
        contract_version=_VERSION,
    )
    task_instances = (first,)
    parent_inputs: tuple[WorkflowTaskPortDeclaration, ...] = ()
    parent_outputs: tuple[WorkflowTaskPortDeclaration, ...] = ()
    input_mappings: tuple[WorkflowInputMapping, ...] = ()
    connections: tuple[WorkflowTaskConnection, ...] = ()
    exports: tuple[WorkflowExportMapping, ...] = ()
    if family == "input":
        source = _port("source")
        parent_inputs = (source,)
        input_mappings = tuple(
            sorted(
                (
                    WorkflowInputMapping(
                        containing_definition_identity=parent_identity,
                        workflow_input_role=source.role,
                        workflow_input_ordinal=0,
                        consumer_task_instance_identity=first.identity,
                        consumer_input_role=child_input.role,
                        consumer_input_ordinal=ordinal,
                        contract_version=_VERSION,
                    )
                    for ordinal in range(2)
                ),
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
    elif family == "connection":
        second = WorkflowTaskInstanceDeclaration(
            containing_definition_identity=parent_identity,
            instance_ordinal=1,
            task_definition_revision_identity=child.revision_identity,
            contract_version=_VERSION,
        )
        task_instances = (first, second)
        connections = tuple(
            sorted(
                (
                    WorkflowTaskConnection(
                        containing_definition_identity=parent_identity,
                        producer_task_instance_identity=first.identity,
                        producer_output_role=child_output.role,
                        producer_output_ordinal=0,
                        consumer_task_instance_identity=second.identity,
                        consumer_input_role=child_input.role,
                        consumer_input_ordinal=ordinal,
                        contract_version=_VERSION,
                    )
                    for ordinal in range(2)
                ),
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
    else:
        target = WorkflowTaskPortDeclaration(
            role="target",
            kind=WorkflowTaskPortKind.OWNER_VALUE,
            payload_contract=_task_payload(),
            minimum_count=2,
            maximum_count=2,
            allow_repeated_payload_reference=allow,
            contract_version=_VERSION,
        )
        parent_outputs = (target,)
        exports = tuple(
            sorted(
                (
                    WorkflowExportMapping(
                        containing_definition_identity=parent_identity,
                        producer_task_instance_identity=first.identity,
                        producer_output_role=child_output.role,
                        producer_output_ordinal=0,
                        workflow_output_role=target.role,
                        workflow_output_ordinal=ordinal,
                        contract_version=_VERSION,
                    )
                    for ordinal in range(2)
                ),
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
    parent = WorkflowDefinition(
        definition_identity=parent_identity,
        input_ports=parent_inputs,
        output_ports=parent_outputs,
        task_instances=task_instances,
        connections=connections,
        input_mappings=input_mappings,
        export_mappings=exports,
        contract_version=_VERSION,
    )
    return _Fixture(
        closure=WorkflowDefinitionClosure(
            root_definition_revision_identity=parent.revision_identity,
            definitions=tuple(
                sorted(
                    (child, parent),
                    key=lambda item: item.revision_identity.value.encode(
                        "ascii"
                    ),
                )
            ),
            contract_version=_VERSION,
        ),
        selections=(),
        profile=base.profile,
        compiler=base.compiler,
        workflow=parent,
    )


@pytest.mark.parametrize("family", ("input", "connection", "export"))
def test_repeat_policy_is_enforced_per_target_port(family: str) -> None:
    with pytest.raises(ValueError, match="repeated payload"):
        _compile(_repeat_reference_fixture(family, allow=False))
    assert _compile(_repeat_reference_fixture(family, allow=True)).plans


def test_profile_representations_are_exactly_bound() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    assert (
        plan.canonical_cpn_definition.representation_profile_identity
        == fixture.profile.definition_representation_identity
    )
    assert all(
        binding.payload_reference_representation_identity
        == fixture.profile.payload_reference_representation_identity
        for binding in plan.payload_color_bindings
    )
    changed = replace(
        fixture.profile,
        payload_reference_representation_identity=WorkflowCpnProfileComponentIdentity(
            "cpn.payload.changed"
        ),
    )
    changed_closure = WorkflowTaskPlanCompiler.compile(
        definition_closure=fixture.closure,
        implementation_selections=fixture.selections,
        cpn_execution_profile=changed,
        compiler_descriptor=fixture.compiler,
    )
    assert changed_closure.identity != _compile(fixture).identity


def test_missing_extra_duplicate_and_unordered_selections_are_rejected() -> (
    None
):
    fixture = _fixture()
    with pytest.raises(ValueError, match="exactly cover"):
        WorkflowTaskPlanCompiler.compile(
            definition_closure=fixture.closure,
            implementation_selections=fixture.selections[:1],
            cpn_execution_profile=fixture.profile,
            compiler_descriptor=fixture.compiler,
        )
    with pytest.raises(ValueError, match="duplicate"):
        WorkflowTaskPlanCompiler.compile(
            definition_closure=fixture.closure,
            implementation_selections=(fixture.selections[0],) * 2,
            cpn_execution_profile=fixture.profile,
            compiler_descriptor=fixture.compiler,
        )
    with pytest.raises(ValueError, match="identity ordered"):
        WorkflowTaskPlanCompiler.compile(
            definition_closure=fixture.closure,
            implementation_selections=tuple(reversed(fixture.selections)),
            cpn_execution_profile=fixture.profile,
            compiler_descriptor=fixture.compiler,
        )


def test_result_mapping_retains_exact_fanout() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    first_mapping = next(
        mapping
        for mapping in plan.result_mappings
        if mapping.task_instance_identity
        == fixture.workflow.task_instances[0].identity
    )
    assert first_mapping.consumer_connection_identities
    assert not first_mapping.export_mapping_identities


def test_unconsumed_owner_output_has_explicit_empty_fanout_mapping() -> None:
    base = _fixture()
    original_atomic = next(
        definition
        for definition in base.closure.definitions
        if type(definition) is WorkflowAtomicTaskDefinition
    )
    evidence_port = WorkflowTaskPortDeclaration(
        role="trace",
        kind=WorkflowTaskPortKind.EVIDENCE,
        payload_contract=_task_payload(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    route = replace(original_atomic.route, evidence_roles=("trace",))
    atomic = replace(
        original_atomic,
        output_ports=(*original_atomic.output_ports, evidence_port),
        route=route,
    )
    workflow_identity = WorkflowTaskDefinitionIdentity("unconsumed-output")
    instance = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=workflow_identity,
        instance_ordinal=0,
        task_definition_revision_identity=atomic.revision_identity,
        contract_version=_VERSION,
    )
    input_mapping = WorkflowInputMapping(
        containing_definition_identity=workflow_identity,
        workflow_input_role=atomic.input_ports[0].role,
        workflow_input_ordinal=0,
        consumer_task_instance_identity=instance.identity,
        consumer_input_role=atomic.input_ports[0].role,
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    workflow = WorkflowDefinition(
        definition_identity=workflow_identity,
        input_ports=atomic.input_ports,
        output_ports=(),
        task_instances=(instance,),
        connections=(),
        input_mappings=(input_mapping,),
        export_mappings=(),
        contract_version=_VERSION,
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=workflow.revision_identity,
        definitions=tuple(
            sorted(
                (atomic, workflow),
                key=lambda item: item.revision_identity.value.encode("ascii"),
            )
        ),
        contract_version=_VERSION,
    )
    original = base.selections[0]
    descriptor = replace(
        original.firer_descriptor,
        evidence_contracts=(_alpha_contract("trace"),),
        bounds=replace(
            original.firer_descriptor.bounds,
            maximum_evidence_count=1,
            maximum_total_bytes=4096,
        ),
    )
    manifest = replace(
        original.integration_manifest,
        firer_descriptors=(descriptor,),
    )
    selection = WorkflowPureTaskImplementationSelection(
        task_instance_identity=instance.identity,
        firer_descriptor=descriptor,
        integration_manifest=manifest,
    )
    compiled = WorkflowTaskPlanCompiler.compile(
        definition_closure=closure,
        implementation_selections=(selection,),
        cpn_execution_profile=base.profile,
        compiler_descriptor=base.compiler,
    )
    results = compiled.plans[0].result_mappings
    assert len(results) == 2
    assert {mapping.output_port_identity for mapping in results} == {
        port.identity for port in atomic.output_ports
    }
    assert all(
        mapping.consumer_connection_identities == ()
        and mapping.export_mapping_identities == ()
        for mapping in results
    )


def _nested_fixture(parent_name: str) -> _Fixture:
    base = _fixture()
    atomic = next(
        definition
        for definition in base.closure.definitions
        if type(definition) is WorkflowAtomicTaskDefinition
    )
    input_port = atomic.input_ports[0]
    output_port = atomic.output_ports[0]
    child_identity = WorkflowTaskDefinitionIdentity("child")
    atomic_instance = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=child_identity,
        instance_ordinal=0,
        task_definition_revision_identity=atomic.revision_identity,
        contract_version=_VERSION,
    )
    child_input = WorkflowInputMapping(
        containing_definition_identity=child_identity,
        workflow_input_role=input_port.role,
        workflow_input_ordinal=0,
        consumer_task_instance_identity=atomic_instance.identity,
        consumer_input_role=input_port.role,
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    child_export = WorkflowExportMapping(
        containing_definition_identity=child_identity,
        producer_task_instance_identity=atomic_instance.identity,
        producer_output_role=output_port.role,
        producer_output_ordinal=0,
        workflow_output_role=output_port.role,
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    child = WorkflowDefinition(
        definition_identity=child_identity,
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(atomic_instance,),
        connections=(),
        input_mappings=(child_input,),
        export_mappings=(child_export,),
        contract_version=_VERSION,
    )
    parent_identity = WorkflowTaskDefinitionIdentity(parent_name)
    child_instance = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=parent_identity,
        instance_ordinal=0,
        task_definition_revision_identity=child.revision_identity,
        contract_version=_VERSION,
    )
    parent_input = WorkflowInputMapping(
        containing_definition_identity=parent_identity,
        workflow_input_role=input_port.role,
        workflow_input_ordinal=0,
        consumer_task_instance_identity=child_instance.identity,
        consumer_input_role=input_port.role,
        consumer_input_ordinal=0,
        contract_version=_VERSION,
    )
    parent_export = WorkflowExportMapping(
        containing_definition_identity=parent_identity,
        producer_task_instance_identity=child_instance.identity,
        producer_output_role=output_port.role,
        producer_output_ordinal=0,
        workflow_output_role=output_port.role,
        workflow_output_ordinal=0,
        contract_version=_VERSION,
    )
    parent = WorkflowDefinition(
        definition_identity=parent_identity,
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(child_instance,),
        connections=(),
        input_mappings=(parent_input,),
        export_mappings=(parent_export,),
        contract_version=_VERSION,
    )
    definitions: tuple[WorkflowTaskDefinition, ...] = tuple(
        sorted(
            (atomic, child, parent),
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=parent.revision_identity,
        definitions=definitions,
        contract_version=_VERSION,
    )
    original_selection = base.selections[0]
    selection = WorkflowPureTaskImplementationSelection(
        task_instance_identity=atomic_instance.identity,
        firer_descriptor=original_selection.firer_descriptor,
        integration_manifest=original_selection.integration_manifest,
    )
    return _Fixture(
        closure=closure,
        selections=(selection,),
        profile=base.profile,
        compiler=base.compiler,
        workflow=parent,
    )


def _wide_child_fixture(
    *, instance_count: int, maximum_output_count: int
) -> _Fixture:
    base = _fixture()
    output = WorkflowTaskPortDeclaration(
        role="result",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_task_payload(),
        minimum_count=0,
        maximum_count=maximum_output_count,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    child = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("wide.child"),
        input_ports=(),
        output_ports=(output,),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    parent_identity = WorkflowTaskDefinitionIdentity("wide.parent")
    instances = tuple(
        WorkflowTaskInstanceDeclaration(
            containing_definition_identity=parent_identity,
            instance_ordinal=ordinal,
            task_definition_revision_identity=child.revision_identity,
            contract_version=_VERSION,
        )
        for ordinal in range(instance_count)
    )
    parent = WorkflowDefinition(
        definition_identity=parent_identity,
        input_ports=(),
        output_ports=(),
        task_instances=instances,
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=parent.revision_identity,
        definitions=tuple(
            sorted(
                (child, parent),
                key=lambda item: item.revision_identity.value.encode("ascii"),
            )
        ),
        contract_version=_VERSION,
    )
    return _Fixture(
        closure=closure,
        selections=(),
        profile=base.profile,
        compiler=base.compiler,
        workflow=parent,
    )


def _cartesian_child_fixture(
    *,
    instance_count: int,
    port_count: int,
    as_inputs: bool = False,
) -> _Fixture:
    base = _fixture()
    outputs = tuple(
        sorted(
            (
                WorkflowTaskPortDeclaration(
                    role=f"result-{ordinal}",
                    kind=WorkflowTaskPortKind.OWNER_VALUE,
                    payload_contract=_task_payload(),
                    minimum_count=0,
                    maximum_count=1,
                    allow_repeated_payload_reference=False,
                    contract_version=_VERSION,
                )
                for ordinal in range(port_count)
            ),
            key=lambda item: item.role.encode("ascii"),
        )
    )
    child = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("cartesian.child"),
        input_ports=outputs if as_inputs else (),
        output_ports=() if as_inputs else outputs,
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    parent_identity = WorkflowTaskDefinitionIdentity("cartesian.parent")
    parent = WorkflowDefinition(
        definition_identity=parent_identity,
        input_ports=(),
        output_ports=(),
        task_instances=tuple(
            WorkflowTaskInstanceDeclaration(
                containing_definition_identity=parent_identity,
                instance_ordinal=ordinal,
                task_definition_revision_identity=child.revision_identity,
                contract_version=_VERSION,
            )
            for ordinal in range(instance_count)
        ),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    return _Fixture(
        closure=WorkflowDefinitionClosure(
            root_definition_revision_identity=parent.revision_identity,
            definitions=tuple(
                sorted(
                    (child, parent),
                    key=lambda item: item.revision_identity.value.encode(
                        "ascii"
                    ),
                )
            ),
            contract_version=_VERSION,
        ),
        selections=(),
        profile=base.profile,
        compiler=base.compiler,
        workflow=parent,
    )


def test_cpn_cartesian_expansion_is_preflight_bounded() -> None:
    exact = _compile(_cartesian_child_fixture(instance_count=64, port_count=64))
    parent = next(plan for plan in exact.plans if plan.child_plan_bindings)
    document = json.loads(parent.canonical_cpn_definition.canonical_bytes)
    assert len(document["places"]) == 4096
    assert len(parent.result_mappings) == 4096
    with pytest.raises(ValueError, match="CPN places"):
        _compile(_cartesian_child_fixture(instance_count=65, port_count=64))


def test_workflow_backed_output_and_result_mapping_boundaries() -> None:
    accepted = _compile(
        _wide_child_fixture(instance_count=64, maximum_output_count=64)
    )
    parent = next(plan for plan in accepted.plans if plan.child_plan_bindings)
    assert len(parent.result_mappings) == 4096
    with pytest.raises(ValueError, match="maximum-64"):
        _compile(_wide_child_fixture(instance_count=1, maximum_output_count=65))
    with pytest.raises(ValueError, match="4,096"):
        _compile(
            _wide_child_fixture(instance_count=65, maximum_output_count=64)
        )


def test_reconstruction_reproves_expansion_and_child_output_bounds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(plan_validation, "MAX_WORKFLOW_BACKED_OUTPUT_COUNT", 65)
    monkeypatch.setattr(compiler_module, "MAX_WORKFLOW_BACKED_OUTPUT_COUNT", 65)
    wide_fixture = _wide_child_fixture(
        instance_count=1, maximum_output_count=65
    )
    wide_plan = next(
        plan
        for plan in _compile(wide_fixture).plans
        if plan.child_plan_bindings
    )
    monkeypatch.setattr(plan_validation, "MAX_WORKFLOW_BACKED_OUTPUT_COUNT", 64)
    monkeypatch.setattr(compiler_module, "MAX_WORKFLOW_BACKED_OUTPUT_COUNT", 64)
    with pytest.raises(ValueError, match="maximum-64"):
        replace(
            wide_plan,
            definition_closure=wide_fixture.closure,
        )

    monkeypatch.setattr(plan_validation, "MAX_CPN_PLACES", 5000)
    monkeypatch.setattr(plan_validation, "MAX_CPN_ARCS_PER_KIND", 5000)
    monkeypatch.setattr(plan_serialization, "MAX_CPN_PLACES", 5000)
    monkeypatch.setattr(plan_serialization, "MAX_CPN_ARCS_PER_KIND", 5000)
    cartesian_fixture = _cartesian_child_fixture(
        instance_count=65, port_count=64, as_inputs=True
    )
    cartesian_plan = next(
        plan
        for plan in _compile(cartesian_fixture).plans
        if plan.child_plan_bindings
    )
    monkeypatch.setattr(plan_validation, "MAX_CPN_PLACES", 4096)
    monkeypatch.setattr(plan_validation, "MAX_CPN_ARCS_PER_KIND", 4096)
    monkeypatch.setattr(plan_serialization, "MAX_CPN_PLACES", 4096)
    monkeypatch.setattr(plan_serialization, "MAX_CPN_ARCS_PER_KIND", 4096)
    with pytest.raises(ValueError, match="CPN places"):
        replace(
            cartesian_plan,
            definition_closure=cartesian_fixture.closure,
        )


def test_nested_child_plan_is_separate_and_parent_independent() -> None:
    first = _compile(_nested_fixture("parent.one"))
    second = _compile(_nested_fixture("parent.two"))
    assert len(first.plans) == 2
    assert len(second.plans) == 2
    first_child = next(
        plan for plan in first.plans if plan.child_plan_bindings == ()
    )
    second_child = next(
        plan for plan in second.plans if plan.child_plan_bindings == ()
    )
    assert first_child.identity == second_child.identity
    parent = next(plan for plan in first.plans if plan.child_plan_bindings)
    parent_cpn = json.loads(parent.canonical_cpn_definition.canonical_bytes)
    assert len(parent_cpn["transitions"]) == 1
    assert (
        parent.child_plan_bindings[0].child_execution_plan_identity
        == first_child.identity
    )
    with pytest.raises(ValueError, match="incomplete"):
        WorkflowExecutionPlanClosure(
            root_execution_plan_identity=parent.identity,
            plans=(parent,),
            contract_version=_VERSION,
        )
    with pytest.raises(ValueError, match="does not contain its root"):
        WorkflowExecutionPlanClosure(
            root_execution_plan_identity=parent.identity,
            plans=(first_child,),
            contract_version=_VERSION,
        )
    unrelated = _compile(_fixture()).plans[0]
    plans_with_extra = tuple(
        sorted(
            (*first.plans, unrelated),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="extra plan"):
        WorkflowExecutionPlanClosure(
            root_execution_plan_identity=parent.identity,
            plans=plans_with_extra,
            contract_version=_VERSION,
        )
    duplicate_child_binding = replace(
        parent.child_plan_bindings[0],
        source_mapping_identities=(),
        result_mapping_identities=(),
    )
    with pytest.raises(ValueError, match="multiple bindings"):
        replace(
            parent,
            child_plan_bindings=tuple(
                sorted(
                    (
                        *parent.child_plan_bindings,
                        duplicate_child_binding,
                    ),
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            definition_closure=_nested_fixture("parent.one").closure,
        )
    unrelated_child = _compile(_fixture()).plans[0]
    substituted_binding = replace(
        parent.child_plan_bindings[0],
        child_execution_plan_identity=unrelated_child.identity,
    )
    substituted_parent = replace(
        parent,
        child_plan_bindings=(substituted_binding,),
        definition_closure=_nested_fixture("parent.one").closure,
    )
    with pytest.raises(ValueError, match="revision differs"):
        WorkflowExecutionPlanClosure(
            root_execution_plan_identity=substituted_parent.identity,
            plans=tuple(
                sorted(
                    (substituted_parent, unrelated_child),
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            contract_version=_VERSION,
        )


def test_pure_inline_cardinality_and_owner_to_inline_fit_are_closed() -> None:
    fixture = _fixture()
    atomic = next(
        definition
        for definition in fixture.closure.definitions
        if type(definition) is WorkflowAtomicTaskDefinition
    )
    descriptor = fixture.selections[0].firer_descriptor
    optional_input = replace(atomic.input_ports[0], minimum_count=0)
    with pytest.raises(ValueError, match="cardinality one"):
        _validate_pure_compatibility(
            replace(atomic, input_ports=(optional_input,)), descriptor
        )
    repeated_output = replace(atomic.output_ports[0], maximum_count=2)
    with pytest.raises(ValueError, match="cardinality one"):
        _validate_pure_compatibility(
            replace(atomic, output_ports=(repeated_output,)), descriptor
        )
    oversized_payload = replace(
        atomic.input_ports[0].payload_contract,
        maximum_owner_byte_length=4096,
    )
    oversized_input = replace(
        atomic.input_ports[0], payload_contract=oversized_payload
    )
    with pytest.raises(ValueError, match="incompatible"):
        _validate_pure_compatibility(
            replace(atomic, input_ports=(oversized_input,)), descriptor
        )
    wrong_role = replace(
        descriptor,
        input_contracts=(_alpha_contract("wrong-role"),),
    )
    with pytest.raises(ValueError, match="role order"):
        _validate_pure_compatibility(atomic, wrong_role)
    for field_name in (
        "maximum_input_count",
        "maximum_output_count",
        "maximum_input_bytes",
        "maximum_output_bytes",
        "maximum_total_bytes",
    ):
        with pytest.raises(ValueError, match="bounds"):
            bounded = replace(
                descriptor,
                bounds=replace(descriptor.bounds, **{field_name: 0}),
            )
            _validate_pure_compatibility(atomic, bounded)
    evidence_fixture = _fixture(
        workflow_input_kind=WorkflowTaskPortKind.EVIDENCE,
        atomic_input_kind=WorkflowTaskPortKind.EVIDENCE,
        atomic_output_kind=WorkflowTaskPortKind.EVIDENCE,
        workflow_output_kind=WorkflowTaskPortKind.EVIDENCE,
    )
    evidence_atomic = next(
        definition
        for definition in evidence_fixture.closure.definitions
        if type(definition) is WorkflowAtomicTaskDefinition
    )
    evidence_descriptor = evidence_fixture.selections[0].firer_descriptor
    with pytest.raises(ValueError, match="bounds"):
        bounded_evidence = replace(
            evidence_descriptor,
            bounds=replace(
                evidence_descriptor.bounds,
                maximum_evidence_count=0,
            ),
        )
        _validate_pure_compatibility(evidence_atomic, bounded_evidence)


def test_task_instance_graph_cycles_are_rejected() -> None:
    base = _fixture()
    input_port = WorkflowTaskPortDeclaration(
        role="input",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_task_payload(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    output_port = WorkflowTaskPortDeclaration(
        role="output",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_task_payload(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    child = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("cycle.child"),
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    parent_identity = WorkflowTaskDefinitionIdentity("cycle.parent")
    instances = tuple(
        WorkflowTaskInstanceDeclaration(
            containing_definition_identity=parent_identity,
            instance_ordinal=ordinal,
            task_definition_revision_identity=child.revision_identity,
            contract_version=_VERSION,
        )
        for ordinal in range(2)
    )
    connections = tuple(
        WorkflowTaskConnection(
            containing_definition_identity=parent_identity,
            producer_task_instance_identity=instances[ordinal].identity,
            producer_output_role=output_port.role,
            producer_output_ordinal=0,
            consumer_task_instance_identity=instances[1 - ordinal].identity,
            consumer_input_role=input_port.role,
            consumer_input_ordinal=0,
            contract_version=_VERSION,
        )
        for ordinal in range(2)
    )
    parent = WorkflowDefinition(
        definition_identity=parent_identity,
        input_ports=(),
        output_ports=(),
        task_instances=instances,
        connections=connections,
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=parent.revision_identity,
        definitions=tuple(
            sorted(
                (child, parent),
                key=lambda item: item.revision_identity.value.encode("ascii"),
            )
        ),
        contract_version=_VERSION,
    )
    with pytest.raises(ValueError, match="graph contains a cycle"):
        WorkflowTaskPlanCompiler.compile(
            definition_closure=closure,
            implementation_selections=(),
            cpn_execution_profile=base.profile,
            compiler_descriptor=base.compiler,
        )


def test_every_effectful_atomic_instance_is_deterministically_unsupported() -> (
    None
):
    base = _fixture()
    effectful = WorkflowAtomicTaskDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("effectful"),
        input_ports=(),
        output_ports=(),
        route=WorkflowEffectfulTaskRoute(
            lifecycle_contract_identity=WorkflowEffectLifecycleContractIdentity(
                "effect.lifecycle"
            ),
            request_roles=(),
            result_roles=(),
            evidence_roles=(),
            contract_version=_VERSION,
        ),
        contract_version=_VERSION,
    )
    workflow_identity = WorkflowTaskDefinitionIdentity("effectful.parent")
    instance = WorkflowTaskInstanceDeclaration(
        containing_definition_identity=workflow_identity,
        instance_ordinal=0,
        task_definition_revision_identity=effectful.revision_identity,
        contract_version=_VERSION,
    )
    workflow = WorkflowDefinition(
        definition_identity=workflow_identity,
        input_ports=(),
        output_ports=(),
        task_instances=(instance,),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    closure = WorkflowDefinitionClosure(
        root_definition_revision_identity=workflow.revision_identity,
        definitions=tuple(
            sorted(
                (effectful, workflow),
                key=lambda item: item.revision_identity.value.encode("ascii"),
            )
        ),
        contract_version=_VERSION,
    )
    with pytest.raises(NotImplementedError, match="effectful"):
        WorkflowTaskPlanCompiler.compile(
            definition_closure=closure,
            implementation_selections=(),
            cpn_execution_profile=base.profile,
            compiler_descriptor=base.compiler,
        )


def test_manifest_mismatch_and_nonexact_compiler_inputs_are_rejected() -> None:
    fixture = _fixture()
    descriptor = fixture.selections[0].firer_descriptor
    wrong_manifest = replace(
        fixture.selections[0].integration_manifest,
        firer_descriptors=(),
    )
    with pytest.raises(ValueError, match="exact firer descriptor"):
        WorkflowPureTaskImplementationSelection(
            task_instance_identity=fixture.workflow.task_instances[0].identity,
            firer_descriptor=descriptor,
            integration_manifest=wrong_manifest,
        )
    with pytest.raises(TypeError, match="definition_closure"):
        WorkflowTaskPlanCompiler.compile(  # type: ignore[arg-type]
            definition_closure={"model": "untrusted"},
            implementation_selections=fixture.selections,
            cpn_execution_profile=fixture.profile,
            compiler_descriptor=fixture.compiler,
        )


@pytest.mark.parametrize(
    "model_value",
    (
        [],
        {},
        lambda: None,
        WorkflowDefinitionClosure,
        property(lambda _: "forbidden"),
        staticmethod(lambda: "forbidden"),
        sys,
    ),
    ids=(
        "list",
        "mapping",
        "callable",
        "class",
        "property",
        "descriptor",
        "module",
    ),
)
def test_model_originated_executable_shapes_are_rejected_before_access(
    model_value: object,
) -> None:
    fixture = _fixture()
    with pytest.raises(TypeError, match="definition_closure"):
        WorkflowTaskPlanCompiler.compile(  # type: ignore[arg-type]
            definition_closure=model_value,
            implementation_selections=fixture.selections,
            cpn_execution_profile=fixture.profile,
            compiler_descriptor=fixture.compiler,
        )


def test_exact_types_reject_monkeypatched_candidate_subclasses() -> None:
    fixture = _fixture()

    class ClosureSubclass(WorkflowDefinitionClosure):
        pass

    class ProfileSubclass(WorkflowCpnExecutionProfile):
        pass

    class DescriptorSubclass(WorkflowCompilerDescriptor):
        pass

    class ManifestSubclass(WorkflowIntegrationManifest):
        pass

    with pytest.raises(TypeError, match="variants are closed"):

        class DefinitionSubclass(WorkflowDefinition):
            pass

    def subclass_record(record: object, record_type: type[object]) -> object:
        return record_type(
            **{
                field.name: getattr(record, field.name)
                for field in fields(record)
                if field.init
            }
        )

    bad_closure = subclass_record(fixture.closure, ClosureSubclass)
    bad_profile = subclass_record(fixture.profile, ProfileSubclass)
    bad_compiler = subclass_record(fixture.compiler, DescriptorSubclass)
    for name, value in (
        ("definition_closure", bad_closure),
        ("cpn_execution_profile", bad_profile),
        ("compiler_descriptor", bad_compiler),
    ):
        arguments = {
            "definition_closure": fixture.closure,
            "implementation_selections": fixture.selections,
            "cpn_execution_profile": fixture.profile,
            "compiler_descriptor": fixture.compiler,
        }
        arguments[name] = value
        with pytest.raises(TypeError, match=name):
            WorkflowTaskPlanCompiler.compile(**arguments)  # type: ignore[arg-type]

    selection = fixture.selections[0]
    bad_manifest = subclass_record(
        selection.integration_manifest, ManifestSubclass
    )
    with pytest.raises(TypeError, match="integration_manifest"):
        WorkflowPureTaskImplementationSelection(
            task_instance_identity=selection.task_instance_identity,
            firer_descriptor=selection.firer_descriptor,
            integration_manifest=bad_manifest,  # type: ignore[arg-type]
        )


def test_semantic_compiler_and_manifest_mutations_change_plan_identity() -> (
    None
):
    fixture = _fixture()
    baseline = _compile(fixture)
    changed_compiler = replace(
        fixture.compiler,
        compiler_distribution_sha256="3" * 64,
    )
    changed = WorkflowTaskPlanCompiler.compile(
        definition_closure=fixture.closure,
        implementation_selections=fixture.selections,
        cpn_execution_profile=fixture.profile,
        compiler_descriptor=changed_compiler,
    )
    assert changed.identity != baseline.identity
    manifest = fixture.selections[0].integration_manifest
    changed_manifest = replace(manifest, distribution_sha256="4" * 64)
    changed_selections = tuple(
        WorkflowPureTaskImplementationSelection(
            task_instance_identity=selection.task_instance_identity,
            firer_descriptor=selection.firer_descriptor,
            integration_manifest=changed_manifest,
        )
        for selection in fixture.selections
    )
    changed_manifest_plan = WorkflowTaskPlanCompiler.compile(
        definition_closure=fixture.closure,
        implementation_selections=changed_selections,
        cpn_execution_profile=fixture.profile,
        compiler_descriptor=fixture.compiler,
    )
    assert changed_manifest_plan.identity != baseline.identity


def test_hash_seed_does_not_change_canonical_compilation() -> None:
    root = Path(__file__).parents[4]
    helper_path = Path(__file__).resolve()
    command = (
        "import importlib.util as i,sys;"
        f"s=i.spec_from_file_location('slice3_helper',{str(helper_path)!r});"
        "m=i.module_from_spec(s);sys.modules['slice3_helper']=m;"
        "s.loader.exec_module(m);c=m._compile(m._fixture());"
        "print(c.identity.value);"
        "print(c.plans[0].canonical_cpn_definition.sha256)"
    )
    values = []
    for seed in ("1", "90210"):
        environment = os.environ.copy()
        environment["PYTHONHASHSEED"] = seed
        environment["PYTHONPATH"] = ":".join(
            (
                str(root / "sdk/src/python"),
                str(root / "src/python"),
                str(root),
            )
        )
        values.append(
            subprocess.check_output(
                [sys.executable, "-c", command],
                cwd=root,
                env=environment,
                text=True,
            )
        )
    assert values[0] == values[1]
