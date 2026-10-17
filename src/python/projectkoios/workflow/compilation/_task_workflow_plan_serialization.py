"""Private canonical identity-preimage and flat-CPN serialization."""

from __future__ import annotations

import hashlib
import json

from ._task_workflow_plan_validation import (
    MAX_CPN_ARCS_PER_KIND,
    MAX_CPN_PLACES,
    MAX_CPN_TRANSITIONS,
    MAX_PLAN_DOCUMENT_BYTES,
    validate_contract_version,
    validate_document_depth,
    validate_plan_identity,
    validate_plan_ordinal,
    validate_plan_sha256,
    validate_version,
)

COMPILER_DESCRIPTOR_PREFIX = "projectkoios.workflow.compiler-descriptor:1:"
CPN_EXECUTION_PROFILE_PREFIX = "projectkoios.workflow.cpn-execution-profile:1:"
CPN_PLACE_PREFIX = "projectkoios.workflow.cpn-place:1:"
CPN_TRANSITION_PREFIX = "projectkoios.workflow.cpn-transition:1:"
CANONICAL_CPN_DEFINITION_PREFIX = (
    "projectkoios.workflow.canonical-cpn-definition:1:"
)
INITIAL_MARKING_CONTRACT_PREFIX = (
    "projectkoios.workflow.initial-marking-contract:1:"
)
PAYLOAD_COLOR_BINDING_PREFIX = "projectkoios.workflow.payload-color-binding:1:"
TASK_SOURCE_MAPPING_PREFIX = "projectkoios.workflow.task-source-mapping:1:"
TASK_RESULT_MAPPING_PREFIX = "projectkoios.workflow.task-result-mapping:1:"
TASK_DEFINITION_REVISION_PREFIX = (
    "projectkoios.workflow.task-definition-revision:1:"
)
TASK_INSTANCE_PREFIX = "projectkoios.workflow.task-instance:1:"
TASK_PORT_DECLARATION_PREFIX = "projectkoios.workflow.task-port-declaration:1:"
TASK_PAYLOAD_CONTRACT_PREFIX = "projectkoios.workflow.task-payload-contract:1:"
TASK_CONNECTION_PREFIX = "projectkoios.workflow.task-connection:1:"
INPUT_MAPPING_PREFIX = "projectkoios.workflow.input-mapping:1:"
EXPORT_MAPPING_PREFIX = "projectkoios.workflow.export-mapping:1:"
DEFINITION_CLOSURE_PREFIX = "projectkoios.workflow.definition-closure:1:"
TASK_IMPLEMENTATION_BINDING_PREFIX = (
    "projectkoios.workflow.task-implementation-binding:1:"
)
CHILD_PLAN_BINDING_PREFIX = "projectkoios.workflow.child-plan-binding:1:"
EXECUTION_PLAN_PREFIX = "projectkoios.workflow.execution-plan:1:"
EXECUTION_PLAN_CLOSURE_PREFIX = (
    "projectkoios.workflow.execution-plan-closure:1:"
)
PURE_TASK_DEPLOYMENT_BINDING_PREFIX = (
    "projectkoios.workflow.pure-task-deployment-binding:1:"
)
CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX = (
    "projectkoios.workflow.child-plan-deployment-binding:1:"
)
EXECUTION_BINDINGS_PREFIX = "projectkoios.workflow.execution-bindings:1:"
EXECUTION_BINDINGS_CLOSURE_PREFIX = (
    "projectkoios.workflow.execution-bindings-closure:1:"
)

_ARC_RANKS = {
    "WORKFLOW_INPUT_MAPPING": 0,
    "TASK_ROUTE_INPUT": 1,
    "TASK_ROUTE_OUTPUT": 2,
    "TASK_CONNECTION": 3,
    "WORKFLOW_EXPORT_MAPPING": 4,
}

_PROFILE_COMPONENT_FIELDS = {
    "binding_selector_identity",
    "constructor_evaluator_identity",
    "control_record_representation_identity",
    "control_record_schema_validator_identity",
    "definition_decoder_identity",
    "definition_representation_identity",
    "definition_validator_identity",
    "directive_representation_identity",
    "enabled_binding_enumerator_identity",
    "enabled_binding_ordering_identity",
    "expression_evaluator_identity",
    "expression_grammar_identity",
    "external_output_validator_identity",
    "marking_representation_identity",
    "marking_validator_identity",
    "payload_reference_representation_identity",
    "result_representation_identity",
    "transition_binding_representation_identity",
    "transition_firer_identity",
    "value_model_identity",
}

