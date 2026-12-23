"""Immutable compiled Workflow execution-plan records."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.compilation._execution_plan_validation import (
    MAX_PLAN_ITEMS,
    validate_contract_version,
)
from projectkoios.workflow.compilation.compiler_descriptor import (
    WorkflowCompilerDescriptor,
)
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowChildPlanBinding,
    WorkflowEffectfulTaskMethodImplementationBinding,
    WorkflowRetainedPayloadBinding,
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.boundary.records import TaskMethodRouteKind
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowTaskImplementationBindingIdentity,
)

_SERIALIZER = TypedJsonMappingSerializer()
_COMPILED_CPN_PREFIX = "projectkoios.workflow.canonical-cpn-definition:1:"
_EXECUTION_PLAN_PREFIX = "projectkoios.workflow.execution-plan:1:"
_TASK_ROUTE_PREFIX = "projectkoios.workflow.task-route:1:"
_TASK_TRANSITION_PROVENANCE_PREFIX = (
    "projectkoios.workflow.task-transition-provenance:1:"
)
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
    """Retain canonical flat CPN bytes and compiler route provenance.

    Parameters
    ----------
    workflow_identity
        Exact SDK Workflow content identity compiled into the definition.
    representation_profile_identity
        Exact canonical definition representation profile identity.
    definition
        Immutable canonical flat CPN definition.
    routing_transition_names
        Canonically ordered compiler-derived internal routing transitions.
    task_route_identity_values
        Canonical compiler-derived identities over Task, method, path,
        transition, and route-kind association.
    pure_task_binding_identities
        Canonical exact identities of compiler-selected pure Task bindings.
    effectful_task_binding_content_identities
        Canonical exact content identities of compiler-selected effectful Task
        method bindings.
    contract_version
        Compiled-definition contract version.

    Notes
    -----
    Routing and exact Task-route identities are derived from source Task
    boundaries before plan implementation bindings are constructed. Exact pure
    and effectful binding inventories are then retained beside them. Their
    separately versioned provenance identity preserves the established
    compiled-definition and plan identity domains while fencing category and
    implementation substitution.
    """

    identity: WorkflowCanonicalCpnDefinitionIdentity = field(init=False)
    workflow_identity: TaskContentIdentity
    representation_profile_identity: WorkflowCpnProfileComponentIdentity
    definition: CpnDefinition
    routing_transition_names: tuple[CpnTransitionName, ...]
    task_route_identity_values: tuple[str, ...]
    pure_task_binding_identities: tuple[
        WorkflowTaskImplementationBindingIdentity, ...
    ]
    effectful_task_binding_content_identities: tuple[str, ...]
    task_transition_provenance_identity: str = field(init=False)
    sha256: str = field(init=False)
    byte_size: int = field(init=False)
    contract_version: str

    @classmethod
    def task_route_identity_value(
        cls,
        *,
        task_identity: TaskContentIdentity,
        method_boundary_identity: TaskMethodBoundaryIdentity,
        task_path: tuple[str, ...],
        transition_name: CpnTransitionName,
        route_kind: TaskMethodRouteKind,
        contract_version: str,
    ) -> str:
        """Derive one exact source Task route identity.

        Parameters
        ----------
        task_identity
            Exact source Task content identity.
        method_boundary_identity
            Exact source method-boundary identity.
        task_path
            Exact parent-local occurrence path.
        transition_name
            Exact compiled transition associated with the method.
        route_kind
            Exact source-declared pure or effectful route category.
        contract_version
            Exact compiler contract version.

        Returns
        -------
        str
            Versioned content identity for the complete Task route association.

        Raises
        ------
        TypeError
            A value does not use its exact nominal or tuple type.
        ValueError
            The path is empty or the contract version is unsupported.
        """
        del cls
        if type(task_identity) is not TaskContentIdentity:
            raise TypeError("task_identity must be TaskContentIdentity")
        if type(method_boundary_identity) is not TaskMethodBoundaryIdentity:
            raise TypeError(
                "method_boundary_identity must be TaskMethodBoundaryIdentity"
            )
        if type(task_path) is not tuple or any(
            type(item) is not str for item in task_path
        ):
            raise TypeError("task_path must be a tuple of strings")
        if not task_path:
            raise ValueError("task_path must not be empty")
        if type(transition_name) is not CpnTransitionName:
            raise TypeError("transition_name must be CpnTransitionName")
        if type(route_kind) is not TaskMethodRouteKind:
            raise TypeError("route_kind must be TaskMethodRouteKind")
        validate_contract_version(contract_version)
        return _content_identity(
            prefix=_TASK_ROUTE_PREFIX,
            values={
                "task_identity": task_identity.value,
                "method_boundary_identity": method_boundary_identity.value,
                "task_path": task_path,
                "transition_name": transition_name.value,
                "route_kind": route_kind.value,
                "contract_version": contract_version,
            },
        )

    def __post_init__(self) -> None:
        """Validate definition ownership and compiler routing provenance.

        Raises
        ------
        TypeError
            A field or routing member does not use its exact nominal type.
        ValueError
            Routing or binding provenance is duplicate, noncanonical, or
            inconsistent with the compiled definition.
        """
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
        routing_transition_names: tuple[CpnTransitionName, ...] = (
            _require_tuple(
                self.routing_transition_names,
                CpnTransitionName,
                "routing_transition_names",
            )
        )
        routing_values: tuple[str, ...] = tuple(
            item.value for item in routing_transition_names
        )
        if len(set(routing_values)) != len(routing_values):
            raise ValueError("routing_transition_names must be unique")
        if routing_values != tuple(sorted(routing_values)):
            raise ValueError(
                "routing_transition_names must be canonically ordered"
            )
        definition_transition_names: set[CpnTransitionName] = {
            item.name for item in self.definition.transitions
        }
        if not set(routing_transition_names).issubset(
            definition_transition_names
        ):
            raise ValueError(
                "routing_transition_names must belong to the definition"
            )
        task_route_identity_values: tuple[str, ...] = _require_tuple(
            self.task_route_identity_values,
            str,
            "task_route_identity_values",
        )
        if len(set(task_route_identity_values)) != len(
            task_route_identity_values
        ):
            raise ValueError("task_route_identity_values must be unique")
        if task_route_identity_values != tuple(
            sorted(task_route_identity_values)
        ):
            raise ValueError(
                "task_route_identity_values must be canonically ordered"
            )
        pure_binding_identities: tuple[
            WorkflowTaskImplementationBindingIdentity, ...
        ] = _require_tuple(
            self.pure_task_binding_identities,
            WorkflowTaskImplementationBindingIdentity,
            "pure_task_binding_identities",
        )
        pure_binding_identity_values: tuple[str, ...] = tuple(
            item.value for item in pure_binding_identities
        )
        if len(set(pure_binding_identity_values)) != len(
            pure_binding_identity_values
        ):
            raise ValueError("pure_task_binding_identities must be unique")
        if pure_binding_identity_values != tuple(
            sorted(pure_binding_identity_values)
        ):
            raise ValueError(
                "pure_task_binding_identities must be canonically ordered"
            )
        effectful_binding_content_identities: tuple[str, ...] = _require_tuple(
            self.effectful_task_binding_content_identities,
            str,
            ("effectful_task_binding_content_identities"),
        )
        if len(set(effectful_binding_content_identities)) != len(
            effectful_binding_content_identities
        ):
            raise ValueError(
                "effectful Task binding content identities must be unique"
            )
        if effectful_binding_content_identities != tuple(
            sorted(effectful_binding_content_identities)
        ):
            raise ValueError(
                "effectful Task binding content identities must be "
                "canonically ordered"
            )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "task_transition_provenance_identity",
            _content_identity(
                prefix=_TASK_TRANSITION_PROVENANCE_PREFIX,
                values={
                    "workflow_identity": self.workflow_identity.value,
                    "definition_sha256": hashlib.sha256(
                        self.definition.to_json()
                    ).hexdigest(),
                    "routing_transition_names": routing_values,
                    "task_route_identity_values": task_route_identity_values,
                    "pure_task_binding_identities": (
                        pure_binding_identity_values
                    ),
                    "effectful_task_binding_content_identities": (
                        effectful_binding_content_identities
                    ),
                    "contract_version": self.contract_version,
                },
            ),
        )
        canonical: bytes = self.definition.to_json()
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
    """Close one separately persisted Workflow boundary and its flat CPN.

    Parameters
    ----------
    workflow_identity
        Exact SDK Workflow content identity owned by this plan.
    compiled_cpn_definition
        Canonical flat CPN definition compiled for the Workflow.
    cpn_execution_profile
        Exact semantic and representation profile named by compilation.
    routing_transition_names
        Canonically ordered compiler inventory of internal routing transitions.
    task_implementation_bindings
        Canonical pure Task method implementation bindings.
    effectful_task_method_bindings
        Canonical effectful Task method implementation bindings.
    child_plan_bindings
        References to separately compiled child Workflow plans.
    retained_payload_bindings
        Domain payload references retained without owner payload bodies.
    compiler_descriptor
        Exact compiler implementation provenance descriptor.
    contract_version
        Execution-plan contract version.

    Notes
    -----
    Routing, pure Task, and effectful Task transition inventories form an exact
    non-overlapping cover of the compiled definition. The record carries no
    live host, owner authority, marking, repository, or effect permission.
    """

    identity: WorkflowExecutionPlanIdentity = field(init=False)
    workflow_identity: TaskContentIdentity
    compiled_cpn_definition: WorkflowCompiledCpnDefinition
    cpn_execution_profile: WorkflowCpnExecutionProfile
    routing_transition_names: tuple[CpnTransitionName, ...]
    task_implementation_bindings: tuple[WorkflowTaskImplementationBinding, ...]
    effectful_task_method_bindings: tuple[
        WorkflowEffectfulTaskMethodImplementationBinding, ...
    ]
    child_plan_bindings: tuple[WorkflowChildPlanBinding, ...]
    retained_payload_bindings: tuple[WorkflowRetainedPayloadBinding, ...]
    compiler_descriptor: WorkflowCompilerDescriptor
    contract_version: str

    def __post_init__(self) -> None:
        """Validate canonical plan ownership, ordering, and route coverage.

        Raises
        ------
        TypeError
            A field or tuple member does not use its exact nominal type.
        ValueError
            Ownership, ordering, uniqueness, route coverage, or contract
            invariants are violated.
        """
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
        routing_transition_names: tuple[CpnTransitionName, ...] = (
            _require_tuple(
                self.routing_transition_names,
                CpnTransitionName,
                "routing_transition_names",
            )
        )
        routing_values: tuple[str, ...] = tuple(
            item.value for item in routing_transition_names
        )
        if len(set(routing_values)) != len(routing_values):
            raise ValueError("routing_transition_names must be unique")
        if routing_values != tuple(sorted(routing_values)):
            raise ValueError(
                "routing_transition_names must be canonically ordered"
            )
        if (
            routing_transition_names
            != self.compiled_cpn_definition.routing_transition_names
        ):
            raise ValueError(
                "routing_transition_names differ from compiled CPN provenance"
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
        pure_binding_identity_values: tuple[str, ...] = _identity_values(
            self.task_implementation_bindings
        )
        compiled_definition: WorkflowCompiledCpnDefinition = (
            self.compiled_cpn_definition
        )
        compiled_pure_binding_identities: tuple[
            WorkflowTaskImplementationBindingIdentity, ...
        ] = compiled_definition.pure_task_binding_identities
        if pure_binding_identity_values != tuple(
            item.value for item in compiled_pure_binding_identities
        ):
            raise ValueError(
                "pure Task bindings differ from compiled CPN provenance"
            )
        effectful_binding_content_identity_values: tuple[str, ...] = (
            _content_identity_values(self.effectful_task_method_bindings)
        )
        if effectful_binding_content_identity_values != (
            compiled_definition.effectful_task_binding_content_identities
        ):
            raise ValueError(
                "effectful Task bindings differ from compiled CPN provenance"
            )
        pure_task_route_identity_values: tuple[str, ...] = tuple(
            WorkflowCompiledCpnDefinition.task_route_identity_value(
                task_identity=item.task_identity,
                method_boundary_identity=item.method_boundary_identity,
                task_path=item.task_path,
                transition_name=item.transition_name,
                route_kind=TaskMethodRouteKind.PURE,
                contract_version=self.contract_version,
            )
            for item in self.task_implementation_bindings
        )
        effectful_task_route_identity_values: tuple[str, ...] = tuple(
            WorkflowCompiledCpnDefinition.task_route_identity_value(
                task_identity=item.task_identity,
                method_boundary_identity=item.method_boundary_identity,
                task_path=item.task_path,
                transition_name=item.transition_name,
                route_kind=TaskMethodRouteKind.EFFECTFUL,
                contract_version=self.contract_version,
            )
            for item in self.effectful_task_method_bindings
        )
        plan_task_route_identity_values: tuple[str, ...] = tuple(
            sorted(
                pure_task_route_identity_values
                + effectful_task_route_identity_values
            )
        )
        if (
            plan_task_route_identity_values
            != compiled_definition.task_route_identity_values
        ):
            raise ValueError(
                "Task routes differ from compiled CPN source provenance"
            )
        pure_transition_names: tuple[CpnTransitionName, ...] = tuple(
            item.transition_name for item in self.task_implementation_bindings
        )
        effectful_transition_names: tuple[CpnTransitionName, ...] = tuple(
            item.transition_name for item in self.effectful_task_method_bindings
        )
        classified_transition_names: tuple[CpnTransitionName, ...] = (
            routing_transition_names
            + pure_transition_names
            + effectful_transition_names
        )
        if len(set(classified_transition_names)) != len(
            classified_transition_names
        ):
            raise ValueError("compiled transition routes must not overlap")
        definition_transition_names: set[CpnTransitionName] = {
            item.name
            for item in self.compiled_cpn_definition.definition.transitions
        }
        if set(classified_transition_names) != definition_transition_names:
            raise ValueError(
                "compiled transition routes must cover the exact definition"
            )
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
