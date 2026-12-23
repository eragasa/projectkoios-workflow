"""Compile immutable SDK Task and Workflow authoring values."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnSelectionPolicy,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnInhibitorPattern,
    CpnInputInscription,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.validation import CpnDefinitionValidator
from projectkoios.workflow.compilation._execution_plan_validation import (
    MAX_PLAN_ITEMS,
)
from projectkoios.workflow.compilation.compiler_descriptor import (
    WorkflowCompilerDescriptor,
)
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowCompiledCpnDefinition,
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowChildPlanBinding,
    WorkflowEffectfulTaskMethodImplementationBinding,
    WorkflowRetainedPayloadBinding,
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowEffectfulTaskMethodImplementationSelection,
    WorkflowPureTaskImplementationSelection,
)
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.firing import WorkflowFirerDescriptor
from projectkoios.workflow.sdk.payloads import WorkflowPayloadContract
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskPayloadResultContract,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskMethodBoundary,
    TaskMethodRouteKind,
)
from projectkoios.workflow.sdk.task.composition.records import (
    TaskExitReference,
    TaskInputReference,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationDescriptor,
)
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)
from projectkoios.workflow.sdk.task.source import Task, Workflow

_CONTRACT_VERSION = "0.2.0a1"
type _Path = tuple[str, ...]
type _PlaceNode = tuple[_Path, CpnPlaceName]
type _ColorNode = tuple[_Path, CpnColorName]


@dataclass(frozen=True, slots=True)
class _Occurrence:
    path: _Path
    task: Task
    opaque_workflow: bool


class _UnionFind[T]:
    """Small deterministic union-find used for exact place/color composition."""

    __slots__ = ("_parent",)

    def __init__(self) -> None:
        self._parent: dict[T, T] = {}

    def add(self, value: T) -> None:
        self._parent.setdefault(value, value)

    def find(self, value: T) -> T:
        parent = self._parent[value]
        if parent != value:
            parent = self.find(parent)
            self._parent[value] = parent
        return parent

    def union(self, left: T, right: T) -> None:
        self.add(left)
        self.add(right)
        first = self.find(left)
        second = self.find(right)
        if first == second:
            return
        low, high = sorted((first, second), key=repr)
        self._parent[high] = low


class WorkflowCompiler:
    """Compile one root Workflow without executing owner code."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("WorkflowCompiler is final")

    @staticmethod
    def compile(
        *,
        workflow: Workflow,
        pure_implementation_selections: tuple[
            WorkflowPureTaskImplementationSelection, ...
        ],
        cpn_execution_profile: WorkflowCpnExecutionProfile,
        compiler_descriptor: WorkflowCompilerDescriptor,
        effectful_implementation_selections: tuple[
            WorkflowEffectfulTaskMethodImplementationSelection, ...
        ] = (),
    ) -> WorkflowExecutionPlanClosure:
        if type(workflow) is not Workflow:
            raise TypeError("workflow must be Workflow")
        if type(pure_implementation_selections) is not tuple or any(
            type(item) is not WorkflowPureTaskImplementationSelection
            for item in pure_implementation_selections
        ):
            raise TypeError(
                "pure_implementation_selections must be a tuple of "
                "WorkflowPureTaskImplementationSelection"
            )
        if len(pure_implementation_selections) > MAX_PLAN_ITEMS:
            raise ValueError(
                "pure_implementation_selections exceeds 4096 entries"
            )
        if type(effectful_implementation_selections) is not tuple or any(
            type(item) is not WorkflowEffectfulTaskMethodImplementationSelection
            for item in effectful_implementation_selections
        ):
            raise TypeError(
                "effectful_implementation_selections must be a tuple of "
                "WorkflowEffectfulTaskMethodImplementationSelection"
            )
        if len(effectful_implementation_selections) > MAX_PLAN_ITEMS:
            raise ValueError(
                "effectful_implementation_selections exceeds 4096 entries"
            )
        if type(cpn_execution_profile) is not WorkflowCpnExecutionProfile:
            raise TypeError(
                "cpn_execution_profile must be WorkflowCpnExecutionProfile"
            )
        if type(compiler_descriptor) is not WorkflowCompilerDescriptor:
            raise TypeError(
                "compiler_descriptor must be WorkflowCompilerDescriptor"
            )
        if cpn_execution_profile.contract_version != _CONTRACT_VERSION:
            raise ValueError("CPN profile uses an unsupported contract version")
        if compiler_descriptor.contract_version != _CONTRACT_VERSION:
            raise ValueError(
                "compiler descriptor uses an unsupported contract version"
            )

        pure_selections = _pure_selection_map(pure_implementation_selections)
        effectful_selections = _effectful_selection_map(
            effectful_implementation_selections
        )
        workflows = _workflow_values(workflow)
        plans_by_workflow: dict[object, WorkflowExecutionPlan] = {}
        remaining = {item.identity: item for item in workflows}
        while remaining:
            ready = tuple(
                sorted(
                    (
                        item
                        for item in remaining.values()
                        if all(
                            child.identity in plans_by_workflow
                            for _, child in _child_workflows(item)
                        )
                    ),
                    key=lambda item: item.identity.value,
                )
            )
            if not ready:
                raise ValueError("Workflow Task graph contains a cycle")
            for item in ready:
                plans_by_workflow[item.identity] = _compile_workflow(
                    workflow=item,
                    pure_selections=pure_selections,
                    effectful_selections=effectful_selections,
                    child_plans=plans_by_workflow,
                    profile=cpn_execution_profile,
                    compiler_descriptor=compiler_descriptor,
                )
                del remaining[item.identity]

        required_pure, required_effectful = _required_selection_keys(workflow)
        if set(pure_selections) != required_pure:
            raise ValueError(
                "pure implementation selections do not exactly cover "
                "pure Task methods"
            )
        if set(effectful_selections) != required_effectful:
            raise ValueError(
                "effectful implementation selections do not exactly cover "
                "effectful Task methods"
            )
        root_plan = plans_by_workflow[workflow.identity]
        plans = tuple(
            sorted(
                plans_by_workflow.values(), key=lambda item: item.identity.value
            )
        )
        return WorkflowExecutionPlanClosure(
            root_execution_plan_identity=root_plan.identity,
            plans=plans,
            contract_version=_CONTRACT_VERSION,
        )