_CONTENT_PREFIX_BY_FIELD = {
    "canonical_cpn_definition_identity": CANONICAL_CPN_DEFINITION_PREFIX,
    "child_execution_bindings_identity": EXECUTION_BINDINGS_PREFIX,
    "child_definition_revision_identity": TASK_DEFINITION_REVISION_PREFIX,
    "child_execution_plan_identity": EXECUTION_PLAN_PREFIX,
    "child_plan_binding_identity": CHILD_PLAN_BINDING_PREFIX,
    "compiler_descriptor_identity": COMPILER_DESCRIPTOR_PREFIX,
    "cpn_execution_profile_identity": CPN_EXECUTION_PROFILE_PREFIX,
    "consumer_input_port_identity": TASK_PORT_DECLARATION_PREFIX,
    "consumer_task_instance_identity": TASK_INSTANCE_PREFIX,
    "cpn_transition_identity": CPN_TRANSITION_PREFIX,
    "definition_closure_identity": DEFINITION_CLOSURE_PREFIX,
    "execution_plan_identity": EXECUTION_PLAN_PREFIX,
    "initial_marking_contract_identity": INITIAL_MARKING_CONTRACT_PREFIX,
    "output_port_identity": TASK_PORT_DECLARATION_PREFIX,
    "payload_color_binding_identity": PAYLOAD_COLOR_BINDING_PREFIX,
    "payload_contract_identity": TASK_PAYLOAD_CONTRACT_PREFIX,
    "plan_closure_identity": EXECUTION_PLAN_CLOSURE_PREFIX,
    "port_declaration_identity": TASK_PORT_DECLARATION_PREFIX,
    "root_execution_bindings_identity": EXECUTION_BINDINGS_PREFIX,
    "root_execution_plan_identity": EXECUTION_PLAN_PREFIX,
    "route_identity": "projectkoios.workflow.task-route:1:",
    "source_place_identity": CPN_PLACE_PREFIX,
    "target_place_identity": CPN_PLACE_PREFIX,
    "task_definition_revision_identity": TASK_DEFINITION_REVISION_PREFIX,
    "task_implementation_binding_identity": TASK_IMPLEMENTATION_BINDING_PREFIX,
    "task_instance_identity": TASK_INSTANCE_PREFIX,
    "workflow_definition_revision_identity": TASK_DEFINITION_REVISION_PREFIX,
}

_ARRAY_PREFIX_BY_FIELD = {
    "child_plan_binding_identities": CHILD_PLAN_BINDING_PREFIX,
    "child_plan_deployment_identities": CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX,
    "consumer_connection_identities": TASK_CONNECTION_PREFIX,
    "execution_bindings_identities": EXECUTION_BINDINGS_PREFIX,
    "execution_plan_identities": EXECUTION_PLAN_PREFIX,
    "export_mapping_identities": EXPORT_MAPPING_PREFIX,
    "payload_color_binding_identities": PAYLOAD_COLOR_BINDING_PREFIX,
    "pure_task_deployment_identities": PURE_TASK_DEPLOYMENT_BINDING_PREFIX,
    "result_mapping_identities": TASK_RESULT_MAPPING_PREFIX,
    "source_mapping_identities": TASK_SOURCE_MAPPING_PREFIX,
    "task_implementation_binding_identities": (
        TASK_IMPLEMENTATION_BINDING_PREFIX
    ),
    "workflow_input_place_identities": CPN_PLACE_PREFIX,
    "workflow_input_port_identities": TASK_PORT_DECLARATION_PREFIX,
}

