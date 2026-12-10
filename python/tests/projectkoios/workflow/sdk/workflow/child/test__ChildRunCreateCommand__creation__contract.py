"""Software verification for child Workflow creation commands."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

import pytest
from _child_run_fixture import binding, command, command_with_ports, workflow
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.workflow.sdk.identities import WorkflowNetInstanceIdentity
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.child._codec._decoding import (
    decode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateCommand,
    ChildRunCreateResults,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
)

pytestmark = pytest.mark.software_verification


class TestChildRunCreateCommand:
    """Own contract tests for ``ChildRunCreateCommand``."""

    def test_constructor__exact_workflow_context__derives_identity(self) -> None:
        child_workflow, deployment_binding, value = command()

        assert value.child_workflow_identity == child_workflow.identity
        assert value.creator_deployment_binding_identity == deployment_binding.identity
        assert value.admitted_inputs == ()
        assert value.export_declarations == ()
        assert value.identity.value.startswith(
            "projectkoios.workflow.child-run-create-command:1:"
        )

    def test_constructor__boundary_ports__replace_legacy_port_declarations(
        self,
    ) -> None:
        child_workflow, _, value = command_with_ports()
        admissions = {item.port_name.value: item for item in value.admitted_inputs}
        export = value.export_declarations[0]

        assert admissions["constructor-input"].boundary_identity == (
            child_workflow.constructor_boundary.identity
        )
        assert admissions["method-input"].boundary_identity == (
            child_workflow.method_boundaries[0].identity
        )
        assert export.method_boundary_identity == (
            child_workflow.method_boundaries[0].identity
        )
        assert export.port_name.value == "result"

    def test_identity__canonical_mapping__has_independent_sha256_oracle(self) -> None:
        _, _, value = command_with_ports()
        semantic: Mapping[str, SerializableValue] = {
            "record_type": "CHILD_RUN_CREATE_COMMAND",
            "admitted_input_identities": tuple(
                item.identity.value for item in value.admitted_inputs
            ),
            "child_workflow_identity": value.child_workflow_identity.value,
            "child_execution_plan_identity": (
                value.child_execution_plan_identity.value
            ),
            "child_subject_identity": value.child_subject_identity.value,
            "contract_version": value.contract_version,
            "creation_dispatch_identity": value.creation_dispatch_identity.value,
            "creation_request_identity": value.creation_request_identity.value,
            "creator_authority_identity": value.creator_authority_identity.value,
            "creator_deployment_binding_identity": (
                value.creator_deployment_binding_identity.value
            ),
            "creator_manifest_identity": value.creator_manifest_identity.value,
            "export_declaration_identities": tuple(
                item.identity.value for item in value.export_declarations
            ),
            "parent_task_invocation_identity": (
                value.parent_task_invocation_identity.value
            ),
            "parent_task_occurrence_identity": (
                value.parent_task_occurrence_identity.value
            ),
            "parent_workflow_run_identity": (value.parent_workflow_run_identity.value),
            "preallocated_child_target_identity": (
                value.preallocated_child_target_identity.value
            ),
        }
        expected = (
            "projectkoios.workflow.child-run-create-command:1:"
            + hashlib.sha256(
                TypedJsonMappingSerializer().serialize(semantic)
            ).hexdigest()
        )

        assert value.identity.value == expected

    def test_constructor__omitted_method_argument__rejects_incomplete_admission(
        self,
    ) -> None:
        child_workflow, deployment_binding, baseline = command_with_ports()

        with pytest.raises(ValueError, match="cover every payload argument"):
            ChildRunCreateCommand(
                creation_dispatch_identity=baseline.creation_dispatch_identity,
                creation_request_identity=baseline.creation_request_identity,
                parent_workflow_run_identity=baseline.parent_workflow_run_identity,
                parent_task_invocation_identity=(
                    baseline.parent_task_invocation_identity
                ),
                parent_task_occurrence_identity=(
                    baseline.parent_task_occurrence_identity
                ),
                preallocated_child_target_identity=(
                    baseline.preallocated_child_target_identity
                ),
                child_workflow_identity=baseline.child_workflow_identity,
                child_execution_plan_identity=(baseline.child_execution_plan_identity),
                child_subject_identity=baseline.child_subject_identity,
                admitted_inputs=(baseline.admitted_inputs[0],),
                export_declarations=baseline.export_declarations,
                creator_authority_identity=baseline.creator_authority_identity,
                creator_manifest_identity=baseline.creator_manifest_identity,
                creator_deployment_binding_identity=(
                    baseline.creator_deployment_binding_identity
                ),
                contract_version=baseline.contract_version,
                child_workflow=child_workflow,
                creator_deployment_binding=deployment_binding,
            )

    def test_constructor__different_workflow_identity__rejects_command(self) -> None:
        child_workflow = workflow()
        deployment_binding = binding()
        _, _, baseline = command()

        with pytest.raises(ValueError, match="Workflow identity differs"):
            ChildRunCreateCommand(
                creation_dispatch_identity=baseline.creation_dispatch_identity,
                creation_request_identity=baseline.creation_request_identity,
                parent_workflow_run_identity=baseline.parent_workflow_run_identity,
                parent_task_invocation_identity=(
                    baseline.parent_task_invocation_identity
                ),
                parent_task_occurrence_identity=(
                    baseline.parent_task_occurrence_identity
                ),
                preallocated_child_target_identity=(
                    baseline.preallocated_child_target_identity
                ),
                child_workflow_identity=TaskContentIdentity(
                    "projectkoios.workflow.task:1:" + "f" * 64
                ),
                child_execution_plan_identity=(baseline.child_execution_plan_identity),
                child_subject_identity=baseline.child_subject_identity,
                admitted_inputs=(),
                export_declarations=(),
                creator_authority_identity=baseline.creator_authority_identity,
                creator_manifest_identity=(
                    deployment_binding.creator_manifest_identity
                ),
                creator_deployment_binding_identity=deployment_binding.identity,
                contract_version=baseline.contract_version,
                child_workflow=child_workflow,
                creator_deployment_binding=deployment_binding,
            )

    def test_codec__canonical_round_trip__requires_exact_workflow_context(self) -> None:
        child_workflow, deployment_binding, value = command_with_ports()

        payload = encode_child_run_record(value)
        decoded = decode_child_run_record(
            payload,
            child_workflow=child_workflow,
            creator_deployment_binding=deployment_binding,
        )

        assert decoded == value
        assert encode_child_run_record(decoded) == payload
        represented = json.loads(payload)
        assert represented["child_workflow_identity"] == child_workflow.identity.value
        admissions = {
            item["port_name"]: item for item in represented["admitted_inputs"]
        }
        assert admissions["constructor-input"]["boundary_kind"] == "CONSTRUCTOR"
        assert admissions["method-input"]["boundary_kind"] == "METHOD"
        assert represented["export_declarations"][0]["port_name"] == "result"
        assert "child_definition_revision_identity" not in represented
        assert "port_declaration_identity" not in admissions["constructor-input"]

    def test_codec__missing_workflow_context__rejects_command_reconstruction(
        self,
    ) -> None:
        _, deployment_binding, value = command()

        with pytest.raises(ValueError, match="exact Workflow/binding"):
            decode_child_run_record(
                encode_child_run_record(value),
                creator_deployment_binding=deployment_binding,
            )

    def test_results__created__retains_workflow_identity_in_relation(self) -> None:
        _, _, value = command()
        results = ChildRunCreateResults(command=value)
        run_identity = WorkflowRunIdentity("child-run")
        net_identity = WorkflowNetInstanceIdentity("child-net")
        observation_identity = WorkflowRetainedObservationReferenceIdentity(
            "observation"
        )

        result = results.created(
            actual_child_run_identity=run_identity,
            actual_child_net_instance_identity=net_identity,
            observation_reference_identity=observation_identity,
        )
        exact_existing = results.exact_existing(
            actual_child_run_identity=run_identity,
            actual_child_net_instance_identity=net_identity,
            observation_reference_identity=observation_identity,
        )

        assert result.relation.child_workflow_identity == value.child_workflow_identity
        assert (
            result.relation.child_execution_plan_identity
            == value.child_execution_plan_identity
        )
        assert result.command_identity == value.identity
        assert result.identity != exact_existing.identity