def _workflow_values(root: Workflow) -> tuple[Workflow, ...]:
    """Return every distinct reachable Workflow in deterministic child order."""
    found: dict[object, Workflow] = {}
    stack: list[Workflow] = [root]
    while stack:
        value = stack.pop()
        found.setdefault(value.identity, value)
        children = tuple(child for _, child in _child_workflows(value))
        stack.extend(reversed(children))
    return tuple(sorted(found.values(), key=lambda item: item.identity.value))


def _child_workflows(task: Task) -> tuple[tuple[_Path, Workflow], ...]:
    """Return Workflow boundaries below Tasks without crossing them."""
    result: list[tuple[_Path, Workflow]] = []

    def visit(value: Task, path: _Path) -> None:
        for name, child in value.tasks.items():
            child_path = path + (name,)
            if type(child) is Workflow:
                result.append((child_path, child))
            else:
                visit(child, child_path)

    visit(task, (task.task_id,))
    return tuple(result)


def _pure_selection_map(
    values: tuple[WorkflowPureTaskImplementationSelection, ...],
) -> dict[tuple[object, object], WorkflowPureTaskImplementationSelection]:
    _validate_selection_order(values, "pure implementation selections")
    return {
        (item.task_identity, item.method_boundary_identity): item
        for item in values
    }


def _effectful_selection_map(
    values: tuple[WorkflowEffectfulTaskMethodImplementationSelection, ...],
) -> dict[
    tuple[object, object],
    WorkflowEffectfulTaskMethodImplementationSelection,
]:
    _validate_selection_order(values, "effectful implementation selections")
    return {
        (item.task_identity, item.method_boundary_identity): item
        for item in values
    }