_PREIMAGE_KEY_PROFILES = {
    frozenset(
        (
            "compiler_distribution_sha256",
            "compiler_identity",
            "compiler_version",
            "contract_version",
        )
    ),
    frozenset(
        (*_PROFILE_COMPONENT_FIELDS, "contract_version", "semantic_version")
    ),
    frozenset(
        (
            "contract_version",
            "place_kind",
            "port_declaration_identity",
            "workflow_definition_revision_identity",
        )
    ),
    frozenset(
        (
            "contract_version",
            "place_kind",
            "port_declaration_identity",
            "task_instance_identity",
            "workflow_definition_revision_identity",
        )
    ),
    frozenset(
        (
            "contract_version",
            "route_kind",
            "task_definition_revision_identity",
            "task_instance_identity",
            "workflow_definition_revision_identity",
        )
    ),
    frozenset(
        (
            "byte_size",
            "contract_version",
            "representation_profile_identity",
            "sha256",
            "workflow_definition_revision_identity",
        )
    ),
    frozenset(
        (
            "contract_version",
            "payload_color_binding_identities",
            "workflow_input_place_identities",
            "workflow_input_port_identities",
        )
    ),
    frozenset(
        (
            "contract_version",
            "payload_contract_identity",
            "payload_reference_representation_identity",
            "port_declaration_identity",
            "port_kind",
        )
    ),
    frozenset(
        (
            "consumer_input_ordinal",
            "consumer_input_port_identity",
            "consumer_task_instance_identity",
            "contract_version",
            "payload_color_binding_identity",
            "source_kind",
            "source_mapping_identity",
            "source_place_identity",
            "target_place_identity",
        )
    ),
    frozenset(
        (
            "consumer_connection_identities",
            "contract_version",
            "export_mapping_identities",
            "output_ordinal",
            "output_port_identity",
            "payload_color_binding_identity",
            "source_place_identity",
            "task_instance_identity",
        )
    ),
    frozenset(
        (
            "action_contract_identity",
            "contract_version",
            "cpn_transition_identity",
            "firer_identity",
            "firer_implementation_identity",
            "integration_manifest_identity",
            "result_mapping_identities",
            "route_identity",
            "source_mapping_identities",
            "task_definition_revision_identity",
            "task_instance_identity",
        )
    ),
    frozenset(
        (
            "child_definition_revision_identity",
            "child_execution_plan_identity",
            "contract_version",
            "cpn_transition_identity",
            "result_mapping_identities",
            "source_mapping_identities",
            "task_instance_identity",
        )
    ),
    frozenset(
        (
            "canonical_cpn_definition_identity",
            "child_plan_binding_identities",
            "compiler_descriptor_identity",
            "contract_version",
            "cpn_execution_profile_identity",
            "definition_closure_identity",
            "initial_marking_contract_identity",
            "payload_color_binding_identities",
            "result_mapping_identities",
            "source_mapping_identities",
            "task_implementation_binding_identities",
            "workflow_definition_revision_identity",
        )
    ),
    frozenset(
        (
            "contract_version",
            "execution_plan_identities",
            "root_execution_plan_identity",
        )
    ),
    frozenset(
        (
            "contract_version",
            "deployment_identity",
            "firer_identity",
            "firer_implementation_identity",
            "integration_manifest_identity",
            "task_implementation_binding_identity",
            "worker_environment_identity",
        )
    ),
    frozenset(
        (
            "child_execution_bindings_identity",
            "child_execution_plan_identity",
            "child_plan_binding_identity",
            "contract_version",
            "deployment_identity",
            "worker_environment_identity",
        )
    ),
    frozenset(
        (
            "child_plan_deployment_identities",
            "contract_version",
            "execution_plan_identity",
            "pure_task_deployment_identities",
        )
    ),
    frozenset(
        (
            "contract_version",
            "execution_bindings_identities",
            "plan_closure_identity",
            "root_execution_bindings_identity",
        )
    ),
}


def compiler_descriptor_identity_bytes(
    *,
    compiler_identity: str,
    compiler_version: str,
    compiler_distribution_sha256: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "compiler_distribution_sha256": compiler_distribution_sha256,
            "compiler_identity": compiler_identity,
            "compiler_version": compiler_version,
            "contract_version": contract_version,
        }
    )


def cpn_execution_profile_identity_bytes(
    *,
    semantic_version: str,
    component_identities: tuple[tuple[str, str], ...],
    contract_version: str,
) -> bytes:
    value: dict[str, object] = {
        name: identity for name, identity in component_identities
    }
    value["contract_version"] = contract_version
    value["semantic_version"] = semantic_version
    return _dump(value)


def cpn_place_identity_bytes(
    *,
    workflow_definition_revision_identity: str,
    place_kind: str,
    port_declaration_identity: str,
    contract_version: str,
    task_instance_identity: str | None = None,
) -> bytes:
    value: dict[str, object] = {
        "contract_version": contract_version,
        "place_kind": place_kind,
        "port_declaration_identity": port_declaration_identity,
        "workflow_definition_revision_identity": (
            workflow_definition_revision_identity
        ),
    }
    if task_instance_identity is not None:
        value["task_instance_identity"] = task_instance_identity
    return _dump(value)


def cpn_transition_identity_bytes(
    *,
    workflow_definition_revision_identity: str,
    task_instance_identity: str,
    task_definition_revision_identity: str,
    route_kind: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "route_kind": route_kind,
            "task_definition_revision_identity": (
                task_definition_revision_identity
            ),
            "task_instance_identity": task_instance_identity,
            "workflow_definition_revision_identity": (
                workflow_definition_revision_identity
            ),
        }
    )


def canonical_cpn_definition_identity_bytes(
    *,
    workflow_definition_revision_identity: str,
    representation_profile_identity: str,
    sha256: str,
    byte_size: int,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "byte_size": byte_size,
            "contract_version": contract_version,
            "representation_profile_identity": representation_profile_identity,
            "sha256": sha256,
            "workflow_definition_revision_identity": (
                workflow_definition_revision_identity
            ),
        }
    )


def initial_marking_contract_identity_bytes(
    *,
    workflow_input_port_identities: tuple[str, ...],
    workflow_input_place_identities: tuple[str, ...],
    payload_color_binding_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "payload_color_binding_identities": list(
                payload_color_binding_identities
            ),
            "workflow_input_place_identities": list(
                workflow_input_place_identities
            ),
            "workflow_input_port_identities": list(
                workflow_input_port_identities
            ),
        }
    )


def payload_color_binding_identity_bytes(
    *,
    port_declaration_identity: str,
    payload_contract_identity: str,
    port_kind: str,
    payload_reference_representation_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "payload_contract_identity": payload_contract_identity,
            "payload_reference_representation_identity": (
                payload_reference_representation_identity
            ),
            "port_declaration_identity": port_declaration_identity,
            "port_kind": port_kind,
        }
    )


