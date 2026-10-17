from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from projectkoios.workflow.compilation.task_workflow_bindings import (
    WorkflowChildPlanDeploymentBinding,
    WorkflowExecutionBindings,
    WorkflowExecutionBindingsClosure,
    WorkflowPureTaskDeploymentBinding,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowDeploymentIdentity,
    WorkflowFirerIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

_HELPER_NAME = "_task_workflow_slice3_compiler_tests"
_HELPER_SPEC = importlib.util.spec_from_file_location(
    _HELPER_NAME,
    Path(__file__).with_name("test__WorkflowTaskCompiler.py"),
)
assert _HELPER_SPEC is not None and _HELPER_SPEC.loader is not None
_HELPER = importlib.util.module_from_spec(_HELPER_SPEC)
sys.modules[_HELPER_NAME] = _HELPER
_HELPER_SPEC.loader.exec_module(_HELPER)
_compile = _HELPER._compile
_fixture = _HELPER._fixture
_nested_fixture = _HELPER._nested_fixture

_VERSION = "0.2.0a1"


def _pure_deployments(plan, suffix: str = "one"):
    return tuple(
        sorted(
            (
                WorkflowPureTaskDeploymentBinding(
                    task_implementation_binding_identity=binding.identity,
                    integration_manifest_identity=binding.integration_manifest.identity,
                    firer_identity=binding.firer_descriptor.identity,
                    firer_implementation_identity=(
                        binding.firer_descriptor.implementation_identity
                    ),
                    deployment_identity=WorkflowDeploymentIdentity(
                        f"deployment.{suffix}.{ordinal}"
                    ),
                    worker_environment_identity=WorkflowWorkerEnvironmentIdentity(
                        f"worker.{suffix}.{ordinal}"
                    ),
                    contract_version=_VERSION,
                )
                for ordinal, binding in enumerate(
                    plan.task_implementation_bindings
                )
            ),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )


def test_deployment_only_mutation_does_not_change_semantic_plan() -> None:
    plan = _compile(_fixture()).plans[0]
    first = WorkflowExecutionBindings(
        execution_plan_identity=plan.identity,
        pure_task_deployments=_pure_deployments(plan, "first"),
        child_plan_deployments=(),
        contract_version=_VERSION,
        execution_plan=plan,
    )
    second = WorkflowExecutionBindings(
        execution_plan_identity=plan.identity,
        pure_task_deployments=_pure_deployments(plan, "second"),
        child_plan_deployments=(),
        contract_version=_VERSION,
        execution_plan=plan,
    )
    assert first.identity != second.identity
    assert first.execution_plan_identity == second.execution_plan_identity
    assert first.execution_plan_identity == plan.identity


def test_execution_bindings_reject_missing_and_semantic_substitution() -> None:
    plan = _compile(_fixture()).plans[0]
    deployments = _pure_deployments(plan)
    with pytest.raises(ValueError, match="exactly cover"):
        WorkflowExecutionBindings(
            execution_plan_identity=plan.identity,
            pure_task_deployments=deployments[:1],
            child_plan_deployments=(),
            contract_version=_VERSION,
            execution_plan=plan,
        )
    substituted = replace(
        deployments[0],
        firer_identity=WorkflowFirerIdentity("substituted.firer"),
    )
    invalid = tuple(
        sorted(
            (substituted, *deployments[1:]),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    with pytest.raises(ValueError, match="substitutes"):
        WorkflowExecutionBindings(
            execution_plan_identity=plan.identity,
            pure_task_deployments=invalid,
            child_plan_deployments=(),
            contract_version=_VERSION,
            execution_plan=plan,
        )


def test_nested_bindings_closure_links_child_without_changing_plans() -> None:
    plan_closure = _compile(_nested_fixture("deployment.parent"))
    child_plan = next(
        plan for plan in plan_closure.plans if not plan.child_plan_bindings
    )
    parent_plan = next(
        plan for plan in plan_closure.plans if plan.child_plan_bindings
    )
    child_bindings = WorkflowExecutionBindings(
        execution_plan_identity=child_plan.identity,
        pure_task_deployments=_pure_deployments(child_plan, "child"),
        child_plan_deployments=(),
        contract_version=_VERSION,
        execution_plan=child_plan,
    )
    child_plan_binding = parent_plan.child_plan_bindings[0]
    child_deployment = WorkflowChildPlanDeploymentBinding(
        child_plan_binding_identity=child_plan_binding.identity,
        child_execution_plan_identity=child_plan.identity,
        child_execution_bindings_identity=child_bindings.identity,
        deployment_identity=WorkflowDeploymentIdentity("deployment.child"),
        worker_environment_identity=WorkflowWorkerEnvironmentIdentity(
            "worker.child"
        ),
        contract_version=_VERSION,
    )
    parent_bindings = WorkflowExecutionBindings(
        execution_plan_identity=parent_plan.identity,
        pure_task_deployments=(),
        child_plan_deployments=(child_deployment,),
        contract_version=_VERSION,
        execution_plan=parent_plan,
    )
    all_bindings = tuple(
        sorted(
            (child_bindings, parent_bindings),
            key=lambda item: item.identity.value.encode("ascii"),
        )
    )
    closure = WorkflowExecutionBindingsClosure(
        plan_closure_identity=plan_closure.identity,
        root_execution_bindings_identity=parent_bindings.identity,
        execution_bindings=all_bindings,
        contract_version=_VERSION,
        plan_closure=plan_closure,
    )
    assert closure.plan_closure_identity == plan_closure.identity
    assert parent_plan.identity == plan_closure.root_execution_plan_identity

    wrong_plan_deployment = replace(
        child_deployment,
        child_execution_plan_identity=parent_plan.identity,
    )
    with pytest.raises(ValueError, match="substitutes"):
        WorkflowExecutionBindings(
            execution_plan_identity=parent_plan.identity,
            pure_task_deployments=(),
            child_plan_deployments=(wrong_plan_deployment,),
            contract_version=_VERSION,
            execution_plan=parent_plan,
        )
    with pytest.raises(ValueError, match="every plan exactly once"):
        WorkflowExecutionBindingsClosure(
            plan_closure_identity=plan_closure.identity,
            root_execution_bindings_identity=parent_bindings.identity,
            execution_bindings=(parent_bindings,),
            contract_version=_VERSION,
            plan_closure=plan_closure,
        )
    substituted_child_bindings = replace(
        child_deployment,
        child_execution_bindings_identity=parent_bindings.identity,
    )
    substituted_parent_bindings = WorkflowExecutionBindings(
        execution_plan_identity=parent_plan.identity,
        pure_task_deployments=(),
        child_plan_deployments=(substituted_child_bindings,),
        contract_version=_VERSION,
        execution_plan=parent_plan,
    )
    with pytest.raises(ValueError, match="child bindings"):
        WorkflowExecutionBindingsClosure(
            plan_closure_identity=plan_closure.identity,
            root_execution_bindings_identity=(
                substituted_parent_bindings.identity
            ),
            execution_bindings=tuple(
                sorted(
                    (child_bindings, substituted_parent_bindings),
                    key=lambda item: item.identity.value.encode("ascii"),
                )
            ),
            contract_version=_VERSION,
            plan_closure=plan_closure,
        )
    with pytest.raises(ValueError, match="unique"):
        WorkflowExecutionBindingsClosure(
            plan_closure_identity=plan_closure.identity,
            root_execution_bindings_identity=parent_bindings.identity,
            execution_bindings=(*all_bindings, child_bindings),
            contract_version=_VERSION,
            plan_closure=plan_closure,
        )
    with pytest.raises(ValueError, match="ordered"):
        WorkflowExecutionBindingsClosure(
            plan_closure_identity=plan_closure.identity,
            root_execution_bindings_identity=parent_bindings.identity,
            execution_bindings=tuple(reversed(all_bindings)),
            contract_version=_VERSION,
            plan_closure=plan_closure,
        )
    with pytest.raises(ValueError, match="4096"):
        WorkflowExecutionBindingsClosure(
            plan_closure_identity=plan_closure.identity,
            root_execution_bindings_identity=parent_bindings.identity,
            execution_bindings=(child_bindings,) * 4097,
            contract_version=_VERSION,
            plan_closure=plan_closure,
        )