def _validate_selection_order(
    values: tuple[
        WorkflowPureTaskImplementationSelection
        | WorkflowEffectfulTaskMethodImplementationSelection,
        ...,
    ],
    label: str,
) -> None:
    keys = tuple(
        (item.task_identity, item.method_boundary_identity) for item in values
    )
    if len(set(keys)) != len(keys):
        raise ValueError(f"{label} contain a duplicate Task method")
    if keys != tuple(
        sorted(keys, key=lambda item: (item[0].value, item[1].value))
    ):
        raise ValueError(f"{label} are not canonically ordered")


def _required_selection_keys(
    root: Workflow,
) -> tuple[set[tuple[object, object]], set[tuple[object, object]]]:
    pure: set[tuple[object, object]] = set()
    effectful: set[tuple[object, object]] = set()
    for workflow in _workflow_values(root):
        for occurrence in _flattened_occurrences(workflow):
            if occurrence.opaque_workflow:
                continue
            for boundary in occurrence.task.method_boundaries:
                if boundary.route_kind not in {
                    TaskMethodRouteKind.PURE,
                    TaskMethodRouteKind.EFFECTFUL,
                }:
                    raise ValueError("Task method route kind is unsupported")
                key = (occurrence.task.identity, boundary.identity)
                if boundary.route_kind is TaskMethodRouteKind.PURE:
                    pure.add(key)
                else:
                    effectful.add(key)
    return pure, effectful


def _flattened_occurrences(workflow: Workflow) -> tuple[_Occurrence, ...]:
    result: list[_Occurrence] = []

    def visit(task: Task, path: _Path) -> None:
        result.append(_Occurrence(path=path, task=task, opaque_workflow=False))
        for name, child in task.tasks.items():
            child_path = path + (name,)
            if type(child) is Workflow:
                result.append(
                    _Occurrence(
                        path=child_path,
                        task=child,
                        opaque_workflow=True,
                    )
                )
            else:
                visit(child, child_path)

    visit(workflow, (workflow.task_id,))
    return tuple(result)