def task_source_mapping_identity_bytes(
    *,
    source_kind: str,
    source_mapping_identity: str,
    consumer_task_instance_identity: str,
    consumer_input_port_identity: str,
    consumer_input_ordinal: int,
    source_place_identity: str,
    target_place_identity: str,
    payload_color_binding_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "consumer_input_ordinal": consumer_input_ordinal,
            "consumer_input_port_identity": consumer_input_port_identity,
            "consumer_task_instance_identity": consumer_task_instance_identity,
            "contract_version": contract_version,
            "payload_color_binding_identity": payload_color_binding_identity,
            "source_kind": source_kind,
            "source_mapping_identity": source_mapping_identity,
            "source_place_identity": source_place_identity,
            "target_place_identity": target_place_identity,
        }
    )


def task_result_mapping_identity_bytes(
    *,
    task_instance_identity: str,
    output_port_identity: str,
    output_ordinal: int,
    source_place_identity: str,
    consumer_connection_identities: tuple[str, ...],
    export_mapping_identities: tuple[str, ...],
    payload_color_binding_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "consumer_connection_identities": list(
                consumer_connection_identities
            ),
            "contract_version": contract_version,
            "export_mapping_identities": list(export_mapping_identities),
            "output_ordinal": output_ordinal,
            "output_port_identity": output_port_identity,
            "payload_color_binding_identity": payload_color_binding_identity,
            "source_place_identity": source_place_identity,
            "task_instance_identity": task_instance_identity,
        }
    )


def task_implementation_binding_identity_bytes(
    *,
    task_instance_identity: str,
    task_definition_revision_identity: str,
    route_identity: str,
    action_contract_identity: str,
    cpn_transition_identity: str,
    firer_identity: str,
    firer_implementation_identity: str,
    integration_manifest_identity: str,
    source_mapping_identities: tuple[str, ...],
    result_mapping_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "action_contract_identity": action_contract_identity,
            "contract_version": contract_version,
            "cpn_transition_identity": cpn_transition_identity,
            "firer_identity": firer_identity,
            "firer_implementation_identity": firer_implementation_identity,
            "integration_manifest_identity": integration_manifest_identity,
            "result_mapping_identities": list(result_mapping_identities),
            "route_identity": route_identity,
            "source_mapping_identities": list(source_mapping_identities),
            "task_definition_revision_identity": (
                task_definition_revision_identity
            ),
            "task_instance_identity": task_instance_identity,
        }
    )


def child_plan_binding_identity_bytes(
    *,
    task_instance_identity: str,
    child_definition_revision_identity: str,
    child_execution_plan_identity: str,
    cpn_transition_identity: str,
    source_mapping_identities: tuple[str, ...],
    result_mapping_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "child_definition_revision_identity": (
                child_definition_revision_identity
            ),
            "child_execution_plan_identity": child_execution_plan_identity,
            "contract_version": contract_version,
            "cpn_transition_identity": cpn_transition_identity,
            "result_mapping_identities": list(result_mapping_identities),
            "source_mapping_identities": list(source_mapping_identities),
            "task_instance_identity": task_instance_identity,
        }
    )


def execution_plan_identity_bytes(
    *,
    workflow_definition_revision_identity: str,
    definition_closure_identity: str,
    canonical_cpn_definition_identity: str,
    cpn_execution_profile_identity: str,
    initial_marking_contract_identity: str,
    payload_color_binding_identities: tuple[str, ...],
    source_mapping_identities: tuple[str, ...],
    result_mapping_identities: tuple[str, ...],
    task_implementation_binding_identities: tuple[str, ...],
    child_plan_binding_identities: tuple[str, ...],
    compiler_descriptor_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "canonical_cpn_definition_identity": (
                canonical_cpn_definition_identity
            ),
            "child_plan_binding_identities": list(
                child_plan_binding_identities
            ),
            "compiler_descriptor_identity": compiler_descriptor_identity,
            "contract_version": contract_version,
            "cpn_execution_profile_identity": cpn_execution_profile_identity,
            "definition_closure_identity": definition_closure_identity,
            "initial_marking_contract_identity": (
                initial_marking_contract_identity
            ),
            "payload_color_binding_identities": list(
                payload_color_binding_identities
            ),
            "result_mapping_identities": list(result_mapping_identities),
            "source_mapping_identities": list(source_mapping_identities),
            "task_implementation_binding_identities": list(
                task_implementation_binding_identities
            ),
            "workflow_definition_revision_identity": (
                workflow_definition_revision_identity
            ),
        }
    )


def execution_plan_closure_identity_bytes(
    *,
    root_execution_plan_identity: str,
    execution_plan_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "execution_plan_identities": list(execution_plan_identities),
            "root_execution_plan_identity": root_execution_plan_identity,
        }
    )


