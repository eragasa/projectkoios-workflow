"""Software verification for child Workflow runtime relations."""

from __future__ import annotations

import json

import pytest
from _child_run_fixture import command, relation

from projectkoios.workflow.sdk.workflow.child._codec._decoding import (
    decode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child.structure import (
    ChildRunRuntimeRelation,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

pytestmark = pytest.mark.software_verification


class TestChildRunRuntimeRelation:
    """Own contract tests for ``ChildRunRuntimeRelation``."""

    def test_constructor__source_workflow_identity__is_retained(self) -> None:
        _, _, create_command = command()
        value = relation(create_command)

        assert value.child_workflow_identity == create_command.child_workflow_identity
        assert value.identity.value.startswith(
            "projectkoios.workflow.child-run-runtime-relation:1:"
        )

    def test_codec__canonical_round_trip__omits_legacy_revision_field(self) -> None:
        _, _, create_command = command()
        value = relation(create_command)

        payload = encode_child_run_record(value)
        decoded = decode_child_run_record(payload)

        assert decoded == value
        represented = json.loads(payload)
        assert represented["child_workflow_identity"] == (
            create_command.child_workflow_identity.value
        )
        assert "child_definition_revision_identity" not in represented

    def test_constructor__same_parent_and_child_run__rejects_relation(self) -> None:
        _, _, create_command = command()
        baseline = relation(create_command)

        with pytest.raises(ValueError, match="must differ"):
            ChildRunRuntimeRelation(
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
                actual_child_run_identity=WorkflowRunIdentity("parent-run"),
                actual_child_net_instance_identity=(
                    baseline.actual_child_net_instance_identity
                ),
                child_workflow_identity=baseline.child_workflow_identity,
                child_execution_plan_identity=(baseline.child_execution_plan_identity),
                child_subject_identity=baseline.child_subject_identity,
                contract_version=baseline.contract_version,
            )
