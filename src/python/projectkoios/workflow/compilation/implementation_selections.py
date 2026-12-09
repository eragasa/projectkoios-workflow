"""Post-authoring implementation selections consumed by Workflow compilation."""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.workflow.sdk.firing import WorkflowFirerDescriptor
from projectkoios.workflow.sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskImplementationSelection:
    """Select one owner implementation for one immutable pure Task method."""

    task_identity: TaskContentIdentity
    method_boundary_identity: TaskMethodBoundaryIdentity
    firer_descriptor: WorkflowFirerDescriptor
    integration_manifest: WorkflowIntegrationManifest

    def __post_init__(self) -> None:
        if type(self.task_identity) is not TaskContentIdentity:
            raise TypeError("task_identity must be TaskContentIdentity")
        if (
            type(self.method_boundary_identity)
            is not TaskMethodBoundaryIdentity
        ):
            raise TypeError(
                "method_boundary_identity must be TaskMethodBoundaryIdentity"
            )
        if type(self.firer_descriptor) is not WorkflowFirerDescriptor:
            raise TypeError("firer_descriptor must be WorkflowFirerDescriptor")
        if type(self.integration_manifest) is not WorkflowIntegrationManifest:
            raise TypeError(
                "integration_manifest must be WorkflowIntegrationManifest"
            )
        if (
            sum(
                descriptor == self.firer_descriptor
                for descriptor in self.integration_manifest.firer_descriptors
            )
            != 1
        ):
            raise ValueError(
                "manifest must contain the exact firer descriptor once"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulTaskMethodImplementationSelection:
    """Select one exact implementation for one effectful Task method."""

    task_identity: TaskContentIdentity
    method_boundary_identity: TaskMethodBoundaryIdentity
    descriptor: EffectfulTaskMethodImplementationDescriptor
    manifest: EffectfulTaskMethodImplementationManifest

    def __post_init__(self) -> None:
        if type(self.task_identity) is not TaskContentIdentity:
            raise TypeError("task_identity must be TaskContentIdentity")
        if (
            type(self.method_boundary_identity)
            is not TaskMethodBoundaryIdentity
        ):
            raise TypeError(
                "method_boundary_identity must be TaskMethodBoundaryIdentity"
            )
        if (
            type(self.descriptor)
            is not EffectfulTaskMethodImplementationDescriptor
        ):
            raise TypeError(
                "descriptor must be EffectfulTaskMethodImplementationDescriptor"
            )
        if type(self.manifest) is not EffectfulTaskMethodImplementationManifest:
            raise TypeError(
                "manifest must be EffectfulTaskMethodImplementationManifest"
            )
        if (
            sum(item == self.descriptor for item in self.manifest.descriptors)
            != 1
        ):
            raise ValueError("manifest must contain the exact descriptor once")


__all__: tuple[str, ...] = ()