def pure_task_deployment_binding_identity_bytes(
    *,
    task_implementation_binding_identity: str,
    integration_manifest_identity: str,
    firer_identity: str,
    firer_implementation_identity: str,
    deployment_identity: str,
    worker_environment_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "deployment_identity": deployment_identity,
            "firer_identity": firer_identity,
            "firer_implementation_identity": firer_implementation_identity,
            "integration_manifest_identity": integration_manifest_identity,
            "task_implementation_binding_identity": (
                task_implementation_binding_identity
            ),
            "worker_environment_identity": worker_environment_identity,
        }
    )


def child_plan_deployment_binding_identity_bytes(
    *,
    child_plan_binding_identity: str,
    child_execution_plan_identity: str,
    child_execution_bindings_identity: str,
    deployment_identity: str,
    worker_environment_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "child_execution_bindings_identity": (
                child_execution_bindings_identity
            ),
            "child_execution_plan_identity": child_execution_plan_identity,
            "child_plan_binding_identity": child_plan_binding_identity,
            "contract_version": contract_version,
            "deployment_identity": deployment_identity,
            "worker_environment_identity": worker_environment_identity,
        }
    )


def execution_bindings_identity_bytes(
    *,
    execution_plan_identity: str,
    pure_task_deployment_identities: tuple[str, ...],
    child_plan_deployment_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "child_plan_deployment_identities": list(
                child_plan_deployment_identities
            ),
            "contract_version": contract_version,
            "execution_plan_identity": execution_plan_identity,
            "pure_task_deployment_identities": list(
                pure_task_deployment_identities
            ),
        }
    )


def execution_bindings_closure_identity_bytes(
    *,
    plan_closure_identity: str,
    root_execution_bindings_identity: str,
    execution_bindings_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "execution_bindings_identities": list(
                execution_bindings_identities
            ),
            "plan_closure_identity": plan_closure_identity,
            "root_execution_bindings_identity": (
                root_execution_bindings_identity
            ),
        }
    )


def canonical_flat_cpn_bytes(
    *,
    workflow_definition_revision_identity: str,
    places: tuple[dict[str, object], ...],
    transitions: tuple[dict[str, object], ...],
    arcs: tuple[dict[str, object], ...],
    contract_version: str,
) -> bytes:
    value: dict[str, object] = {
        "arcs": list(arcs),
        "contract_version": contract_version,
        "places": list(places),
        "transitions": list(transitions),
        "workflow_definition_revision_identity": (
            workflow_definition_revision_identity
        ),
    }
    _validate_flat_cpn(value)
    return _dump(value)


def validate_canonical_flat_cpn_bytes(payload: bytes) -> bytes:
    value = _load(payload)
    _validate_flat_cpn(value)
    if _dump(value) != payload:
        raise ValueError("canonical flat CPN bytes are not canonical")
    return payload


def canonical_flat_cpn_context(payload: bytes) -> tuple[str, str]:
    value = _load(validate_canonical_flat_cpn_bytes(payload))
    return (
        _string(value, "workflow_definition_revision_identity"),
        _string(value, "contract_version"),
    )


def content_identity_value(prefix: str, semantic_bytes: bytes) -> str:
    if type(semantic_bytes) is not bytes:
        raise TypeError("semantic_bytes must be built-in bytes")
    if not semantic_bytes or len(semantic_bytes) > MAX_PLAN_DOCUMENT_BYTES:
        raise ValueError("semantic_bytes violates the plan document bound")
    return prefix + hashlib.sha256(semantic_bytes).hexdigest()


def validate_identity_preimage(
    payload: bytes, *, expected_keys: tuple[str, ...]
) -> bytes:
    value = _load(payload)
    profile = frozenset(expected_keys)
    if profile not in _PREIMAGE_KEY_PROFILES:
        raise ValueError("unknown identity preimage profile")
    if frozenset(value) != profile:
        raise ValueError("identity preimage keys differ from the exact profile")
    preserve_alignment = "workflow_input_port_identities" in profile
    for name, item in value.items():
        _validate_preimage_field(
            name,
            item,
            document=value,
            require_order=not preserve_alignment,
        )
    if "place_kind" in profile:
        task_place = value["place_kind"] in {"TASK_INPUT", "TASK_OUTPUT"}
        has_task_instance = "task_instance_identity" in profile
        if task_place != has_task_instance:
            raise ValueError(
                "CPN place preimage has an incompatible Task-instance shape"
            )
    if preserve_alignment:
        lengths = {
            len(_array(value, name, 4096))
            for name in (
                "payload_color_binding_identities",
                "workflow_input_place_identities",
                "workflow_input_port_identities",
            )
        }
        if len(lengths) != 1:
            raise ValueError("initial-marking arrays must have equal lengths")
    if _dump(value) != payload:
        raise ValueError("identity preimage is not canonical")
    return payload


