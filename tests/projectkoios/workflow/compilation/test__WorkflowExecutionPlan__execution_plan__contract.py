"""Contract tests owned by source-model Workflow execution plan records."""

import hashlib
from dataclasses import FrozenInstanceError, replace

import pytest
from _source_fixture import (  # type: ignore[import-not-found]
    compiler_descriptor,
    implementation_selection,
    profile,
    workflow_with_task,
)
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowPureTaskImplementationSelection,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowExecutionPlanIdentity,
)


def _compiled() -> tuple[
    Workflow,
    tuple[WorkflowPureTaskImplementationSelection, ...],
    WorkflowExecutionPlanClosure,
    WorkflowExecutionPlan,
]:
    """Return one independently constructed source, selection, and plan set."""
    workflow = workflow_with_task()
    selections = tuple(
        sorted(
            (
                implementation_selection(task=workflow),
                implementation_selection(task=workflow.tasks["operation"]),
            ),
            key=lambda item: (
                item.task_identity.value,
                item.method_boundary_identity.value,
            ),
        )
    )
    closure = WorkflowCompiler.compile(
        workflow=workflow,
        pure_implementation_selections=selections,
        cpn_execution_profile=profile(),
        compiler_descriptor=compiler_descriptor(),
    )
    root = next(
        plan
        for plan in closure.plans
        if plan.identity == closure.root_execution_plan_identity
    )
    return workflow, selections, closure, root


class TestWorkflowExecutionPlan:
    """Own software-verification tests for plan records and closure rules."""

    def test__compiler_descriptor__uses_standard_canonical_serialization(
        self,
    ) -> None:
        """Compiler identity hashes one explicit standard typed mapping."""
        descriptor = compiler_descriptor()
        canonical = TypedJsonMappingSerializer().serialize(
            {
                "compiler_identity": descriptor.compiler_identity.value,
                "compiler_version": descriptor.compiler_version,
                "compiler_distribution_sha256": (
                    descriptor.compiler_distribution_sha256
                ),
                "contract_version": descriptor.contract_version,
            }
        )
        expected = (
            "projectkoios.workflow.compiler-descriptor:1:"
            + hashlib.sha256(canonical).hexdigest()
        )

        assert descriptor.identity.value == expected

    def test__selection__binds_exact_source_and_manifest_descriptor(
        self,
    ) -> None:
        """A pure selection names the exact Task method and installed firer."""
        workflow = workflow_with_task()
        task = workflow.tasks["operation"]
        selection = implementation_selection(task=task)

        assert type(selection) is WorkflowPureTaskImplementationSelection
        assert selection.task_identity == task.identity
        assert (
            selection.method_boundary_identity
            == task.method_boundaries[0].identity
        )
        assert (
            selection.firer_descriptor
            in selection.integration_manifest.firer_descriptors
        )

    def test__compiled_definition__retains_direct_cpn_definition(self) -> None:
        """The plan retains a canonical CPN model rather than private bytes."""
        workflow, _, _, root = _compiled()

        assert root.workflow_identity == workflow.identity
        assert (
            root.compiled_cpn_definition.workflow_identity == workflow.identity
        )
        assert root.compiled_cpn_definition.definition.name.value.startswith(
            "compiled/"
        )
        assert tuple(root.compiled_cpn_definition.definition.transitions)

    def test__execution_plan__identity_closes_semantic_inputs(self) -> None:
        """Changing compiler evidence changes the derived plan identity."""
        _, _, _, root = _compiled()
        changed = replace(
            root,
            compiler_descriptor=replace(
                root.compiler_descriptor,
                compiler_version="1.0.1",
            ),
        )

        assert changed.identity != root.identity
        assert changed.compiled_cpn_definition == root.compiled_cpn_definition

    def test__closure__rejects_missing_root(self) -> None:
        """A closure cannot reference a root plan it does not retain."""
        _, _, closure, _ = _compiled()

        with pytest.raises(ValueError, match="does not contain its root"):
            WorkflowExecutionPlanClosure(
                root_execution_plan_identity=WorkflowExecutionPlanIdentity(
                    "projectkoios.workflow.execution-plan:1:" + "0" * 64
                ),
                plans=closure.plans,
                contract_version="0.2.0a1",
            )

    def test__closure__rejects_unreachable_plan(self) -> None:
        """Every retained plan must be reachable from the declared root."""
        _, _, _, root = _compiled()
        extra = replace(
            root,
            workflow_identity=workflow_with_task().identity,
            compiler_descriptor=replace(
                root.compiler_descriptor,
                compiler_version="1.0.1",
            ),
        )
        plans = tuple(
            sorted((root, extra), key=lambda item: item.identity.value)
        )

        with pytest.raises(ValueError, match="unreachable"):
            WorkflowExecutionPlanClosure(
                root_execution_plan_identity=root.identity,
                plans=plans,
                contract_version="0.2.0a1",
            )

    def test__records__are_frozen_and_slotted(self) -> None:
        """Plan state cannot acquire mutable or process-local attributes."""
        _, _, closure, root = _compiled()

        assert not hasattr(root, "__dict__")
        assert not hasattr(closure, "__dict__")
        with pytest.raises((FrozenInstanceError, AttributeError)):
            root.contract_version = "changed"  # type: ignore[misc]

    def test__identity__uses_current_versioned_prefix(self) -> None:
        """Plan and closure identities remain in their nominal hash domains."""
        _, _, closure, root = _compiled()

        assert root.identity.value.startswith(
            "projectkoios.workflow.execution-plan:1:"
        )
        assert closure.identity.value.startswith(
            "projectkoios.workflow.execution-plan-closure:1:"
        )
