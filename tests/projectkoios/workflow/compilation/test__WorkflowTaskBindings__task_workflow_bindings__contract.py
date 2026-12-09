"""Contract tests owned by deployment-only Workflow execution bindings."""

from dataclasses import replace

import pytest
from _source_fixture import (  # type: ignore[import-not-found]
    child_workflow_root,
    compiler_descriptor,
    implementation_selection,
    profile,
    workflow_with_task,
)
from projectkoios.workflow.compilation.task_workflow_bindings import (
    WorkflowChildPlanDeploymentBinding,
    WorkflowExecutionBindings,
    WorkflowExecutionBindingsClosure,
    WorkflowPureTaskDeploymentBinding,
)
from projectkoios.workflow.compilation.task_workflow_compiler import (
    WorkflowTaskPlanCompiler,
)
from projectkoios.workflow.compilation.task_workflow_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.sdk.identities import WorkflowFirerIdentity
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowDeploymentIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

_VERSION = "0.2.0a1"


def _compile(*, workflow: Workflow) -> WorkflowExecutionPlanClosure:
    """Compile a fixture Workflow and each direct child implementation."""
    tasks = [workflow, *workflow.tasks.values()]
    selections = tuple(
        sorted(
            (implementation_selection(task=task) for task in tasks),
            key=lambda item: (
                item.task_identity.value,
                item.method_boundary_identity.value,
            ),
        )
    )
    return WorkflowTaskPlanCompiler.compile(
        workflow=workflow,
        implementation_selections=selections,
        cpn_execution_profile=profile(),
        compiler_descriptor=compiler_descriptor(),
    )


def _pure_deployments(
    *,
    plan: WorkflowExecutionPlan,
    suffix: str = "one",
) -> tuple[WorkflowPureTaskDeploymentBinding, ...]:
    """Create deterministic deployment records for every pure plan binding."""
    return tuple(
        sorted(
            (
                WorkflowPureTaskDeploymentBinding(
                    task_implementation_binding_identity=binding.identity,
                    integration_manifest_identity=(
                        binding.integration_manifest.identity
                    ),
                    firer_identity=binding.firer_descriptor.identity,
                    firer_implementation_identity=(
                        binding.firer_descriptor.implementation_identity
                    ),
                    deployment_identity=WorkflowDeploymentIdentity(
                        f"deployment.{suffix}.{ordinal}"
                    ),
                    worker_environment_identity=(
                        WorkflowWorkerEnvironmentIdentity(
                            f"worker.{suffix}.{ordinal}"
                        )
                    ),
                    contract_version=_VERSION,
                )
                for ordinal, binding in enumerate(
                    plan.task_implementation_bindings
                )
            ),
            key=lambda item: item.identity.value,
        )
    )


class TestWorkflowExecutionBindings:
    """Own software-verification tests for semantic/deployment separation."""

    def test__deployment_mutation__does_not_change_semantic_plan(self) -> None:
        """Deployment changes leave the selected semantic plan unchanged."""
        plan = _compile(workflow=workflow_with_task()).plans[0]
        first = WorkflowExecutionBindings(
            execution_plan_identity=plan.identity,
            pure_task_deployments=_pure_deployments(
                plan=plan,
                suffix="first",
            ),
            child_plan_deployments=(),
            contract_version=_VERSION,
            execution_plan=plan,
        )
        second = WorkflowExecutionBindings(
            execution_plan_identity=plan.identity,
            pure_task_deployments=_pure_deployments(
                plan=plan,
                suffix="second",
            ),
            child_plan_deployments=(),
            contract_version=_VERSION,
            execution_plan=plan,
        )

        assert first.identity != second.identity
        assert first.execution_plan_identity == second.execution_plan_identity
        assert first.execution_plan_identity == plan.identity

    def test__constructor__rejects_missing_and_substituted_semantics(
        self,
    ) -> None:
        """Deployments must exactly cover and preserve semantic bindings."""
        plan = _compile(workflow=workflow_with_task()).plans[0]
        deployments = _pure_deployments(plan=plan)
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
                key=lambda item: item.identity.value,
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

    def test__closure__links_separate_child_plan(self) -> None:
        """A parent deployment references the exact child bindings record."""
        plan_closure = _compile(workflow=child_workflow_root())
        child_plan = next(
            plan for plan in plan_closure.plans if not plan.child_plan_bindings
        )
        parent_plan = next(
            plan for plan in plan_closure.plans if plan.child_plan_bindings
        )
        child_bindings = WorkflowExecutionBindings(
            execution_plan_identity=child_plan.identity,
            pure_task_deployments=_pure_deployments(
                plan=child_plan,
                suffix="child",
            ),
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
            pure_task_deployments=_pure_deployments(
                plan=parent_plan,
                suffix="parent",
            ),
            child_plan_deployments=(child_deployment,),
            contract_version=_VERSION,
            execution_plan=parent_plan,
        )
        all_bindings = tuple(
            sorted(
                (child_bindings, parent_bindings),
                key=lambda item: item.identity.value,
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

    def test__child_deployment__cannot_substitute_another_plan(self) -> None:
        """A child binding cannot be redirected to the parent plan identity."""
        plan_closure = _compile(workflow=child_workflow_root())
        child_plan = next(
            plan for plan in plan_closure.plans if not plan.child_plan_bindings
        )
        parent_plan = next(
            plan for plan in plan_closure.plans if plan.child_plan_bindings
        )
        child_binding = parent_plan.child_plan_bindings[0]
        wrong = WorkflowChildPlanDeploymentBinding(
            child_plan_binding_identity=child_binding.identity,
            child_execution_plan_identity=parent_plan.identity,
            child_execution_bindings_identity=WorkflowExecutionBindings(
                execution_plan_identity=child_plan.identity,
                pure_task_deployments=_pure_deployments(plan=child_plan),
                child_plan_deployments=(),
                contract_version=_VERSION,
                execution_plan=child_plan,
            ).identity,
            deployment_identity=WorkflowDeploymentIdentity("deployment.child"),
            worker_environment_identity=WorkflowWorkerEnvironmentIdentity(
                "worker.child"
            ),
            contract_version=_VERSION,
        )

        with pytest.raises(ValueError, match="substitutes"):
            WorkflowExecutionBindings(
                execution_plan_identity=parent_plan.identity,
                pure_task_deployments=_pure_deployments(plan=parent_plan),
                child_plan_deployments=(wrong,),
                contract_version=_VERSION,
                execution_plan=parent_plan,
            )
