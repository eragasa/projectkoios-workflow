"""Immutable compiled Workflow execution-plan records."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
)

from ._execution_plan_validation import (
    MAX_PLAN_ITEMS,
    validate_contract_version,
)
from .compiler_descriptor import WorkflowCompilerDescriptor
from .cpn_execution_profile import WorkflowCpnExecutionProfile
from .execution_plan_bindings import (
    WorkflowChildPlanBinding,
    WorkflowEffectfulTaskMethodImplementationBinding,
    WorkflowRetainedPayloadBinding,
    WorkflowTaskImplementationBinding,
)

_SERIALIZER = TypedJsonMappingSerializer()
_COMPILED_CPN_PREFIX = "projectkoios.workflow.canonical-cpn-definition:1:"
_EXECUTION_PLAN_PREFIX = "projectkoios.workflow.execution-plan:1:"
_EXECUTION_PLAN_CLOSURE_PREFIX = (
    "projectkoios.workflow.execution-plan-closure:1:"
)


def _content_identity(
    *, prefix: str, values: dict[str, SerializableValue]
) -> str:
    return prefix + hashlib.sha256(_SERIALIZER.serialize(values)).hexdigest()


def _require_tuple[T](
    value: object,
    expected: type[T],
    label: str,
) -> tuple[T, ...]:
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    if len(value) > MAX_PLAN_ITEMS:
        raise ValueError(f"{label} exceeds {MAX_PLAN_ITEMS} entries")
    if any(type(item) is not expected for item in value):
        raise TypeError(f"{label} contains an invalid item type")
    return value


def _identity_values(
    values: tuple[
        WorkflowTaskImplementationBinding | WorkflowChildPlanBinding,
        ...,
    ],
) -> tuple[str, ...]:
    return tuple(value.identity.value for value in values)


def _content_identity_values(
    values: tuple[WorkflowEffectfulTaskMethodImplementationBinding, ...],
) -> tuple[str, ...]:
    return tuple(value.content_identity for value in values)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCompiledCpnDefinition:
    """Retain the exact deterministic flat CPN compiled for one Workflow."""

    identity: WorkflowCanonicalCpnDefinitionIdentity = field(init=False)
    workflow_identity: TaskContentIdentity
    representation_profile_identity: WorkflowCpnProfileComponentIdentity
    definition: CpnDefinition
    sha256: str = field(init=False)
    byte_size: int = field(init=False)
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.workflow_identity) is not TaskContentIdentity:
            raise TypeError("workflow_identity must be TaskContentIdentity")
        if type(self.representation_profile_identity) is not (
            WorkflowCpnProfileComponentIdentity
        ):
            raise TypeError(
                "representation_profile_identity must be "
                "WorkflowCpnProfileComponentIdentity"
            )
        if type(self.definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        validate_contract_version(self.contract_version)
        canonical = self.definition.to_json()
        digest = hashlib.sha256(canonical).hexdigest()
        object.__setattr__(self, "sha256", digest)
        object.__setattr__(self, "byte_size", len(canonical))
        object.__setattr__(
            self,
            "identity",
            WorkflowCanonicalCpnDefinitionIdentity(
                _content_identity(
                    prefix=_COMPILED_CPN_PREFIX,
                    values={
                        "workflow_identity": self.workflow_identity.value,
                        "representation_profile_identity": (
                            self.representation_profile_identity.value
                        ),
                        "definition_sha256": digest,
                        "definition_byte_size": len(canonical),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )

    @property
    def canonical_bytes(self) -> bytes:
        """Return standard canonical typed JSON for the flat CPN definition."""
        return self.definition.to_json()


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionPlan:
    """Close one separately persisted Workflow boundary and its flat CPN."""

    identity: WorkflowExecutionPlanIdentity = field(init=False)
    workflow_identity: TaskContentIdentity
    compiled_cpn_definition: WorkflowCompiledCpnDefinition
    cpn_execution_profile: WorkflowCpnExecutionProfile
    task_implementation_bindings: tuple[WorkflowTaskImplementationBinding, ...]
    effectful_task_method_bindings: tuple[
        WorkflowEffectfulTaskMethodImplementationBinding, ...
    ]
    child_plan_bindings: tuple[WorkflowChildPlanBinding, ...]
    retained_payload_bindings: tuple[WorkflowRetainedPayloadBinding, ...]
    compiler_descriptor: WorkflowCompilerDescriptor
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.workflow_identity) is not TaskContentIdentity:
            raise TypeError("workflow_identity must be TaskContentIdentity")
        if (
            type(self.compiled_cpn_definition)
            is not WorkflowCompiledCpnDefinition
        ):
            raise TypeError(
                "compiled_cpn_definition must be WorkflowCompiledCpnDefinition"
            )
        if (
            self.compiled_cpn_definition.workflow_identity
            != self.workflow_identity
        ):
            raise ValueError("compiled CPN belongs to another Workflow")
        if type(self.cpn_execution_profile) is not WorkflowCpnExecutionProfile:
            raise TypeError(
                "cpn_execution_profile must be WorkflowCpnExecutionProfile"
            )
        if type(self.compiler_descriptor) is not WorkflowCompilerDescriptor:
            raise TypeError(
                "compiler_descriptor must be WorkflowCompilerDescriptor"
            )
        for name, expected in (
            ("task_implementation_bindings", WorkflowTaskImplementationBinding),
            (
                "effectful_task_method_bindings",
                WorkflowEffectfulTaskMethodImplementationBinding,
            ),
            ("child_plan_bindings", WorkflowChildPlanBinding),
            ("retained_payload_bindings", WorkflowRetainedPayloadBinding),
        ):
            values = _require_tuple(getattr(self, name), expected, name)
            keys = tuple(
                (
                    item.identity.value
                    if hasattr(item, "identity")
                    else item.content_identity
                    if hasattr(item, "content_identity")
                    else repr(item)
                )
                for item in values
            )
            if len(set(keys)) != len(keys):
                raise ValueError(f"{name} must be unique")
            if keys != tuple(sorted(keys)):
                raise ValueError(f"{name} must be canonically ordered")
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowExecutionPlanIdentity(
                _content_identity(
                    prefix=_EXECUTION_PLAN_PREFIX,
                    values={
                        "workflow_identity": self.workflow_identity.value,
                        "compiled_cpn_definition_identity": (
                            self.compiled_cpn_definition.identity.value
                        ),
                        "cpn_execution_profile_identity": (
                            self.cpn_execution_profile.identity.value
                        ),
                        "task_implementation_binding_identities": (
                            _identity_values(self.task_implementation_bindings)
                        ),
                        "effectful_task_method_binding_content_identities": (
                            _content_identity_values(
                                self.effectful_task_method_bindings
                            )
                        ),
                        "child_plan_binding_identities": _identity_values(
                            self.child_plan_bindings
                        ),
                        "retained_payload_bindings": tuple(
                            item.semantic_mapping()
                            for item in self.retained_payload_bindings
                        ),
                        "compiler_descriptor_identity": (
                            self.compiler_descriptor.identity.value
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionPlanClosure:
    """Retain the root plan and all separate child Workflow plans."""

    identity: WorkflowExecutionPlanClosureIdentity = field(init=False)
    root_execution_plan_identity: WorkflowExecutionPlanIdentity
    plans: tuple[WorkflowExecutionPlan, ...]
    contract_version: str

    def __post_init__(self) -> None:
        if (
            type(self.root_execution_plan_identity)
            is not WorkflowExecutionPlanIdentity
        ):
            raise TypeError(
                "root_execution_plan_identity must be "
                "WorkflowExecutionPlanIdentity"
            )
        plans = _require_tuple(self.plans, WorkflowExecutionPlan, "plans")
        if not plans:
            raise ValueError("plans must not be empty")
        identities = tuple(plan.identity.value for plan in plans)
        if len(set(identities)) != len(identities):
            raise ValueError("plans must be unique")
        if identities != tuple(sorted(identities)):
            raise ValueError("plans must be canonically ordered")
        by_identity = {plan.identity: plan for plan in plans}
        if self.root_execution_plan_identity not in by_identity:
            raise ValueError("plan closure does not contain its root")
        reached: set[WorkflowExecutionPlanIdentity] = set()
        visiting: set[WorkflowExecutionPlanIdentity] = set()

        def visit(identity: WorkflowExecutionPlanIdentity) -> None:
            if identity in reached:
                return
            if identity in visiting:
                raise ValueError("plan closure contains a child-plan cycle")
            plan = by_identity.get(identity)
            if plan is None:
                raise ValueError("plan closure is incomplete")
            visiting.add(identity)
            for binding in plan.child_plan_bindings:
                visit(binding.child_execution_plan_identity)
            visiting.remove(identity)
            reached.add(identity)

        visit(self.root_execution_plan_identity)
        if reached != set(by_identity):
            raise ValueError("plan closure contains unreachable plans")
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowExecutionPlanClosureIdentity(
                _content_identity(
                    prefix=_EXECUTION_PLAN_CLOSURE_PREFIX,
                    values={
                        "root_execution_plan_identity": (
                            self.root_execution_plan_identity.value
                        ),
                        "execution_plan_identities": identities,
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


__all__: tuple[str, ...] = ()
