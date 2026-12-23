"""Immutable source-model builders owned by Workflow compiler tests.

The module supplies statically typed synthetic Tasks, Workflows, implementation
selections, and compiler descriptors shared by compilation and EEA-2 scheduler
software-verification owners. Values are process-lifetime immutable test inputs;
they manage no fixture lifecycle, perform no I/O or owner effect, and establish
no deployment, release, scientific, or external-owner acceptance claim.
"""

from __future__ import annotations

from typing import TypedDict

from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInputInscription,
    CpnInputMode,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.compilation.compiler_descriptor import (
    WorkflowCompilerDescriptor,
)
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WORKFLOW_CPN_EXECUTION_PROFILE_V1,
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowEffectfulTaskMethodImplementationSelection,
    WorkflowPureTaskImplementationSelection,
)
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.firing import (
    WorkflowFirerDescriptor,
    WorkflowFiringBounds,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowIntegrationIdentity,
)
from projectkoios.workflow.sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskUnitResultContract,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskConstructorBoundary,
    TaskMethodBoundary,
    TaskMethodRouteKind,
    TaskResultPort,
)
from projectkoios.workflow.sdk.task.composition.records import (
    TaskConnection,
    TaskExitReference,
    TaskExport,
    TaskInputReference,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.source import Task, Workflow
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCompilerIdentity,
)

_VERSION = "0.2.0a1"
_CONTROL = CpnColorName("control")
_READY = CpnPlaceName("ready")
_REQUEST = CpnPlaceName("request")
_RESULT = CpnPlaceName("result")
_READY_PORT = CpnFragmentPortName("ready")
_REQUEST_PORT = CpnFragmentPortName("request")
_RESULT_PORT = CpnFragmentPortName("result")


class _Metadata(TypedDict):
    task_id: str
    title: str
    objective: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    acceptance: tuple[str, ...]
    non_goals: tuple[str, ...]


def _metadata(*, task_id: str) -> _Metadata:
    """Return valid inherited Mothership Task metadata."""
    return {
        "task_id": task_id,
        "title": f"Title for {task_id}",
        "objective": f"Objective for {task_id}",
        "inputs": (),
        "outputs": (),
        "acceptance": ("The source contract is compiled.",),
        "non_goals": ("This value is not runtime state.",),
    }


def _ports() -> tuple[CpnFragmentPort, ...]:
    """Return the shared constructor, request, and result ports."""
    return (
        CpnFragmentPort(
            name=_READY_PORT,
            place_name=_READY,
            color_name=_CONTROL,
        ),
        CpnFragmentPort(
            name=_REQUEST_PORT,
            place_name=_REQUEST,
            color_name=_CONTROL,
        ),
        CpnFragmentPort(
            name=_RESULT_PORT,
            place_name=_RESULT,
            color_name=_CONTROL,
        ),
    )


def _constructor() -> TaskConstructorBoundary:
    """Return a no-argument constructor with one initial control exit."""
    return TaskConstructorBoundary(
        arguments=(),
        initial_control_port_name=_READY_PORT,
        admission_errors=(),
        contract_version=_VERSION,
    )


def _fragment(*, name: str, routed: bool) -> CpnFragment:
    """Return a control-only fragment with an optional pure route."""
    color = CpnColorDefinition(_CONTROL, (CpnValueKind.NONE,))
    places = tuple(
        CpnPlaceDefinition(place, (_CONTROL,))
        for place in (_READY, _REQUEST, _RESULT)
    )
    transitions: tuple[CpnTransitionDefinition, ...] = ()
    arcs: tuple[CpnArcDefinition, ...] = ()
    priority: tuple[CpnTransitionName, ...] = ()
    if routed:
        variable = CpnBindingVariableName("control")
        transition = CpnTransitionDefinition(
            name=CpnTransitionName("run"),
            input_variable_names=(variable,),
            external_output_variable_names=(),
            guard=CpnGuardExpression(CpnGuardOperator.TRUE),
        )
        transitions = (transition,)
        arcs = (
            CpnArcDefinition(
                CpnArcName("consume-request"),
                _REQUEST,
                transition.name,
                CpnInputInscription(
                    CpnInputMode.CONSUME,
                    (CpnTokenPattern(variable, (_CONTROL,)),),
                ),
            ),
            CpnArcDefinition(
                CpnArcName("produce-result"),
                _RESULT,
                transition.name,
                output_inscription=CpnOutputInscription(
                    (
                        CpnTokenTemplate(
                            _CONTROL,
                            CpnValueExpression(
                                CpnValueExpressionKind.VARIABLE,
                                variable_name=variable,
                            ),
                        ),
                    )
                ),
            ),
        )
        priority = (transition.name,)
    definition = CpnDefinition(
        CpnDefinitionName(name),
        (color,),
        places,
        transitions,
        arcs,
        priority,
    )
    ports = _ports()
    return CpnFragment(
        definition=definition,
        entry_ports=(ports[1],),
        exit_ports=(ports[0], ports[2]),
        contract_version=_VERSION,
    )


