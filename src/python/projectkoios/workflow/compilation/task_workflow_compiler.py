"""Deterministic, non-executing Task/Workflow plan compiler candidate."""

from __future__ import annotations

from collections import defaultdict
from typing import cast

from projectkoios.workflow_sdk.definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowDefinitionClosure,
    WorkflowPureTaskRoute,
    WorkflowTaskDefinition,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
    WorkflowTaskRouteKind,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowCpnPlaceIdentity,
    WorkflowCpnTransitionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInstanceIdentity,
    WorkflowTaskPortDeclarationIdentity,
)

from ._task_workflow_plan_serialization import (
    CPN_PLACE_PREFIX,
    CPN_TRANSITION_PREFIX,
    canonical_flat_cpn_bytes,
    content_identity_value,
    cpn_place_identity_bytes,
    cpn_transition_identity_bytes,
)
from ._task_workflow_plan_validation import (
    MAX_PLAN_ITEMS,
    MAX_WORKFLOW_BACKED_OUTPUT_COUNT,
    require_exact_tuple,
    require_exact_type,
    validate_workflow_expansion_bounds,
)
from ._task_workflow_plan_validation import (
    validate_pure_compatibility as _validate_pure_compatibility,
)
from .task_workflow_plan import (
    WorkflowCanonicalFlatCpnDefinition,
    WorkflowChildPlanBinding,
    WorkflowCompilerDescriptor,
    WorkflowCpnExecutionProfile,
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
    WorkflowInitialMarkingContract,
    WorkflowPayloadColorBinding,
    WorkflowPureTaskImplementationSelection,
    WorkflowTaskImplementationBinding,
    WorkflowTaskResultMapping,
    WorkflowTaskSourceMapping,
)

_CONTRACT_VERSION = "0.2.0a1"
type _Definition = WorkflowAtomicTaskDefinition | WorkflowDefinition


