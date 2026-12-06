from __future__ import annotations

from child_run_owner_fixture import (
    CreatedChildEvidence,
    FakeSimulationChildAction,
    FakeSimulationObservationAction,
    FakeSimulationProviderClient,
    ObservedExactEvidence,
)
from projectkoios.workflow_sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateResult,
    ChildRunCreateResults,
    ChildRunCreatorDeploymentBinding,
)
from projectkoios.workflow_sdk.child_run.observation import (
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
)
from projectkoios.workflow_sdk.child_run.structure import (
    ChildRunAdmittedInput,
    ChildRunConflictObservation,
    ChildRunExportDeclaration,
    ChildRunRuntimeRelation,
)
from projectkoios.workflow_sdk.definitions import (
    WorkflowDefinition,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowAdmissionEvidenceIdentity,
    WorkflowAdmissionProvenanceIdentity,
    WorkflowChildCreatorAuthorityIdentity,
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildRegistryObserverAuthorityIdentity,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowChildRunCreationDispatchIdentity,
    WorkflowChildRunCreationRequestIdentity,
    WorkflowChildRunTargetIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowIntegrationManifestIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
    WorkflowTaskDefinitionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskInvocationIdentity,
    WorkflowTaskOccurrenceIdentity,
    WorkflowWorkerEnvironmentIdentity,
)
from projectkoios.workflow_sdk.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)

_VERSION = "0.2.0a1"
_DIGEST = "a" * 64


type _ExampleContext = tuple[
    ChildRunCreatorDeploymentBinding,
    ChildRunCreateCommand,
    ChildRunObserveQuery,
    ChildRunRuntimeRelation,
    ChildRunConflictObservation,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    FakeSimulationChildAction,
    FakeSimulationObservationAction,
]


def _content(prefix: str, digest: str = _DIGEST) -> str:
    return prefix + digest


def _payload_contract() -> WorkflowTaskPayloadContract:
    return WorkflowTaskPayloadContract(
        owner_identity=WorkflowPayloadOwnerIdentity("simulation"),
        payload_type_identity=WorkflowPayloadTypeIdentity("simulation-result"),
        schema_identity=WorkflowPayloadSchemaIdentity("simulation-result-v1"),
        codec_identity=WorkflowPayloadCodecIdentity("canonical-json"),
        representation_identity=WorkflowPayloadRepresentationIdentity("artifact-ref"),
        media_type="application/json",
        maximum_owner_byte_length=100,
        contract_version=_VERSION,
    )