def _compile_workflow(
    *,
    workflow: Workflow,
    pure_selections: dict[
        tuple[object, object], WorkflowPureTaskImplementationSelection
    ],
    effectful_selections: dict[
        tuple[object, object],
        WorkflowEffectfulTaskMethodImplementationSelection,
    ],
    child_plans: dict[object, WorkflowExecutionPlan],
    profile: WorkflowCpnExecutionProfile,
    compiler_descriptor: WorkflowCompilerDescriptor,
) -> WorkflowExecutionPlan:
    """Compile one Workflow into an identity-bound exact route inventory.

    Parameters
    ----------
    workflow
        Exact SDK Workflow source owned by this plan boundary.
    pure_selections
        Exact pure implementation selections indexed by Task and method.
    effectful_selections
        Exact effectful implementation selections indexed by Task and method.
    child_plans
        Separately compiled child Workflow plans indexed by identity.
    profile
        Exact execution profile retained by compilation.
    compiler_descriptor
        Exact compiler implementation provenance descriptor.

    Returns
    -------
    WorkflowExecutionPlan
        Canonical plan whose routing and Task transition categories exactly
        cover its compiled CPN definition.

    Raises
    ------
    ValueError
        A Task method lacks its route-specific selection, names an unsupported
        route, or violates implementation compatibility.

    Notes
    -----
    Internal routing is derived from source Task method boundaries before
    implementation bindings are constructed. The resulting inventory is closed
    into compiled-definition and plan identities and grants no runtime or effect
    authority.
    """
    occurrences: tuple[_Occurrence, ...] = _flattened_occurrences(workflow)
    compiled_definition: CpnDefinition
    transition_names: dict[tuple[_Path, CpnTransitionName], CpnTransitionName]
    retained: tuple[WorkflowRetainedPayloadBinding, ...]
    compiled_definition, transition_names, retained = _compose_definition(
        workflow=workflow,
        occurrences=occurrences,
    )
    # Derive routing from source Task boundaries before implementation binding
    # construction, so binding/category substitution cannot rewrite provenance.
    task_transition_names: set[CpnTransitionName] = {
        transition_names[(occurrence.path, boundary.transition_name)]
        for occurrence in occurrences
        if not occurrence.opaque_workflow
        for boundary in occurrence.task.method_boundaries
    }
    routing_transition_names: tuple[CpnTransitionName, ...] = tuple(
        sorted(
            (
                item.name
                for item in compiled_definition.transitions
                if item.name not in task_transition_names
            ),
            key=lambda item: item.value,
        )
    )
    task_route_identity_values: tuple[str, ...] = tuple(
        sorted(
            WorkflowCompiledCpnDefinition.task_route_identity_value(
                task_identity=occurrence.task.identity,
                method_boundary_identity=boundary.identity,
                task_path=occurrence.path,
                transition_name=transition_names[
                    (occurrence.path, boundary.transition_name)
                ],
                route_kind=boundary.route_kind,
                contract_version=_CONTRACT_VERSION,
            )
            for occurrence in occurrences
            if not occurrence.opaque_workflow
            for boundary in occurrence.task.method_boundaries
        )
    )
    implementation_bindings: list[WorkflowTaskImplementationBinding] = []
    effectful_bindings: list[
        WorkflowEffectfulTaskMethodImplementationBinding
    ] = []
    for occurrence in occurrences:
        if occurrence.opaque_workflow:
            continue
        for boundary in occurrence.task.method_boundaries:
            key: tuple[object, object] = (
                occurrence.task.identity,
                boundary.identity,
            )
            if boundary.route_kind is TaskMethodRouteKind.PURE:
                selection: WorkflowPureTaskImplementationSelection | None = (
                    pure_selections.get(key)
                )
                if selection is None:
                    raise ValueError(
                        "pure Task method has no pure implementation selection"
                    )
                _validate_pure_compatibility(
                    boundary,
                    selection.firer_descriptor,
                )
                implementation_bindings.append(
                    WorkflowTaskImplementationBinding(
                        task_identity=occurrence.task.identity,
                        method_boundary_identity=boundary.identity,
                        task_path=occurrence.path,
                        transition_name=transition_names[
                            (occurrence.path, boundary.transition_name)
                        ],
                        firer_descriptor=selection.firer_descriptor,
                        integration_manifest=selection.integration_manifest,
                        contract_version=_CONTRACT_VERSION,
                    )
                )
            elif boundary.route_kind is TaskMethodRouteKind.EFFECTFUL:
                effectful_selection: (
                    WorkflowEffectfulTaskMethodImplementationSelection | None
                ) = effectful_selections.get(key)
                if effectful_selection is None:
                    raise ValueError(
                        "effectful Task method has no effectful "
                        "implementation selection"
                    )
                _validate_effectful_compatibility(
                    boundary,
                    effectful_selection.descriptor,
                )
                effectful_bindings.append(
                    WorkflowEffectfulTaskMethodImplementationBinding(
                        task_identity=occurrence.task.identity,
                        method_boundary_identity=boundary.identity,
                        task_path=occurrence.path,
                        transition_name=transition_names[
                            (occurrence.path, boundary.transition_name)
                        ],
                        descriptor=effectful_selection.descriptor,
                        manifest=effectful_selection.manifest,
                        contract_version=_CONTRACT_VERSION,
                    )
                )
            else:
                raise ValueError("Task method route kind is unsupported")
    child_bindings: tuple[WorkflowChildPlanBinding, ...] = tuple(
        WorkflowChildPlanBinding(
            task_identity=child.identity,
            task_path=path,
            child_execution_plan_identity=child_plans[child.identity].identity,
            contract_version=_CONTRACT_VERSION,
        )
        for path, child in _child_workflows(workflow)
    )
    implementation_tuple: tuple[WorkflowTaskImplementationBinding, ...] = tuple(
        sorted(implementation_bindings, key=lambda item: item.identity.value)
    )
    effectful_tuple: tuple[
        WorkflowEffectfulTaskMethodImplementationBinding, ...
    ] = tuple(
        sorted(effectful_bindings, key=lambda item: item.content_identity)
    )
    child_tuple: tuple[WorkflowChildPlanBinding, ...] = tuple(
        sorted(child_bindings, key=lambda item: item.identity.value)
    )
    retained_tuple: tuple[WorkflowRetainedPayloadBinding, ...] = tuple(
        sorted(retained, key=lambda item: repr(item.semantic_mapping()))
    )
    compiled_cpn: WorkflowCompiledCpnDefinition = WorkflowCompiledCpnDefinition(
        workflow_identity=workflow.identity,
        representation_profile_identity=profile.definition_representation_identity,
        definition=compiled_definition,
        routing_transition_names=routing_transition_names,
        task_route_identity_values=task_route_identity_values,
        pure_task_binding_identities=tuple(
            item.identity for item in implementation_tuple
        ),
        effectful_task_binding_content_identities=tuple(
            item.content_identity for item in effectful_tuple
        ),
        contract_version=_CONTRACT_VERSION,
    )
    return WorkflowExecutionPlan(
        workflow_identity=workflow.identity,
        compiled_cpn_definition=compiled_cpn,
        cpn_execution_profile=profile,
        routing_transition_names=routing_transition_names,
        task_implementation_bindings=implementation_tuple,
        effectful_task_method_bindings=effectful_tuple,
        child_plan_bindings=child_tuple,
        retained_payload_bindings=retained_tuple,
        compiler_descriptor=compiler_descriptor,
        contract_version=_CONTRACT_VERSION,
    )


