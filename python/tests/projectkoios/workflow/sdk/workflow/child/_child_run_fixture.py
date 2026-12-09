"""Explicit fixtures for child Workflow run software verification."""

from __future__ import annotations

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.definitions import (
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.identities import (
    WorkflowIntegrationManifestIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskPayloadResultContract,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskArgumentPort,
    TaskConstructorBoundary,
    TaskMethodBoundary,
    TaskMethodRouteKind,
    TaskResultPort,
)
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateCommand,
    ChildRunCreatorDeploymentBinding,
)
from projectkoios.workflow.sdk.workflow.child.observation import ChildRunObserveQuery
from projectkoios.workflow.sdk.workflow.child.structure import (
    ChildRunAdmittedInput,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildCreatorAuthorityIdentity,
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildRegistryObserverAuthorityIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowChildRunCreationDispatchIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

CONTRACT_VERSION = "0.2.0a1"


def _content(prefix: str, digit: str) -> str:
    return prefix + digit * 64


def workflow() -> Workflow:
    """Return a no-argument child Workflow with no payload-valued exits."""
    color_name = CpnColorName("control")
    place_name = CpnPlaceName("control")
    fragment = CpnFragment(
        definition=CpnDefinition(
            CpnDefinitionName("child-workflow"),
            (CpnColorDefinition(color_name, (CpnValueKind.NONE,)),),
            (CpnPlaceDefinition(place_name, (color_name,)),),
            (),
            (),
            (),
        ),
        entry_ports=(),
        exit_ports=(
            CpnFragmentPort(
                name=CpnFragmentPortName("control"),
                place_name=place_name,
                color_name=color_name,
            ),
        ),
        contract_version=CONTRACT_VERSION,
    )
    return Workflow(
        task_id="child-workflow",
        title="Child Workflow",
        objective="Exercise the child Workflow run contract.",
        inputs=(),
        outputs=(),
        acceptance=("The child run is correlated exactly.",),
        non_goals=("This fixture does not execute a Workflow.",),
        fragment=fragment,
        constructor_boundary=TaskConstructorBoundary(
            arguments=(),
            initial_control_port_name=CpnFragmentPortName("control"),
            admission_errors=(),
            contract_version=CONTRACT_VERSION,
        ),
        method_boundaries=(),
    )


def _payload_contract() -> WorkflowTaskPayloadContract:
    """Return one exact payload contract for boundary migration evidence."""
    return WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity("simulations"),
        payload_type_identity=WorkflowPayloadTypeIdentity("calculation"),
        schema_identity=WorkflowPayloadSchemaIdentity("calculation-schema"),
        codec_identity=WorkflowPayloadCodecIdentity("calculation-json"),
        representation_identity=WorkflowPayloadRepresentationIdentity("canonical-json"),
        media_type="application/json",
        maximum_owner_byte_length=4096,
        contract_version=CONTRACT_VERSION,
    )


