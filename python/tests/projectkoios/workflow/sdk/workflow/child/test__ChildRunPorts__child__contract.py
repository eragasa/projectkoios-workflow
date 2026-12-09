"""Software verification for child Workflow creator and observer ports."""

from __future__ import annotations

from dataclasses import replace

import pytest
from _child_run_fixture import binding, command, query, relation

from projectkoios.workflow.sdk.identities import WorkflowNetInstanceIdentity
from projectkoios.workflow.sdk.workflow.child.creation import (
    ChildRunCreateCommand,
    ChildRunCreateResult,
    ChildRunCreateResults,
    ChildRunCreator,
    ChildRunCreatorDeploymentBinding,
)
from projectkoios.workflow.sdk.workflow.child.observation import (
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
    ChildRunRegistryObserver,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowChildRegistrySourceIdentity,
    WorkflowDeploymentIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
)

pytestmark = pytest.mark.software_verification


class TestChildRunPorts:
    """Own runtime-enforced creator and observer port contract tests."""

    def test_creator__exact_command__invokes_once_and_correlates(self) -> None:
        """The creator validates its binding and returns one correlated result."""
        _, deployment_binding, create_command = command()
        calls: list[ChildRunCreateCommand] = []

        class Creator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return deployment_binding

            def _create(
                self, *, command: ChildRunCreateCommand
            ) -> ChildRunCreateResult:
                calls.append(command)
                return ChildRunCreateResults(command=command).created(
                    actual_child_run_identity=WorkflowRunIdentity("child-run"),
                    actual_child_net_instance_identity=WorkflowNetInstanceIdentity(
                        "child-net"
                    ),
                    observation_reference_identity=(
                        WorkflowRetainedObservationReferenceIdentity("observation")
                    ),
                )

        result = Creator().create(command=create_command)

        assert calls == [create_command]
        assert result.command_identity == create_command.identity

    def test_creator__different_binding__rejects_before_invocation(self) -> None:
        """A creator with another deployment binding cannot invoke its hook."""
        _, _, create_command = command()
        wrong_binding = replace(
            binding(),
            deployment_identity=WorkflowDeploymentIdentity("other-deployment"),
        )
        calls: list[ChildRunCreateCommand] = []

        class Creator(ChildRunCreator):
            __slots__ = ()

            @property
            def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
                return wrong_binding

            def _create(
                self, *, command: ChildRunCreateCommand
            ) -> ChildRunCreateResult:
                calls.append(command)
                return ChildRunCreateResults(command=command).error(
                    failure_codes=("UNEXPECTED",)
                )

        with pytest.raises(ValueError, match="binding differs"):
            Creator().create(command=create_command)

        assert calls == []

    def test_observer__exact_query__invokes_once_and_correlates(self) -> None:
        """The observer invokes once and returns exact retained observation state."""
        _, _, create_command = command()
        observe_query = query(create_command)
        calls: list[ChildRunObserveQuery] = []

        class Observer(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
                calls.append(query)
                return ChildRunObserveResults(query=query).exact_existing(
                    relation=relation(create_command),
                    observed_registry_snapshot_identity=(
                        WorkflowChildRegistrySnapshotIdentity("snapshot")
                    ),
                    observation_reference_identity=(
                        WorkflowRetainedObservationReferenceIdentity("observation")
                    ),
                )

        result = Observer().observe(query=observe_query)

        assert calls == [observe_query]
        assert result.query_identity == observe_query.identity

    def test_observer__different_query_result__rejects_after_one_invocation(
        self,
    ) -> None:
        """The observer rejects a result correlated to another exact query."""
        _, _, create_command = command()
        baseline_query = query(create_command)
        requested_query = replace(
            baseline_query,
            registry_source_identity=WorkflowChildRegistrySourceIdentity(
                "other-registry"
            ),
        )
        calls: list[ChildRunObserveQuery] = []

        class Observer(ChildRunRegistryObserver):
            __slots__ = ()

            def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
                calls.append(query)
                return ChildRunObserveResults(query=baseline_query).absent(
                    observed_registry_snapshot_identity=(
                        WorkflowChildRegistrySnapshotIdentity("snapshot")
                    ),
                    observation_reference_identity=(
                        WorkflowRetainedObservationReferenceIdentity("observation")
                    ),
                )

        with pytest.raises(ValueError, match="correlation differs"):
            Observer().observe(query=requested_query)

        assert calls == [requested_query]