def _compose_definition(
    *,
    workflow: Workflow,
    occurrences: tuple[_Occurrence, ...],
) -> tuple[
    CpnDefinition,
    dict[tuple[_Path, CpnTransitionName], CpnTransitionName],
    tuple[WorkflowRetainedPayloadBinding, ...],
]:
    place_union: _UnionFind[_PlaceNode] = _UnionFind()
    color_union: _UnionFind[_ColorNode] = _UnionFind()
    by_path = {item.path: item for item in occurrences}

    for occurrence in occurrences:
        definition = occurrence.task.fragment.definition
        if occurrence.opaque_workflow:
            admitted_place_names = {
                port.place_name
                for port in (
                    occurrence.task.fragment.entry_ports
                    + occurrence.task.fragment.exit_ports
                )
            }
            admitted_color_names = {
                port.color_name
                for port in (
                    occurrence.task.fragment.entry_ports
                    + occurrence.task.fragment.exit_ports
                )
            }
        else:
            admitted_place_names = {item.name for item in definition.places}
            admitted_color_names = {item.name for item in definition.colors}
        for place_name in admitted_place_names:
            place_union.add((occurrence.path, place_name))
        for color_name in admitted_color_names:
            color_union.add((occurrence.path, color_name))

    retained: list[WorkflowRetainedPayloadBinding] = []
    for occurrence in occurrences:
        if occurrence.opaque_workflow:
            continue
        parent = occurrence.task
        for connection in parent.connections:
            target_path = occurrence.path + (connection.target.task_name or "",)
            target_port = _entry_port(
                by_path[target_path].task, connection.target.port_name
            )
            if type(connection.source) is WorkflowDomainPayloadReference:
                retained.append(
                    WorkflowRetainedPayloadBinding(
                        task_path=occurrence.path,
                        connection=connection,
                    )
                )
                continue
            if type(connection.source) is TaskInputReference:
                source_path = occurrence.path
                source_port = _entry_port(parent, connection.source.port_name)
            else:
                assert type(connection.source) is TaskExitReference
                source_path = (
                    occurrence.path
                    if connection.source.task_name is None
                    else occurrence.path + (connection.source.task_name,)
                )
                source_port = _exit_port(
                    by_path[source_path].task,
                    connection.source.port_name,
                )
            place_union.union(
                (source_path, source_port.place_name),
                (target_path, target_port.place_name),
            )
            color_union.union(
                (source_path, source_port.color_name),
                (target_path, target_port.color_name),
            )
        for export in parent.exports:
            source_path = (
                occurrence.path
                if export.source.task_name is None
                else occurrence.path + (export.source.task_name,)
            )
            source_port = _exit_port(
                by_path[source_path].task,
                export.source.port_name,
            )
            target_port = _exit_port(parent, export.target.port_name)
            place_union.union(
                (source_path, source_port.place_name),
                (occurrence.path, target_port.place_name),
            )
            color_union.union(
                (source_path, source_port.color_name),
                (occurrence.path, target_port.color_name),
            )

    place_names: dict[_PlaceNode, CpnPlaceName] = {}
    color_names: dict[_ColorNode, CpnColorName] = {}
    for place_node in tuple(place_union._parent):
        place_representative = place_union.find(place_node)
        place_names[place_node] = CpnPlaceName(
            _qualified(*place_representative)
        )
    for color_node in tuple(color_union._parent):
        color_representative = color_union.find(color_node)
        color_names[color_node] = CpnColorName(
            _qualified(*color_representative)
        )

    colors_by_name: dict[CpnColorName, CpnColorDefinition] = {}
    places_to_colors: dict[CpnPlaceName, set[CpnColorName]] = {}
    transitions: list[CpnTransitionDefinition] = []
    arcs: list[CpnArcDefinition] = []
    transition_names: dict[
        tuple[_Path, CpnTransitionName], CpnTransitionName
    ] = {}
    policies: set[CpnSelectionPolicy] = set()

    for occurrence in occurrences:
        definition = occurrence.task.fragment.definition
        policies.add(definition.selection_policy)
        admitted_colors = (
            {port.color_name for port in occurrence.task.fragment.entry_ports}
            | {port.color_name for port in occurrence.task.fragment.exit_ports}
            if occurrence.opaque_workflow
            else {item.name for item in definition.colors}
        )
        for color in definition.colors:
            if color.name not in admitted_colors:
                continue
            final_color_name = color_names[(occurrence.path, color.name)]
            candidate = CpnColorDefinition(
                final_color_name, color.allowed_value_kinds
            )
            previous = colors_by_name.get(final_color_name)
            if previous is not None and previous != candidate:
                raise ValueError(
                    "connected CPN colors have different definitions"
                )
            colors_by_name[final_color_name] = candidate

        admitted_places = (
            {
                port.place_name
                for port in (
                    occurrence.task.fragment.entry_ports
                    + occurrence.task.fragment.exit_ports
                )
            }
            if occurrence.opaque_workflow
            else {item.name for item in definition.places}
        )
        for place in definition.places:
            if place.name not in admitted_places:
                continue
            final_place = place_names[(occurrence.path, place.name)]
            final_colors = places_to_colors.setdefault(final_place, set())
            final_colors.update(
                color_names[(occurrence.path, item)]
                for item in place.allowed_color_names
                if (occurrence.path, item) in color_names
            )
        if occurrence.opaque_workflow:
            continue
        for transition in definition.transitions:
            final_transition_name = CpnTransitionName(
                _qualified(occurrence.path, transition.name)
            )
            transition_names[(occurrence.path, transition.name)] = (
                final_transition_name
            )
            transitions.append(
                CpnTransitionDefinition(
                    final_transition_name,
                    transition.input_variable_names,
                    transition.external_output_variable_names,
                    transition.guard,
                )
            )
        for arc in definition.arcs:
            arcs.append(
                CpnArcDefinition(
                    CpnArcName(_qualified(occurrence.path, arc.name)),
                    place_names[(occurrence.path, arc.place_name)],
                    transition_names[(occurrence.path, arc.transition_name)],
                    input_inscription=_remap_input(
                        arc.input_inscription,
                        occurrence.path,
                        color_names,
                    ),
                    output_inscription=_remap_output(
                        arc.output_inscription,
                        occurrence.path,
                        color_names,
                    ),
                )
            )

    places = tuple(
        CpnPlaceDefinition(
            name, tuple(sorted(colors, key=lambda item: item.value))
        )
        for name, colors in places_to_colors.items()
    )
    if len(colors_by_name) > MAX_PLAN_ITEMS or len(places) > MAX_PLAN_ITEMS:
        raise ValueError("flattened CPN exceeds 4096 colors or places")
    if len(transitions) > MAX_PLAN_ITEMS or len(arcs) > MAX_PLAN_ITEMS:
        raise ValueError("flattened CPN exceeds 4096 transitions or arcs")
    compiled = CpnDefinition(
        CpnDefinitionName(
            "compiled/" + workflow.identity.value.rsplit(":", maxsplit=1)[-1]
        ),
        tuple(colors_by_name.values()),
        places,
        tuple(transitions),
        tuple(arcs),
        tuple(
            sorted(
                (item.name for item in transitions), key=lambda item: item.value
            )
        ),
        (
            CpnSelectionPolicy.DIRECTED_ALLOWED
            if CpnSelectionPolicy.DIRECTED_ALLOWED in policies
            else CpnSelectionPolicy.DETERMINISTIC_ONLY
        ),
    )
    validation = CpnDefinitionValidator().execute(compiled)
    if not validation.is_valid:
        codes = ", ".join(item.code.value for item in validation.issues)
        raise ValueError(f"flattened CPN is structurally invalid: {codes}")
    return compiled, transition_names, tuple(retained)