def workflow_with_ports() -> Workflow:
    """Return a Workflow with one constructor input and payload result."""
    control_color = CpnColorName("control")
    payload_color = CpnColorName("payload")
    constructor_place = CpnPlaceName("constructor-input")
    method_argument_place = CpnPlaceName("method-input")
    request_place = CpnPlaceName("request")
    control_place = CpnPlaceName("control")
    result_place = CpnPlaceName("result")
    fragment = CpnFragment(
        definition=CpnDefinition(
            CpnDefinitionName("child-workflow-with-ports"),
            (
                CpnColorDefinition(control_color, (CpnValueKind.NONE,)),
                CpnColorDefinition(payload_color, (CpnValueKind.STRING,)),
            ),
            (
                CpnPlaceDefinition(constructor_place, (payload_color,)),
                CpnPlaceDefinition(method_argument_place, (payload_color,)),
                CpnPlaceDefinition(request_place, (control_color,)),
                CpnPlaceDefinition(control_place, (control_color,)),
                CpnPlaceDefinition(result_place, (payload_color,)),
            ),
            (
                CpnTransitionDefinition(
                    CpnTransitionName("calculate"),
                    (),
                    (),
                    CpnGuardExpression(CpnGuardOperator.TRUE),
                ),
            ),
            (),
            (CpnTransitionName("calculate"),),
        ),
        entry_ports=(
            CpnFragmentPort(
                name=CpnFragmentPortName("constructor-input"),
                place_name=constructor_place,
                color_name=payload_color,
            ),
            CpnFragmentPort(
                name=CpnFragmentPortName("method-input"),
                place_name=method_argument_place,
                color_name=payload_color,
            ),
            CpnFragmentPort(
                name=CpnFragmentPortName("request"),
                place_name=request_place,
                color_name=control_color,
            ),
        ),
        exit_ports=(
            CpnFragmentPort(
                name=CpnFragmentPortName("control"),
                place_name=control_place,
                color_name=control_color,
            ),
            CpnFragmentPort(
                name=CpnFragmentPortName("result"),
                place_name=result_place,
                color_name=payload_color,
            ),
        ),
        contract_version=CONTRACT_VERSION,
    )
    payload_contract = _payload_contract()
    return Workflow(
        task_id="child-workflow-with-ports",
        title="Child Workflow With Ports",
        objective="Exercise boundary-derived child run admission and export.",
        inputs=("constructor-input",),
        outputs=("result",),
        acceptance=("Boundary ports are validated exactly.",),
        non_goals=("This fixture does not execute a Workflow.",),
        fragment=fragment,
        constructor_boundary=TaskConstructorBoundary(
            arguments=(
                TaskArgumentPort(
                    role="input",
                    ordinal=0,
                    payload_contract=payload_contract,
                    port_name=CpnFragmentPortName("constructor-input"),
                ),
            ),
            initial_control_port_name=CpnFragmentPortName("control"),
            admission_errors=(),
            contract_version=CONTRACT_VERSION,
        ),
        method_boundaries=(
            TaskMethodBoundary(
                method_name="calculate",
                arguments=(
                    TaskArgumentPort(
                        role="method-input",
                        ordinal=0,
                        payload_contract=payload_contract,
                        port_name=CpnFragmentPortName("method-input"),
                    ),
                ),
                request_port_name=CpnFragmentPortName("request"),
                transition_name=CpnTransitionName("calculate"),
                result=TaskResultPort(
                    contract=TaskPayloadResultContract(
                        payload_contract=payload_contract
                    ),
                    port_name=CpnFragmentPortName("result"),
                ),
                errors=(),
                route_kind=TaskMethodRouteKind.PURE,
                contract_version=CONTRACT_VERSION,
            ),
        ),
    )


def admission_and_export(
    child_workflow: Workflow,
) -> tuple[tuple[ChildRunAdmittedInput, ...], ChildRunExportDeclaration]:
    """Return exact constructor/method admissions and one method export."""
    constructor_argument = child_workflow.constructor_boundary.arguments[0]
    method = child_workflow.method_boundaries[0]
    method_argument = method.arguments[0]
    result_contract = method.result.contract
    assert type(result_contract) is TaskPayloadResultContract
    admissions: list[ChildRunAdmittedInput] = []
    for boundary_identity, argument, suffix in (
        (
            child_workflow.constructor_boundary.identity,
            constructor_argument,
            "constructor",
        ),
        (method.identity, method_argument, "method"),
    ):
        reference = WorkflowDomainPayloadReference(
            payload_identity=f"payload-{suffix}",
            schema_identity=argument.payload_contract.schema_identity,
            media_type=argument.payload_contract.media_type,
            sha256=("8" if suffix == "constructor" else "9") * 64,
            byte_size=128,
            artifact_identity=f"artifact-{suffix}",
        )
        admissions.append(
            ChildRunAdmittedInput(
                boundary_identity=boundary_identity,
                port_name=argument.port_name,
                role=argument.role,
                ordinal=argument.ordinal,
                payload_reference_identity=reference.identity,
                payload_reference=reference,
                provenance_identity=WorkflowAdmissionProvenanceIdentity(
                    f"provenance-{suffix}"
                ),
                admission_evidence_identity=WorkflowAdmissionEvidenceIdentity(
                    f"evidence-{suffix}"
                ),
                contract_version=CONTRACT_VERSION,
            )
        )
    admissions.sort(
        key=lambda item: (
            item.boundary_identity.value,
            item.ordinal,
            item.port_name.value,
            item.identity.value,
        )
    )
    export = ChildRunExportDeclaration(
        method_boundary_identity=method.identity,
        port_name=method.result.port_name,
        payload_contract_identity=result_contract.payload_contract.identity,
        contract_version=CONTRACT_VERSION,
    )
    return tuple(admissions), export


def binding() -> ChildRunCreatorDeploymentBinding:
    """Return one exact creator deployment binding."""
    return ChildRunCreatorDeploymentBinding(
        creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
            "creator-implementation"
        ),
        creator_manifest_identity=WorkflowIntegrationManifestIdentity("1" * 64),
        deployment_identity=WorkflowDeploymentIdentity("deployment"),
        worker_environment_identity=WorkflowWorkerEnvironmentIdentity("worker"),
        contract_version=CONTRACT_VERSION,
    )