def _validate_flat_cpn(value: dict[str, object]) -> None:
    _closed(
        value,
        {
            "arcs",
            "contract_version",
            "places",
            "transitions",
            "workflow_definition_revision_identity",
        },
    )
    contract_version = _string(value, "contract_version")
    validate_contract_version(contract_version)
    workflow_revision = _string(value, "workflow_definition_revision_identity")
    _validate_content_identity(
        workflow_revision,
        TASK_DEFINITION_REVISION_PREFIX,
        "workflow_definition_revision_identity",
    )
    places = _array(value, "places", MAX_CPN_PLACES)
    transitions = _array(value, "transitions", MAX_CPN_TRANSITIONS)
    arcs = _array(
        value,
        "arcs",
        MAX_CPN_ARCS_PER_KIND * len(_ARC_RANKS),
    )
    place_ids: list[str] = []
    place_context: dict[str, tuple[str, str | None, str]] = {}
    for place in places:
        if type(place) is not dict:
            raise TypeError("places must contain objects")
        kind = _string(place, "place_kind")
        task_instance: str | None
        if kind in {"WORKFLOW_INPUT", "WORKFLOW_OUTPUT"}:
            _closed(
                place,
                {
                    "payload_color_binding_identity",
                    "place_identity",
                    "place_kind",
                    "port_declaration_identity",
                },
            )
        elif kind in {"TASK_INPUT", "TASK_OUTPUT"}:
            _closed(
                place,
                {
                    "payload_color_binding_identity",
                    "place_identity",
                    "place_kind",
                    "port_declaration_identity",
                    "task_instance_identity",
                },
            )
            task_instance = _string(place, "task_instance_identity")
            _validate_content_identity(
                task_instance,
                TASK_INSTANCE_PREFIX,
                "task_instance_identity",
            )
        else:
            raise ValueError("unsupported CPN place kind")
        if kind in {"WORKFLOW_INPUT", "WORKFLOW_OUTPUT"}:
            task_instance = None
        place_identity = _string(place, "place_identity")
        color_identity = _string(place, "payload_color_binding_identity")
        port_identity = _string(place, "port_declaration_identity")
        _validate_content_identity(
            color_identity,
            PAYLOAD_COLOR_BINDING_PREFIX,
            "payload_color_binding_identity",
        )
        _validate_content_identity(
            port_identity,
            TASK_PORT_DECLARATION_PREFIX,
            "port_declaration_identity",
        )
        expected_place = content_identity_value(
            CPN_PLACE_PREFIX,
            cpn_place_identity_bytes(
                workflow_definition_revision_identity=workflow_revision,
                place_kind=kind,
                task_instance_identity=task_instance,
                port_declaration_identity=port_identity,
                contract_version=contract_version,
            ),
        )
        if place_identity != expected_place:
            raise ValueError("CPN place identity differs from semantic fields")
        place_ids.append(place_identity)
        place_context[place_identity] = (kind, task_instance, port_identity)
    _unique(place_ids, "CPN place identities")
    if place_ids != sorted(place_ids, key=lambda item: item.encode("ascii")):
        raise ValueError("CPN places are not canonically ordered")

    transition_ids: list[str] = []
    task_ids: list[str] = []
    transition_context: dict[str, tuple[str, str]] = {}
    for transition in transitions:
        if type(transition) is not dict:
            raise TypeError("transitions must contain objects")
        _closed(
            transition,
            {
                "route_kind",
                "task_definition_revision_identity",
                "task_instance_identity",
                "transition_identity",
            },
        )
        kind = _string(transition, "route_kind")
        if kind not in {"PURE_ATOMIC", "WORKFLOW_BACKED"}:
            raise ValueError("unsupported CPN transition route kind")
        task_identity = _string(transition, "task_instance_identity")
        definition_revision = _string(
            transition, "task_definition_revision_identity"
        )
        _validate_content_identity(
            task_identity,
            TASK_INSTANCE_PREFIX,
            "task_instance_identity",
        )
        _validate_content_identity(
            definition_revision,
            TASK_DEFINITION_REVISION_PREFIX,
            "task_definition_revision_identity",
        )
        transition_identity = _string(transition, "transition_identity")
        expected_transition = content_identity_value(
            CPN_TRANSITION_PREFIX,
            cpn_transition_identity_bytes(
                workflow_definition_revision_identity=workflow_revision,
                task_instance_identity=task_identity,
                task_definition_revision_identity=definition_revision,
                route_kind=kind,
                contract_version=contract_version,
            ),
        )
        if transition_identity != expected_transition:
            raise ValueError(
                "CPN transition identity differs from semantic fields"
            )
        task_ids.append(task_identity)
        transition_ids.append(transition_identity)
        transition_context[transition_identity] = (task_identity, kind)
    _unique(task_ids, "transition Task instances")
    _unique(transition_ids, "CPN transition identities")

    arc_keys: list[tuple[int, bytes, bytes, bytes]] = []
    kind_counts: dict[str, int] = {}
    routed_input_places: set[str] = set()
    routed_output_places: set[str] = set()
    for arc in arcs:
        if type(arc) is not dict:
            raise TypeError("arcs must contain objects")
        kind = _string(arc, "arc_kind")
        if kind not in _ARC_RANKS:
            raise ValueError("unsupported CPN arc kind")
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
        if kind_counts[kind] > MAX_CPN_ARCS_PER_KIND:
            raise ValueError("CPN arc kind exceeds its bound")
        if kind in {
            "WORKFLOW_INPUT_MAPPING",
            "TASK_CONNECTION",
            "WORKFLOW_EXPORT_MAPPING",
        }:
            _closed(
                arc,
                {
                    "arc_kind",
                    "mapping_identity",
                    "source_place_identity",
                    "target_place_identity",
                },
            )
            semantic = _string(arc, "mapping_identity")
            mapping_prefix = {
                "WORKFLOW_INPUT_MAPPING": INPUT_MAPPING_PREFIX,
                "TASK_CONNECTION": TASK_CONNECTION_PREFIX,
                "WORKFLOW_EXPORT_MAPPING": EXPORT_MAPPING_PREFIX,
            }[kind]
            _validate_content_identity(
                semantic, mapping_prefix, "mapping_identity"
            )
            source = _string(arc, "source_place_identity")
            target = _string(arc, "target_place_identity")
        elif kind == "TASK_ROUTE_INPUT":
            _closed(
                arc,
                {
                    "arc_kind",
                    "port_declaration_identity",
                    "source_place_identity",
                    "target_transition_identity",
                },
            )
            semantic = _string(arc, "port_declaration_identity")
            _validate_content_identity(
                semantic,
                TASK_PORT_DECLARATION_PREFIX,
                "port_declaration_identity",
            )
            source = _string(arc, "source_place_identity")
            target = _string(arc, "target_transition_identity")
        else:
            _closed(
                arc,
                {
                    "arc_kind",
                    "port_declaration_identity",
                    "source_transition_identity",
                    "target_place_identity",
                },
            )
            semantic = _string(arc, "port_declaration_identity")
            _validate_content_identity(
                semantic,
                TASK_PORT_DECLARATION_PREFIX,
                "port_declaration_identity",
            )
            source = _string(arc, "source_transition_identity")
            target = _string(arc, "target_place_identity")
        if kind == "WORKFLOW_INPUT_MAPPING":
            _require_place_kinds(
                place_context, source, target, "WORKFLOW_INPUT", "TASK_INPUT"
            )
        elif kind == "TASK_CONNECTION":
            _require_place_kinds(
                place_context, source, target, "TASK_OUTPUT", "TASK_INPUT"
            )
        elif kind == "WORKFLOW_EXPORT_MAPPING":
            _require_place_kinds(
                place_context,
                source,
                target,
                "TASK_OUTPUT",
                "WORKFLOW_OUTPUT",
            )
        elif kind == "TASK_ROUTE_INPUT":
            place = _require_place(place_context, source, "TASK_INPUT")
            transition = transition_context.get(target)
            if transition is None:
                raise ValueError(
                    "route-input arc references an unknown transition"
                )
            if place[1] != transition[0] or place[2] != semantic:
                raise ValueError("route-input arc endpoint context differs")
            if source in routed_input_places:
                raise ValueError("Task input place has duplicate route arcs")
            routed_input_places.add(source)
        else:
            place = _require_place(place_context, target, "TASK_OUTPUT")
            transition = transition_context.get(source)
            if transition is None:
                raise ValueError(
                    "route-output arc references an unknown transition"
                )
            if place[1] != transition[0] or place[2] != semantic:
                raise ValueError("route-output arc endpoint context differs")
            if target in routed_output_places:
                raise ValueError("Task output place has duplicate route arcs")
            routed_output_places.add(target)
        arc_keys.append(
            (
                _ARC_RANKS[kind],
                semantic.encode("ascii"),
                source.encode("ascii"),
                target.encode("ascii"),
            )
        )
    if arc_keys != sorted(arc_keys):
        raise ValueError("CPN arcs are not canonically ordered")
    _unique(arc_keys, "CPN arcs")
    expected_inputs = {
        identity
        for identity, context in place_context.items()
        if context[0] == "TASK_INPUT"
    }
    expected_outputs = {
        identity
        for identity, context in place_context.items()
        if context[0] == "TASK_OUTPUT"
    }
    if routed_input_places != expected_inputs:
        raise ValueError(
            "Task input places do not have exact route-arc coverage"
        )
    if routed_output_places != expected_outputs:
        raise ValueError(
            "Task output places do not have exact route-arc coverage"
        )


