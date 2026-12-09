"""Immutable semantic bindings retained by Workflow execution plans."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.firing import WorkflowFirerDescriptor
from projectkoios.workflow.sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.composition.records import TaskConnection
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowChildPlanBindingIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowTaskImplementationBindingIdentity,
)

from ._execution_plan_validation import validate_contract_version

_SERIALIZER = TypedJsonMappingSerializer()
_TASK_IMPLEMENTATION_PREFIX = (
    "projectkoios.workflow.task-implementation-binding:1:"
)
_EFFECTFUL_TASK_METHOD_IMPLEMENTATION_PREFIX = (
    "projectkoios.workflow.effectful-task-method-implementation-binding:1:"
)
_CHILD_PLAN_PREFIX = "projectkoios.workflow.child-plan-binding:1:"


def _content_identity(
    *, prefix: str, values: dict[str, SerializableValue]
) -> str:
    return prefix + hashlib.sha256(_SERIALIZER.serialize(values)).hexdigest()


def _require_path(value: object, label: str) -> tuple[str, ...]:
    if type(value) is not tuple or any(type(item) is not str for item in value):
        raise TypeError(f"{label} must be a tuple of strings")
    if not value or any(not item for item in value):
        raise ValueError(f"{label} must contain nonempty Task names")
    return value


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskImplementationBinding:
    """Bind a flattened Task method to its pure implementation."""

    identity: WorkflowTaskImplementationBindingIdentity = field(init=False)
    task_identity: TaskContentIdentity
    method_boundary_identity: TaskMethodBoundaryIdentity
    task_path: tuple[str, ...]
    transition_name: CpnTransitionName
    firer_descriptor: WorkflowFirerDescriptor
    integration_manifest: WorkflowIntegrationManifest
    contract_version: str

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
        _require_path(self.task_path, "task_path")
        if type(self.transition_name) is not CpnTransitionName:
            raise TypeError("transition_name must be CpnTransitionName")
        if type(self.firer_descriptor) is not WorkflowFirerDescriptor:
            raise TypeError("firer_descriptor must be WorkflowFirerDescriptor")
        if type(self.integration_manifest) is not WorkflowIntegrationManifest:
            raise TypeError(
                "integration_manifest must be WorkflowIntegrationManifest"
            )
        if (
            self.firer_descriptor
            not in self.integration_manifest.firer_descriptors
        ):
            raise ValueError(
                "manifest does not contain the selected descriptor"
            )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowTaskImplementationBindingIdentity(
                _content_identity(
                    prefix=_TASK_IMPLEMENTATION_PREFIX,
                    values={
                        "task_identity": self.task_identity.value,
                        "method_boundary_identity": (
                            self.method_boundary_identity.value
                        ),
                        "task_path": self.task_path,
                        "transition_name": self.transition_name.value,
                        "firer_identity": self.firer_descriptor.identity.value,
                        "firer_implementation_identity": (
                            self.firer_descriptor.implementation_identity.value
                        ),
                        "integration_manifest_identity": (
                            self.integration_manifest.identity.value
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulTaskMethodImplementationBinding:
    """Bind a flattened effectful Task method to immutable semantics."""

    content_identity: str = field(init=False)
    task_identity: TaskContentIdentity
    method_boundary_identity: TaskMethodBoundaryIdentity
    task_path: tuple[str, ...]
    transition_name: CpnTransitionName
    descriptor: EffectfulTaskMethodImplementationDescriptor
    manifest: EffectfulTaskMethodImplementationManifest
    contract_version: str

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
        _require_path(self.task_path, "task_path")
        if type(self.transition_name) is not CpnTransitionName:
            raise TypeError("transition_name must be CpnTransitionName")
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
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "content_identity",
            _content_identity(
                prefix=_EFFECTFUL_TASK_METHOD_IMPLEMENTATION_PREFIX,
                values={
                    "task_identity": self.task_identity.value,
                    "method_boundary_identity": (
                        self.method_boundary_identity.value
                    ),
                    "task_path": self.task_path,
                    "transition_name": self.transition_name.value,
                    "descriptor_content_identity": (
                        self.descriptor.content_identity
                    ),
                    "manifest_content_identity": self.manifest.content_identity,
                    "contract_version": self.contract_version,
                },
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowChildPlanBinding:
    """Bind one parent-local child Workflow occurrence to a separate plan."""

    identity: WorkflowChildPlanBindingIdentity = field(init=False)
    task_identity: TaskContentIdentity
    task_path: tuple[str, ...]
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.task_identity) is not TaskContentIdentity:
            raise TypeError("task_identity must be TaskContentIdentity")
        _require_path(self.task_path, "task_path")
        if (
            type(self.child_execution_plan_identity)
            is not WorkflowExecutionPlanIdentity
        ):
            raise TypeError(
                "child_execution_plan_identity must be "
                "WorkflowExecutionPlanIdentity"
            )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildPlanBindingIdentity(
                _content_identity(
                    prefix=_CHILD_PLAN_PREFIX,
                    values={
                        "task_identity": self.task_identity.value,
                        "task_path": self.task_path,
                        "child_execution_plan_identity": (
                            self.child_execution_plan_identity.value
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowRetainedPayloadBinding:
    """Retain one authored domain-payload source for a flattened Task input."""

    task_path: tuple[str, ...]
    connection: TaskConnection

    def __post_init__(self) -> None:
        _require_path(self.task_path, "task_path")
        if type(self.connection) is not TaskConnection:
            raise TypeError("connection must be TaskConnection")

    def semantic_mapping(self) -> dict[str, SerializableValue]:
        return {
            "task_path": self.task_path,
            "connection": self.connection.to_dict(),
        }


__all__: tuple[str, ...] = ()