def command() -> tuple[
    Workflow,
    ChildRunCreatorDeploymentBinding,
    ChildRunCreateCommand,
]:
    """Return one valid command and its exact contextual authoring values."""
    child_workflow = workflow()
    deployment_binding = binding()
    value = ChildRunCreateCommand(
        creation_dispatch_identity=WorkflowChildRunCreationDispatchIdentity(
            _content("projectkoios.workflow.child-run-creation-dispatch:1:", "2")
        ),
        creation_request_identity=WorkflowChildRunCreationRequestIdentity(
            _content("projectkoios.workflow.child-run-creation-request:1:", "3")
        ),
        parent_workflow_run_identity=WorkflowRunIdentity("parent-run"),
        parent_task_invocation_identity=WorkflowTaskInvocationIdentity(
            _content("projectkoios.workflow.task-invocation:1:", "4")
        ),
        parent_task_occurrence_identity=WorkflowTaskOccurrenceIdentity(
            _content("projectkoios.workflow.task-occurrence:1:", "5")
        ),
        preallocated_child_target_identity=WorkflowChildRunTargetIdentity(
            _content("projectkoios.workflow.child-run-target:1:", "6")
        ),
        child_workflow_identity=child_workflow.identity,
        child_execution_plan_identity=WorkflowExecutionPlanIdentity(
            _content("projectkoios.workflow.execution-plan:1:", "7")
        ),
        child_subject_identity=WorkflowSubjectIdentity("subject"),
        admitted_inputs=(),
        export_declarations=(),
        creator_authority_identity=WorkflowChildCreatorAuthorityIdentity(
            "creator-authority"
        ),
        creator_manifest_identity=deployment_binding.creator_manifest_identity,
        creator_deployment_binding_identity=deployment_binding.identity,
        contract_version=CONTRACT_VERSION,
        child_workflow=child_workflow,
        creator_deployment_binding=deployment_binding,
    )
    return child_workflow, deployment_binding, value


def command_with_ports() -> tuple[
    Workflow,
    ChildRunCreatorDeploymentBinding,
    ChildRunCreateCommand,
]:
    """Return a command validated from exact constructor and method boundaries."""
    child_workflow = workflow_with_ports()
    deployment_binding = binding()
    admissions, export = admission_and_export(child_workflow)
    _, _, baseline = command()
    value = ChildRunCreateCommand(
        creation_dispatch_identity=baseline.creation_dispatch_identity,
        creation_request_identity=baseline.creation_request_identity,
        parent_workflow_run_identity=baseline.parent_workflow_run_identity,
        parent_task_invocation_identity=baseline.parent_task_invocation_identity,
        parent_task_occurrence_identity=baseline.parent_task_occurrence_identity,
        preallocated_child_target_identity=(
            baseline.preallocated_child_target_identity
        ),
        child_workflow_identity=child_workflow.identity,
        child_execution_plan_identity=baseline.child_execution_plan_identity,
        child_subject_identity=baseline.child_subject_identity,
        admitted_inputs=admissions,
        export_declarations=(export,),
        creator_authority_identity=baseline.creator_authority_identity,
        creator_manifest_identity=deployment_binding.creator_manifest_identity,
        creator_deployment_binding_identity=deployment_binding.identity,
        contract_version=CONTRACT_VERSION,
        child_workflow=child_workflow,
        creator_deployment_binding=deployment_binding,
    )
    return child_workflow, deployment_binding, value


def relation(command: ChildRunCreateCommand) -> ChildRunRuntimeRelation:
    """Return one exact runtime relation correlated to a command."""
    return ChildRunRuntimeRelation(
        creation_request_identity=command.creation_request_identity,
        parent_workflow_run_identity=command.parent_workflow_run_identity,
        parent_task_invocation_identity=command.parent_task_invocation_identity,
        parent_task_occurrence_identity=command.parent_task_occurrence_identity,
        preallocated_child_target_identity=command.preallocated_child_target_identity,
        actual_child_run_identity=WorkflowRunIdentity("actual-child-run"),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity(
            "actual-child-net"
        ),
        child_workflow_identity=command.child_workflow_identity,
        child_execution_plan_identity=command.child_execution_plan_identity,
        child_subject_identity=command.child_subject_identity,
        contract_version=command.contract_version,
    )


def query(command: ChildRunCreateCommand) -> ChildRunObserveQuery:
    """Return one exact observation query correlated to a command."""
    return ChildRunObserveQuery(
        creation_request_identity=command.creation_request_identity,
        preallocated_child_target_identity=command.preallocated_child_target_identity,
        expected_child_workflow_identity=command.child_workflow_identity,
        expected_child_execution_plan_identity=command.child_execution_plan_identity,
        registry_observer_authority_identity=(
            WorkflowChildRegistryObserverAuthorityIdentity("observer-authority")
        ),
        registry_source_identity=WorkflowChildRegistrySourceIdentity("registry-source"),
        requested_registry_snapshot_identity=None,
        contract_version=command.contract_version,
    )