def _dump(value: dict[str, object]) -> bytes:
    validate_document_depth(value)
    payload = json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    if len(payload) > MAX_PLAN_DOCUMENT_BYTES:
        raise ValueError("canonical document exceeds the plan byte bound")
    return payload


def _load(payload: bytes) -> dict[str, object]:
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_PLAN_DOCUMENT_BYTES:
        raise ValueError("payload violates the plan document bound")
    if payload.startswith(b"\xef\xbb\xbf"):
        raise ValueError("payload must not contain a UTF-8 BOM")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("payload must be valid UTF-8") from error
    value = json.loads(
        text,
        object_pairs_hook=_object_pairs,
        parse_constant=_reject_constant,
    )
    validate_document_depth(value)
    if type(value) is not dict:
        raise TypeError("canonical document must be an object")
    return value


def _object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _reject_constant(value: str) -> object:
    raise ValueError(f"unsupported JSON constant: {value}")


def _closed(value: dict[str, object], expected: set[str]) -> None:
    if set(value) != expected:
        raise ValueError("canonical object keys differ from the exact profile")


def _array(value: dict[str, object], field: str, maximum: int) -> list[object]:
    result = value[field]
    if type(result) is not list:
        raise TypeError(f"{field} must be an array")
    if len(result) > maximum:
        raise ValueError(f"{field} exceeds {maximum} entries")
    return result