class WorkflowTaskPlanCompiler:
    """Compile exact declarative definitions without running owner code."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowTaskPlanCompiler is final")

    @staticmethod
    def compile(
        *,
        definition_closure: WorkflowDefinitionClosure,
        implementation_selections: tuple[
            WorkflowPureTaskImplementationSelection, ...
        ],
        cpn_execution_profile: WorkflowCpnExecutionProfile,
        compiler_descriptor: WorkflowCompilerDescriptor,
    ) -> WorkflowExecutionPlanClosure:
        require_exact_type(
            definition_closure, WorkflowDefinitionClosure, "definition_closure"
        )
        selections = require_exact_tuple(
            implementation_selections,
            item_type=WorkflowPureTaskImplementationSelection,
            label="implementation_selections",
            maximum=MAX_PLAN_ITEMS,
        )
        require_exact_type(
            cpn_execution_profile,
            WorkflowCpnExecutionProfile,
            "cpn_execution_profile",
        )
        require_exact_type(
            compiler_descriptor,
            WorkflowCompilerDescriptor,
            "compiler_descriptor",
        )
        if definition_closure.contract_version != _CONTRACT_VERSION:
            raise ValueError(
                "definition closure uses an unsupported contract version"
            )
        if cpn_execution_profile.contract_version != _CONTRACT_VERSION:
            raise ValueError("CPN profile uses an unsupported contract version")
        if compiler_descriptor.contract_version != _CONTRACT_VERSION:
            raise ValueError(
                "compiler descriptor uses an unsupported contract version"
            )

        by_revision = {
            definition.revision_identity: definition
            for definition in definition_closure.definitions
        }
        root = by_revision[definition_closure.root_definition_revision_identity]
        if type(root) is not WorkflowDefinition:
            raise TypeError(
                "definition closure root must be an exact WorkflowDefinition"
            )

        expected_instances = _pure_instances(
            definition_closure.definitions, by_revision
        )
        selection_by_instance = _validate_selections(
            selections, expected_instances
        )
        workflows: tuple[WorkflowDefinition, ...] = tuple(
            definition
            for definition in definition_closure.definitions
            if type(definition) is WorkflowDefinition
        )
        compiled: dict[
            WorkflowTaskDefinitionRevisionIdentity, WorkflowExecutionPlan
        ] = {}
        remaining = {
            workflow.revision_identity: workflow for workflow in workflows
        }
        while remaining:
            ready = tuple(
                sorted(
                    (
                        workflow
                        for workflow in remaining.values()
                        if all(
                            type(
                                by_revision[
                                    instance.task_definition_revision_identity
                                ]
                            )
                            is not WorkflowDefinition
                            or instance.task_definition_revision_identity
                            in compiled
                            for instance in workflow.task_instances
                        )
                    ),
                    key=lambda item: item.revision_identity.value.encode(
                        "ascii"
                    ),
                )
            )
            if not ready:
                raise ValueError(
                    "Workflow definition references contain a cycle"
                )
            for workflow in ready:
                local_closure = _child_rooted_closure(workflow, by_revision)
                compiled[workflow.revision_identity] = _compile_workflow(
                    workflow=workflow,
                    definition_closure=local_closure,
                    by_revision=by_revision,
                    selection_by_instance=selection_by_instance,
                    compiled_children=compiled,
                    profile=cpn_execution_profile,
                    compiler_descriptor=compiler_descriptor,
                )
                del remaining[workflow.revision_identity]

        root_plan = compiled[root.revision_identity]
        plans = tuple(
            sorted(
                compiled.values(),
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
        return WorkflowExecutionPlanClosure(
            root_execution_plan_identity=root_plan.identity,
            plans=plans,
            contract_version=_CONTRACT_VERSION,
        )


def _pure_instances(
    definitions: tuple[WorkflowTaskDefinition, ...],
    by_revision: dict[
        WorkflowTaskDefinitionRevisionIdentity, WorkflowTaskDefinition
    ],
) -> dict[WorkflowTaskInstanceIdentity, WorkflowAtomicTaskDefinition]:
    result: dict[
        WorkflowTaskInstanceIdentity, WorkflowAtomicTaskDefinition
    ] = {}
    for definition in definitions:
        if type(definition) is not WorkflowDefinition:
            continue
        for instance in definition.task_instances:
            referenced = by_revision[instance.task_definition_revision_identity]
            if type(referenced) is WorkflowAtomicTaskDefinition:
                if (
                    referenced.route_kind
                    is WorkflowTaskRouteKind.EFFECTFUL_ATOMIC
                ):
                    raise NotImplementedError(
                        "effectful atomic Task compilation is unsupported"
                    )
                result[instance.identity] = referenced
    return result


def _validate_selections(
    selections: tuple[WorkflowPureTaskImplementationSelection, ...],
    expected: dict[WorkflowTaskInstanceIdentity, WorkflowAtomicTaskDefinition],
) -> dict[
    WorkflowTaskInstanceIdentity, WorkflowPureTaskImplementationSelection
]:
    keys = tuple(selection.task_instance_identity for selection in selections)
    if len(keys) != len(set(keys)):
        raise ValueError(
            "implementation selections contain a duplicate Task instance"
        )
    if keys != tuple(sorted(keys, key=lambda item: item.value.encode("ascii"))):
        raise ValueError("implementation selections are not identity ordered")
    if set(keys) != set(expected):
        raise ValueError(
            "implementation selections do not exactly cover pure Task instances"
        )
    result = {
        selection.task_instance_identity: selection for selection in selections
    }
    for identity, atomic in expected.items():
        _validate_pure_compatibility(atomic, result[identity].firer_descriptor)
    return result


def _child_rooted_closure(
    root: WorkflowDefinition,
    by_revision: dict[
        WorkflowTaskDefinitionRevisionIdentity, WorkflowTaskDefinition
    ],
) -> WorkflowDefinitionClosure:
    reached: set[WorkflowTaskDefinitionRevisionIdentity] = set()
    stack = [root.revision_identity]
    while stack:
        revision = stack.pop()
        if revision in reached:
            continue
        definition = by_revision.get(revision)
        if definition is None:
            raise ValueError("definition closure is incomplete")
        reached.add(revision)
        if type(definition) is WorkflowDefinition:
            stack.extend(
                instance.task_definition_revision_identity
                for instance in reversed(definition.task_instances)
            )
    definitions = tuple(
        sorted(
            (by_revision[revision] for revision in reached),
            key=lambda item: item.revision_identity.value.encode("ascii"),
        )
    )
    return WorkflowDefinitionClosure(
        root_definition_revision_identity=root.revision_identity,
        definitions=definitions,
        contract_version=_CONTRACT_VERSION,
    )


def _compile_workflow(
    *,
    workflow: WorkflowDefinition,
    definition_closure: WorkflowDefinitionClosure,
    by_revision: dict[
        WorkflowTaskDefinitionRevisionIdentity, WorkflowTaskDefinition
    ],
    selection_by_instance: dict[
        WorkflowTaskInstanceIdentity, WorkflowPureTaskImplementationSelection
    ],
    compiled_children: dict[
        WorkflowTaskDefinitionRevisionIdentity, WorkflowExecutionPlan
    ],
    profile: WorkflowCpnExecutionProfile,
    compiler_descriptor: WorkflowCompilerDescriptor,
) -> WorkflowExecutionPlan:
    validate_workflow_expansion_bounds(workflow, by_revision)
    instance_definition: dict[WorkflowTaskInstanceIdentity, _Definition] = {
        instance.identity: cast(
            _Definition,
            by_revision[instance.task_definition_revision_identity],
        )
        for instance in workflow.task_instances
    }
    _validate_graph(workflow, instance_definition)

    contextual_ports: dict[
        WorkflowTaskPortDeclarationIdentity,
        tuple[WorkflowTaskPortDeclaration, WorkflowTaskPortKind],
    ] = {}
    for port in workflow.input_ports:
        _add_contextual_port(contextual_ports, port, port.kind)
    for port in workflow.output_ports:
        _add_contextual_port(contextual_ports, port, port.kind)
    for definition in instance_definition.values():
        for port in definition.input_ports:
            _add_contextual_port(contextual_ports, port, port.kind)
        for port in definition.output_ports:
            _add_contextual_port(contextual_ports, port, port.kind)

    color_bindings = tuple(
        sorted(
            (
                WorkflowPayloadColorBinding(
                    port_declaration_identity=port.identity,
                    payload_contract_identity=port.payload_contract.identity,
                    port_kind=kind,
                    payload_reference_representation_identity=(
                        profile.payload_reference_representation_identity
                    ),
                    contract_version=_CONTRACT_VERSION,
                )
                for port, kind in contextual_ports.values()
            ),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    color_by_port = {
        binding.port_declaration_identity: binding for binding in color_bindings
    }

    place_by_key: dict[tuple[str, str, str], WorkflowCpnPlaceIdentity] = {}
    places: list[dict[str, object]] = []
    for kind, ports in (
        ("WORKFLOW_INPUT", workflow.input_ports),
        ("WORKFLOW_OUTPUT", workflow.output_ports),
    ):
        for port in ports:
            identity = _place_identity(workflow, kind, port)
            place_by_key[(kind, "", port.role)] = identity
            places.append(
                {
                    "payload_color_binding_identity": color_by_port[
                        port.identity
                    ].identity.value,
                    "place_identity": identity.value,
                    "place_kind": kind,
                    "port_declaration_identity": port.identity.value,
                }
            )

    transition_by_instance: dict[
        WorkflowTaskInstanceIdentity, WorkflowCpnTransitionIdentity
    ] = {}
    transitions: list[dict[str, object]] = []
    for instance in workflow.task_instances:
        definition = instance_definition[instance.identity]
        route_kind = (
            "PURE_ATOMIC"
            if type(definition) is WorkflowAtomicTaskDefinition
            else "WORKFLOW_BACKED"
        )
        transition = _transition_identity(
            workflow, instance.identity, definition, route_kind
        )
        transition_by_instance[instance.identity] = transition
        transitions.append(
            {
                "route_kind": route_kind,
                "task_definition_revision_identity": (
                    definition.revision_identity.value
                ),
                "task_instance_identity": instance.identity.value,
                "transition_identity": transition.value,
            }
        )
        for kind, ports in (
            ("TASK_INPUT", definition.input_ports),
            ("TASK_OUTPUT", definition.output_ports),
        ):
            for port in ports:
                identity = _place_identity(
                    workflow, kind, port, instance.identity
                )
                place_by_key[(kind, instance.identity.value, port.role)] = (
                    identity
                )
                places.append(
                    {
                        "payload_color_binding_identity": color_by_port[
                            port.identity
                        ].identity.value,
                        "place_identity": identity.value,
                        "place_kind": kind,
                        "port_declaration_identity": port.identity.value,
                        "task_instance_identity": instance.identity.value,
                    }
                )

    source_mappings = _source_mappings(
        workflow, instance_definition, place_by_key, color_by_port
    )
    result_mappings = _result_mappings(
        workflow, instance_definition, place_by_key, color_by_port
    )

    source_by_instance: dict[
        WorkflowTaskInstanceIdentity, list[WorkflowTaskSourceMapping]
    ] = defaultdict(list)
    for source_mapping in source_mappings:
        source_by_instance[
            source_mapping.consumer_task_instance_identity
        ].append(source_mapping)
    result_by_instance: dict[
        WorkflowTaskInstanceIdentity, list[WorkflowTaskResultMapping]
    ] = defaultdict(list)
    for result_mapping in result_mappings:
        result_by_instance[result_mapping.task_instance_identity].append(
            result_mapping
        )

    implementation_bindings: list[WorkflowTaskImplementationBinding] = []
    child_bindings: list[WorkflowChildPlanBinding] = []
    for instance in workflow.task_instances:
        definition = instance_definition[instance.identity]
        source_ids = tuple(
            item.identity
            for item in sorted(
                source_by_instance[instance.identity],
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
        result_ids = tuple(
            item.identity
            for item in sorted(
                result_by_instance[instance.identity],
                key=lambda item: item.identity.value.encode("ascii"),
            )
        )
        transition = transition_by_instance[instance.identity]
        if type(definition) is WorkflowAtomicTaskDefinition:
            if type(definition.route) is not WorkflowPureTaskRoute:
                raise NotImplementedError(
                    "effectful atomic Task compilation is unsupported"
                )
            selection = selection_by_instance[instance.identity]
            implementation_bindings.append(
                WorkflowTaskImplementationBinding(
                    task_instance_identity=instance.identity,
                    task_definition_revision_identity=definition.revision_identity,
                    route_identity=definition.route.identity,
                    action_contract_identity=definition.route.action_contract_identity,
                    cpn_transition_identity=transition,
                    firer_descriptor=selection.firer_descriptor,
                    integration_manifest=selection.integration_manifest,
                    source_mapping_identities=source_ids,
                    result_mapping_identities=result_ids,
                    contract_version=_CONTRACT_VERSION,
                )
            )
        else:
            child = compiled_children[definition.revision_identity]
            child_bindings.append(
                WorkflowChildPlanBinding(
                    task_instance_identity=instance.identity,
                    child_definition_revision_identity=definition.revision_identity,
                    child_execution_plan_identity=child.identity,
                    cpn_transition_identity=transition,
                    source_mapping_identities=source_ids,
                    result_mapping_identities=result_ids,
                    contract_version=_CONTRACT_VERSION,
                )
            )

    arcs = _arcs(
        workflow, instance_definition, place_by_key, transition_by_instance
    )
    canonical_bytes = canonical_flat_cpn_bytes(
        workflow_definition_revision_identity=workflow.revision_identity.value,
        places=tuple(
            sorted(
                places,
                key=lambda item: str(item["place_identity"]).encode("ascii"),
            )
        ),
        transitions=tuple(transitions),
        arcs=tuple(arcs),
        contract_version=_CONTRACT_VERSION,
    )
    canonical_cpn = WorkflowCanonicalFlatCpnDefinition(
        workflow_definition_revision_identity=workflow.revision_identity,
        representation_profile_identity=profile.definition_representation_identity,
        canonical_bytes=canonical_bytes,
        contract_version=_CONTRACT_VERSION,
    )
    initial = WorkflowInitialMarkingContract(
        workflow_input_port_identities=tuple(
            port.identity for port in workflow.input_ports
        ),
        workflow_input_place_identities=tuple(
            place_by_key[("WORKFLOW_INPUT", "", port.role)]
            for port in workflow.input_ports
        ),
        payload_color_binding_identities=tuple(
            color_by_port[port.identity].identity
            for port in workflow.input_ports
        ),
        contract_version=_CONTRACT_VERSION,
    )
    return WorkflowExecutionPlan(
        workflow_definition_revision_identity=workflow.revision_identity,
        definition_closure_identity=definition_closure.identity,
        canonical_cpn_definition=canonical_cpn,
        cpn_execution_profile=profile,
        initial_marking_contract=initial,
        payload_color_bindings=color_bindings,
        source_mappings=source_mappings,
        result_mappings=result_mappings,
        task_implementation_bindings=tuple(
            sorted(
                implementation_bindings,
                key=lambda item: item.identity.value.encode("ascii"),
            )
        ),
        child_plan_bindings=tuple(
            sorted(
                child_bindings,
                key=lambda item: item.identity.value.encode("ascii"),
            )
        ),
        compiler_descriptor=compiler_descriptor,
        contract_version=_CONTRACT_VERSION,
        definition_closure=definition_closure,
    )


def _validate_graph(
    workflow: WorkflowDefinition,
    instances: dict[WorkflowTaskInstanceIdentity, _Definition],
) -> None:
    input_counts: dict[tuple[WorkflowTaskInstanceIdentity, str], set[int]] = (
        defaultdict(set)
    )
    output_counts: dict[str, set[int]] = defaultdict(set)
    input_sources: dict[
        tuple[WorkflowTaskInstanceIdentity, str], set[tuple[object, ...]]
    ] = defaultdict(set)
    output_sources: dict[str, set[tuple[object, ...]]] = defaultdict(set)
    edges: dict[
        WorkflowTaskInstanceIdentity, set[WorkflowTaskInstanceIdentity]
    ] = defaultdict(set)
    indegree = {identity: 0 for identity in instances}
    for input_mapping in workflow.input_mappings:
        definition = instances[input_mapping.consumer_task_instance_identity]
        consumer = _port(
            definition.input_ports,
            input_mapping.consumer_input_role,
            "consumer input",
        )
        _ordinal(
            input_mapping.consumer_input_ordinal, consumer, "consumer input"
        )
        source = _port(
            workflow.input_ports,
            input_mapping.workflow_input_role,
            "Workflow input",
        )
        _ordinal(input_mapping.workflow_input_ordinal, source, "Workflow input")
        _compatible(source, consumer)
        consumer_key = (
            input_mapping.consumer_task_instance_identity,
            consumer.role,
        )
        _claim_target_ordinal(
            input_counts[consumer_key],
            input_mapping.consumer_input_ordinal,
            "consumer input",
        )
        _claim_source_endpoint(
            input_sources[consumer_key],
            (
                "WORKFLOW_INPUT",
                source.identity,
                input_mapping.workflow_input_ordinal,
            ),
            consumer,
            "consumer input",
        )
    for connection in workflow.connections:
        producer_definition = instances[
            connection.producer_task_instance_identity
        ]
        consumer_definition = instances[
            connection.consumer_task_instance_identity
        ]
        producer = _port(
            producer_definition.output_ports,
            connection.producer_output_role,
            "producer output",
        )
        consumer = _port(
            consumer_definition.input_ports,
            connection.consumer_input_role,
            "consumer input",
        )
        _ordinal(
            connection.producer_output_ordinal, producer, "producer output"
        )
        _ordinal(connection.consumer_input_ordinal, consumer, "consumer input")
        _compatible(producer, consumer)
        consumer_key = (
            connection.consumer_task_instance_identity,
            consumer.role,
        )
        _claim_target_ordinal(
            input_counts[consumer_key],
            connection.consumer_input_ordinal,
            "consumer input",
        )
        _claim_source_endpoint(
            input_sources[consumer_key],
            (
                "TASK_OUTPUT",
                connection.producer_task_instance_identity,
                producer.identity,
                connection.producer_output_ordinal,
            ),
            consumer,
            "consumer input",
        )
        if (
            connection.consumer_task_instance_identity
            not in edges[connection.producer_task_instance_identity]
        ):
            edges[connection.producer_task_instance_identity].add(
                connection.consumer_task_instance_identity
            )
            indegree[connection.consumer_task_instance_identity] += 1
    for export_mapping in workflow.export_mappings:
        definition = instances[export_mapping.producer_task_instance_identity]
        producer = _port(
            definition.output_ports,
            export_mapping.producer_output_role,
            "producer output",
        )
        target = _port(
            workflow.output_ports,
            export_mapping.workflow_output_role,
            "Workflow output",
        )
        _ordinal(
            export_mapping.producer_output_ordinal,
            producer,
            "producer output",
        )
        _ordinal(
            export_mapping.workflow_output_ordinal,
            target,
            "Workflow output",
        )
        _compatible(producer, target)
        _claim_target_ordinal(
            output_counts[target.role],
            export_mapping.workflow_output_ordinal,
            "Workflow output",
        )
        _claim_source_endpoint(
            output_sources[target.role],
            (
                "TASK_OUTPUT",
                export_mapping.producer_task_instance_identity,
                producer.identity,
                export_mapping.producer_output_ordinal,
            ),
            target,
            "Workflow output",
        )
    for node_identity, definition in instances.items():
        for port in definition.input_ports:
            _coverage(
                input_counts[(node_identity, port.role)],
                port,
                "consumer input",
            )
        if type(definition) is WorkflowDefinition:
            for port in definition.output_ports:
                if port.maximum_count > MAX_WORKFLOW_BACKED_OUTPUT_COUNT:
                    raise ValueError(
                        "Workflow-backed output exceeds the maximum-64 profile"
                    )
    for port in workflow.output_ports:
        _coverage(output_counts[port.role], port, "Workflow output")
    ready = [node for node, count in indegree.items() if count == 0]
    visited = 0
    while ready:
        node = ready.pop()
        visited += 1
        for downstream in edges[node]:
            indegree[downstream] -= 1
            if indegree[downstream] == 0:
                ready.append(downstream)
    if visited != len(instances):
        raise ValueError("Task instance graph contains a cycle")


def _source_mappings(
    workflow: WorkflowDefinition,
    definitions: dict[WorkflowTaskInstanceIdentity, _Definition],
    places: dict[tuple[str, str, str], WorkflowCpnPlaceIdentity],
    colors: dict[
        WorkflowTaskPortDeclarationIdentity, WorkflowPayloadColorBinding
    ],
) -> tuple[WorkflowTaskSourceMapping, ...]:
    result: list[WorkflowTaskSourceMapping] = []
    for input_mapping in workflow.input_mappings:
        consumer = _port(
            definitions[
                input_mapping.consumer_task_instance_identity
            ].input_ports,
            input_mapping.consumer_input_role,
            "consumer input",
        )
        result.append(
            WorkflowTaskSourceMapping(
                source_mapping_identity=input_mapping.identity,
                consumer_task_instance_identity=(
                    input_mapping.consumer_task_instance_identity
                ),
                consumer_input_port_identity=consumer.identity,
                consumer_input_ordinal=input_mapping.consumer_input_ordinal,
                source_place_identity=places[
                    (
                        "WORKFLOW_INPUT",
                        "",
                        input_mapping.workflow_input_role,
                    )
                ],
                target_place_identity=places[
                    (
                        "TASK_INPUT",
                        input_mapping.consumer_task_instance_identity.value,
                        input_mapping.consumer_input_role,
                    )
                ],
                payload_color_binding_identity=colors[
                    consumer.identity
                ].identity,
                contract_version=_CONTRACT_VERSION,
            )
        )
    for connection in workflow.connections:
        consumer = _port(
            definitions[connection.consumer_task_instance_identity].input_ports,
            connection.consumer_input_role,
            "consumer input",
        )
        result.append(
            WorkflowTaskSourceMapping(
                source_mapping_identity=connection.identity,
                consumer_task_instance_identity=(
                    connection.consumer_task_instance_identity
                ),
                consumer_input_port_identity=consumer.identity,
                consumer_input_ordinal=connection.consumer_input_ordinal,
                source_place_identity=places[
                    (
                        "TASK_OUTPUT",
                        connection.producer_task_instance_identity.value,
                        connection.producer_output_role,
                    )
                ],
                target_place_identity=places[
                    (
                        "TASK_INPUT",
                        connection.consumer_task_instance_identity.value,
                        connection.consumer_input_role,
                    )
                ],
                payload_color_binding_identity=colors[
                    consumer.identity
                ].identity,
                contract_version=_CONTRACT_VERSION,
            )
        )
    if len(result) > MAX_PLAN_ITEMS:
        raise ValueError("source mappings exceed 4,096 entries")
    return tuple(
        sorted(result, key=lambda item: item.identity.value.encode("ascii"))
    )


def _result_mappings(
    workflow: WorkflowDefinition,
    definitions: dict[WorkflowTaskInstanceIdentity, _Definition],
    places: dict[tuple[str, str, str], WorkflowCpnPlaceIdentity],
    colors: dict[
        WorkflowTaskPortDeclarationIdentity, WorkflowPayloadColorBinding
    ],
) -> tuple[WorkflowTaskResultMapping, ...]:
    result: list[WorkflowTaskResultMapping] = []
    for instance in workflow.task_instances:
        definition = definitions[instance.identity]
        for port in definition.output_ports:
            for ordinal in range(port.maximum_count):
                connections = tuple(
                    sorted(
                        (
                            item.identity
                            for item in workflow.connections
                            if item.producer_task_instance_identity
                            == instance.identity
                            and item.producer_output_role == port.role
                            and item.producer_output_ordinal == ordinal
                        ),
                        key=lambda item: item.value.encode("ascii"),
                    )
                )
                exports = tuple(
                    sorted(
                        (
                            item.identity
                            for item in workflow.export_mappings
                            if item.producer_task_instance_identity
                            == instance.identity
                            and item.producer_output_role == port.role
                            and item.producer_output_ordinal == ordinal
                        ),
                        key=lambda item: item.value.encode("ascii"),
                    )
                )
                result.append(
                    WorkflowTaskResultMapping(
                        task_instance_identity=instance.identity,
                        output_port_identity=port.identity,
                        output_ordinal=ordinal,
                        source_place_identity=places[
                            ("TASK_OUTPUT", instance.identity.value, port.role)
                        ],
                        consumer_connection_identities=connections,
                        export_mapping_identities=exports,
                        payload_color_binding_identity=colors[
                            port.identity
                        ].identity,
                        contract_version=_CONTRACT_VERSION,
                    )
                )
                if len(result) > MAX_PLAN_ITEMS:
                    raise ValueError("result mappings exceed 4,096 entries")
    return tuple(
        sorted(result, key=lambda item: item.identity.value.encode("ascii"))
    )


def _arcs(
    workflow: WorkflowDefinition,
    definitions: dict[WorkflowTaskInstanceIdentity, _Definition],
    places: dict[tuple[str, str, str], WorkflowCpnPlaceIdentity],
    transitions: dict[
        WorkflowTaskInstanceIdentity, WorkflowCpnTransitionIdentity
    ],
) -> list[dict[str, object]]:
    arcs: list[dict[str, object]] = []
    for input_mapping in workflow.input_mappings:
        arcs.append(
            {
                "arc_kind": "WORKFLOW_INPUT_MAPPING",
                "mapping_identity": input_mapping.identity.value,
                "source_place_identity": places[
                    (
                        "WORKFLOW_INPUT",
                        "",
                        input_mapping.workflow_input_role,
                    )
                ].value,
                "target_place_identity": places[
                    (
                        "TASK_INPUT",
                        input_mapping.consumer_task_instance_identity.value,
                        input_mapping.consumer_input_role,
                    )
                ].value,
            }
        )
    for instance in workflow.task_instances:
        definition = definitions[instance.identity]
        for port in definition.input_ports:
            arcs.append(
                {
                    "arc_kind": "TASK_ROUTE_INPUT",
                    "port_declaration_identity": port.identity.value,
                    "source_place_identity": places[
                        ("TASK_INPUT", instance.identity.value, port.role)
                    ].value,
                    "target_transition_identity": transitions[
                        instance.identity
                    ].value,
                }
            )
        for port in definition.output_ports:
            arcs.append(
                {
                    "arc_kind": "TASK_ROUTE_OUTPUT",
                    "port_declaration_identity": port.identity.value,
                    "source_transition_identity": transitions[
                        instance.identity
                    ].value,
                    "target_place_identity": places[
                        ("TASK_OUTPUT", instance.identity.value, port.role)
                    ].value,
                }
            )
    for connection in workflow.connections:
        arcs.append(
            {
                "arc_kind": "TASK_CONNECTION",
                "mapping_identity": connection.identity.value,
                "source_place_identity": places[
                    (
                        "TASK_OUTPUT",
                        connection.producer_task_instance_identity.value,
                        connection.producer_output_role,
                    )
                ].value,
                "target_place_identity": places[
                    (
                        "TASK_INPUT",
                        connection.consumer_task_instance_identity.value,
                        connection.consumer_input_role,
                    )
                ].value,
            }
        )
    for export_mapping in workflow.export_mappings:
        arcs.append(
            {
                "arc_kind": "WORKFLOW_EXPORT_MAPPING",
                "mapping_identity": export_mapping.identity.value,
                "source_place_identity": places[
                    (
                        "TASK_OUTPUT",
                        export_mapping.producer_task_instance_identity.value,
                        export_mapping.producer_output_role,
                    )
                ].value,
                "target_place_identity": places[
                    (
                        "WORKFLOW_OUTPUT",
                        "",
                        export_mapping.workflow_output_role,
                    )
                ].value,
            }
        )
    ranks = {
        "WORKFLOW_INPUT_MAPPING": 0,
        "TASK_ROUTE_INPUT": 1,
        "TASK_ROUTE_OUTPUT": 2,
        "TASK_CONNECTION": 3,
        "WORKFLOW_EXPORT_MAPPING": 4,
    }

    def key(arc: dict[str, object]) -> tuple[int, bytes, bytes, bytes]:
        kind = str(arc["arc_kind"])
        semantic = str(
            arc.get("mapping_identity", arc.get("port_declaration_identity"))
        )
        source = str(
            arc.get(
                "source_place_identity", arc.get("source_transition_identity")
            )
        )
        target = str(
            arc.get(
                "target_place_identity", arc.get("target_transition_identity")
            )
        )
        return (
            ranks[kind],
            semantic.encode("ascii"),
            source.encode("ascii"),
            target.encode("ascii"),
        )

    return sorted(arcs, key=key)


def _place_identity(
    workflow: WorkflowDefinition,
    kind: str,
    port: WorkflowTaskPortDeclaration,
    instance: WorkflowTaskInstanceIdentity | None = None,
) -> WorkflowCpnPlaceIdentity:
    semantic = cpn_place_identity_bytes(
        workflow_definition_revision_identity=workflow.revision_identity.value,
        place_kind=kind,
        task_instance_identity=None if instance is None else instance.value,
        port_declaration_identity=port.identity.value,
        contract_version=_CONTRACT_VERSION,
    )
    return WorkflowCpnPlaceIdentity(
        content_identity_value(CPN_PLACE_PREFIX, semantic)
    )


def _transition_identity(
    workflow: WorkflowDefinition,
    instance: WorkflowTaskInstanceIdentity,
    definition: _Definition,
    route_kind: str,
) -> WorkflowCpnTransitionIdentity:
    semantic = cpn_transition_identity_bytes(
        workflow_definition_revision_identity=workflow.revision_identity.value,
        task_instance_identity=instance.value,
        task_definition_revision_identity=definition.revision_identity.value,
        route_kind=route_kind,
        contract_version=_CONTRACT_VERSION,
    )
    return WorkflowCpnTransitionIdentity(
        content_identity_value(CPN_TRANSITION_PREFIX, semantic)
    )


def _add_contextual_port(
    result: dict[
        WorkflowTaskPortDeclarationIdentity,
        tuple[WorkflowTaskPortDeclaration, WorkflowTaskPortKind],
    ],
    port: WorkflowTaskPortDeclaration,
    kind: WorkflowTaskPortKind,
) -> None:
    existing = result.get(port.identity)
    if existing is not None and existing[1] != kind:
        raise ValueError(
            "one port declaration is reused with conflicting contextual kinds"
        )
    result[port.identity] = (port, kind)


def _port(
    ports: tuple[WorkflowTaskPortDeclaration, ...], role: str, label: str
) -> WorkflowTaskPortDeclaration:
    matches = tuple(port for port in ports if port.role == role)
    if len(matches) != 1:
        raise ValueError(f"{label} role does not exist exactly once")
    return matches[0]


def _ordinal(
    ordinal: int, port: WorkflowTaskPortDeclaration, label: str
) -> None:
    if ordinal >= port.maximum_count:
        raise ValueError(f"{label} ordinal exceeds maximum count")


def _claim_target_ordinal(ordinals: set[int], ordinal: int, label: str) -> None:
    if ordinal in ordinals:
        raise ValueError(f"{label} ordinal has more than one producer")
    ordinals.add(ordinal)


def _claim_source_endpoint(
    endpoints: set[tuple[object, ...]],
    endpoint: tuple[object, ...],
    target_port: WorkflowTaskPortDeclaration,
    label: str,
) -> None:
    if (
        endpoint in endpoints
        and not target_port.allow_repeated_payload_reference
    ):
        raise ValueError(f"{label} forbids repeated payload references")
    endpoints.add(endpoint)


def _coverage(
    ordinals: set[int], port: WorkflowTaskPortDeclaration, label: str
) -> None:
    expected = set(range(len(ordinals)))
    if (
        ordinals != expected
        or len(ordinals) < port.minimum_count
        or len(ordinals) > port.maximum_count
    ):
        raise ValueError(
            f"{label} ordinal coverage is not contiguous and within bounds"
        )


def _compatible(
    left_port: WorkflowTaskPortDeclaration,
    right_port: WorkflowTaskPortDeclaration,
) -> None:
    if left_port.kind is not right_port.kind:
        raise ValueError("connected port kinds differ")
    if (
        left_port.payload_contract.identity
        != right_port.payload_contract.identity
    ):
        raise ValueError("connected payload contracts differ")


__all__: tuple[str, ...] = ()
