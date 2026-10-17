"""Private identity-preimage serialization for definition candidates."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable

from ._task_definition_validation import (
    MAX_COMPOSITION_ITEMS,
    MAX_DEFINITION_DOCUMENT_BYTES,
    MAX_PORTS_OR_ROLES,
    require_sorted,
    require_unique,
    validate_contract_version,
    validate_count,
    validate_document_depth,
    validate_exact_bool,
    validate_ordinal,
    validate_role,
)

TASK_DEFINITION_REVISION_PREFIX = "projectkoios.workflow.task-definition-revision:1:"
TASK_INSTANCE_PREFIX = "projectkoios.workflow.task-instance:1:"
TASK_CONNECTION_PREFIX = "projectkoios.workflow.task-connection:1:"
INPUT_MAPPING_PREFIX = "projectkoios.workflow.input-mapping:1:"
EXPORT_MAPPING_PREFIX = "projectkoios.workflow.export-mapping:1:"
TASK_PORT_DECLARATION_PREFIX = "projectkoios.workflow.task-port-declaration:1:"
TASK_ROUTE_PREFIX = "projectkoios.workflow.task-route:1:"
DEFINITION_CLOSURE_PREFIX = "projectkoios.workflow.definition-closure:1:"


def port_declaration_identity_bytes(
    *,
    role: str,
    kind: str,
    payload_contract_identity: str,
    minimum_count: int,
    maximum_count: int,
    allow_repeated_payload_reference: bool,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "allow_repeated_payload_reference": allow_repeated_payload_reference,
            "contract_version": contract_version,
            "kind": kind,
            "maximum_count": maximum_count,
            "minimum_count": minimum_count,
            "payload_contract_identity": payload_contract_identity,
            "role": role,
        }
    )


def pure_task_route_identity_bytes(
    *,
    action_contract_identity: str,
    input_roles: tuple[str, ...],
    output_roles: tuple[str, ...],
    evidence_roles: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "action_contract_identity": action_contract_identity,
            "contract_version": contract_version,
            "evidence_roles": list(evidence_roles),
            "input_roles": list(input_roles),
            "output_roles": list(output_roles),
            "route_kind": "PURE_ATOMIC",
        }
    )


def effectful_task_route_identity_bytes(
    *,
    lifecycle_contract_identity: str,
    request_roles: tuple[str, ...],
    result_roles: tuple[str, ...],
    evidence_roles: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "evidence_roles": list(evidence_roles),
            "lifecycle_contract_identity": lifecycle_contract_identity,
            "request_roles": list(request_roles),
            "result_roles": list(result_roles),
            "route_kind": "EFFECTFUL_ATOMIC",
        }
    )


def atomic_definition_revision_bytes(
    *,
    definition_identity: str,
    input_port_identities: tuple[str, ...],
    output_port_identities: tuple[str, ...],
    route_kind: str,
    route_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "definition_identity": definition_identity,
            "definition_kind": "ATOMIC_TASK",
            "input_port_identities": list(input_port_identities),
            "output_port_identities": list(output_port_identities),
            "route_identity": route_identity,
            "route_kind": route_kind,
        }
    )


def workflow_definition_revision_bytes(
    *,
    definition_identity: str,
    input_port_identities: tuple[str, ...],
    output_port_identities: tuple[str, ...],
    task_instance_identities: tuple[str, ...],
    connection_identities: tuple[str, ...],
    input_mapping_identities: tuple[str, ...],
    export_mapping_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "connection_identities": list(connection_identities),
            "contract_version": contract_version,
            "definition_identity": definition_identity,
            "definition_kind": "WORKFLOW",
            "export_mapping_identities": list(export_mapping_identities),
            "input_mapping_identities": list(input_mapping_identities),
            "input_port_identities": list(input_port_identities),
            "output_port_identities": list(output_port_identities),
            "task_instance_identities": list(task_instance_identities),
        }
    )


def task_instance_identity_bytes(
    *,
    containing_definition_identity: str,
    instance_ordinal: int,
    task_definition_revision_identity: str,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "containing_definition_identity": containing_definition_identity,
            "contract_version": contract_version,
            "instance_ordinal": instance_ordinal,
            "task_definition_revision_identity": task_definition_revision_identity,
        }
    )


def task_connection_identity_bytes(
    *,
    containing_definition_identity: str,
    producer_task_instance_identity: str,
    producer_output_role: str,
    producer_output_ordinal: int,
    consumer_task_instance_identity: str,
    consumer_input_role: str,
    consumer_input_ordinal: int,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "consumer_input_ordinal": consumer_input_ordinal,
            "consumer_input_role": consumer_input_role,
            "consumer_task_instance_identity": consumer_task_instance_identity,
            "containing_definition_identity": containing_definition_identity,
            "contract_version": contract_version,
            "producer_output_ordinal": producer_output_ordinal,
            "producer_output_role": producer_output_role,
            "producer_task_instance_identity": producer_task_instance_identity,
        }
    )


def input_mapping_identity_bytes(
    *,
    containing_definition_identity: str,
    workflow_input_role: str,
    workflow_input_ordinal: int,
    consumer_task_instance_identity: str,
    consumer_input_role: str,
    consumer_input_ordinal: int,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "consumer_input_ordinal": consumer_input_ordinal,
            "consumer_input_role": consumer_input_role,
            "consumer_task_instance_identity": consumer_task_instance_identity,
            "containing_definition_identity": containing_definition_identity,
            "contract_version": contract_version,
            "workflow_input_ordinal": workflow_input_ordinal,
            "workflow_input_role": workflow_input_role,
        }
    )


def export_mapping_identity_bytes(
    *,
    containing_definition_identity: str,
    producer_task_instance_identity: str,
    producer_output_role: str,
    producer_output_ordinal: int,
    workflow_output_role: str,
    workflow_output_ordinal: int,
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "containing_definition_identity": containing_definition_identity,
            "contract_version": contract_version,
            "producer_output_ordinal": producer_output_ordinal,
            "producer_output_role": producer_output_role,
            "producer_task_instance_identity": producer_task_instance_identity,
            "workflow_output_ordinal": workflow_output_ordinal,
            "workflow_output_role": workflow_output_role,
        }
    )


def definition_closure_identity_bytes(
    *,
    root_definition_revision_identity: str,
    definition_revision_identities: tuple[str, ...],
    contract_version: str,
) -> bytes:
    return _dump(
        {
            "contract_version": contract_version,
            "definition_revision_identities": list(definition_revision_identities),
            "root_definition_revision_identity": root_definition_revision_identity,
        }
    )


def content_identity_value(prefix: str, semantic_bytes: bytes) -> str:
    if type(semantic_bytes) is not bytes:
        raise TypeError("semantic_bytes must be built-in bytes")
    if not semantic_bytes or len(semantic_bytes) > MAX_DEFINITION_DOCUMENT_BYTES:
        raise ValueError("semantic_bytes violates the definition document bound")
    return prefix + hashlib.sha256(semantic_bytes).hexdigest()


def validate_identity_preimage(payload: bytes, *, profile: str) -> bytes:
    """Validate and canonically re-encode one closed identity preimage."""
    item = _load(payload)
    encoders: dict[str, Callable[[dict[str, object]], bytes]] = {
        "port_declaration": _validate_port_declaration,
        "pure_route": _validate_pure_route,
        "effectful_route": _validate_effectful_route,
        "atomic_definition": _validate_atomic_definition,
        "workflow_definition": _validate_workflow_definition,
        "task_instance": _validate_task_instance,
        "task_connection": _validate_task_connection,
        "input_mapping": _validate_input_mapping,
        "export_mapping": _validate_export_mapping,
        "definition_closure": _validate_definition_closure,
    }
    try:
        encoded = encoders[profile](item)
    except KeyError as error:
        raise ValueError("unsupported identity-preimage profile") from error
    if encoded != payload:
        raise ValueError("payload is not the exact canonical encoding")
    return payload


def _validate_port_declaration(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "allow_repeated_payload_reference",
            "contract_version",
            "kind",
            "maximum_count",
            "minimum_count",
            "payload_contract_identity",
            "role",
        },
    )
    role = _role(item, "role")
    kind = _string(item, "kind")
    if kind not in {"OWNER_VALUE", "EVIDENCE"}:
        raise ValueError("unsupported Task port kind")
    from .identities import WorkflowTaskPayloadContractIdentity

    payload_identity = WorkflowTaskPayloadContractIdentity(
        _string(item, "payload_contract_identity")
    ).value
    minimum = validate_count(_integer(item, "minimum_count"), "minimum_count")
    maximum = validate_count(_integer(item, "maximum_count"), "maximum_count")
    if maximum == 0 or minimum > maximum:
        raise ValueError("port count bounds are invalid")
    return port_declaration_identity_bytes(
        role=role,
        kind=kind,
        payload_contract_identity=payload_identity,
        minimum_count=minimum,
        maximum_count=maximum,
        allow_repeated_payload_reference=validate_exact_bool(
            item["allow_repeated_payload_reference"],
            "allow_repeated_payload_reference",
        ),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_pure_route(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "action_contract_identity",
            "contract_version",
            "evidence_roles",
            "input_roles",
            "output_roles",
            "route_kind",
        },
    )
    if _string(item, "route_kind") != "PURE_ATOMIC":
        raise ValueError("unsupported pure route kind")
    from .identities import WorkflowTaskActionContractIdentity

    return pure_task_route_identity_bytes(
        action_contract_identity=WorkflowTaskActionContractIdentity(
            _string(item, "action_contract_identity")
        ).value,
        input_roles=_roles(item, "input_roles"),
        output_roles=_roles(item, "output_roles"),
        evidence_roles=_roles(item, "evidence_roles"),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_effectful_route(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "contract_version",
            "evidence_roles",
            "lifecycle_contract_identity",
            "request_roles",
            "result_roles",
            "route_kind",
        },
    )
    if _string(item, "route_kind") != "EFFECTFUL_ATOMIC":
        raise ValueError("unsupported effectful route kind")
    from .identities import WorkflowEffectLifecycleContractIdentity

    return effectful_task_route_identity_bytes(
        lifecycle_contract_identity=WorkflowEffectLifecycleContractIdentity(
            _string(item, "lifecycle_contract_identity")
        ).value,
        request_roles=_roles(item, "request_roles"),
        result_roles=_roles(item, "result_roles"),
        evidence_roles=_roles(item, "evidence_roles"),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_atomic_definition(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "contract_version",
            "definition_identity",
            "definition_kind",
            "input_port_identities",
            "output_port_identities",
            "route_identity",
            "route_kind",
        },
    )
    if _string(item, "definition_kind") != "ATOMIC_TASK":
        raise ValueError("unsupported atomic definition kind")
    route_kind = _string(item, "route_kind")
    if route_kind not in {"PURE_ATOMIC", "EFFECTFUL_ATOMIC"}:
        raise ValueError("unsupported atomic route kind")
    from .identities import (
        WorkflowTaskDefinitionIdentity,
        WorkflowTaskPortDeclarationIdentity,
        WorkflowTaskRouteIdentity,
    )

    return atomic_definition_revision_bytes(
        definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "definition_identity")
        ).value,
        input_port_identities=_identity_array(
            item,
            "input_port_identities",
            WorkflowTaskPortDeclarationIdentity,
            MAX_PORTS_OR_ROLES,
        ),
        output_port_identities=_identity_array(
            item,
            "output_port_identities",
            WorkflowTaskPortDeclarationIdentity,
            MAX_PORTS_OR_ROLES,
        ),
        route_kind=route_kind,
        route_identity=WorkflowTaskRouteIdentity(_string(item, "route_identity")).value,
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_workflow_definition(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "connection_identities",
            "contract_version",
            "definition_identity",
            "definition_kind",
            "export_mapping_identities",
            "input_mapping_identities",
            "input_port_identities",
            "output_port_identities",
            "task_instance_identities",
        },
    )
    if _string(item, "definition_kind") != "WORKFLOW":
        raise ValueError("unsupported Workflow definition kind")
    from .identities import (
        WorkflowExportMappingIdentity,
        WorkflowInputMappingIdentity,
        WorkflowTaskConnectionIdentity,
        WorkflowTaskDefinitionIdentity,
        WorkflowTaskInstanceIdentity,
        WorkflowTaskPortDeclarationIdentity,
    )

    return workflow_definition_revision_bytes(
        definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "definition_identity")
        ).value,
        input_port_identities=_identity_array(
            item,
            "input_port_identities",
            WorkflowTaskPortDeclarationIdentity,
            MAX_PORTS_OR_ROLES,
        ),
        output_port_identities=_identity_array(
            item,
            "output_port_identities",
            WorkflowTaskPortDeclarationIdentity,
            MAX_PORTS_OR_ROLES,
        ),
        task_instance_identities=_identity_array(
            item,
            "task_instance_identities",
            WorkflowTaskInstanceIdentity,
            MAX_COMPOSITION_ITEMS,
        ),
        connection_identities=_identity_array(
            item,
            "connection_identities",
            WorkflowTaskConnectionIdentity,
            MAX_COMPOSITION_ITEMS,
            canonical_ascii=True,
        ),
        input_mapping_identities=_identity_array(
            item,
            "input_mapping_identities",
            WorkflowInputMappingIdentity,
            MAX_COMPOSITION_ITEMS,
            canonical_ascii=True,
        ),
        export_mapping_identities=_identity_array(
            item,
            "export_mapping_identities",
            WorkflowExportMappingIdentity,
            MAX_COMPOSITION_ITEMS,
            canonical_ascii=True,
        ),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_task_instance(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "containing_definition_identity",
            "contract_version",
            "instance_ordinal",
            "task_definition_revision_identity",
        },
    )
    from .identities import (
        WorkflowTaskDefinitionIdentity,
        WorkflowTaskDefinitionRevisionIdentity,
    )

    return task_instance_identity_bytes(
        containing_definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "containing_definition_identity")
        ).value,
        instance_ordinal=validate_ordinal(
            _integer(item, "instance_ordinal"), "instance_ordinal"
        ),
        task_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _string(item, "task_definition_revision_identity")
        ).value,
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_task_connection(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "consumer_input_ordinal",
            "consumer_input_role",
            "consumer_task_instance_identity",
            "containing_definition_identity",
            "contract_version",
            "producer_output_ordinal",
            "producer_output_role",
            "producer_task_instance_identity",
        },
    )
    from .identities import WorkflowTaskDefinitionIdentity, WorkflowTaskInstanceIdentity

    return task_connection_identity_bytes(
        containing_definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "containing_definition_identity")
        ).value,
        producer_task_instance_identity=WorkflowTaskInstanceIdentity(
            _string(item, "producer_task_instance_identity")
        ).value,
        producer_output_role=_role(item, "producer_output_role"),
        producer_output_ordinal=validate_ordinal(
            _integer(item, "producer_output_ordinal"), "producer_output_ordinal"
        ),
        consumer_task_instance_identity=WorkflowTaskInstanceIdentity(
            _string(item, "consumer_task_instance_identity")
        ).value,
        consumer_input_role=_role(item, "consumer_input_role"),
        consumer_input_ordinal=validate_ordinal(
            _integer(item, "consumer_input_ordinal"), "consumer_input_ordinal"
        ),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_input_mapping(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "consumer_input_ordinal",
            "consumer_input_role",
            "consumer_task_instance_identity",
            "containing_definition_identity",
            "contract_version",
            "workflow_input_ordinal",
            "workflow_input_role",
        },
    )
    from .identities import WorkflowTaskDefinitionIdentity, WorkflowTaskInstanceIdentity

    return input_mapping_identity_bytes(
        containing_definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "containing_definition_identity")
        ).value,
        workflow_input_role=_role(item, "workflow_input_role"),
        workflow_input_ordinal=validate_ordinal(
            _integer(item, "workflow_input_ordinal"), "workflow_input_ordinal"
        ),
        consumer_task_instance_identity=WorkflowTaskInstanceIdentity(
            _string(item, "consumer_task_instance_identity")
        ).value,
        consumer_input_role=_role(item, "consumer_input_role"),
        consumer_input_ordinal=validate_ordinal(
            _integer(item, "consumer_input_ordinal"), "consumer_input_ordinal"
        ),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_export_mapping(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "containing_definition_identity",
            "contract_version",
            "producer_output_ordinal",
            "producer_output_role",
            "producer_task_instance_identity",
            "workflow_output_ordinal",
            "workflow_output_role",
        },
    )
    from .identities import WorkflowTaskDefinitionIdentity, WorkflowTaskInstanceIdentity

    return export_mapping_identity_bytes(
        containing_definition_identity=WorkflowTaskDefinitionIdentity(
            _string(item, "containing_definition_identity")
        ).value,
        producer_task_instance_identity=WorkflowTaskInstanceIdentity(
            _string(item, "producer_task_instance_identity")
        ).value,
        producer_output_role=_role(item, "producer_output_role"),
        producer_output_ordinal=validate_ordinal(
            _integer(item, "producer_output_ordinal"), "producer_output_ordinal"
        ),
        workflow_output_role=_role(item, "workflow_output_role"),
        workflow_output_ordinal=validate_ordinal(
            _integer(item, "workflow_output_ordinal"), "workflow_output_ordinal"
        ),
        contract_version=validate_contract_version(item["contract_version"]),
    )


def _validate_definition_closure(item: dict[str, object]) -> bytes:
    _closed(
        item,
        {
            "contract_version",
            "definition_revision_identities",
            "root_definition_revision_identity",
        },
    )
    from .identities import WorkflowTaskDefinitionRevisionIdentity

    return definition_closure_identity_bytes(
        root_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _string(item, "root_definition_revision_identity")
        ).value,
        definition_revision_identities=_identity_array(
            item,
            "definition_revision_identities",
            WorkflowTaskDefinitionRevisionIdentity,
            MAX_COMPOSITION_ITEMS,
            canonical_ascii=True,
        ),
        contract_version=validate_contract_version(item["contract_version"]),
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
    if len(payload) > MAX_DEFINITION_DOCUMENT_BYTES:
        raise ValueError("identity preimage exceeds the definition document bound")
    return payload


def _load(payload: bytes) -> dict[str, object]:
    if type(payload) is not bytes:
        raise TypeError("payload must be built-in bytes")
    if not payload or len(payload) > MAX_DEFINITION_DOCUMENT_BYTES:
        raise ValueError("payload violates the definition document bound")
    if payload.startswith(b"\xef\xbb\xbf"):
        raise ValueError("payload must not contain a UTF-8 BOM")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("payload must be valid UTF-8") from error
    value = json.loads(
        text,
        object_pairs_hook=_object_pairs,
        parse_constant=_reject_json_constant,
    )
    validate_document_depth(value)
    if type(value) is not dict:
        raise TypeError("identity preimage must be an object")
    return value


def _object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _reject_json_constant(value: str) -> object:
    raise ValueError(f"unsupported JSON constant: {value}")


def _closed(item: dict[str, object], expected: set[str]) -> None:
    actual = set(item)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(
            f"identity preimage keys differ; missing={missing}, extra={extra}"
        )


def _string(item: dict[str, object], field: str) -> str:
    value = item[field]
    if type(value) is not str:
        raise TypeError(f"{field} must be a string")
    return value


def _integer(item: dict[str, object], field: str) -> int:
    value = item[field]
    if type(value) is not int:
        raise TypeError(f"{field} must be an integer")
    return value


def _role(item: dict[str, object], field: str) -> str:
    return validate_role(_string(item, field), field)


def _roles(item: dict[str, object], field: str) -> tuple[str, ...]:
    value = item[field]
    if type(value) is not list:
        raise TypeError(f"{field} must be an array")
    if len(value) > MAX_PORTS_OR_ROLES:
        raise ValueError(f"{field} exceeds {MAX_PORTS_OR_ROLES} entries")
    roles: list[str] = []
    for index, role in enumerate(value):
        roles.append(validate_role(role, f"{field}[{index}]"))
    require_unique(roles, field)
    require_sorted(roles, key=lambda role: role.encode("ascii"), label=field)
    return tuple(roles)


def _identity_array(
    item: dict[str, object],
    field: str,
    identity_type: Callable[[str], object],
    maximum: int,
    *,
    canonical_ascii: bool = False,
) -> tuple[str, ...]:
    value = item[field]
    if type(value) is not list:
        raise TypeError(f"{field} must be an array")
    if len(value) > maximum:
        raise ValueError(f"{field} exceeds {maximum} entries")
    identities: list[str] = []
    for raw in value:
        if type(raw) is not str:
            raise TypeError(f"{field} contains a non-string identity")
        identity = identity_type(raw)
        canonical = getattr(identity, "value", None)
        if type(canonical) is not str:
            raise TypeError(f"{field} contains an invalid identity")
        identities.append(canonical)
    require_unique(identities, field)
    if canonical_ascii:
        require_sorted(
            identities,
            key=lambda value: value.encode("ascii"),
            label=field,
        )
    return tuple(identities)


__all__: tuple[str, ...] = ()
