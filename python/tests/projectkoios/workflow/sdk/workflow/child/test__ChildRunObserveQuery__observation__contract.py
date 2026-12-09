"""Software verification for child Workflow observation queries."""

from __future__ import annotations

import json

import pytest
from _child_run_fixture import command, query, relation

from projectkoios.workflow.sdk.workflow.child._codec._decoding import (
    decode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child.observation import (
    ChildRunObserveQuery,
    ChildRunObserveResults,
)
from projectkoios.workflow.sdk.workflow.child.structure import (
    ChildRunConflictObservation,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRetainedObservationReferenceIdentity,
)

pytestmark = pytest.mark.software_verification


class TestChildRunObserveQuery:
    """Own contract tests for ``ChildRunObserveQuery``."""

    def test_constructor__workflow_and_plan_expectation__derives_identity(self) -> None:
        _, _, create_command = command()
        value = query(create_command)

        assert value.expected_child_workflow_identity == (
            create_command.child_workflow_identity
        )
        assert value.expected_child_execution_plan_identity == (
            create_command.child_execution_plan_identity
        )
        assert value.identity.value.startswith(
            "projectkoios.workflow.child-run-observe-query:1:"
        )

    def test_codec__canonical_round_trip__uses_workflow_vocabulary(self) -> None:
        _, _, create_command = command()
        value = query(create_command)

        payload = encode_child_run_record(value)
        decoded = decode_child_run_record(payload)

        assert decoded == value
        represented = json.loads(payload)
        assert represented["expected_child_workflow_identity"] == (
            create_command.child_workflow_identity.value
        )
        assert "expected_child_definition_revision_identity" not in represented

    def test_results__exact_existing__correlates_workflow_relation(self) -> None:
        _, _, create_command = command()
        value = query(create_command)
        runtime_relation = relation(create_command)

        observed = ChildRunObserveResults(query=value).exact_existing(
            relation=runtime_relation,
            observed_registry_snapshot_identity=(
                WorkflowChildRegistrySnapshotIdentity("snapshot")
            ),
            observation_reference_identity=(
                WorkflowRetainedObservationReferenceIdentity("observation")
            ),
        )

        assert observed.relation == runtime_relation
        assert observed.query_identity == value.identity

    def test_results__mismatched_plan_conflict__is_demonstrable(self) -> None:
        _, _, create_command = command()
        value = query(create_command)
        conflict = ChildRunConflictObservation(
            observed_child_run_identity=None,
            observed_child_net_instance_identity=None,
            observed_workflow_identity=create_command.child_workflow_identity,
            observed_execution_plan_identity=WorkflowExecutionPlanIdentity(
                "projectkoios.workflow.execution-plan:1:" + "e" * 64
            ),
            contract_version=create_command.contract_version,
        )

        observed = ChildRunObserveResults(query=value).conflict(
            conflicts=(conflict,),
            observed_registry_snapshot_identity=(
                WorkflowChildRegistrySnapshotIdentity("snapshot")
            ),
            observation_reference_identity=(
                WorkflowRetainedObservationReferenceIdentity("observation")
            ),
        )

        assert observed.conflicts == (conflict,)

    def test_constructor__wrong_nominal_workflow_identity__rejects(self) -> None:
        _, _, create_command = command()

        with pytest.raises(TypeError, match="expected_child_workflow_identity"):
            ChildRunObserveQuery(
                creation_request_identity=create_command.creation_request_identity,
                preallocated_child_target_identity=(
                    create_command.preallocated_child_target_identity
                ),
                expected_child_workflow_identity=create_command.child_execution_plan_identity,  # type: ignore[arg-type]
                expected_child_execution_plan_identity=(
                    create_command.child_execution_plan_identity
                ),
                registry_observer_authority_identity=(
                    query(create_command).registry_observer_authority_identity
                ),
                registry_source_identity=query(create_command).registry_source_identity,
                requested_registry_snapshot_identity=None,
                contract_version=create_command.contract_version,
            )