def _method_boundary(
    *,
    route_kind: TaskMethodRouteKind = TaskMethodRouteKind.PURE,
) -> TaskMethodBoundary:
    """Return one unit-result method boundary for the fixture transition."""
    return TaskMethodBoundary(
        method_name="run",
        arguments=(),
        request_port_name=_REQUEST_PORT,
        transition_name=CpnTransitionName("run"),
        result=TaskResultPort(
            contract=TaskUnitResultContract(contract_version=_VERSION),
            port_name=_RESULT_PORT,
        ),
        errors=(),
        route_kind=route_kind,
        contract_version=_VERSION,
    )


def pure_task(
    *, route_kind: TaskMethodRouteKind = TaskMethodRouteKind.PURE
) -> Task:
    """Return one leaf Task with a selectable pure or effectful route."""
    return Task(
        **_metadata(task_id="pure-task"),
        fragment=_fragment(name="pure-task", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(_method_boundary(route_kind=route_kind),),
        tasks={},
    )


def workflow_with_task(*, task: Task | None = None) -> Workflow:
    """Return a root Workflow containing one ordinary nested Task."""
    child = pure_task() if task is None else task
    return Workflow(
        **_metadata(task_id="root-workflow"),
        fragment=_fragment(name="root-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(_method_boundary(),),
        tasks={"operation": child},
        connections=(
            TaskConnection(
                source=TaskInputReference(
                    task_name=None,
                    port_name=_REQUEST_PORT,
                ),
                target=TaskInputReference(
                    task_name="operation",
                    port_name=_REQUEST_PORT,
                ),
            ),
        ),
        exports=(
            TaskExport(
                source=TaskExitReference(
                    task_name="operation",
                    port_name=_RESULT_PORT,
                ),
                target=TaskExitReference(
                    task_name=None,
                    port_name=_RESULT_PORT,
                ),
            ),
        ),
    )


def effectful_workflow() -> Workflow:
    """Return one root Workflow whose sole method route is effectful.

    Returns
    -------
    Workflow
        Immutable source with one compiler-visible effectful method.

    Notes
    -----
    The EEA-2 plan and scheduler owners consume each fresh value as synthetic
    process-local setup. It performs no owner invocation or external effect.
    """
    return Workflow(
        **_metadata(task_id="effectful-workflow"),
        fragment=_fragment(name="effectful-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(
            _method_boundary(route_kind=TaskMethodRouteKind.EFFECTFUL),
        ),
        tasks={},
        connections=(),
        exports=(),
    )


def effectful_child_workflow_root() -> Workflow:
    """Return an effectful root that delegates to one child Workflow.

    Returns
    -------
    Workflow
        Immutable source whose root has effectful and child-plan bindings.

    Notes
    -----
    The EEA-2 plan owner consumes each fresh value as a negative admission
    partition. It creates no child run and proves no child execution behavior.
    """
    child: Workflow = Workflow(
        **_metadata(task_id="child-workflow"),
        fragment=_fragment(name="child-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(_method_boundary(),),
        tasks={},
    )
    return Workflow(
        **_metadata(task_id="effectful-root-workflow"),
        fragment=_fragment(name="effectful-root-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(
            _method_boundary(route_kind=TaskMethodRouteKind.EFFECTFUL),
        ),
        tasks={"child": child},
        connections=(
            TaskConnection(
                source=TaskInputReference(
                    task_name=None,
                    port_name=_REQUEST_PORT,
                ),
                target=TaskInputReference(
                    task_name="child",
                    port_name=_REQUEST_PORT,
                ),
            ),
        ),
        exports=(
            TaskExport(
                source=TaskExitReference(
                    task_name="child",
                    port_name=_RESULT_PORT,
                ),
                target=TaskExitReference(
                    task_name=None,
                    port_name=_RESULT_PORT,
                ),
            ),
        ),
    )


def child_workflow_root() -> Workflow:
    """Return a root Workflow with one separately compiled child Workflow."""
    child = Workflow(
        **_metadata(task_id="child-workflow"),
        fragment=_fragment(name="child-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(_method_boundary(),),
        tasks={},
    )
    return Workflow(
        **_metadata(task_id="root-workflow"),
        fragment=_fragment(name="root-workflow", routed=True),
        constructor_boundary=_constructor(),
        method_boundaries=(_method_boundary(),),
        tasks={"child": child},
        connections=(
            TaskConnection(
                source=TaskInputReference(
                    task_name=None,
                    port_name=_REQUEST_PORT,
                ),
                target=TaskInputReference(
                    task_name="child",
                    port_name=_REQUEST_PORT,
                ),
            ),
        ),
        exports=(
            TaskExport(
                source=TaskExitReference(
                    task_name="child",
                    port_name=_RESULT_PORT,
                ),
                target=TaskExitReference(
                    task_name=None,
                    port_name=_RESULT_PORT,
                ),
            ),
        ),
    )


def effectful_routing_workflow(
    *,
    route_requires_external_output: bool = False,
) -> Workflow:
    """Return one internal route followed by one effectful Task method.

    Parameters
    ----------
    route_requires_external_output
        Whether the internal route declares one owner-supplied output variable.

    Returns
    -------
    Workflow
        Immutable source with an unbound route before an effectful method.

    Notes
    -----
    The EEA-2 plan and scheduler owners use each fresh value for route
    provenance and classification only. No transition is fired.
    """
    intermediate: CpnPlaceName = CpnPlaceName(value="intermediate")
    route: CpnTransitionName = CpnTransitionName(value="route")
    run: CpnTransitionName = CpnTransitionName(value="run")
    variable: CpnBindingVariableName = CpnBindingVariableName(value="control")
    external_variable: CpnBindingVariableName = CpnBindingVariableName(
        value="owner-output"
    )
    value: CpnValueExpression = CpnValueExpression(
        kind=CpnValueExpressionKind.VARIABLE,
        variable_name=variable,
    )
    definition: CpnDefinition = CpnDefinition(
        name=CpnDefinitionName(value="effectful-routing-workflow"),
        colors=(
            CpnColorDefinition(
                name=_CONTROL,
                allowed_value_kinds=(CpnValueKind.NONE,),
            ),
        ),
        places=tuple(
            CpnPlaceDefinition(
                name=place,
                allowed_color_names=(_CONTROL,),
            )
            for place in (_READY, _REQUEST, intermediate, _RESULT)
        ),
        transitions=tuple(
            CpnTransitionDefinition(
                name=transition,
                input_variable_names=(variable,),
                external_output_variable_names=(
                    (external_variable,)
                    if route_requires_external_output and transition == route
                    else ()
                ),
                guard=CpnGuardExpression(operator=CpnGuardOperator.TRUE),
            )
            for transition in (route, run)
        ),
        arcs=(
            CpnArcDefinition(
                name=CpnArcName(value="consume-request"),
                place_name=_REQUEST,
                transition_name=route,
                input_inscription=CpnInputInscription(
                    mode=CpnInputMode.CONSUME,
                    patterns=(
                        CpnTokenPattern(
                            variable_name=variable,
                            allowed_color_names=(_CONTROL,),
                        ),
                    ),
                ),
            ),
            CpnArcDefinition(
                name=CpnArcName(value="produce-intermediate"),
                place_name=intermediate,
                transition_name=route,
                output_inscription=CpnOutputInscription(
                    templates=(
                        CpnTokenTemplate(
                            color_name=_CONTROL,
                            value_expression=value,
                        ),
                    )
                ),
            ),
            CpnArcDefinition(
                name=CpnArcName(value="consume-intermediate"),
                place_name=intermediate,
                transition_name=run,
                input_inscription=CpnInputInscription(
                    mode=CpnInputMode.CONSUME,
                    patterns=(
                        CpnTokenPattern(
                            variable_name=variable,
                            allowed_color_names=(_CONTROL,),
                        ),
                    ),
                ),
            ),
            CpnArcDefinition(
                name=CpnArcName(value="produce-result"),
                place_name=_RESULT,
                transition_name=run,
                output_inscription=CpnOutputInscription(
                    templates=(
                        CpnTokenTemplate(
                            color_name=_CONTROL,
                            value_expression=value,
                        ),
                    )
                ),
            ),
        ),
        transition_priority=(route, run),
    )
    ports: tuple[CpnFragmentPort, ...] = _ports()
    return Workflow(
        **_metadata(task_id="effectful-routing-workflow"),
        fragment=CpnFragment(
            definition=definition,
            entry_ports=(ports[1],),
            exit_ports=(ports[0], ports[2]),
            contract_version=_VERSION,
        ),
        constructor_boundary=_constructor(),
        method_boundaries=(
            _method_boundary(route_kind=TaskMethodRouteKind.EFFECTFUL),
        ),
        tasks={},
    )


def profile() -> WorkflowCpnExecutionProfile:
    """Return the exact installed Workflow CPN execution profile.

    Returns
    -------
    WorkflowCpnExecutionProfile
        Immutable owner-produced profile shared by compilation and execution.

    Notes
    -----
    Compilation and EEA-2 owners borrow the process-lifetime constant. The
    helper manages no lifecycle and is not an independent profile oracle.
    """
    return WORKFLOW_CPN_EXECUTION_PROFILE_V1


def compiler_descriptor() -> WorkflowCompilerDescriptor:
    """Return deterministic compiler provenance for fixture plans."""
    return WorkflowCompilerDescriptor(
        compiler_identity=WorkflowCompilerIdentity("workflow.compiler"),
        compiler_version="1.0.0",
        compiler_distribution_sha256="2" * 64,
        contract_version=_VERSION,
    )


def effectful_implementation_selection(
    *,
    task: Task,
) -> WorkflowEffectfulTaskMethodImplementationSelection:
    """Select one exact empty-contract effectful implementation.

    Parameters
    ----------
    task
        Exact synthetic Task whose first method receives the selection.

    Returns
    -------
    WorkflowEffectfulTaskMethodImplementationSelection
        Immutable descriptor and manifest selection used by compiler fixtures.

    Notes
    -----
    The synthetic descriptor grants no owner execution authority and carries no
    live host, payload, credential, or external resource.
    """
    descriptor: EffectfulTaskMethodImplementationDescriptor = (
        EffectfulTaskMethodImplementationDescriptor(
            operation_name="test.effectful-operation",
            implementation_revision="test.effectful-operation.v1",
            input_contracts=(),
            output_contracts=(),
            error_contracts=(),
            evidence_contracts=(),
            bounds=EffectfulTaskMethodImplementationBounds(
                maximum_input_count=0,
                maximum_output_count=0,
                maximum_error_count=0,
                maximum_evidence_count=0,
                maximum_input_bytes=0,
                maximum_output_bytes=0,
                maximum_error_bytes=0,
                maximum_evidence_bytes=0,
                maximum_total_bytes=0,
                maximum_reason_count=0,
            ),
        )
    )
    manifest: EffectfulTaskMethodImplementationManifest = (
        EffectfulTaskMethodImplementationManifest(
            package_name="test-effectful-integration",
            package_version="1.0.0",
            distribution_sha256="3" * 64,
            descriptors=(descriptor,),
        )
    )
    return WorkflowEffectfulTaskMethodImplementationSelection(
        task_identity=task.identity,
        method_boundary_identity=task.method_boundaries[0].identity,
        descriptor=descriptor,
        manifest=manifest,
    )


def implementation_selection(
    *,
    task: Task,
) -> WorkflowPureTaskImplementationSelection:
    """Select one exact empty-contract firer for a Task method."""
    descriptor = WorkflowFirerDescriptor(
        identity=WorkflowFirerIdentity("test.firer"),
        implementation_identity=WorkflowFirerImplementationIdentity(
            "test.firer.implementation"
        ),
        input_contracts=(),
        output_contracts=(),
        evidence_contracts=(),
        bounds=WorkflowFiringBounds(
            maximum_input_count=0,
            maximum_output_count=0,
            maximum_evidence_count=0,
            maximum_input_bytes=0,
            maximum_output_bytes=0,
            maximum_total_bytes=0,
            maximum_reason_count=0,
        ),
    )
    manifest = WorkflowIntegrationManifest(
        integration_identity=WorkflowIntegrationIdentity("test.integration"),
        package_name="test-integration",
        package_version="1.0.0",
        distribution_sha256="1" * 64,
        sdk_contract_version=_VERSION,
        firer_descriptors=(descriptor,),
    )
    return WorkflowPureTaskImplementationSelection(
        task_identity=task.identity,
        method_boundary_identity=task.method_boundaries[0].identity,
        firer_descriptor=descriptor,
        integration_manifest=manifest,
    )
