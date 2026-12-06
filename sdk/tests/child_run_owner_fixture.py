from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from projectkoios.workflow_sdk.child_run.creation import ChildRunCreateCommand
from projectkoios.workflow_sdk.child_run.observation import ChildRunObserveQuery
from projectkoios.workflow_sdk.child_run.structure import ChildRunRuntimeRelation
from projectkoios.workflow_sdk.identities import (
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class CreatedChildEvidence:
    run_identity: WorkflowRunIdentity
    net_instance_identity: WorkflowNetInstanceIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

    def __post_init__(self) -> None:
        if type(self.run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be exact")
        if type(self.net_instance_identity) is not WorkflowNetInstanceIdentity:
            raise TypeError("net_instance_identity must be exact")
        if (
            type(self.observation_reference_identity)
            is not WorkflowRetainedObservationReferenceIdentity
        ):
            raise TypeError("observation_reference_identity must be exact")


class SimulationChildAction(ABC):
    __slots__ = ()

    @abstractmethod
    def create_child(self, *, command: ChildRunCreateCommand) -> CreatedChildEvidence:
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class ObservedExactEvidence:
    relation: ChildRunRuntimeRelation
    snapshot_identity: WorkflowChildRegistrySnapshotIdentity
    observation_reference_identity: WorkflowRetainedObservationReferenceIdentity

    def __post_init__(self) -> None:
        if type(self.relation) is not ChildRunRuntimeRelation:
            raise TypeError("relation must be exact")
        if type(self.snapshot_identity) is not WorkflowChildRegistrySnapshotIdentity:
            raise TypeError("snapshot_identity must be exact")
        if (
            type(self.observation_reference_identity)
            is not WorkflowRetainedObservationReferenceIdentity
        ):
            raise TypeError("observation_reference_identity must be exact")


class SimulationObservationAction(ABC):
    __slots__ = ()

    @abstractmethod
    def observe_exact(self, *, query: ChildRunObserveQuery) -> ObservedExactEvidence:
        raise NotImplementedError


class FakeSimulationProviderClient:
    __slots__ = (
        "__weakref__",
        "_create_error",
        "_created_evidence",
        "_observe_error",
        "_observed_evidence",
        "create_commands",
        "observe_queries",
    )

    def __init__(
        self,
        *,
        created_evidence: CreatedChildEvidence,
        observed_evidence: ObservedExactEvidence,
        create_error: Exception | None = None,
        observe_error: Exception | None = None,
    ) -> None:
        if type(created_evidence) is not CreatedChildEvidence:
            raise TypeError("created_evidence must be exact")
        if type(observed_evidence) is not ObservedExactEvidence:
            raise TypeError("observed_evidence must be exact")
        if create_error is not None and not isinstance(create_error, Exception):
            raise TypeError("create_error must be an exception or None")
        if observe_error is not None and not isinstance(observe_error, Exception):
            raise TypeError("observe_error must be an exception or None")
        self._created_evidence = created_evidence
        self._observed_evidence = observed_evidence
        self._create_error = create_error
        self._observe_error = observe_error
        self.create_commands: list[ChildRunCreateCommand] = []
        self.observe_queries: list[ChildRunObserveQuery] = []

    def create_child(self, *, command: ChildRunCreateCommand) -> CreatedChildEvidence:
        if type(command) is not ChildRunCreateCommand:
            raise TypeError("command must be exact")
        self.create_commands.append(command)
        if self._create_error is not None:
            raise self._create_error
        return self._created_evidence

    def observe_exact(self, *, query: ChildRunObserveQuery) -> ObservedExactEvidence:
        if type(query) is not ChildRunObserveQuery:
            raise TypeError("query must be exact")
        self.observe_queries.append(query)
        if self._observe_error is not None:
            raise self._observe_error
        return self._observed_evidence


@dataclass(frozen=True, slots=True, kw_only=True)
class FakeSimulationChildAction(SimulationChildAction):
    client: FakeSimulationProviderClient

    def __post_init__(self) -> None:
        if type(self.client) is not FakeSimulationProviderClient:
            raise TypeError("client must be exact")

    def create_child(self, *, command: ChildRunCreateCommand) -> CreatedChildEvidence:
        return self.client.create_child(command=command)


@dataclass(frozen=True, slots=True, kw_only=True)
class FakeSimulationObservationAction(SimulationObservationAction):
    client: FakeSimulationProviderClient

    def __post_init__(self) -> None:
        if type(self.client) is not FakeSimulationProviderClient:
            raise TypeError("client must be exact")

    def observe_exact(self, *, query: ChildRunObserveQuery) -> ObservedExactEvidence:
        return self.client.observe_exact(query=query)