def _make_context() -> _ExampleContext:
    input_port = WorkflowTaskPortDeclaration(
        role="input",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_payload_contract(),
        minimum_count=1,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    output_port = WorkflowTaskPortDeclaration(
        role="output",
        kind=WorkflowTaskPortKind.OWNER_VALUE,
        payload_contract=_payload_contract(),
        minimum_count=0,
        maximum_count=1,
        allow_repeated_payload_reference=False,
        contract_version=_VERSION,
    )
    definition = WorkflowDefinition(
        definition_identity=WorkflowTaskDefinitionIdentity("child-workflow"),
        input_ports=(input_port,),
        output_ports=(output_port,),
        task_instances=(),
        connections=(),
        input_mappings=(),
        export_mappings=(),
        contract_version=_VERSION,
    )
    payload_reference = WorkflowDomainPayloadReference(
        payload_identity="payload-1",
        schema_identity=input_port.payload_contract.schema_identity,
        media_type="application/json",
        sha256="b" * 64,
        byte_size=10,
        artifact_identity="artifact-1",
    )
    admission = ChildRunAdmittedInput(
        port_declaration_identity=input_port.identity,
        role=input_port.role,
        ordinal=0,
        kind=input_port.kind,
        payload_reference_identity=payload_reference.identity,
        payload_reference=payload_reference,
        provenance_identity=WorkflowAdmissionProvenanceIdentity("provenance-1"),
        admission_evidence_identity=WorkflowAdmissionEvidenceIdentity("admission-1"),
        contract_version=_VERSION,
    )
    export = ChildRunExportDeclaration(
        port_declaration_identity=output_port.identity,
        role=output_port.role,
        kind=output_port.kind,
        payload_contract_identity=output_port.payload_contract.identity,
        minimum_count=output_port.minimum_count,
        maximum_count=output_port.maximum_count,
        contract_version=_VERSION,
    )
    binding = ChildRunCreatorDeploymentBinding(
        creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
            "creator-v1"
        ),
        creator_manifest_identity=WorkflowIntegrationManifestIdentity(_DIGEST),
        deployment_identity=WorkflowDeploymentIdentity("deployment-1"),
        worker_environment_identity=WorkflowWorkerEnvironmentIdentity("worker-1"),
        contract_version=_VERSION,
    )
    creation_request_identity = WorkflowChildRunCreationRequestIdentity(
        _content("projectkoios.workflow.child-run-creation-request:1:")
    )
    target_identity = WorkflowChildRunTargetIdentity(
        _content("projectkoios.workflow.child-run-target:1:")
    )
    invocation_identity = WorkflowTaskInvocationIdentity(
        _content("projectkoios.workflow.task-invocation:1:")
    )
    occurrence_identity = WorkflowTaskOccurrenceIdentity(
        _content("projectkoios.workflow.task-occurrence:1:")
    )
    execution_plan_identity = WorkflowExecutionPlanIdentity(
        _content("projectkoios.workflow.execution-plan:1:")
    )
    command = ChildRunCreateCommand(
        creation_dispatch_identity=WorkflowChildRunCreationDispatchIdentity(
            _content("projectkoios.workflow.child-run-creation-dispatch:1:")
        ),
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=WorkflowRunIdentity("parent-run"),
        parent_task_invocation_identity=invocation_identity,
        parent_task_occurrence_identity=occurrence_identity,
        preallocated_child_target_identity=target_identity,
        child_definition_revision_identity=definition.revision_identity,
        child_execution_plan_identity=execution_plan_identity,
        child_subject_identity=WorkflowSubjectIdentity("subject-1"),
        admitted_inputs=(admission,),
        export_declarations=(export,),
        creator_authority_identity=WorkflowChildCreatorAuthorityIdentity("authority-1"),
        creator_manifest_identity=binding.creator_manifest_identity,
        creator_deployment_binding_identity=binding.identity,
        contract_version=_VERSION,
        child_definition=definition,
        creator_deployment_binding=binding,
    )
    relation = ChildRunRuntimeRelation(
        creation_request_identity=creation_request_identity,
        parent_workflow_run_identity=command.parent_workflow_run_identity,
        parent_task_invocation_identity=invocation_identity,
        parent_task_occurrence_identity=occurrence_identity,
        preallocated_child_target_identity=target_identity,
        actual_child_run_identity=WorkflowRunIdentity("child-run"),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity("child-net"),
        child_definition_revision_identity=definition.revision_identity,
        child_execution_plan_identity=execution_plan_identity,
        child_subject_identity=command.child_subject_identity,
        contract_version=_VERSION,
    )
    snapshot_identity = WorkflowChildRegistrySnapshotIdentity("snapshot-1")
    query = ChildRunObserveQuery(
        creation_request_identity=creation_request_identity,
        preallocated_child_target_identity=target_identity,
        expected_child_definition_revision_identity=definition.revision_identity,
        expected_child_execution_plan_identity=execution_plan_identity,
        registry_observer_authority_identity=(
            WorkflowChildRegistryObserverAuthorityIdentity("observer-authority")
        ),
        registry_source_identity=WorkflowChildRegistrySourceIdentity("registry-1"),
        requested_registry_snapshot_identity=snapshot_identity,
        contract_version=_VERSION,
    )
    conflict = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=WorkflowTaskDefinitionRevisionIdentity(
            _content(
                "projectkoios.workflow.task-definition-revision:1:",
                "c" * 64,
            )
        ),
        observed_execution_plan_identity=None,
        contract_version=_VERSION,
    )
    observation_reference_identity = WorkflowRetainedObservationReferenceIdentity(
        "observation-1"
    )
    client = FakeSimulationProviderClient(
        created_evidence=CreatedChildEvidence(
            run_identity=relation.actual_child_run_identity,
            net_instance_identity=relation.actual_child_net_instance_identity,
            observation_reference_identity=observation_reference_identity,
        ),
        observed_evidence=ObservedExactEvidence(
            relation=relation,
            snapshot_identity=snapshot_identity,
            observation_reference_identity=observation_reference_identity,
        ),
    )
    return (
        binding,
        command,
        query,
        relation,
        conflict,
        snapshot_identity,
        observation_reference_identity,
        FakeSimulationChildAction(client=client),
        FakeSimulationObservationAction(client=client),
    )


def make_creator_example_inputs() -> tuple[
    ChildRunCreatorDeploymentBinding,
    ChildRunCreateCommand,
    FakeSimulationChildAction,
]:
    binding, command, _, _, _, _, _, action, _ = _make_context()
    return binding, command, action


def make_observer_example_inputs() -> tuple[
    ChildRunObserveQuery,
    FakeSimulationObservationAction,
]:
    _, _, query, _, _, _, _, _, action = _make_context()
    return query, action


def make_create_result_examples() -> tuple[
    ChildRunCreatorDeploymentBinding,
    ChildRunCreateCommand,
    tuple[ChildRunCreateResult, ...],
]:
    (
        binding,
        command,
        _,
        relation,
        conflict,
        _,
        observation,
        _,
        _,
    ) = _make_context()
    results = ChildRunCreateResults(command=command)
    return (
        binding,
        command,
        (
            results.created(
                actual_child_run_identity=relation.actual_child_run_identity,
                actual_child_net_instance_identity=(
                    relation.actual_child_net_instance_identity
                ),
                observation_reference_identity=observation,
            ),
            results.exact_existing(
                actual_child_run_identity=relation.actual_child_run_identity,
                actual_child_net_instance_identity=(
                    relation.actual_child_net_instance_identity
                ),
                observation_reference_identity=observation,
            ),
            results.conflict(
                conflicts=(conflict,),
                observation_reference_identity=observation,
            ),
            results.rejected(
                reason_codes=("POLICY",),
                observation_reference_identity=observation,
            ),
            results.indeterminate(observation_reference_identity=observation),
            results.error(failure_codes=("OWNER_FAILURE",)),
        ),
    )


def make_observe_result_examples() -> tuple[
    ChildRunObserveQuery,
    tuple[ChildRunObserveResult, ...],
]:
    _, _, query, relation, conflict, snapshot, observation, _, _ = _make_context()
    results = ChildRunObserveResults(query=query)
    return (
        query,
        (
            results.exact_existing(
                relation=relation,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            results.absent(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            results.conflict(
                conflicts=(conflict,),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            results.indeterminate(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            results.error(failure_codes=("REGISTRY_FAILURE",)),
        ),
    )


__all__ = (
    "make_create_result_examples",
    "make_creator_example_inputs",
    "make_observe_result_examples",
    "make_observer_example_inputs",
)