def _entry_port(
    task: Task,
    name: CpnFragmentPortName,
) -> CpnFragmentPort:
    return next(port for port in task.fragment.entry_ports if port.name == name)


def _exit_port(
    task: Task,
    name: CpnFragmentPortName,
) -> CpnFragmentPort:
    return next(port for port in task.fragment.exit_ports if port.name == name)


def _qualified(
    path: _Path,
    name: CpnPlaceName | CpnColorName | CpnTransitionName | CpnArcName,
) -> str:
    return "/".join((*path, name.value))


def _remap_input(
    inscription: CpnInputInscription | None,
    path: _Path,
    colors: dict[_ColorNode, CpnColorName],
) -> CpnInputInscription | None:
    if inscription is None:
        return None
    patterns: list[CpnTokenPattern | CpnInhibitorPattern] = []
    for pattern in inscription.patterns:
        remapped = tuple(
            colors[(path, item)] for item in pattern.allowed_color_names
        )
        if type(pattern) is CpnTokenPattern:
            patterns.append(CpnTokenPattern(pattern.variable_name, remapped))
        else:
            patterns.append(CpnInhibitorPattern(remapped))
    return CpnInputInscription(inscription.mode, tuple(patterns))


def _remap_output(
    inscription: CpnOutputInscription | None,
    path: _Path,
    colors: dict[_ColorNode, CpnColorName],
) -> CpnOutputInscription | None:
    if inscription is None:
        return None
    return CpnOutputInscription(
        tuple(
            CpnTokenTemplate(
                colors[(path, template.color_name)],
                template.value_expression,
                template.token_identifier_expression,
            )
            for template in inscription.templates
        )
    )