def _string(value: dict[str, object], field: str) -> str:
    result = value[field]
    if type(result) is not str:
        raise TypeError(f"{field} must be a string")
    if not result:
        raise ValueError(f"{field} must not be empty")
    try:
        result.encode("ascii")
    except UnicodeEncodeError as error:
        raise ValueError(f"{field} must be ASCII") from error
    return result


def _require_place(
    contexts: dict[str, tuple[str, str | None, str]],
    identity: str,
    expected_kind: str,
) -> tuple[str, str | None, str]:
    context = contexts.get(identity)
    if context is None:
        raise ValueError("arc references an unknown place")
    if context[0] != expected_kind:
        raise ValueError("arc references an incompatible place kind")
    return context


def _require_place_kinds(
    contexts: dict[str, tuple[str, str | None, str]],
    source: str,
    target: str,
    source_kind: str,
    target_kind: str,
) -> None:
    _require_place(contexts, source, source_kind)
    _require_place(contexts, target, target_kind)


def _validate_preimage_field(
    name: str,
    value: object,
    *,
    document: dict[str, object],
    require_order: bool,
) -> None:
    if name == "contract_version":
        validate_contract_version(value)
        return
    if name in {"compiler_distribution_sha256", "sha256"}:
        validate_plan_sha256(value, name)
        return
    if name == "byte_size" or name.endswith("_ordinal"):
        validate_plan_ordinal(value, name)
        return
    if name.endswith("_identities"):
        if type(value) is not list:
            raise TypeError(f"{name} must be an array")
        if len(value) > 4096:
            raise ValueError(f"{name} exceeds 4096 entries")
        prefix = _ARRAY_PREFIX_BY_FIELD.get(name)
        if prefix is None:
            raise ValueError(f"{name} has no exact identity profile")
        identities = [
            _validate_content_identity(identity, prefix, f"{name} item")
            for identity in value
        ]
        if len(identities) != len(set(identities)):
            raise ValueError(f"{name} must contain unique identities")
        if require_order and identities != sorted(
            identities, key=lambda item: item.encode("ascii")
        ):
            raise ValueError(f"{name} is not canonically ordered")
        return
    if name == "integration_manifest_identity":
        validate_plan_sha256(value, name)
        return
    if name == "source_mapping_identity":
        source_kind = document["source_kind"]
        prefix = (
            INPUT_MAPPING_PREFIX
            if source_kind == "WORKFLOW_INPUT"
            else TASK_CONNECTION_PREFIX
        )
        _validate_content_identity(value, prefix, name)
        return
    prefix = _CONTENT_PREFIX_BY_FIELD.get(name)
    if prefix is not None:
        _validate_content_identity(value, prefix, name)
        return
    if name.endswith("_identity"):
        validate_plan_identity(value, name)
        return
    if name in {"compiler_version", "semantic_version"}:
        validate_version(value, name)
        return
    if name == "source_kind":
        if value not in {"WORKFLOW_INPUT", "TASK_OUTPUT"}:
            raise ValueError("source_kind is unsupported")
        return
    if name == "port_kind":
        if value not in {"OWNER_VALUE", "EVIDENCE"}:
            raise ValueError("port_kind is unsupported")
        return
    if name == "place_kind":
        if value not in {
            "WORKFLOW_INPUT",
            "WORKFLOW_OUTPUT",
            "TASK_INPUT",
            "TASK_OUTPUT",
        }:
            raise ValueError("place_kind is unsupported")
        return
    if name == "route_kind":
        if value not in {"PURE_ATOMIC", "WORKFLOW_BACKED"}:
            raise ValueError("route_kind is unsupported")
        return
    raise ValueError(f"{name} has no exact preimage field profile")


def _validate_content_identity(value: object, prefix: str, label: str) -> str:
    validated = validate_plan_identity(value, label)
    digest = validated.removeprefix(prefix)
    if not validated.startswith(prefix) or len(digest) != 64:
        raise ValueError(f"{label} has an invalid content-identity profile")
    if any(character not in "0123456789abcdef" for character in digest):
        raise ValueError(f"{label} has an invalid content-identity digest")
    return validated


def _unique[T](values: list[T], label: str) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"{label} must be unique")


__all__: tuple[str, ...] = ()
