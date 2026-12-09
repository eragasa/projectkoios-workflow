"""Software verification for the complete child Workflow record codec."""

from __future__ import annotations

import json

import pytest
from _child_run_fixture import command, command_with_ports, query, relation

from projectkoios.workflow.sdk.identities import WorkflowNetInstanceIdentity
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.child._codec._decoding import (
    decode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateOutcome,
    ChildRunCreateResults,
)
from projectkoios.workflow.sdk.workflow.child.observation import (
    ChildRunObserveOutcome,
    ChildRunObserveResults,
)
from projectkoios.workflow.sdk.workflow.child.structure import (
    ChildRunConflictObservation,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
)

pytestmark = pytest.mark.software_verification


class TestChildRunCodec:
    """Own full closed-variant codec tests for child Workflow records."""

    @staticmethod
    def _conflict() -> ChildRunConflictObservation:
        """Return one demonstrable conflict with a different Workflow identity."""
        return ChildRunConflictObservation(
            observed_child_run_identity=None,
            observed_child_net_instance_identity=None,
            observed_workflow_identity=TaskContentIdentity(
                "projectkoios.workflow.task:1:" + "f" * 64
            ),
            observed_execution_plan_identity=None,
            contract_version="0.2.0a1",
        )

    def test_codec__create_outcomes__round_trip_every_closed_variant(self) -> None:
        """Every create outcome preserves exact type, state, and identity."""
        _, _, create_command = command()
        outcomes = ChildRunCreateResults(command=create_command)
        observation = WorkflowRetainedObservationReferenceIdentity("observation")
        conflict = self._conflict()
        values: tuple[ChildRunCreateOutcome, ...] = (
            outcomes.created(
                actual_child_run_identity=WorkflowRunIdentity("child-run"),
                actual_child_net_instance_identity=WorkflowNetInstanceIdentity(
                    "child-net"
                ),
                observation_reference_identity=observation,
            ),
            outcomes.exact_existing(
                actual_child_run_identity=WorkflowRunIdentity("child-run"),
                actual_child_net_instance_identity=WorkflowNetInstanceIdentity(
                    "child-net"
                ),
                observation_reference_identity=observation,
            ),
            outcomes.conflict(
                conflicts=(conflict,),
                observation_reference_identity=observation,
            ),
            outcomes.rejected(
                reason_codes=("REJECTED",),
                observation_reference_identity=observation,
            ),
            outcomes.indeterminate(observation_reference_identity=observation),
            outcomes.error(failure_codes=("ERROR",)),
            outcomes.error_with_observation(
                failure_codes=("ERROR",),
                observation_reference_identity=observation,
            ),
        )

        for value in values:
            payload = encode_child_run_record(value)
            decoded = decode_child_run_record(payload)

            assert type(decoded) is type(value)
            assert decoded == value
            assert decoded.identity == value.identity
        assert len({value.identity for value in values}) == len(values)

    def test_codec__observe_outcomes__round_trip_every_closed_variant(self) -> None:
        """Every observe outcome preserves exact type, state, and identity."""
        _, _, create_command = command()
        observe_query = query(create_command)
        outcomes = ChildRunObserveResults(query=observe_query)
        observation = WorkflowRetainedObservationReferenceIdentity("observation")
        snapshot = WorkflowChildRegistrySnapshotIdentity("snapshot")
        conflict = self._conflict()
        values: tuple[ChildRunObserveOutcome, ...] = (
            outcomes.exact_existing(
                relation=relation(create_command),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            outcomes.absent(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            outcomes.conflict(
                conflicts=(conflict,),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            outcomes.indeterminate(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            outcomes.error(failure_codes=("ERROR",)),
            outcomes.error_with_observation(
                failure_codes=("ERROR",),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        )

        for value in values:
            payload = encode_child_run_record(value)
            decoded = decode_child_run_record(payload)

            assert type(decoded) is type(value)
            assert decoded == value
            assert decoded.identity == value.identity
        assert len({value.identity for value in values}) == len(values)

    def test_decode__admission_boundary_kind__rejects_nominal_mismatch(self) -> None:
        """A changed wire discriminator cannot reinterpret a boundary identity."""
        child_workflow, deployment_binding, value = command_with_ports()
        represented = json.loads(encode_child_run_record(value))
        constructor_admission = next(
            item
            for item in represented["admitted_inputs"]
            if item["boundary_kind"] == "CONSTRUCTOR"
        )
        constructor_admission["boundary_kind"] = "METHOD"
        payload = (json.dumps(represented, indent=2, sort_keys=True) + "\n").encode()

        with pytest.raises(ValueError):
            decode_child_run_record(
                payload,
                child_workflow=child_workflow,
                creator_deployment_binding=deployment_binding,
            )