def _validate_pure_compatibility(
    boundary: TaskMethodBoundary,
    descriptor: WorkflowFirerDescriptor,
) -> None:
    """Require exact Task payload compatibility with the frozen pure Firer."""
    if type(boundary) is not TaskMethodBoundary:
        raise TypeError("boundary must be TaskMethodBoundary")
    if type(descriptor) is not WorkflowFirerDescriptor:
        raise TypeError("descriptor must be WorkflowFirerDescriptor")
    if boundary.route_kind is not TaskMethodRouteKind.PURE:
        raise ValueError("boundary must use the pure method route")
    if tuple(item.role for item in descriptor.input_contracts) != tuple(
        item.role for item in boundary.arguments
    ):
        raise ValueError("firer input role order differs from Task boundary")
    if len(descriptor.input_contracts) != len(boundary.arguments):
        raise ValueError("firer input count differs from Task boundary")
    for argument, contract in zip(
        boundary.arguments,
        descriptor.input_contracts,
        strict=True,
    ):
        _validate_payload_compatibility(argument.payload_contract, contract)
    if type(boundary.result.contract) is TaskPayloadResultContract:
        if len(descriptor.output_contracts) != 1:
            raise ValueError(
                "payload result requires one firer output contract"
            )
        _validate_payload_compatibility(
            boundary.result.contract.payload_contract,
            descriptor.output_contracts[0],
        )
    elif descriptor.output_contracts:
        raise ValueError("unit result requires no firer output contract")
    if descriptor.evidence_contracts:
        raise ValueError("Task method boundary does not declare firer evidence")
    input_bytes = sum(
        item.payload_contract.maximum_owner_byte_length
        for item in boundary.arguments
    )
    output_bytes = (
        boundary.result.contract.payload_contract.maximum_owner_byte_length
        if type(boundary.result.contract) is TaskPayloadResultContract
        else 0
    )
    bounds = descriptor.bounds
    if (
        len(boundary.arguments) > bounds.maximum_input_count
        or len(descriptor.output_contracts) > bounds.maximum_output_count
        or input_bytes > bounds.maximum_input_bytes
        or output_bytes > bounds.maximum_output_bytes
        or max(input_bytes, output_bytes) > bounds.maximum_total_bytes
    ):
        raise ValueError("Task method exceeds frozen firer descriptor bounds")


