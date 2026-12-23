"""Software verification owned by execution-plan routing provenance.

The tests reconstruct immutable compiler records to exercise exact route and
implementation provenance. They perform no transition firing, owner entry,
persistence, engine loop, external effect, release, or deployment.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WORKFLOW_CPN_EXECUTION_PROFILE_V1,
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowCompiledCpnDefinition,
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCpnProfileComponentIdentity,
)

from tests.projectkoios.workflow.compilation._execution_plan_support import (
    WORKFLOW_EXECUTION_PLAN_FIXTURE,
)


class TestWorkflowExecutionPlan:
    """Own exact compiler provenance and identity compatibility evidence.

    Notes
    -----
    Literal diagnostics and identity strings are independent acceptance oracles.
    Passing tests establish only immutable record validation, not compiler
    authenticity against a malicious external signer or any runtime effect.
    """

    def test__identity__preserves_pre_provenance_pure_plan_vectors(
        self,
    ) -> None:
        """Preserve established pure compiled-plan identity domains.

        Notes
        -----
        The three literals were produced by the merged pre-EEA-2 compiler at
        ``b0416f5acc6da80fe283bbaaf1d804349464bb40``. The separately versioned
        provenance identity may evolve without silently changing them.
        """
        legacy_profile: WorkflowCpnExecutionProfile = replace(
            WORKFLOW_CPN_EXECUTION_PROFILE_V1,
            definition_validator_identity=WorkflowCpnProfileComponentIdentity(
                "cpn.definition_validator_identity"
            ),
            marking_validator_identity=WorkflowCpnProfileComponentIdentity(
                "cpn.marking_validator_identity"
            ),
            expression_evaluator_identity=WorkflowCpnProfileComponentIdentity(
                "cpn.expression_evaluator_identity"
            ),
            enabled_binding_enumerator_identity=(
                WorkflowCpnProfileComponentIdentity(
                    "cpn.enabled_binding_enumerator_identity"
                )
            ),
            enabled_binding_ordering_identity=(
                WorkflowCpnProfileComponentIdentity(
                    "cpn.enabled_binding_ordering_identity"
                )
            ),
            binding_selector_identity=WorkflowCpnProfileComponentIdentity(
                "cpn.binding_selector_identity"
            ),
            transition_firer_identity=WorkflowCpnProfileComponentIdentity(
                "cpn.transition_firer_identity"
            ),
        )
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.pure_closure(
                execution_profile=legacy_profile
            )
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        assert root.compiled_cpn_definition.identity.value == (
            "projectkoios.workflow.canonical-cpn-definition:1:"
            "3c6b9a09ca215237cf5d6cee8b16e5f98ac1790ba93ab273e500f27a3281f656"
        )
        assert root.identity.value == (
            "projectkoios.workflow.execution-plan:1:"
            "f5a191179581a8802523546127723d52f4115d1d8dc3f7d3029a688b36d71c70"
        )
        assert closure.identity.value == (
            "projectkoios.workflow.execution-plan-closure:1:"
            "c152b9e6650b15bbd2af8cdc15d499b4238335c11c064e416d526d5c5034000b"
        )
        assert root.compiled_cpn_definition.task_route_identity_values == (
            (
                "projectkoios.workflow.task-route:1:"
                "39972c581e228e58a3e81b1941d7226aa48fb7a7cdc135896366ae5eaad18437"
            ),
            (
                "projectkoios.workflow.task-route:1:"
                "b120e6d5692a62342e9d14e9f3ae1ff6ec7cfb8785cab4ae53e3ff1e3a3298c0"
            ),
        )
        assert (
            root.compiled_cpn_definition.task_transition_provenance_identity
            == (
                "projectkoios.workflow.task-transition-provenance:1:"
                "caf03be40cd1eb87451b7729081987100608aaa2017d7480a155abbbc848b930"
            )
        )

    def test__compiled_route_inventory__rejects_binding_removal(
        self,
    ) -> None:
        """Reject removal of a compiler-selected effectful binding.

        Notes
        -----
        The compiled provenance remains unchanged, isolating exact binding
        inventory from transition-set coverage.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        with pytest.raises(
            ValueError,
            match="effectful Task bindings differ from compiled CPN provenance",
        ):
            replace(root, effectful_task_method_bindings=())

    def test__compiled_route_inventory__rejects_duplicate_binding(
        self,
    ) -> None:
        """Reject a duplicate compiler-selected effectful binding.

        Notes
        -----
        The duplicated exact object isolates canonical inventory uniqueness.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            root.effectful_task_method_bindings[0]
        )

        with pytest.raises(ValueError, match="must be unique"):
            replace(
                root,
                effectful_task_method_bindings=(binding, binding),
            )

    def test__compiled_route_inventory__rejects_absent_binding_transition(
        self,
    ) -> None:
        """Reject a binding whose transition is absent from the definition.

        Notes
        -----
        Descriptor, manifest, Task, method, and path values remain unchanged so
        the exact compiler binding inventory is the first violated boundary.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            root.effectful_task_method_bindings[0]
        )
        substituted: WorkflowEffectfulTaskMethodImplementationBinding = replace(
            binding,
            transition_name=CpnTransitionName(value="absent-transition"),
        )

        with pytest.raises(
            ValueError,
            match="effectful Task bindings differ from compiled CPN provenance",
        ):
            replace(root, effectful_task_method_bindings=(substituted,))

    def test__compiled_route_provenance__rejects_full_category_swap(
        self,
    ) -> None:
        """Reject coordinated compiled-definition and plan category swapping.

        Notes
        -----
        Routing names, binding transition, compiled binding identity inventory,
        and plan transition cover are changed together. The unchanged
        source-derived Task-route identity independently rejects the category
        substitution.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.routing_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            root.effectful_task_method_bindings[0]
        )
        routing_transition: CpnTransitionName = root.routing_transition_names[0]
        task_transition: CpnTransitionName = binding.transition_name
        substituted_binding: WorkflowEffectfulTaskMethodImplementationBinding
        substituted_binding = replace(
            binding,
            transition_name=routing_transition,
        )
        substituted_definition: WorkflowCompiledCpnDefinition = replace(
            root.compiled_cpn_definition,
            routing_transition_names=(task_transition,),
            effectful_task_binding_content_identities=(
                substituted_binding.content_identity,
            ),
        )

        with pytest.raises(
            ValueError,
            match="Task routes differ from compiled CPN source provenance",
        ):
            replace(
                root,
                compiled_cpn_definition=substituted_definition,
                routing_transition_names=(task_transition,),
                effectful_task_method_bindings=(substituted_binding,),
            )

    def test__compiled_route_provenance__rejects_pure_to_effectful_relabeling(
        self,
    ) -> None:
        """Reject relabeling a pure compiler binding as effectful.

        Notes
        -----
        Task identity, method identity, path, transition, and both compiled
        binding identity inventories are changed together. The independent
        source-derived route-kind identity rejects the reconstructed category.
        """
        pure_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.pure_closure()
        )
        pure_root: WorkflowExecutionPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(closure=pure_closure)
        )
        effectful_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        effectful_root: WorkflowExecutionPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(closure=effectful_closure)
        )
        pure_binding: WorkflowTaskImplementationBinding = (
            pure_root.task_implementation_bindings[0]
        )
        effectful_binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            effectful_root.effectful_task_method_bindings[0]
        )
        forged_effectful_binding: (
            WorkflowEffectfulTaskMethodImplementationBinding
        )
        forged_effectful_binding = replace(
            effectful_binding,
            task_identity=pure_binding.task_identity,
            method_boundary_identity=pure_binding.method_boundary_identity,
            task_path=pure_binding.task_path,
            transition_name=pure_binding.transition_name,
        )
        retained_pure_bindings: tuple[
            WorkflowTaskImplementationBinding, ...
        ] = tuple(
            item
            for item in pure_root.task_implementation_bindings
            if item is not pure_binding
        )
        substituted_definition: WorkflowCompiledCpnDefinition = replace(
            pure_root.compiled_cpn_definition,
            pure_task_binding_identities=tuple(
                item.identity for item in retained_pure_bindings
            ),
            effectful_task_binding_content_identities=(
                forged_effectful_binding.content_identity,
            ),
        )

        with pytest.raises(
            ValueError,
            match="Task routes differ from compiled CPN source provenance",
        ):
            replace(
                pure_root,
                compiled_cpn_definition=substituted_definition,
                task_implementation_bindings=retained_pure_bindings,
                effectful_task_method_bindings=(forged_effectful_binding,),
            )

    def test__compiled_provenance__rejects_descriptor_substitution(
        self,
    ) -> None:
        """Reject descriptor and manifest substitution on an effectful route.

        Notes
        -----
        Route category and occurrence values remain exact. The replacement
        manifest validly advertises the replacement descriptor, isolating the
        compiler-selected implementation identity fence.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            root.effectful_task_method_bindings[0]
        )
        descriptor: EffectfulTaskMethodImplementationDescriptor = replace(
            binding.descriptor,
            implementation_revision="test.effectful-operation.v2",
        )
        manifest: EffectfulTaskMethodImplementationManifest = replace(
            binding.manifest,
            descriptors=(descriptor,),
        )
        substituted: WorkflowEffectfulTaskMethodImplementationBinding = replace(
            binding,
            descriptor=descriptor,
            manifest=manifest,
        )

        with pytest.raises(
            ValueError,
            match="effectful Task bindings differ from compiled CPN provenance",
        ):
            replace(root, effectful_task_method_bindings=(substituted,))
