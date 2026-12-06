"""Private validation for Task/Workflow plan candidates."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping, Sequence

from projectkoios.workflow_sdk._task_contract_validation import (
    validate_candidate_contract_version,
)
from projectkoios.workflow_sdk._validation import (
    MAX_ROLE_BYTES,
    validate_identity,
    validate_nonnegative_int,
    validate_sha256,
    validate_token,
)
from projectkoios.workflow_sdk.definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowPureTaskRoute,
    WorkflowTaskDefinition,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
)
from projectkoios.workflow_sdk.firing import (
    WorkflowFirerDescriptor,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowTaskDefinitionRevisionIdentity,
)
from projectkoios.workflow_sdk.payloads import WorkflowPayloadContract

MAX_PLAN_ITEMS = 4096
MAX_CPN_PLACES = 4096
MAX_CPN_TRANSITIONS = 4096
MAX_CPN_ARCS_PER_KIND = 4096
MAX_WORKFLOW_BACKED_OUTPUT_COUNT = 64
MAX_PLAN_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_PLAN_DOCUMENT_DEPTH = 16
MAX_VERSION_BYTES = 128
MAX_SIGNED_64 = (1 << 63) - 1


def validate_contract_version(value: object) -> str:
    return validate_candidate_contract_version(value)


def validate_version(value: object, label: str) -> str:
    return validate_token(value, label, MAX_VERSION_BYTES)


def validate_plan_identity(value: object, label: str) -> str:
    return validate_identity(value, label)


def validate_plan_role(value: object, label: str) -> str:
    return validate_token(value, label, MAX_ROLE_BYTES)


def validate_plan_ordinal(value: object, label: str) -> int:
    validated = validate_nonnegative_int(value, label)
    if validated > MAX_SIGNED_64:
        raise ValueError(f"{label} exceeds signed-64 range")
    return validated


def validate_plan_sha256(value: object, label: str) -> str:
    return validate_sha256(value, label)


def validate_workflow_expansion_bounds(
    workflow: WorkflowDefinition,
    by_revision: Mapping[
        WorkflowTaskDefinitionRevisionIdentity, WorkflowTaskDefinition
    ],
) -> None:
    if type(workflow) is not WorkflowDefinition:
        raise TypeError("workflow must be WorkflowDefinition")
    transition_count = len(workflow.task_instances)
    if transition_count > MAX_CPN_TRANSITIONS:
        raise ValueError("CPN transitions exceed 4,096 entries")
    task_input_count = 0
    task_output_count = 0
    result_count = 0
    for instance in workflow.task_instances:
        definition = by_revision.get(instance.task_definition_revision_identity)
        if type(definition) is WorkflowAtomicTaskDefinition:
            input_ports = definition.input_ports
            output_ports = definition.output_ports
        elif type(definition) is WorkflowDefinition:
            input_ports = definition.input_ports
            output_ports = definition.output_ports
            if any(
                port.maximum_count > MAX_WORKFLOW_BACKED_OUTPUT_COUNT
                for port in output_ports
            ):
                raise ValueError(
                    "Workflow-backed output exceeds the maximum-64 profile"
                )
        else:
            raise ValueError("Workflow instance definition is unavailable")
        task_input_count += len(input_ports)
        task_output_count += len(output_ports)
        result_count += sum(port.maximum_count for port in output_ports)
    place_count = (
        len(workflow.input_ports)
        + len(workflow.output_ports)
        + task_input_count
        + task_output_count
    )
    if place_count > MAX_CPN_PLACES:
        raise ValueError("CPN places exceed 4,096 entries")
    arc_counts = (
        len(workflow.input_mappings),
        task_input_count,
        task_output_count,
        len(workflow.connections),
        len(workflow.export_mappings),
    )
    if any(count > MAX_CPN_ARCS_PER_KIND for count in arc_counts):
        raise ValueError("one CPN arc kind exceeds 4,096 entries")
    if result_count > MAX_PLAN_ITEMS:
        raise ValueError("result mappings exceed 4,096 entries")
    source_count = len(workflow.input_mappings) + len(workflow.connections)
    if source_count > MAX_PLAN_ITEMS:
        raise ValueError("source mappings exceed 4,096 entries")


def validate_pure_compatibility(
    atomic: WorkflowAtomicTaskDefinition,
    descriptor: WorkflowFirerDescriptor,
) -> None:
    if type(atomic) is not WorkflowAtomicTaskDefinition:
        raise TypeError("atomic must be WorkflowAtomicTaskDefinition")
    if type(descriptor) is not WorkflowFirerDescriptor:
        raise TypeError("descriptor must be WorkflowFirerDescriptor")
    if type(atomic.route) is not WorkflowPureTaskRoute:
        raise NotImplementedError(
            "effectful atomic Task compilation is unsupported"
        )
    inputs = atomic.input_ports
    owners = tuple(
        port
        for port in atomic.output_ports
        if port.kind is WorkflowTaskPortKind.OWNER_VALUE
    )
    evidence = tuple(
        port
        for port in atomic.output_ports
        if port.kind is WorkflowTaskPortKind.EVIDENCE
    )
    if any(
        port.minimum_count != 1 or port.maximum_count != 1
        for port in inputs + owners
    ):
        raise ValueError(
            "pure inputs and owner outputs require exact cardinality one"
        )
    if any(
        port.minimum_count != 0 or port.maximum_count != 1 for port in evidence
    ):
        raise ValueError(
            "pure evidence outputs require cardinality zero-to-one"
        )
    if (
        tuple(contract.role for contract in descriptor.input_contracts)
        != atomic.route.input_roles
    ):
        raise ValueError("firer input role order differs from pure route")
    if (
        tuple(contract.role for contract in descriptor.output_contracts)
        != atomic.route.output_roles
    ):
        raise ValueError("firer output role order differs from pure route")
    if (
        tuple(contract.role for contract in descriptor.evidence_contracts)
        != atomic.route.evidence_roles
    ):
        raise ValueError("firer evidence role order differs from pure route")
    for port, contract in zip(inputs, descriptor.input_contracts, strict=True):
        _validate_alpha_compatibility(port, contract)
    for port, contract in zip(owners, descriptor.output_contracts, strict=True):
        _validate_alpha_compatibility(port, contract)
    for port, contract in zip(
        evidence, descriptor.evidence_contracts, strict=True
    ):
        _validate_alpha_compatibility(port, contract)
    bounds = descriptor.bounds
    input_bytes = sum(
        port.payload_contract.maximum_owner_byte_length for port in inputs
    )
    output_bytes = sum(
        port.payload_contract.maximum_owner_byte_length for port in owners
    )
    evidence_bytes = sum(
        port.payload_contract.maximum_owner_byte_length for port in evidence
    )
    if (
        len(inputs) > bounds.maximum_input_count
        or len(owners) > bounds.maximum_output_count
        or len(evidence) > bounds.maximum_evidence_count
    ):
        raise ValueError(
            "Task roles exceed frozen firer descriptor count bounds"
        )
    if (
        input_bytes > bounds.maximum_input_bytes
        or output_bytes > bounds.maximum_output_bytes
        or max(input_bytes, output_bytes + evidence_bytes)
        > bounds.maximum_total_bytes
    ):
        raise ValueError(
            "Task owner byte maxima exceed frozen firer descriptor bounds"
        )


def _validate_alpha_compatibility(
    port: WorkflowTaskPortDeclaration,
    contract: WorkflowPayloadContract,
) -> None:
    task = port.payload_contract
    exact = (
        task.owner_identity == contract.owner_identity
        and task.payload_type_identity == contract.payload_type_identity
        and task.schema_identity == contract.schema_identity
        and task.codec_identity == contract.codec_identity
        and task.representation_identity == contract.representation_identity
        and task.media_type == contract.media_type
    )
    if (
        not exact
        or task.maximum_owner_byte_length > contract.maximum_byte_length
    ):
        raise ValueError(
            "Task payload contract is incompatible with frozen inline contract"
        )


def validate_document_depth(value: object, depth: int = 1) -> None:
    if depth > MAX_PLAN_DOCUMENT_DEPTH:
        raise ValueError("document exceeds maximum JSON depth")
    if type(value) is dict:
        for nested in value.values():
            validate_document_depth(nested, depth + 1)
    elif type(value) is list:
        for nested in value:
            validate_document_depth(nested, depth + 1)


def require_exact_type(
    value: object, expected: type[object], label: str
) -> None:
    if type(value) is not expected:
        raise TypeError(f"{label} must be {expected.__name__}")


def require_exact_tuple[T](
    value: object,
    *,
    item_type: type[T],
    label: str,
    maximum: int = MAX_PLAN_ITEMS,
) -> tuple[T, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(value) > maximum:
        raise ValueError(f"{label} exceeds {maximum} entries")
    if any(type(item) is not item_type for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    return value


def require_unique[T, K: Hashable](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], K],
) -> None:
    keys = [key(value) for value in values]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{label} must be unique")


def require_sorted[T](
    values: Sequence[T],
    label: str,
    *,
    key: Callable[[T], bytes],
) -> None:
    keys = [key(value) for value in values]
    if keys != sorted(keys):
        raise ValueError(f"{label} must be canonically ordered")


def require_same_length(label: str, *values: Sequence[object]) -> None:
    lengths = {len(value) for value in values}
    if len(lengths) > 1:
        raise ValueError(f"{label} tuples must have equal length")


__all__: tuple[str, ...] = ()