def _validate_effectful_compatibility(
    boundary: TaskMethodBoundary,
    descriptor: EffectfulTaskMethodImplementationDescriptor,
) -> None:
    """Require exact compatibility with effectful implementation semantics."""
    if type(boundary) is not TaskMethodBoundary:
        raise TypeError("boundary must be TaskMethodBoundary")
    if type(descriptor) is not EffectfulTaskMethodImplementationDescriptor:
        raise TypeError(
            "descriptor must be EffectfulTaskMethodImplementationDescriptor"
        )
    if boundary.route_kind is not TaskMethodRouteKind.EFFECTFUL:
        raise ValueError("boundary must use the effectful method route")
    if tuple(item.role for item in descriptor.input_contracts) != tuple(
        item.role for item in boundary.arguments
    ):
        raise ValueError(
            "effectful input role order differs from Task boundary"
        )
    if len(descriptor.input_contracts) != len(boundary.arguments):
        raise ValueError("effectful input count differs from Task boundary")
    for argument, contract in zip(
        boundary.arguments,
        descriptor.input_contracts,
        strict=True,
    ):
        _validate_payload_compatibility(argument.payload_contract, contract)
    if type(boundary.result.contract) is TaskPayloadResultContract:
        if len(descriptor.output_contracts) != 1:
            raise ValueError(
                "payload result requires one effectful output contract"
            )
        _validate_payload_compatibility(
            boundary.result.contract.payload_contract,
            descriptor.output_contracts[0],
        )
    elif descriptor.output_contracts:
        raise ValueError("unit result requires no effectful output contract")
    boundary_errors = tuple(
        (item.contract.error_code, item.contract.payload_contract)
        for item in boundary.errors
    )
    descriptor_errors = tuple(
        (item.error_code, item.payload_contract)
        for item in descriptor.error_contracts
    )
    if tuple(item[0] for item in descriptor_errors) != tuple(
        item[0] for item in boundary_errors
    ):
        raise ValueError("effectful error codes differ from Task boundary")
    for (_, task_contract), (_, implementation_contract) in zip(
        boundary_errors,
        descriptor_errors,
        strict=True,
    ):
        _validate_payload_compatibility(
            task_contract,
            implementation_contract,
        )
    input_bytes = sum(
        item.payload_contract.maximum_owner_byte_length
        for item in boundary.arguments
    )
    output_bytes = (
        boundary.result.contract.payload_contract.maximum_owner_byte_length
        if type(boundary.result.contract) is TaskPayloadResultContract
        else 0
    )
    error_bytes = max(
        (
            item.contract.payload_contract.maximum_owner_byte_length
            for item in boundary.errors
        ),
        default=0,
    )
    bounds = descriptor.bounds
    if (
        len(boundary.arguments) > bounds.maximum_input_count
        or len(descriptor.output_contracts) > bounds.maximum_output_count
        or len(boundary.errors) > bounds.maximum_error_count
        or input_bytes > bounds.maximum_input_bytes
        or output_bytes > bounds.maximum_output_bytes
        or error_bytes > bounds.maximum_error_bytes
        or max(
            input_bytes,
            output_bytes + bounds.maximum_evidence_bytes,
            error_bytes + bounds.maximum_evidence_bytes,
        )
        > bounds.maximum_total_bytes
    ):
        raise ValueError(
            "Task method exceeds effectful implementation descriptor bounds"
        )


def _validate_payload_compatibility(
    task: WorkflowTaskPayloadContract,
    contract: WorkflowPayloadContract,
) -> None:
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


__all__: tuple[str, ...] = ()
