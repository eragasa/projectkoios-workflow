"""Immutable Task/Workflow compilation plan records."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.firing import WorkflowFirerDescriptor
from projectkoios.workflow.sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.composition.records import TaskConnection
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowChildPlanBindingIdentity,
    WorkflowCompilerDescriptorIdentity,
    WorkflowCompilerIdentity,
    WorkflowCpnExecutionProfileIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowTaskImplementationBindingIdentity,
)

from ._task_workflow_plan_validation import (
    MAX_PLAN_ITEMS,
    validate_contract_version,
    validate_plan_sha256,
    validate_version,
)

_CONTRACT_VERSION = "0.2.0a1"
_SERIALIZER = TypedJsonMappingSerializer()
_COMPILER_DESCRIPTOR_PREFIX = "projectkoios.workflow.compiler-descriptor:1:"
_CPN_EXECUTION_PROFILE_PREFIX = "projectkoios.workflow.cpn-execution-profile:1:"
_COMPILED_CPN_PREFIX = "projectkoios.workflow.canonical-cpn-definition:1:"
_TASK_IMPLEMENTATION_PREFIX = (
    "projectkoios.workflow.task-implementation-binding:1:"
)
_CHILD_PLAN_PREFIX = "projectkoios.workflow.child-plan-binding:1:"
_EXECUTION_PLAN_PREFIX = "projectkoios.workflow.execution-plan:1:"
_EXECUTION_PLAN_CLOSURE_PREFIX = (
    "projectkoios.workflow.execution-plan-closure:1:"
)


def _content_identity(
    *,
    prefix: str,
    values: dict[str, SerializableValue],
) -> str:
    """Hash one standard typed mapping at exactly one identity boundary."""
    return prefix + hashlib.sha256(_SERIALIZER.serialize(values)).hexdigest()


def _require_exact(value: object, expected: type[object], label: str) -> None:
    if type(value) is not expected:
        raise TypeError(f"{label} must be {expected.__name__}")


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


def _require_path(value: object, label: str) -> tuple[str, ...]:
    if type(value) is not tuple or any(type(item) is not str for item in value):
        raise TypeError(f"{label} must be a tuple of strings")
    if not value or any(not item for item in value):
        raise ValueError(f"{label} must contain nonempty Task names")
    return value


def _identity_values(
    values: tuple[
        WorkflowTaskImplementationBinding | WorkflowChildPlanBinding,
        ...,
    ],
) -> tuple[str, ...]:
    return tuple(value.identity.value for value in values)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCompilerDescriptor:
    """Close the exact compiler implementation used for one plan."""

    identity: WorkflowCompilerDescriptorIdentity = field(init=False)
    compiler_identity: WorkflowCompilerIdentity
    compiler_version: str
    compiler_distribution_sha256: str
    contract_version: str

    def __post_init__(self) -> None:
        _require_exact(
            self.compiler_identity,
            WorkflowCompilerIdentity,
            "compiler_identity",
        )
        validate_version(self.compiler_version, "compiler_version")
        validate_plan_sha256(
            self.compiler_distribution_sha256,
            "compiler_distribution_sha256",
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowCompilerDescriptorIdentity(
                _content_identity(
                    prefix=_COMPILER_DESCRIPTOR_PREFIX,
                    values={
                        "compiler_identity": self.compiler_identity.value,
                        "compiler_version": self.compiler_version,
                        "compiler_distribution_sha256": (
                            self.compiler_distribution_sha256
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCpnExecutionProfile:
    """Close the exact CPN semantic components required by a plan."""

    identity: WorkflowCpnExecutionProfileIdentity = field(init=False)
    semantic_version: str
    value_model_identity: WorkflowCpnProfileComponentIdentity
    control_record_representation_identity: WorkflowCpnProfileComponentIdentity
    expression_grammar_identity: WorkflowCpnProfileComponentIdentity
    payload_reference_representation_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    definition_representation_identity: WorkflowCpnProfileComponentIdentity
    definition_decoder_identity: WorkflowCpnProfileComponentIdentity
    marking_representation_identity: WorkflowCpnProfileComponentIdentity
    transition_binding_representation_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    directive_representation_identity: WorkflowCpnProfileComponentIdentity
    result_representation_identity: WorkflowCpnProfileComponentIdentity
    definition_validator_identity: WorkflowCpnProfileComponentIdentity
    marking_validator_identity: WorkflowCpnProfileComponentIdentity
    control_record_schema_validator_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    expression_evaluator_identity: WorkflowCpnProfileComponentIdentity
    constructor_evaluator_identity: WorkflowCpnProfileComponentIdentity
    enabled_binding_enumerator_identity: WorkflowCpnProfileComponentIdentity
    enabled_binding_ordering_identity: WorkflowCpnProfileComponentIdentity
    binding_selector_identity: WorkflowCpnProfileComponentIdentity
    external_output_validator_identity: WorkflowCpnProfileComponentIdentity
    transition_firer_identity: WorkflowCpnProfileComponentIdentity
    contract_version: str

    def __post_init__(self) -> None:
        validate_version(self.semantic_version, "semantic_version")
        for name, component in self.component_items():
            _require_exact(component, WorkflowCpnProfileComponentIdentity, name)
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowCpnExecutionProfileIdentity(
                _content_identity(
                    prefix=_CPN_EXECUTION_PROFILE_PREFIX,
                    values={
                        "semantic_version": self.semantic_version,
                        "components": tuple(
                            (name, component.value)
                            for name, component in self.component_items()
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )

    def component_items(
        self,
    ) -> tuple[tuple[str, WorkflowCpnProfileComponentIdentity], ...]:
        names = (
            "value_model_identity",
            "control_record_representation_identity",
            "expression_grammar_identity",
            "payload_reference_representation_identity",
            "definition_representation_identity",
            "definition_decoder_identity",
            "marking_representation_identity",
            "transition_binding_representation_identity",
            "directive_representation_identity",
            "result_representation_identity",
            "definition_validator_identity",
            "marking_validator_identity",
            "control_record_schema_validator_identity",
            "expression_evaluator_identity",
            "constructor_evaluator_identity",
            "enabled_binding_enumerator_identity",
            "enabled_binding_ordering_identity",
            "binding_selector_identity",
            "external_output_validator_identity",
            "transition_firer_identity",
        )
        return tuple((name, getattr(self, name)) for name in names)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskImplementationSelection:
    """Select one owner implementation for one immutable pure Task method."""

    task_identity: TaskContentIdentity
    method_boundary_identity: TaskMethodBoundaryIdentity
    firer_descriptor: WorkflowFirerDescriptor
    integration_manifest: WorkflowIntegrationManifest

    def __post_init__(self) -> None:
        _require_exact(self.task_identity, TaskContentIdentity, "task_identity")
        _require_exact(
            self.method_boundary_identity,
            TaskMethodBoundaryIdentity,
            "method_boundary_identity",
        )
        _require_exact(
            self.firer_descriptor,
            WorkflowFirerDescriptor,
            "firer_descriptor",
        )
        _require_exact(
            self.integration_manifest,
            WorkflowIntegrationManifest,
            "integration_manifest",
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
        _require_exact(self.task_identity, TaskContentIdentity, "task_identity")
        _require_exact(
            self.method_boundary_identity,
            TaskMethodBoundaryIdentity,
            "method_boundary_identity",
        )
        _require_path(self.task_path, "task_path")
        _require_exact(
            self.transition_name, CpnTransitionName, "transition_name"
        )
        _require_exact(
            self.firer_descriptor,
            WorkflowFirerDescriptor,
            "firer_descriptor",
        )
        _require_exact(
            self.integration_manifest,
            WorkflowIntegrationManifest,
            "integration_manifest",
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
class WorkflowChildPlanBinding:
    """Bind one parent-local child Workflow occurrence to a separate plan."""

    identity: WorkflowChildPlanBindingIdentity = field(init=False)
    task_identity: TaskContentIdentity
    task_path: tuple[str, ...]
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    contract_version: str

    def __post_init__(self) -> None:
        _require_exact(self.task_identity, TaskContentIdentity, "task_identity")
        _require_path(self.task_path, "task_path")
        _require_exact(
            self.child_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "child_execution_plan_identity",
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
        _require_exact(self.connection, TaskConnection, "connection")

    def semantic_mapping(self) -> dict[str, SerializableValue]:
        return {
            "task_path": self.task_path,
            "connection": self.connection.to_dict(),
        }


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
        _require_exact(
            self.workflow_identity, TaskContentIdentity, "workflow_identity"
        )
        _require_exact(
            self.representation_profile_identity,
            WorkflowCpnProfileComponentIdentity,
            "representation_profile_identity",
        )
        _require_exact(self.definition, CpnDefinition, "definition")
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
    child_plan_bindings: tuple[WorkflowChildPlanBinding, ...]
    retained_payload_bindings: tuple[WorkflowRetainedPayloadBinding, ...]
    compiler_descriptor: WorkflowCompilerDescriptor
    contract_version: str

    def __post_init__(self) -> None:
        _require_exact(
            self.workflow_identity, TaskContentIdentity, "workflow_identity"
        )
        _require_exact(
            self.compiled_cpn_definition,
            WorkflowCompiledCpnDefinition,
            "compiled_cpn_definition",
        )
        if (
            self.compiled_cpn_definition.workflow_identity
            != self.workflow_identity
        ):
            raise ValueError("compiled CPN belongs to another Workflow")
        _require_exact(
            self.cpn_execution_profile,
            WorkflowCpnExecutionProfile,
            "cpn_execution_profile",
        )
        _require_exact(
            self.compiler_descriptor,
            WorkflowCompilerDescriptor,
            "compiler_descriptor",
        )
        for name, expected in (
            ("task_implementation_bindings", WorkflowTaskImplementationBinding),
            ("child_plan_bindings", WorkflowChildPlanBinding),
            ("retained_payload_bindings", WorkflowRetainedPayloadBinding),
        ):
            values = _require_tuple(getattr(self, name), expected, name)
            keys = tuple(
                item.identity.value if hasattr(item, "identity") else repr(item)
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
        _require_exact(
            self.root_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "root_execution_plan_identity",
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
