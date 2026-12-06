from __future__ import annotations

import ast
import importlib.util
import inspect
import json
import pickle
import sys
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, fields, replace
from pathlib import Path
from typing import cast

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.compilation import (
    _task_workflow_plan_serialization as plan_serialization,
)
from projectkoios.workflow.compilation import (
    task_workflow_bindings as binding_records,
)
from projectkoios.workflow.compilation import (
    task_workflow_plan as plan_records,
)
from projectkoios.workflow.compilation.task_workflow_plan import (
    WorkflowCanonicalFlatCpnDefinition,
    WorkflowChildPlanBinding,
    WorkflowCpnExecutionProfile,
    WorkflowExecutionPlan,
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow_sdk._candidate_no_pickle import CandidateNoPickle
from projectkoios.workflow_sdk.identities import (
    WorkflowCompilerIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
)

_HELPER_NAME = "_task_workflow_slice3_compiler_tests"
_HELPER_SPEC = importlib.util.spec_from_file_location(
    _HELPER_NAME,
    Path(__file__).with_name("test__WorkflowTaskCompiler.py"),
)
assert _HELPER_SPEC is not None and _HELPER_SPEC.loader is not None
_HELPER = importlib.util.module_from_spec(_HELPER_SPEC)
sys.modules[_HELPER_NAME] = _HELPER
_HELPER_SPEC.loader.exec_module(_HELPER)
_compile = _HELPER._compile
_fixture = _HELPER._fixture

_FIXTURE = (
    Path(__file__).parent / "fixtures" / "task_workflow_slice_3_vectors.json"
)
_TYPED_JSON_SERIALIZER = TypedJsonMappingSerializer()


def _mothership_bytes(value: dict[str, object]) -> bytes:
    return _TYPED_JSON_SERIALIZER.serialize(
        cast(Mapping[str, SerializableValue], value)
    )


def test_identity_vector_fixes_compiler_profile_cpn_and_plan_hashes() -> None:
    expected = json.loads(_FIXTURE.read_text())
    fixture = _fixture()
    closure = _compile(fixture)
    plan = closure.plans[0]
    assert expected == {
        "canonical_cpn_sha256": plan.canonical_cpn_definition.sha256,
        "compiler_descriptor_identity": fixture.compiler.identity.value,
        "cpn_execution_profile_identity": fixture.profile.identity.value,
        "execution_plan_closure_identity": closure.identity.value,
        "execution_plan_identity": plan.identity.value,
    }


def test_plan_and_binding_candidates_reject_pickle() -> None:
    candidate_types = {
        value
        for module in (plan_records, binding_records)
        for value in vars(module).values()
        if inspect.isclass(value)
        and value.__module__ == module.__name__
        and not value.__name__.startswith("_")
    }
    assert candidate_types
    assert all(
        issubclass(value, CandidateNoPickle) for value in candidate_types
    )

    plan = _compile(_fixture()).plans[0]
    with pytest.raises(
        TypeError, match="does not support pickle.*canonical JSON"
    ):
        pickle.dumps(plan)


def test_derived_identity_fields_are_not_caller_inputs() -> None:
    records = tuple(
        value
        for module in (plan_records, binding_records)
        for value in vars(module).values()
        if (
            inspect.isclass(value)
            and value.__module__ == module.__name__
            and "identity" in getattr(value, "__dataclass_fields__", {})
        )
    )
    assert len(records) == 15
    for record in records:
        assert "identity" not in inspect.signature(record).parameters


def test_records_are_frozen_slotted_and_exact_tuples_are_required() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    assert not hasattr(plan, "__dict__")
    with pytest.raises(FrozenInstanceError):
        plan.contract_version = "changed"  # type: ignore[misc]
    kwargs = {
        field.name: getattr(fixture.profile, field.name)
        for field in fields(fixture.profile)
        if field.init
    }
    kwargs["semantic_version"] = 1
    with pytest.raises(TypeError):
        WorkflowCpnExecutionProfile(**kwargs)


def test_nominal_identities_reject_machine_paths_and_substitution() -> None:
    with pytest.raises(ValueError, match="machine path"):
        WorkflowCompilerIdentity("/tmp/model-output.py")
    with pytest.raises(TypeError):
        WorkflowExecutionPlanIdentity(  # type: ignore[arg-type]
            WorkflowCpnProfileComponentIdentity("not-a-string")
        )


def test_compiler_preimage_is_closed_and_canonical() -> None:
    fixture = _fixture()
    payload = plan_serialization.compiler_descriptor_identity_bytes(
        compiler_identity=fixture.compiler.compiler_identity.value,
        compiler_version=fixture.compiler.compiler_version,
        compiler_distribution_sha256=fixture.compiler.compiler_distribution_sha256,
        contract_version=fixture.compiler.contract_version,
    )
    assert (
        plan_serialization.validate_identity_preimage(
            payload,
            expected_keys=(
                "compiler_distribution_sha256",
                "compiler_identity",
                "compiler_version",
                "contract_version",
            ),
        )
        == payload
    )
    extra = cast(dict[str, object], json.loads(payload))
    extra["callable"] = "evil"
    with pytest.raises(ValueError, match="exact profile"):
        plan_serialization.validate_identity_preimage(
            _mothership_bytes(extra),
            expected_keys=(
                "compiler_distribution_sha256",
                "compiler_identity",
                "compiler_version",
                "contract_version",
            ),
        )


def test_identity_preimage_rejects_wrong_types_and_noncanonical_bytes() -> None:
    fixture = _fixture()
    valid = plan_serialization.compiler_descriptor_identity_bytes(
        compiler_identity=fixture.compiler.compiler_identity.value,
        compiler_version=fixture.compiler.compiler_version,
        compiler_distribution_sha256=fixture.compiler.compiler_distribution_sha256,
        contract_version=fixture.compiler.contract_version,
    )
    expected_keys = (
        "compiler_distribution_sha256",
        "compiler_identity",
        "compiler_version",
        "contract_version",
    )
    wrong_type = json.loads(valid)
    wrong_type["compiler_version"] = ["1.0.0"]
    with pytest.raises(TypeError):
        plan_serialization.validate_identity_preimage(
            json.dumps(
                wrong_type, separators=(",", ":"), sort_keys=True
            ).encode(),
            expected_keys=expected_keys,
        )
    noncanonical = json.dumps(
        json.loads(valid), separators=(", ", ": "), sort_keys=True
    ).encode()
    with pytest.raises(ValueError, match="not canonical"):
        plan_serialization.validate_identity_preimage(
            noncanonical, expected_keys=expected_keys
        )


def test_plan_reconstruction_rejects_swapped_instance_transitions() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    first, second = plan.task_implementation_bindings
    substituted = (
        replace(first, cpn_transition_identity=second.cpn_transition_identity),
        replace(second, cpn_transition_identity=first.cpn_transition_identity),
    )
    with pytest.raises(ValueError, match="transition differs"):
        replace(
            plan,
            task_implementation_bindings=tuple(
                sorted(
                    substituted,
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            definition_closure=fixture.closure,
        )


def test_plan_reconstruction_revalidates_pure_descriptor_contract() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    binding = plan.task_implementation_bindings[0]
    wrong_input = replace(
        binding.firer_descriptor.input_contracts[0], role="WRONG"
    )
    wrong_descriptor = replace(
        binding.firer_descriptor, input_contracts=(wrong_input,)
    )
    wrong_manifest = replace(
        binding.integration_manifest,
        firer_descriptors=(wrong_descriptor,),
    )
    wrong_binding = replace(
        binding,
        firer_descriptor=wrong_descriptor,
        integration_manifest=wrong_manifest,
    )
    bindings = tuple(
        sorted(
            (
                wrong_binding,
                *(
                    item
                    for item in plan.task_implementation_bindings
                    if item != binding
                ),
            ),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="input role order"):
        replace(
            plan,
            task_implementation_bindings=bindings,
            definition_closure=fixture.closure,
        )


def test_plan_reconstruction_rejects_duplicate_semantic_owners() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    original = plan.task_implementation_bindings[0]
    descriptor = replace(
        original.firer_descriptor,
        identity=_HELPER.WorkflowFirerIdentity("duplicate-compatible"),
        implementation_identity=_HELPER.WorkflowFirerImplementationIdentity(
            "duplicate-compatible.impl"
        ),
    )
    manifest = replace(
        original.integration_manifest,
        firer_descriptors=(descriptor,),
    )
    duplicate = WorkflowTaskImplementationBinding(
        task_instance_identity=original.task_instance_identity,
        task_definition_revision_identity=(
            original.task_definition_revision_identity
        ),
        route_identity=original.route_identity,
        action_contract_identity=original.action_contract_identity,
        cpn_transition_identity=original.cpn_transition_identity,
        firer_descriptor=descriptor,
        integration_manifest=manifest,
        source_mapping_identities=(),
        result_mapping_identities=(),
        contract_version=original.contract_version,
    )
    with pytest.raises(ValueError, match="multiple bindings"):
        replace(
            plan,
            task_implementation_bindings=tuple(
                sorted(
                    (*plan.task_implementation_bindings, duplicate),
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            definition_closure=fixture.closure,
        )


def test_plan_reconstruction_rejects_duplicate_source_origins() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    original = plan.source_mappings[0]
    duplicate = replace(
        original,
        consumer_input_port_identity=fixture.workflow.output_ports[0].identity,
    )
    with pytest.raises(ValueError, match="graph mappings"):
        replace(
            plan,
            source_mappings=tuple(
                sorted(
                    (*plan.source_mappings, duplicate),
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            definition_closure=fixture.closure,
        )


def test_plan_reconstruction_rejects_reordered_cpn_transitions() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    document = json.loads(plan.canonical_cpn_definition.canonical_bytes)
    document["transitions"].reverse()
    canonical_bytes = _mothership_bytes(cast(dict[str, object], document))
    changed = WorkflowCanonicalFlatCpnDefinition(
        workflow_definition_revision_identity=(
            plan.workflow_definition_revision_identity
        ),
        representation_profile_identity=(
            plan.canonical_cpn_definition.representation_profile_identity
        ),
        canonical_bytes=canonical_bytes,
        contract_version=plan.contract_version,
    )
    with pytest.raises(ValueError, match="Task instance order"):
        replace(
            plan,
            canonical_cpn_definition=changed,
            definition_closure=fixture.closure,
        )


def test_identity_preimages_reject_invalid_discriminants_and_arrays() -> None:
    fixture = _fixture()
    plan = _compile(fixture).plans[0]
    transition = plan_serialization.cpn_transition_identity_bytes(
        workflow_definition_revision_identity=(
            plan.workflow_definition_revision_identity.value
        ),
        task_instance_identity=(
            fixture.workflow.task_instances[0].identity.value
        ),
        task_definition_revision_identity=(
            plan.task_implementation_bindings[
                0
            ].task_definition_revision_identity.value
        ),
        route_kind="NOT_A_ROUTE",
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="route_kind"):
        plan_serialization.validate_identity_preimage(
            transition,
            expected_keys=(
                "contract_version",
                "route_kind",
                "task_definition_revision_identity",
                "task_instance_identity",
                "workflow_definition_revision_identity",
            ),
        )
    duplicate = plan_serialization.execution_plan_closure_identity_bytes(
        root_execution_plan_identity=plan.identity.value,
        execution_plan_identities=(plan.identity.value, plan.identity.value),
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="unique"):
        plan_serialization.validate_identity_preimage(
            duplicate,
            expected_keys=(
                "contract_version",
                "execution_plan_identities",
                "root_execution_plan_identity",
            ),
        )
    port_identity = fixture.workflow.input_ports[0].identity.value
    workflow_place = plan_serialization.cpn_place_identity_bytes(
        workflow_definition_revision_identity=(
            fixture.workflow.revision_identity.value
        ),
        place_kind="TASK_INPUT",
        port_declaration_identity=port_identity,
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="Task-instance shape"):
        plan_serialization.validate_identity_preimage(
            workflow_place,
            expected_keys=(
                "contract_version",
                "place_kind",
                "port_declaration_identity",
                "workflow_definition_revision_identity",
            ),
        )
    task_place = plan_serialization.cpn_place_identity_bytes(
        workflow_definition_revision_identity=(
            fixture.workflow.revision_identity.value
        ),
        place_kind="WORKFLOW_INPUT",
        task_instance_identity=(
            fixture.workflow.task_instances[0].identity.value
        ),
        port_declaration_identity=port_identity,
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="Task-instance shape"):
        plan_serialization.validate_identity_preimage(
            task_place,
            expected_keys=(
                "contract_version",
                "place_kind",
                "port_declaration_identity",
                "task_instance_identity",
                "workflow_definition_revision_identity",
            ),
        )
    marking = plan_serialization.initial_marking_contract_identity_bytes(
        workflow_input_port_identities=(port_identity,),
        workflow_input_place_identities=(),
        payload_color_binding_identities=(),
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="equal lengths"):
        plan_serialization.validate_identity_preimage(
            marking,
            expected_keys=(
                "contract_version",
                "payload_color_binding_identities",
                "workflow_input_place_identities",
                "workflow_input_port_identities",
            ),
        )


def test_preimage_resource_and_parser_adversarial_matrix() -> None:
    fixture = _fixture()
    valid = json.loads(
        plan_serialization.compiler_descriptor_identity_bytes(
            compiler_identity=fixture.compiler.compiler_identity.value,
            compiler_version=fixture.compiler.compiler_version,
            compiler_distribution_sha256=(
                fixture.compiler.compiler_distribution_sha256
            ),
            contract_version=fixture.compiler.contract_version,
        )
    )
    compiler_keys = (
        "compiler_distribution_sha256",
        "compiler_identity",
        "compiler_version",
        "contract_version",
    )
    invalid_payloads = []
    missing = dict(valid)
    del missing["compiler_version"]
    invalid_payloads.append(
        json.dumps(missing, separators=(",", ":"), sort_keys=True).encode()
    )
    unknown = dict(valid)
    unknown["callback"] = "evil"
    invalid_payloads.append(
        json.dumps(unknown, separators=(",", ":"), sort_keys=True).encode()
    )
    floating = dict(valid)
    floating["compiler_version"] = 1.5
    invalid_payloads.append(
        json.dumps(floating, separators=(",", ":"), sort_keys=True).encode()
    )
    invalid_payloads.extend(
        (
            b"\xff",
            b"\xef\xbb\xbf" + json.dumps(valid).encode(),
            (
                b'{"compiler_distribution_sha256":"'
                + b"2" * 64
                + b'","compiler_identity":"one",'
                + b'"compiler_identity":"two",'
                + b'"compiler_version":"1.0.0",'
                + b'"contract_version":"0.2.0a1"}'
            ),
        )
    )
    for payload in invalid_payloads:
        with pytest.raises((TypeError, ValueError)):
            plan_serialization.validate_identity_preimage(
                payload, expected_keys=compiler_keys
            )
    nested: object = "leaf"
    for _ in range(18):
        nested = [nested]
    with pytest.raises(ValueError, match="depth"):
        plan_serialization.validate_identity_preimage(
            json.dumps({"nested": nested}, separators=(",", ":")).encode(),
            expected_keys=compiler_keys,
        )
    with pytest.raises(ValueError, match="bound"):
        plan_serialization.validate_identity_preimage(
            b" " * (plan_serialization.MAX_PLAN_DOCUMENT_BYTES + 1),
            expected_keys=compiler_keys,
        )
    plan_identity = _compile(fixture).plans[0].identity.value
    over_count = plan_serialization.execution_plan_closure_identity_bytes(
        root_execution_plan_identity=plan_identity,
        execution_plan_identities=(plan_identity,) * 4097,
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="4096"):
        plan_serialization.validate_identity_preimage(
            over_count,
            expected_keys=(
                "contract_version",
                "execution_plan_identities",
                "root_execution_plan_identity",
            ),
        )
    ordered = (
        "projectkoios.workflow.execution-plan:1:" + "1" * 64,
        "projectkoios.workflow.execution-plan:1:" + "2" * 64,
    )
    reordered = plan_serialization.execution_plan_closure_identity_bytes(
        root_execution_plan_identity=ordered[0],
        execution_plan_identities=tuple(reversed(ordered)),
        contract_version=_HELPER._VERSION,
    )
    with pytest.raises(ValueError, match="ordered"):
        plan_serialization.validate_identity_preimage(
            reordered,
            expected_keys=(
                "contract_version",
                "execution_plan_identities",
                "root_execution_plan_identity",
            ),
        )


def _forged_plan(
    ordinal: int,
    child_ordinal: int | None,
) -> WorkflowExecutionPlan:
    plan = object.__new__(WorkflowExecutionPlan)
    identity = WorkflowExecutionPlanIdentity(
        "projectkoios.workflow.execution-plan:1:" + f"{ordinal:064x}"
    )
    revision = WorkflowTaskDefinitionRevisionIdentity(
        "projectkoios.workflow.task-definition-revision:1:" + f"{ordinal:064x}"
    )
    object.__setattr__(plan, "identity", identity)
    object.__setattr__(plan, "workflow_definition_revision_identity", revision)
    if child_ordinal is None:
        child_bindings = ()
    else:
        binding = object.__new__(WorkflowChildPlanBinding)
        object.__setattr__(
            binding,
            "child_execution_plan_identity",
            WorkflowExecutionPlanIdentity(
                "projectkoios.workflow.execution-plan:1:"
                + f"{child_ordinal:064x}"
            ),
        )
        object.__setattr__(
            binding,
            "child_definition_revision_identity",
            WorkflowTaskDefinitionRevisionIdentity(
                "projectkoios.workflow.task-definition-revision:1:"
                + f"{child_ordinal:064x}"
            ),
        )
        child_bindings = (binding,)
    object.__setattr__(plan, "child_plan_bindings", child_bindings)
    return plan


def _mutated_preimage_value(name: str, value: object) -> object:
    if type(value) is int:
        return value + 1
    if type(value) is tuple:
        assert value
        first, *remaining = value
        if type(first) is tuple:
            component_name, component_identity = first
            return (
                (component_name, component_identity + ".changed"),
                *remaining,
            )
        assert type(first) is str
        return (_mutated_preimage_value(name, first), *remaining)
    assert type(value) is str
    alternatives = {
        "place_kind": "WORKFLOW_OUTPUT",
        "port_kind": "EVIDENCE",
        "route_kind": "WORKFLOW_BACKED",
        "source_kind": "TASK_OUTPUT",
    }
    if name in alternatives:
        return alternatives[name]
    if name in {"compiler_version", "semantic_version"}:
        return value + ".1"
    if name.endswith("sha256") or name == "sha256":
        return ("1" if value[-1] != "1" else "2").join((value[:-1], ""))
    if ":1:" in value and len(value.rsplit(":", 1)[-1]) == 64:
        return value[:-1] + ("1" if value[-1] != "1" else "2")
    return value + ".changed"


def test_every_plan_identity_preimage_field_is_semantic() -> None:
    def content(prefix: str, digit: str) -> str:
        return prefix + digit * 64

    revision = content("projectkoios.workflow.task-definition-revision:1:", "1")
    instance = content("projectkoios.workflow.task-instance:1:", "2")
    port = content("projectkoios.workflow.task-port-declaration:1:", "3")
    place = content(plan_serialization.CPN_PLACE_PREFIX, "4")
    transition = content(plan_serialization.CPN_TRANSITION_PREFIX, "5")
    color = content(plan_serialization.PAYLOAD_COLOR_BINDING_PREFIX, "6")
    source = content(plan_serialization.TASK_SOURCE_MAPPING_PREFIX, "7")
    result = content(plan_serialization.TASK_RESULT_MAPPING_PREFIX, "8")
    implementation = content(
        plan_serialization.TASK_IMPLEMENTATION_BINDING_PREFIX, "9"
    )
    child = content(plan_serialization.CHILD_PLAN_BINDING_PREFIX, "a")
    plan = content(plan_serialization.EXECUTION_PLAN_PREFIX, "b")
    bindings = content(plan_serialization.EXECUTION_BINDINGS_PREFIX, "c")
    contract = _HELPER._VERSION
    cases = (
        (
            plan_serialization.compiler_descriptor_identity_bytes,
            plan_serialization.COMPILER_DESCRIPTOR_PREFIX,
            {
                "compiler_identity": "compiler.one",
                "compiler_version": "1.0.0",
                "compiler_distribution_sha256": "1" * 64,
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.cpn_execution_profile_identity_bytes,
            plan_serialization.CPN_EXECUTION_PROFILE_PREFIX,
            {
                "semantic_version": "1.0.0",
                "component_identities": (("value_model_identity", "cpn.one"),),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.cpn_place_identity_bytes,
            plan_serialization.CPN_PLACE_PREFIX,
            {
                "workflow_definition_revision_identity": revision,
                "place_kind": "WORKFLOW_INPUT",
                "port_declaration_identity": port,
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.cpn_transition_identity_bytes,
            plan_serialization.CPN_TRANSITION_PREFIX,
            {
                "workflow_definition_revision_identity": revision,
                "task_instance_identity": instance,
                "task_definition_revision_identity": revision,
                "route_kind": "PURE_ATOMIC",
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.canonical_cpn_definition_identity_bytes,
            plan_serialization.CANONICAL_CPN_DEFINITION_PREFIX,
            {
                "workflow_definition_revision_identity": revision,
                "representation_profile_identity": "cpn.definition.one",
                "sha256": "2" * 64,
                "byte_size": 10,
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.initial_marking_contract_identity_bytes,
            plan_serialization.INITIAL_MARKING_CONTRACT_PREFIX,
            {
                "workflow_input_port_identities": (port,),
                "workflow_input_place_identities": (place,),
                "payload_color_binding_identities": (color,),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.payload_color_binding_identity_bytes,
            plan_serialization.PAYLOAD_COLOR_BINDING_PREFIX,
            {
                "port_declaration_identity": port,
                "payload_contract_identity": content(
                    "projectkoios.workflow.task-payload-contract:1:", "d"
                ),
                "port_kind": "OWNER_VALUE",
                "payload_reference_representation_identity": "cpn.payload.one",
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.task_source_mapping_identity_bytes,
            plan_serialization.TASK_SOURCE_MAPPING_PREFIX,
            {
                "source_kind": "WORKFLOW_INPUT",
                "source_mapping_identity": content(
                    "projectkoios.workflow.input-mapping:1:", "e"
                ),
                "consumer_task_instance_identity": instance,
                "consumer_input_port_identity": port,
                "consumer_input_ordinal": 0,
                "source_place_identity": place,
                "target_place_identity": place,
                "payload_color_binding_identity": color,
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.task_result_mapping_identity_bytes,
            plan_serialization.TASK_RESULT_MAPPING_PREFIX,
            {
                "task_instance_identity": instance,
                "output_port_identity": port,
                "output_ordinal": 0,
                "source_place_identity": place,
                "consumer_connection_identities": (
                    content("projectkoios.workflow.task-connection:1:", "1"),
                ),
                "export_mapping_identities": (
                    content("projectkoios.workflow.export-mapping:1:", "2"),
                ),
                "payload_color_binding_identity": color,
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.task_implementation_binding_identity_bytes,
            plan_serialization.TASK_IMPLEMENTATION_BINDING_PREFIX,
            {
                "task_instance_identity": instance,
                "task_definition_revision_identity": revision,
                "route_identity": content(
                    "projectkoios.workflow.task-route:1:", "3"
                ),
                "action_contract_identity": "action.one",
                "cpn_transition_identity": transition,
                "firer_identity": "firer.one",
                "firer_implementation_identity": "firer.impl.one",
                "integration_manifest_identity": "4" * 64,
                "source_mapping_identities": (source,),
                "result_mapping_identities": (result,),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.child_plan_binding_identity_bytes,
            plan_serialization.CHILD_PLAN_BINDING_PREFIX,
            {
                "task_instance_identity": instance,
                "child_definition_revision_identity": revision,
                "child_execution_plan_identity": plan,
                "cpn_transition_identity": transition,
                "source_mapping_identities": (source,),
                "result_mapping_identities": (result,),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.execution_plan_identity_bytes,
            plan_serialization.EXECUTION_PLAN_PREFIX,
            {
                "workflow_definition_revision_identity": revision,
                "definition_closure_identity": content(
                    "projectkoios.workflow.definition-closure:1:", "5"
                ),
                "canonical_cpn_definition_identity": content(
                    plan_serialization.CANONICAL_CPN_DEFINITION_PREFIX, "6"
                ),
                "cpn_execution_profile_identity": content(
                    plan_serialization.CPN_EXECUTION_PROFILE_PREFIX, "7"
                ),
                "initial_marking_contract_identity": content(
                    plan_serialization.INITIAL_MARKING_CONTRACT_PREFIX, "8"
                ),
                "payload_color_binding_identities": (color,),
                "source_mapping_identities": (source,),
                "result_mapping_identities": (result,),
                "task_implementation_binding_identities": (implementation,),
                "child_plan_binding_identities": (child,),
                "compiler_descriptor_identity": content(
                    plan_serialization.COMPILER_DESCRIPTOR_PREFIX, "9"
                ),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.execution_plan_closure_identity_bytes,
            plan_serialization.EXECUTION_PLAN_CLOSURE_PREFIX,
            {
                "root_execution_plan_identity": plan,
                "execution_plan_identities": (plan,),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.pure_task_deployment_binding_identity_bytes,
            plan_serialization.PURE_TASK_DEPLOYMENT_BINDING_PREFIX,
            {
                "task_implementation_binding_identity": implementation,
                "integration_manifest_identity": "a" * 64,
                "firer_identity": "firer.one",
                "firer_implementation_identity": "firer.impl.one",
                "deployment_identity": "deployment.one",
                "worker_environment_identity": "worker.one",
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.child_plan_deployment_binding_identity_bytes,
            plan_serialization.CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX,
            {
                "child_plan_binding_identity": child,
                "child_execution_plan_identity": plan,
                "child_execution_bindings_identity": bindings,
                "deployment_identity": "deployment.one",
                "worker_environment_identity": "worker.one",
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.execution_bindings_identity_bytes,
            plan_serialization.EXECUTION_BINDINGS_PREFIX,
            {
                "execution_plan_identity": plan,
                "pure_task_deployment_identities": (
                    content(
                        plan_serialization.PURE_TASK_DEPLOYMENT_BINDING_PREFIX,
                        "1",
                    ),
                ),
                "child_plan_deployment_identities": (
                    content(
                        plan_serialization.CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX,
                        "2",
                    ),
                ),
                "contract_version": contract,
            },
        ),
        (
            plan_serialization.execution_bindings_closure_identity_bytes,
            plan_serialization.EXECUTION_BINDINGS_CLOSURE_PREFIX,
            {
                "plan_closure_identity": content(
                    plan_serialization.EXECUTION_PLAN_CLOSURE_PREFIX, "3"
                ),
                "root_execution_bindings_identity": bindings,
                "execution_bindings_identities": (bindings,),
                "contract_version": contract,
            },
        ),
    )
    for builder, prefix, arguments in cases:
        original = builder(**arguments)
        original_identity = plan_serialization.content_identity_value(
            prefix, original
        )
        for name, value in arguments.items():
            if name == "contract_version":
                continue
            mutated = dict(arguments)
            mutated[name] = _mutated_preimage_value(name, value)
            changed = builder(**mutated)
            assert changed != original, (builder.__name__, name)
            assert (
                plan_serialization.content_identity_value(prefix, changed)
                != original_identity
            ), (builder.__name__, name)


def test_plan_closure_cycle_and_full_depth_iterative_matrix() -> None:
    direct = _forged_plan(1, 1)
    with pytest.raises(ValueError, match="cycle"):
        _HELPER.WorkflowExecutionPlanClosure(
            root_execution_plan_identity=direct.identity,
            plans=(direct,),
            contract_version=_HELPER._VERSION,
        )
    first = _forged_plan(1, 2)
    second = _forged_plan(2, 1)
    with pytest.raises(ValueError, match="cycle"):
        _HELPER.WorkflowExecutionPlanClosure(
            root_execution_plan_identity=first.identity,
            plans=(first, second),
            contract_version=_HELPER._VERSION,
        )
    plans = tuple(
        _forged_plan(
            ordinal,
            ordinal + 1 if ordinal < 4095 else None,
        )
        for ordinal in range(4096)
    )
    closure = _HELPER.WorkflowExecutionPlanClosure(
        root_execution_plan_identity=plans[0].identity,
        plans=plans,
        contract_version=_HELPER._VERSION,
    )
    assert len(closure.plans) == 4096
    with pytest.raises(ValueError, match="4096"):
        _HELPER.WorkflowExecutionPlanClosure(
            root_execution_plan_identity=plans[0].identity,
            plans=(*plans, _forged_plan(4096, None)),
            contract_version=_HELPER._VERSION,
        )


def test_new_source_has_closed_imports_and_no_dynamic_execution_calls() -> None:
    root = Path(__file__).parents[4]
    paths = tuple(
        root / "src/python/projectkoios/workflow/compilation" / name
        for name in (
            "_task_workflow_plan_serialization.py",
            "_task_workflow_plan_validation.py",
            "task_workflow_plan.py",
            "task_workflow_compiler.py",
            "task_workflow_bindings.py",
        )
    )
    forbidden_calls = {
        "eval",
        "exec",
        "compile",
        "__import__",
        "open",
    }
    forbidden_imports = {
        "importlib",
        "pickle",
        "subprocess",
        "socket",
        "requests",
        "pathlib",
        "os",
        "random",
        "time",
    }
    for path in paths:
        source = path.read_text()
        tree = ast.parse(source)
        assert "__all__: tuple[str, ...] = ()" in source
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in forbidden_calls
            if isinstance(node, ast.Import):
                assert (
                    not {alias.name.split(".", 1)[0] for alias in node.names}
                    & forbidden_imports
                )
            if isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".", 1)[0] not in forbidden_imports


def test_canonical_cpn_validator_rejects_noncanonical_or_open_documents() -> (
    None
):
    payload = (
        _compile(_fixture()).plans[0].canonical_cpn_definition.canonical_bytes
    )
    with pytest.raises(ValueError, match="UTF-8 BOM"):
        plan_serialization.validate_canonical_flat_cpn_bytes(
            b"\xef\xbb\xbf" + payload
        )
    document = json.loads(payload)
    document["model_code"] = "__import__('os').system('false')"
    opened = json.dumps(
        document,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    with pytest.raises(ValueError, match="exact profile"):
        plan_serialization.validate_canonical_flat_cpn_bytes(opened)
    reordered = (
        b'{"workflow_definition_revision_identity":'
        + payload.split(b'"workflow_definition_revision_identity":', 1)[1]
    )
    with pytest.raises((ValueError, KeyError, json.JSONDecodeError)):
        plan_serialization.validate_canonical_flat_cpn_bytes(reordered)
