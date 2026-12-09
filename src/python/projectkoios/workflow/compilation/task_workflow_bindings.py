"""Deployment-only linking for immutable Task/Workflow plans."""

from __future__ import annotations

import hashlib
from dataclasses import InitVar, dataclass, field
from typing import Any

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.identities import (
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowIntegrationManifestIdentity,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowChildPlanBindingIdentity,
    WorkflowChildPlanDeploymentBindingIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionBindingsClosureIdentity,
    WorkflowExecutionBindingsIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowPureTaskDeploymentBindingIdentity,
    WorkflowTaskImplementationBindingIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

from ._task_workflow_plan_validation import (
    MAX_PLAN_ITEMS,
    require_exact_tuple,
    require_exact_type,
    require_sorted,
    require_unique,
    validate_contract_version,
)
from .task_workflow_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)

_SERIALIZER = TypedJsonMappingSerializer()
_PURE_TASK_DEPLOYMENT_BINDING_PREFIX = (
    "projectkoios.workflow.pure-task-deployment-binding:1:"
)
_CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX = (
    "projectkoios.workflow.child-plan-deployment-binding:1:"
)
_EXECUTION_BINDINGS_PREFIX = "projectkoios.workflow.execution-bindings:1:"
_EXECUTION_BINDINGS_CLOSURE_PREFIX = (
    "projectkoios.workflow.execution-bindings-closure:1:"
)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskDeploymentBinding:
    identity: WorkflowPureTaskDeploymentBindingIdentity = field(init=False)
    task_implementation_binding_identity: (
        WorkflowTaskImplementationBindingIdentity
    )
    integration_manifest_identity: WorkflowIntegrationManifestIdentity
    firer_identity: WorkflowFirerIdentity
    firer_implementation_identity: WorkflowFirerImplementationIdentity
    deployment_identity: WorkflowDeploymentIdentity
    worker_environment_identity: WorkflowWorkerEnvironmentIdentity
    contract_version: str

    def __post_init__(self) -> None:
        _checks(
            (
                (
                    self.task_implementation_binding_identity,
                    WorkflowTaskImplementationBindingIdentity,
                    "task_implementation_binding_identity",
                ),
                (
                    self.integration_manifest_identity,
                    WorkflowIntegrationManifestIdentity,
                    "integration_manifest_identity",
                ),
                (self.firer_identity, WorkflowFirerIdentity, "firer_identity"),
                (
                    self.firer_implementation_identity,
                    WorkflowFirerImplementationIdentity,
                    "firer_implementation_identity",
                ),
                (
                    self.deployment_identity,
                    WorkflowDeploymentIdentity,
                    "deployment_identity",
                ),
                (
                    self.worker_environment_identity,
                    WorkflowWorkerEnvironmentIdentity,
                    "worker_environment_identity",
                ),
            )
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowPureTaskDeploymentBindingIdentity(
                _content_identity(
                    prefix=_PURE_TASK_DEPLOYMENT_BINDING_PREFIX,
                    values={
                        "task_implementation_binding_identity": (
                            self.task_implementation_binding_identity.value
                        ),
                        "integration_manifest_identity": (
                            self.integration_manifest_identity.value
                        ),
                        "firer_identity": self.firer_identity.value,
                        "firer_implementation_identity": (
                            self.firer_implementation_identity.value
                        ),
                        "deployment_identity": self.deployment_identity.value,
                        "worker_environment_identity": (
                            self.worker_environment_identity.value
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowChildPlanDeploymentBinding:
    identity: WorkflowChildPlanDeploymentBindingIdentity = field(init=False)
    child_plan_binding_identity: WorkflowChildPlanBindingIdentity
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    child_execution_bindings_identity: WorkflowExecutionBindingsIdentity
    deployment_identity: WorkflowDeploymentIdentity
    worker_environment_identity: WorkflowWorkerEnvironmentIdentity
    contract_version: str

    def __post_init__(self) -> None:
        _checks(
            (
                (
                    self.child_plan_binding_identity,
                    WorkflowChildPlanBindingIdentity,
                    "child_plan_binding_identity",
                ),
                (
                    self.child_execution_plan_identity,
                    WorkflowExecutionPlanIdentity,
                    "child_execution_plan_identity",
                ),
                (
                    self.child_execution_bindings_identity,
                    WorkflowExecutionBindingsIdentity,
                    "child_execution_bindings_identity",
                ),
                (
                    self.deployment_identity,
                    WorkflowDeploymentIdentity,
                    "deployment_identity",
                ),
                (
                    self.worker_environment_identity,
                    WorkflowWorkerEnvironmentIdentity,
                    "worker_environment_identity",
                ),
            )
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowChildPlanDeploymentBindingIdentity(
                _content_identity(
                    prefix=_CHILD_PLAN_DEPLOYMENT_BINDING_PREFIX,
                    values={
                        "child_plan_binding_identity": (
                            self.child_plan_binding_identity.value
                        ),
                        "child_execution_plan_identity": (
                            self.child_execution_plan_identity.value
                        ),
                        "child_execution_bindings_identity": (
                            self.child_execution_bindings_identity.value
                        ),
                        "deployment_identity": self.deployment_identity.value,
                        "worker_environment_identity": (
                            self.worker_environment_identity.value
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionBindings:
    identity: WorkflowExecutionBindingsIdentity = field(init=False)
    execution_plan_identity: WorkflowExecutionPlanIdentity
    pure_task_deployments: tuple[WorkflowPureTaskDeploymentBinding, ...]
    child_plan_deployments: tuple[WorkflowChildPlanDeploymentBinding, ...]
    contract_version: str
    execution_plan: InitVar[WorkflowExecutionPlan]

    def __post_init__(self, execution_plan: WorkflowExecutionPlan) -> None:
        require_exact_type(
            self.execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "execution_plan_identity",
        )
        require_exact_type(
            execution_plan, WorkflowExecutionPlan, "execution_plan"
        )
        if execution_plan.identity != self.execution_plan_identity:
            raise ValueError("execution bindings do not bind the supplied plan")
        _tuple(self, "pure_task_deployments", WorkflowPureTaskDeploymentBinding)
        _tuple(
            self, "child_plan_deployments", WorkflowChildPlanDeploymentBinding
        )
        _unique_records(self.pure_task_deployments, "pure_task_deployments")
        _unique_records(self.child_plan_deployments, "child_plan_deployments")
        _sorted_records(self.pure_task_deployments, "pure_task_deployments")
        _sorted_records(self.child_plan_deployments, "child_plan_deployments")
        implementation_by_id = {
            binding.identity: binding
            for binding in execution_plan.task_implementation_bindings
        }
        pure_ids = {
            deployment.task_implementation_binding_identity
            for deployment in self.pure_task_deployments
        }
        if pure_ids != set(implementation_by_id) or len(pure_ids) != len(
            self.pure_task_deployments
        ):
            raise ValueError(
                "pure deployments do not exactly cover semantic bindings"
            )
        for pure_deployment in self.pure_task_deployments:
            binding = implementation_by_id[
                pure_deployment.task_implementation_binding_identity
            ]
            if (
                pure_deployment.integration_manifest_identity
                != binding.integration_manifest.identity
                or pure_deployment.firer_identity
                != binding.firer_descriptor.identity
                or pure_deployment.firer_implementation_identity
                != binding.firer_descriptor.implementation_identity
            ):
                raise ValueError(
                    "pure deployment substitutes semantic implementation"
                )
        child_by_id = {
            binding.identity: binding
            for binding in execution_plan.child_plan_bindings
        }
        child_ids = {
            child_deployment.child_plan_binding_identity
            for child_deployment in self.child_plan_deployments
        }
        if child_ids != set(child_by_id) or len(child_ids) != len(
            self.child_plan_deployments
        ):
            raise ValueError(
                "child deployments do not exactly cover child bindings"
            )
        for child_deployment in self.child_plan_deployments:
            if (
                child_deployment.child_execution_plan_identity
                != child_by_id[
                    child_deployment.child_plan_binding_identity
                ].child_execution_plan_identity
            ):
                raise ValueError(
                    "child deployment substitutes the semantic child plan"
                )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowExecutionBindingsIdentity(
                _content_identity(
                    prefix=_EXECUTION_BINDINGS_PREFIX,
                    values={
                        "execution_plan_identity": (
                            self.execution_plan_identity.value
                        ),
                        "pure_task_deployment_identities": _record_values(
                            self.pure_task_deployments
                        ),
                        "child_plan_deployment_identities": _record_values(
                            self.child_plan_deployments
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionBindingsClosure:
    identity: WorkflowExecutionBindingsClosureIdentity = field(init=False)
    plan_closure_identity: WorkflowExecutionPlanClosureIdentity
    root_execution_bindings_identity: WorkflowExecutionBindingsIdentity
    execution_bindings: tuple[WorkflowExecutionBindings, ...]
    contract_version: str
    plan_closure: InitVar[WorkflowExecutionPlanClosure]

    def __post_init__(self, plan_closure: WorkflowExecutionPlanClosure) -> None:
        require_exact_type(
            self.plan_closure_identity,
            WorkflowExecutionPlanClosureIdentity,
            "plan_closure_identity",
        )
        require_exact_type(
            self.root_execution_bindings_identity,
            WorkflowExecutionBindingsIdentity,
            "root_execution_bindings_identity",
        )
        require_exact_type(
            plan_closure, WorkflowExecutionPlanClosure, "plan_closure"
        )
        if plan_closure.identity != self.plan_closure_identity:
            raise ValueError(
                "bindings closure does not bind the supplied plan closure"
            )
        _tuple(self, "execution_bindings", WorkflowExecutionBindings)
        _unique_records(self.execution_bindings, "execution_bindings")
        _sorted_records(self.execution_bindings, "execution_bindings")
        by_plan = {
            bindings.execution_plan_identity: bindings
            for bindings in self.execution_bindings
        }
        if set(by_plan) != {
            plan.identity for plan in plan_closure.plans
        } or len(by_plan) != len(self.execution_bindings):
            raise ValueError(
                "execution bindings do not cover every plan exactly once"
            )
        root_bindings = by_plan[plan_closure.root_execution_plan_identity]
        if root_bindings.identity != self.root_execution_bindings_identity:
            raise ValueError("root execution-bindings identity is incorrect")
        plan_by_id = {plan.identity: plan for plan in plan_closure.plans}
        for plan in plan_closure.plans:
            bindings = by_plan[plan.identity]
            deployment_by_binding = {
                deployment.child_plan_binding_identity: deployment
                for deployment in bindings.child_plan_deployments
            }
            for child_binding in plan.child_plan_bindings:
                deployment = deployment_by_binding[child_binding.identity]
                child_bindings = by_plan[
                    child_binding.child_execution_plan_identity
                ]
                if (
                    deployment.child_execution_bindings_identity
                    != child_bindings.identity
                ):
                    raise ValueError(
                        "child deployment does not reference child bindings"
                    )
                if (
                    child_binding.child_execution_plan_identity
                    not in plan_by_id
                ):
                    raise ValueError(
                        "child deployment references a plan outside the closure"
                    )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowExecutionBindingsClosureIdentity(
                _content_identity(
                    prefix=_EXECUTION_BINDINGS_CLOSURE_PREFIX,
                    values={
                        "plan_closure_identity": (
                            self.plan_closure_identity.value
                        ),
                        "root_execution_bindings_identity": (
                            self.root_execution_bindings_identity.value
                        ),
                        "execution_bindings_identities": _record_values(
                            self.execution_bindings
                        ),
                        "contract_version": self.contract_version,
                    },
                )
            ),
        )


def _checks(checks: tuple[tuple[object, type[object], str], ...]) -> None:
    for value, expected, label in checks:
        require_exact_type(value, expected, label)


def _tuple(owner: object, name: str, expected: type[object]) -> None:
    require_exact_tuple(
        getattr(owner, name),
        item_type=expected,
        label=name,
        maximum=MAX_PLAN_ITEMS,
    )


def _unique_records(values: tuple[Any, ...], label: str) -> None:
    require_unique(values, label, key=lambda item: item.identity.value)


def _sorted_records(values: tuple[Any, ...], label: str) -> None:
    require_sorted(
        values,
        label,
        key=lambda item: item.identity.value.encode("ascii"),
    )


def _record_values(values: tuple[Any, ...]) -> tuple[str, ...]:
    return tuple(item.identity.value for item in values)


def _content_identity(
    *,
    prefix: str,
    values: dict[str, SerializableValue],
) -> str:
    canonical = _SERIALIZER.serialize(values)
    return prefix + hashlib.sha256(canonical).hexdigest()


__all__: tuple[str, ...] = ()
