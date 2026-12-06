"""Closed immutable Task/Workflow definition candidates."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import NoReturn

from projectkoios.serialization.enums import StrWireEnum

from ._candidate_no_pickle import CandidateNoPickle, reject_candidate_pickle
from ._task_definition_serialization import (
    DEFINITION_CLOSURE_PREFIX,
    EXPORT_MAPPING_PREFIX,
    INPUT_MAPPING_PREFIX,
    TASK_CONNECTION_PREFIX,
    TASK_DEFINITION_REVISION_PREFIX,
    TASK_INSTANCE_PREFIX,
    TASK_PORT_DECLARATION_PREFIX,
    TASK_ROUTE_PREFIX,
    atomic_definition_revision_bytes,
    content_identity_value,
    definition_closure_identity_bytes,
    effectful_task_route_identity_bytes,
    export_mapping_identity_bytes,
    input_mapping_identity_bytes,
    port_declaration_identity_bytes,
    pure_task_route_identity_bytes,
    task_connection_identity_bytes,
    task_instance_identity_bytes,
    workflow_definition_revision_bytes,
)
from ._task_definition_validation import (
    MAX_COMPOSITION_ITEMS,
    MAX_PORTS_OR_ROLES,
    require_exact_tuple,
    require_sorted,
    require_unique,
    validate_contract_version,
    validate_count,
    validate_exact_bool,
    validate_ordinal,
    validate_role,
    validate_role_tuple,
)
from .identities import (
    WorkflowDefinitionClosureIdentity,
    WorkflowEffectLifecycleContractIdentity,
    WorkflowExportMappingIdentity,
    WorkflowInputMappingIdentity,
    WorkflowTaskActionContractIdentity,
    WorkflowTaskConnectionIdentity,
    WorkflowTaskDefinitionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInstanceIdentity,
    WorkflowTaskPortDeclarationIdentity,
    WorkflowTaskRouteIdentity,
)
from .payloads import WorkflowTaskPayloadContract


class WorkflowTaskPortKind(StrWireEnum):
    OWNER_VALUE = "OWNER_VALUE"
    EVIDENCE = "EVIDENCE"

    def __reduce__(self) -> NoReturn:
        reject_candidate_pickle(self)

    def __reduce_ex__(self, protocol: object) -> NoReturn:
        reject_candidate_pickle(self)


class WorkflowTaskRouteKind(StrWireEnum):
    PURE_ATOMIC = "PURE_ATOMIC"
    EFFECTFUL_ATOMIC = "EFFECTFUL_ATOMIC"
    WORKFLOW_BACKED = "WORKFLOW_BACKED"

    def __reduce__(self) -> NoReturn:
        reject_candidate_pickle(self)

    def __reduce_ex__(self, protocol: object) -> NoReturn:
        reject_candidate_pickle(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskPortDeclaration(CandidateNoPickle):
    identity: WorkflowTaskPortDeclarationIdentity = field(init=False)
    role: str
    kind: WorkflowTaskPortKind
    payload_contract: WorkflowTaskPayloadContract
    minimum_count: int
    maximum_count: int
    allow_repeated_payload_reference: bool
    contract_version: str

    def __post_init__(self) -> None:
        validate_role(self.role, "role")
        if type(self.kind) is not WorkflowTaskPortKind:
            raise TypeError("kind must be WorkflowTaskPortKind")
        if type(self.payload_contract) is not WorkflowTaskPayloadContract:
            raise TypeError("payload_contract must be WorkflowTaskPayloadContract")
        minimum = validate_count(self.minimum_count, "minimum_count")
        maximum = validate_count(self.maximum_count, "maximum_count")
        if maximum == 0 or minimum > maximum:
            raise ValueError("port count bounds are invalid")
        validate_exact_bool(
            self.allow_repeated_payload_reference,
            "allow_repeated_payload_reference",
        )
        validate_contract_version(self.contract_version)
        semantic = port_declaration_identity_bytes(
            role=self.role,
            kind=self.kind.value,
            payload_contract_identity=self.payload_contract.identity.value,
            minimum_count=self.minimum_count,
            maximum_count=self.maximum_count,
            allow_repeated_payload_reference=self.allow_repeated_payload_reference,
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskPortDeclarationIdentity(
                content_identity_value(TASK_PORT_DECLARATION_PREFIX, semantic)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskRoute(CandidateNoPickle):
    identity: WorkflowTaskRouteIdentity = field(init=False)
    action_contract_identity: WorkflowTaskActionContractIdentity
    input_roles: tuple[str, ...]
    output_roles: tuple[str, ...]
    evidence_roles: tuple[str, ...]
    contract_version: str

    def __post_init__(self) -> None:
        if (
            type(self.action_contract_identity)
            is not WorkflowTaskActionContractIdentity
        ):
            raise TypeError(
                "action_contract_identity must be WorkflowTaskActionContractIdentity"
            )
        validate_role_tuple(self.input_roles, "input_roles")
        validate_role_tuple(self.output_roles, "output_roles")
        validate_role_tuple(self.evidence_roles, "evidence_roles")
        validate_contract_version(self.contract_version)
        semantic = pure_task_route_identity_bytes(
            action_contract_identity=self.action_contract_identity.value,
            input_roles=self.input_roles,
            output_roles=self.output_roles,
            evidence_roles=self.evidence_roles,
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskRouteIdentity(
                content_identity_value(TASK_ROUTE_PREFIX, semantic)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulTaskRoute(CandidateNoPickle):
    identity: WorkflowTaskRouteIdentity = field(init=False)
    lifecycle_contract_identity: WorkflowEffectLifecycleContractIdentity
    request_roles: tuple[str, ...]
    result_roles: tuple[str, ...]
    evidence_roles: tuple[str, ...]
    contract_version: str

    def __post_init__(self) -> None:
        if (
            type(self.lifecycle_contract_identity)
            is not WorkflowEffectLifecycleContractIdentity
        ):
            raise TypeError(
                "lifecycle_contract_identity must be "
                "WorkflowEffectLifecycleContractIdentity"
            )
        validate_role_tuple(self.request_roles, "request_roles")
        validate_role_tuple(self.result_roles, "result_roles")
        validate_role_tuple(self.evidence_roles, "evidence_roles")
        validate_contract_version(self.contract_version)
        semantic = effectful_task_route_identity_bytes(
            lifecycle_contract_identity=self.lifecycle_contract_identity.value,
            request_roles=self.request_roles,
            result_roles=self.result_roles,
            evidence_roles=self.evidence_roles,
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskRouteIdentity(
                content_identity_value(TASK_ROUTE_PREFIX, semantic)
            ),
        )


_DEFINITION_TYPES_READY = False


class WorkflowTaskDefinition(CandidateNoPickle, ABC):
    """Nominal closed base for exact atomic and composite definitions."""

    __slots__ = ()
    definition_identity: WorkflowTaskDefinitionIdentity
    revision_identity: WorkflowTaskDefinitionRevisionIdentity
    contract_version: str

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if _DEFINITION_TYPES_READY:
            raise TypeError("WorkflowTaskDefinition variants are closed")

    @classmethod
    @abstractmethod
    def _definition_variant(cls) -> str:
        """Return the private exact variant discriminant."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskInstanceDeclaration(CandidateNoPickle):
    identity: WorkflowTaskInstanceIdentity = field(init=False)
    task_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    contract_version: str

    def __init__(
        self,
        *,
        containing_definition_identity: WorkflowTaskDefinitionIdentity,
        instance_ordinal: int,
        task_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity,
        contract_version: str,
    ) -> None:
        _require_exact_type(
            containing_definition_identity,
            WorkflowTaskDefinitionIdentity,
            "containing_definition_identity",
        )
        validate_ordinal(instance_ordinal, "instance_ordinal")
        _require_exact_type(
            task_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "task_definition_revision_identity",
        )
        validate_contract_version(contract_version)
        semantic = task_instance_identity_bytes(
            containing_definition_identity=containing_definition_identity.value,
            instance_ordinal=instance_ordinal,
            task_definition_revision_identity=task_definition_revision_identity.value,
            contract_version=contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskInstanceIdentity(
                content_identity_value(TASK_INSTANCE_PREFIX, semantic)
            ),
        )
        object.__setattr__(
            self,
            "task_definition_revision_identity",
            task_definition_revision_identity,
        )
        object.__setattr__(self, "contract_version", contract_version)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskConnection(CandidateNoPickle):
    identity: WorkflowTaskConnectionIdentity = field(init=False)
    producer_task_instance_identity: WorkflowTaskInstanceIdentity
    producer_output_role: str
    producer_output_ordinal: int
    consumer_task_instance_identity: WorkflowTaskInstanceIdentity
    consumer_input_role: str
    consumer_input_ordinal: int
    contract_version: str

    def __init__(
        self,
        *,
        containing_definition_identity: WorkflowTaskDefinitionIdentity,
        producer_task_instance_identity: WorkflowTaskInstanceIdentity,
        producer_output_role: str,
        producer_output_ordinal: int,
        consumer_task_instance_identity: WorkflowTaskInstanceIdentity,
        consumer_input_role: str,
        consumer_input_ordinal: int,
        contract_version: str,
    ) -> None:
        _require_exact_type(
            containing_definition_identity,
            WorkflowTaskDefinitionIdentity,
            "containing_definition_identity",
        )
        _require_exact_type(
            producer_task_instance_identity,
            WorkflowTaskInstanceIdentity,
            "producer_task_instance_identity",
        )
        validate_role(producer_output_role, "producer_output_role")
        validate_ordinal(producer_output_ordinal, "producer_output_ordinal")
        _require_exact_type(
            consumer_task_instance_identity,
            WorkflowTaskInstanceIdentity,
            "consumer_task_instance_identity",
        )
        validate_role(consumer_input_role, "consumer_input_role")
        validate_ordinal(consumer_input_ordinal, "consumer_input_ordinal")
        validate_contract_version(contract_version)
        semantic = task_connection_identity_bytes(
            containing_definition_identity=containing_definition_identity.value,
            producer_task_instance_identity=producer_task_instance_identity.value,
            producer_output_role=producer_output_role,
            producer_output_ordinal=producer_output_ordinal,
            consumer_task_instance_identity=consumer_task_instance_identity.value,
            consumer_input_role=consumer_input_role,
            consumer_input_ordinal=consumer_input_ordinal,
            contract_version=contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskConnectionIdentity(
                content_identity_value(TASK_CONNECTION_PREFIX, semantic)
            ),
        )
        object.__setattr__(
            self,
            "producer_task_instance_identity",
            producer_task_instance_identity,
        )
        object.__setattr__(self, "producer_output_role", producer_output_role)
        object.__setattr__(self, "producer_output_ordinal", producer_output_ordinal)
        object.__setattr__(
            self,
            "consumer_task_instance_identity",
            consumer_task_instance_identity,
        )
        object.__setattr__(self, "consumer_input_role", consumer_input_role)
        object.__setattr__(self, "consumer_input_ordinal", consumer_input_ordinal)
        object.__setattr__(self, "contract_version", contract_version)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowInputMapping(CandidateNoPickle):
    identity: WorkflowInputMappingIdentity = field(init=False)
    workflow_input_role: str
    workflow_input_ordinal: int
    consumer_task_instance_identity: WorkflowTaskInstanceIdentity
    consumer_input_role: str
    consumer_input_ordinal: int
    contract_version: str

    def __init__(
        self,
        *,
        containing_definition_identity: WorkflowTaskDefinitionIdentity,
        workflow_input_role: str,
        workflow_input_ordinal: int,
        consumer_task_instance_identity: WorkflowTaskInstanceIdentity,
        consumer_input_role: str,
        consumer_input_ordinal: int,
        contract_version: str,
    ) -> None:
        _require_exact_type(
            containing_definition_identity,
            WorkflowTaskDefinitionIdentity,
            "containing_definition_identity",
        )
        validate_role(workflow_input_role, "workflow_input_role")
        validate_ordinal(workflow_input_ordinal, "workflow_input_ordinal")
        _require_exact_type(
            consumer_task_instance_identity,
            WorkflowTaskInstanceIdentity,
            "consumer_task_instance_identity",
        )
        validate_role(consumer_input_role, "consumer_input_role")
        validate_ordinal(consumer_input_ordinal, "consumer_input_ordinal")
        validate_contract_version(contract_version)
        semantic = input_mapping_identity_bytes(
            containing_definition_identity=containing_definition_identity.value,
            workflow_input_role=workflow_input_role,
            workflow_input_ordinal=workflow_input_ordinal,
            consumer_task_instance_identity=consumer_task_instance_identity.value,
            consumer_input_role=consumer_input_role,
            consumer_input_ordinal=consumer_input_ordinal,
            contract_version=contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowInputMappingIdentity(
                content_identity_value(INPUT_MAPPING_PREFIX, semantic)
            ),
        )
        object.__setattr__(self, "workflow_input_role", workflow_input_role)
        object.__setattr__(self, "workflow_input_ordinal", workflow_input_ordinal)
        object.__setattr__(
            self,
            "consumer_task_instance_identity",
            consumer_task_instance_identity,
        )
        object.__setattr__(self, "consumer_input_role", consumer_input_role)
        object.__setattr__(self, "consumer_input_ordinal", consumer_input_ordinal)
        object.__setattr__(self, "contract_version", contract_version)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExportMapping(CandidateNoPickle):
    identity: WorkflowExportMappingIdentity = field(init=False)
    producer_task_instance_identity: WorkflowTaskInstanceIdentity
    producer_output_role: str
    producer_output_ordinal: int
    workflow_output_role: str
    workflow_output_ordinal: int
    contract_version: str

    def __init__(
        self,
        *,
        containing_definition_identity: WorkflowTaskDefinitionIdentity,
        producer_task_instance_identity: WorkflowTaskInstanceIdentity,
        producer_output_role: str,
        producer_output_ordinal: int,
        workflow_output_role: str,
        workflow_output_ordinal: int,
        contract_version: str,
    ) -> None:
        _require_exact_type(
            containing_definition_identity,
            WorkflowTaskDefinitionIdentity,
            "containing_definition_identity",
        )
        _require_exact_type(
            producer_task_instance_identity,
            WorkflowTaskInstanceIdentity,
            "producer_task_instance_identity",
        )
        validate_role(producer_output_role, "producer_output_role")
        validate_ordinal(producer_output_ordinal, "producer_output_ordinal")
        validate_role(workflow_output_role, "workflow_output_role")
        validate_ordinal(workflow_output_ordinal, "workflow_output_ordinal")
        validate_contract_version(contract_version)
        semantic = export_mapping_identity_bytes(
            containing_definition_identity=containing_definition_identity.value,
            producer_task_instance_identity=producer_task_instance_identity.value,
            producer_output_role=producer_output_role,
            producer_output_ordinal=producer_output_ordinal,
            workflow_output_role=workflow_output_role,
            workflow_output_ordinal=workflow_output_ordinal,
            contract_version=contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowExportMappingIdentity(
                content_identity_value(EXPORT_MAPPING_PREFIX, semantic)
            ),
        )
        object.__setattr__(
            self,
            "producer_task_instance_identity",
            producer_task_instance_identity,
        )
        object.__setattr__(self, "producer_output_role", producer_output_role)
        object.__setattr__(self, "producer_output_ordinal", producer_output_ordinal)
        object.__setattr__(self, "workflow_output_role", workflow_output_role)
        object.__setattr__(self, "workflow_output_ordinal", workflow_output_ordinal)
        object.__setattr__(self, "contract_version", contract_version)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowAtomicTaskDefinition(WorkflowTaskDefinition):
    definition_identity: WorkflowTaskDefinitionIdentity
    revision_identity: WorkflowTaskDefinitionRevisionIdentity = field(init=False)
    input_ports: tuple[WorkflowTaskPortDeclaration, ...]
    output_ports: tuple[WorkflowTaskPortDeclaration, ...]
    route_kind: WorkflowTaskRouteKind = field(init=False)
    route: WorkflowPureTaskRoute | WorkflowEffectfulTaskRoute
    contract_version: str

    @classmethod
    def _definition_variant(cls) -> str:
        return "ATOMIC_TASK"

    def __post_init__(self) -> None:
        _require_exact_type(
            self.definition_identity,
            WorkflowTaskDefinitionIdentity,
            "definition_identity",
        )
        input_ports = _validate_ports(self.input_ports, "input_ports")
        output_ports = _validate_ports(self.output_ports, "output_ports")
        validate_contract_version(self.contract_version)
        if type(self.route) is WorkflowPureTaskRoute:
            route_kind = WorkflowTaskRouteKind.PURE_ATOMIC
            input_roles = self.route.input_roles
            owner_roles = self.route.output_roles
        elif type(self.route) is WorkflowEffectfulTaskRoute:
            route_kind = WorkflowTaskRouteKind.EFFECTFUL_ATOMIC
            input_roles = self.route.request_roles
            owner_roles = self.route.result_roles
        else:
            raise TypeError("route must be an exact atomic Task route")
        if self.route.contract_version != self.contract_version:
            raise ValueError("route contract version differs from definition")
        declared_inputs = tuple(port.role for port in input_ports)
        owner_outputs = tuple(
            port.role
            for port in output_ports
            if port.kind is WorkflowTaskPortKind.OWNER_VALUE
        )
        evidence_outputs = tuple(
            port.role
            for port in output_ports
            if port.kind is WorkflowTaskPortKind.EVIDENCE
        )
        if input_roles != declared_inputs:
            raise ValueError("route input roles do not cover declared inputs")
        if owner_roles != owner_outputs:
            raise ValueError("route owner-value roles do not cover outputs")
        if self.route.evidence_roles != evidence_outputs:
            raise ValueError("route evidence roles do not cover outputs")
        object.__setattr__(self, "route_kind", route_kind)
        semantic = atomic_definition_revision_bytes(
            definition_identity=self.definition_identity.value,
            input_port_identities=tuple(port.identity.value for port in input_ports),
            output_port_identities=tuple(port.identity.value for port in output_ports),
            route_kind=route_kind.value,
            route_identity=self.route.identity.value,
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "revision_identity",
            WorkflowTaskDefinitionRevisionIdentity(
                content_identity_value(TASK_DEFINITION_REVISION_PREFIX, semantic)
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDefinition(WorkflowTaskDefinition):
    definition_identity: WorkflowTaskDefinitionIdentity
    revision_identity: WorkflowTaskDefinitionRevisionIdentity = field(init=False)
    input_ports: tuple[WorkflowTaskPortDeclaration, ...]
    output_ports: tuple[WorkflowTaskPortDeclaration, ...]
    task_instances: tuple[WorkflowTaskInstanceDeclaration, ...]
    connections: tuple[WorkflowTaskConnection, ...]
    input_mappings: tuple[WorkflowInputMapping, ...]
    export_mappings: tuple[WorkflowExportMapping, ...]
    contract_version: str

    @classmethod
    def _definition_variant(cls) -> str:
        return "WORKFLOW"

    def __post_init__(self) -> None:
        _require_exact_type(
            self.definition_identity,
            WorkflowTaskDefinitionIdentity,
            "definition_identity",
        )
        input_ports = _validate_ports(self.input_ports, "input_ports")
        output_ports = _validate_ports(self.output_ports, "output_ports")
        validate_contract_version(self.contract_version)
        instances = require_exact_tuple(
            self.task_instances,
            item_type=WorkflowTaskInstanceDeclaration,
            label="task_instances",
            maximum=MAX_COMPOSITION_ITEMS,
        )
        require_unique(instances, "task_instances", key=lambda item: item.identity)
        for ordinal, instance in enumerate(instances):
            expected = _task_instance_identity(
                self.definition_identity,
                ordinal,
                instance.task_definition_revision_identity,
                self.contract_version,
            )
            if instance.identity != expected:
                raise ValueError("Task instance identity differs from tuple context")
        connections = _validate_contextual_tuple(
            self.connections,
            item_type=WorkflowTaskConnection,
            label="connections",
            definition_identity=self.definition_identity,
            contract_version=self.contract_version,
        )
        input_mappings = _validate_contextual_tuple(
            self.input_mappings,
            item_type=WorkflowInputMapping,
            label="input_mappings",
            definition_identity=self.definition_identity,
            contract_version=self.contract_version,
        )
        export_mappings = _validate_contextual_tuple(
            self.export_mappings,
            item_type=WorkflowExportMapping,
            label="export_mappings",
            definition_identity=self.definition_identity,
            contract_version=self.contract_version,
        )
        instance_identities = {instance.identity for instance in instances}
        _validate_local_references(
            connections,
            input_mappings,
            export_mappings,
            instance_identities,
        )
        _validate_endpoint_collisions(connections, input_mappings, export_mappings)
        semantic = workflow_definition_revision_bytes(
            definition_identity=self.definition_identity.value,
            input_port_identities=tuple(port.identity.value for port in input_ports),
            output_port_identities=tuple(port.identity.value for port in output_ports),
            task_instance_identities=tuple(
                instance.identity.value for instance in instances
            ),
            connection_identities=tuple(item.identity.value for item in connections),
            input_mapping_identities=tuple(
                item.identity.value for item in input_mappings
            ),
            export_mapping_identities=tuple(
                item.identity.value for item in export_mappings
            ),
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "revision_identity",
            WorkflowTaskDefinitionRevisionIdentity(
                content_identity_value(TASK_DEFINITION_REVISION_PREFIX, semantic)
            ),
        )


_DEFINITION_TYPES_READY = True


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDefinitionClosure(CandidateNoPickle):
    identity: WorkflowDefinitionClosureIdentity = field(init=False)
    root_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    definitions: tuple[WorkflowTaskDefinition, ...]
    contract_version: str

    def __post_init__(self) -> None:
        _require_exact_type(
            self.root_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "root_definition_revision_identity",
        )
        validate_contract_version(self.contract_version)
        if type(self.definitions) is not tuple:
            raise TypeError("definitions must be a tuple")
        if len(self.definitions) > MAX_COMPOSITION_ITEMS:
            raise ValueError(f"definitions exceeds {MAX_COMPOSITION_ITEMS} entries")
        if any(
            type(item) not in {WorkflowAtomicTaskDefinition, WorkflowDefinition}
            for item in self.definitions
        ):
            raise TypeError("definitions contains an invalid definition variant")
        definitions = self.definitions
        if any(item.contract_version != self.contract_version for item in definitions):
            raise ValueError("definition contract version differs from closure")
        require_unique(
            definitions,
            "definitions",
            key=lambda item: item.revision_identity,
        )
        require_sorted(
            definitions,
            key=lambda item: item.revision_identity.value.encode("ascii"),
            label="definitions",
        )
        by_revision = {item.revision_identity: item for item in definitions}
        if self.root_definition_revision_identity not in by_revision:
            raise ValueError("definition closure does not contain its root")
        reached: set[WorkflowTaskDefinitionRevisionIdentity] = set()
        visiting: set[WorkflowTaskDefinitionRevisionIdentity] = set()
        stack: list[tuple[WorkflowTaskDefinitionRevisionIdentity, bool]] = [
            (self.root_definition_revision_identity, False)
        ]
        while stack:
            revision, exiting = stack.pop()
            if exiting:
                visiting.remove(revision)
                reached.add(revision)
                continue
            if revision in visiting:
                raise ValueError("definition closure contains a reference cycle")
            if revision in reached:
                continue
            definition = by_revision.get(revision)
            if definition is None:
                raise ValueError("definition closure is incomplete")
            visiting.add(revision)
            stack.append((revision, True))
            if type(definition) is WorkflowDefinition:
                stack.extend(
                    (
                        instance.task_definition_revision_identity,
                        False,
                    )
                    for instance in reversed(definition.task_instances)
                )
        if reached != set(by_revision):
            raise ValueError("definition closure contains an extra definition")
        semantic = definition_closure_identity_bytes(
            root_definition_revision_identity=(
                self.root_definition_revision_identity.value
            ),
            definition_revision_identities=tuple(
                item.revision_identity.value for item in definitions
            ),
            contract_version=self.contract_version,
        )
        object.__setattr__(
            self,
            "identity",
            WorkflowDefinitionClosureIdentity(
                content_identity_value(DEFINITION_CLOSURE_PREFIX, semantic)
            ),
        )


def _require_exact_type(value: object, expected: type[object], label: str) -> None:
    if type(value) is not expected:
        raise TypeError(f"{label} must be {expected.__name__}")


def _validate_ports(
    value: object,
    label: str,
) -> tuple[WorkflowTaskPortDeclaration, ...]:
    ports = require_exact_tuple(
        value,
        item_type=WorkflowTaskPortDeclaration,
        label=label,
        maximum=MAX_PORTS_OR_ROLES,
    )
    require_unique(ports, label, key=lambda item: item.role)
    require_sorted(
        ports,
        key=lambda item: item.role.encode("ascii"),
        label=label,
    )
    return ports


def _task_instance_identity(
    definition_identity: WorkflowTaskDefinitionIdentity,
    ordinal: int,
    revision_identity: WorkflowTaskDefinitionRevisionIdentity,
    contract_version: str,
) -> WorkflowTaskInstanceIdentity:
    semantic = task_instance_identity_bytes(
        containing_definition_identity=definition_identity.value,
        instance_ordinal=ordinal,
        task_definition_revision_identity=revision_identity.value,
        contract_version=contract_version,
    )
    return WorkflowTaskInstanceIdentity(
        content_identity_value(TASK_INSTANCE_PREFIX, semantic)
    )


def _validate_contextual_tuple[
    ContextualT: (WorkflowTaskConnection, WorkflowInputMapping, WorkflowExportMapping)
](
    value: object,
    *,
    item_type: type[ContextualT],
    label: str,
    definition_identity: WorkflowTaskDefinitionIdentity,
    contract_version: str,
) -> tuple[ContextualT, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(value) > MAX_COMPOSITION_ITEMS:
        raise ValueError(f"{label} exceeds {MAX_COMPOSITION_ITEMS} entries")
    if any(type(item) is not item_type for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    require_unique(value, label, key=lambda item: item.identity)
    require_sorted(
        value,
        key=lambda item: item.identity.value.encode("ascii"),
        label=label,
    )
    for item in value:
        expected = _contextual_identity(item, definition_identity, contract_version)
        if item.identity != expected:
            raise ValueError(f"{label} identity differs from containing definition")
    return value


def _contextual_identity(
    value: WorkflowTaskConnection | WorkflowInputMapping | WorkflowExportMapping,
    definition_identity: WorkflowTaskDefinitionIdentity,
    contract_version: str,
) -> (
    WorkflowTaskConnectionIdentity
    | WorkflowInputMappingIdentity
    | WorkflowExportMappingIdentity
):
    if type(value) is WorkflowTaskConnection:
        semantic = task_connection_identity_bytes(
            containing_definition_identity=definition_identity.value,
            producer_task_instance_identity=value.producer_task_instance_identity.value,
            producer_output_role=value.producer_output_role,
            producer_output_ordinal=value.producer_output_ordinal,
            consumer_task_instance_identity=value.consumer_task_instance_identity.value,
            consumer_input_role=value.consumer_input_role,
            consumer_input_ordinal=value.consumer_input_ordinal,
            contract_version=contract_version,
        )
        return WorkflowTaskConnectionIdentity(
            content_identity_value(TASK_CONNECTION_PREFIX, semantic)
        )
    if type(value) is WorkflowInputMapping:
        semantic = input_mapping_identity_bytes(
            containing_definition_identity=definition_identity.value,
            workflow_input_role=value.workflow_input_role,
            workflow_input_ordinal=value.workflow_input_ordinal,
            consumer_task_instance_identity=value.consumer_task_instance_identity.value,
            consumer_input_role=value.consumer_input_role,
            consumer_input_ordinal=value.consumer_input_ordinal,
            contract_version=contract_version,
        )
        return WorkflowInputMappingIdentity(
            content_identity_value(INPUT_MAPPING_PREFIX, semantic)
        )
    if type(value) is WorkflowExportMapping:
        semantic = export_mapping_identity_bytes(
            containing_definition_identity=definition_identity.value,
            producer_task_instance_identity=value.producer_task_instance_identity.value,
            producer_output_role=value.producer_output_role,
            producer_output_ordinal=value.producer_output_ordinal,
            workflow_output_role=value.workflow_output_role,
            workflow_output_ordinal=value.workflow_output_ordinal,
            contract_version=contract_version,
        )
        return WorkflowExportMappingIdentity(
            content_identity_value(EXPORT_MAPPING_PREFIX, semantic)
        )
    raise TypeError("unsupported contextual record")


def _validate_local_references(
    connections: tuple[WorkflowTaskConnection, ...],
    input_mappings: tuple[WorkflowInputMapping, ...],
    export_mappings: tuple[WorkflowExportMapping, ...],
    instance_identities: set[WorkflowTaskInstanceIdentity],
) -> None:
    for connection in connections:
        if (
            connection.producer_task_instance_identity not in instance_identities
            or connection.consumer_task_instance_identity not in instance_identities
        ):
            raise ValueError("connection references an unknown Task instance")
    for input_mapping in input_mappings:
        if input_mapping.consumer_task_instance_identity not in instance_identities:
            raise ValueError("input mapping references an unknown Task instance")
    for export_mapping in export_mappings:
        if export_mapping.producer_task_instance_identity not in instance_identities:
            raise ValueError("export mapping references an unknown Task instance")


def _validate_endpoint_collisions(
    connections: tuple[WorkflowTaskConnection, ...],
    input_mappings: tuple[WorkflowInputMapping, ...],
    export_mappings: tuple[WorkflowExportMapping, ...],
) -> None:
    consumer_targets = [
        (
            item.consumer_task_instance_identity,
            item.consumer_input_role,
            item.consumer_input_ordinal,
        )
        for item in connections
    ] + [
        (
            item.consumer_task_instance_identity,
            item.consumer_input_role,
            item.consumer_input_ordinal,
        )
        for item in input_mappings
    ]
    if len(consumer_targets) != len(set(consumer_targets)):
        raise ValueError("consumer input endpoint has multiple sources")
    workflow_outputs = [
        (item.workflow_output_role, item.workflow_output_ordinal)
        for item in export_mappings
    ]
    if len(workflow_outputs) != len(set(workflow_outputs)):
        raise ValueError("Workflow output endpoint has multiple sources")


__all__: tuple[str, ...] = ()
