"""Software verification owned by EEA-2 effectful-plan admission.

The tests admit only compiler-produced immutable plans and use literal route
partitions as independent expectations. They do not invoke an owner, schedule a
run loop, persist history, or establish release or deployment acceptance.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowCompiledCpnDefinition,
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution.effectful import WorkflowEffectfulPlan
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCpnProfileComponentIdentity,
)

from tests.projectkoios.workflow.compilation._execution_plan_support import (
    WORKFLOW_EXECUTION_PLAN_FIXTURE,
)


class TestWorkflowEffectfulPlan:
    """Own exact effectful-only compiler-plan admission verification.

    Notes
    -----
    The owner exercises public compiler records and ``WorkflowEffectfulPlan``
    with literal admission and rejection expectations. Synthetic records are
    software-verification inputs only; no owner integration, effect execution,
    deployment, or EEA-3 engine behavior is claimed.
    """

    def _substituted_profile(
        self,
        *,
        profile: WorkflowCpnExecutionProfile,
        component_name: str,
        substitution: WorkflowCpnProfileComponentIdentity,
    ) -> WorkflowCpnExecutionProfile:
        """Return one profile with exactly one named component substituted.

        Parameters
        ----------
        profile
            Exact installed profile used by the compiler fixture.
        component_name
            One maintained semantic component field under negative test.
        substitution
            Literal unsupported identity used as the independent oracle.

        Returns
        -------
        WorkflowCpnExecutionProfile
            Fresh immutable negative input owned by the profile-substitution
            test.

        Raises
        ------
        AssertionError
            The maintained parameter set names an unknown component.

        Notes
        -----
        The helper is test-local, creates no retained state, and deliberately
        repeats field spelling so static typing verifies every constructor path.
        """
        if component_name == "value_model_identity":
            return replace(profile, value_model_identity=substitution)
        if component_name == "control_record_representation_identity":
            return replace(
                profile,
                control_record_representation_identity=substitution,
            )
        if component_name == "expression_grammar_identity":
            return replace(profile, expression_grammar_identity=substitution)
        if component_name == "payload_reference_representation_identity":
            return replace(
                profile,
                payload_reference_representation_identity=substitution,
            )
        if component_name == "definition_representation_identity":
            return replace(
                profile,
                definition_representation_identity=substitution,
            )
        if component_name == "definition_decoder_identity":
            return replace(profile, definition_decoder_identity=substitution)
        if component_name == "marking_representation_identity":
            return replace(
                profile, marking_representation_identity=substitution
            )
        if component_name == "transition_binding_representation_identity":
            return replace(
                profile,
                transition_binding_representation_identity=substitution,
            )
        if component_name == "directive_representation_identity":
            return replace(
                profile,
                directive_representation_identity=substitution,
            )
        if component_name == "result_representation_identity":
            return replace(profile, result_representation_identity=substitution)
        if component_name == "definition_validator_identity":
            return replace(profile, definition_validator_identity=substitution)
        if component_name == "marking_validator_identity":
            return replace(profile, marking_validator_identity=substitution)
        if component_name == "control_record_schema_validator_identity":
            return replace(
                profile,
                control_record_schema_validator_identity=substitution,
            )
        if component_name == "expression_evaluator_identity":
            return replace(profile, expression_evaluator_identity=substitution)
        if component_name == "constructor_evaluator_identity":
            return replace(profile, constructor_evaluator_identity=substitution)
        if component_name == "enabled_binding_enumerator_identity":
            return replace(
                profile,
                enabled_binding_enumerator_identity=substitution,
            )
        if component_name == "enabled_binding_ordering_identity":
            return replace(
                profile,
                enabled_binding_ordering_identity=substitution,
            )
        if component_name == "binding_selector_identity":
            return replace(profile, binding_selector_identity=substitution)
        if component_name == "external_output_validator_identity":
            return replace(
                profile,
                external_output_validator_identity=substitution,
            )
        if component_name == "transition_firer_identity":
            return replace(profile, transition_firer_identity=substitution)
        raise AssertionError("test parameter must name a profile component")

    def test__admission__retains_exact_root_profile_and_binding_objects(
        self,
    ) -> None:
        """Admit the exact compiler root and derived binding index.

        Notes
        -----
        Object identity is intentional: equal reconstructed bindings are not
        evidence that the admitted closure retained the compiler-owned object.
        Literal profile versions and component identities independently verify
        the installed descriptor rather than trusting the compiler fixture.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        admitted: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(closure=closure)
        )

        # Exact identity proves admission retained compiler-owned objects rather
        # than accepting equal reconstructed plan or binding values.
        assert admitted.execution_plan_closure is closure
        assert admitted.execution_plan is root
        assert admitted.definition is root.compiled_cpn_definition.definition
        assert admitted.execution_profile is root.cpn_execution_profile
        assert admitted.execution_profile.semantic_version == "1.0.0"
        assert admitted.execution_profile.contract_version == "0.2.0a1"
        # Literal component values prevent the shared production descriptor and
        # compiler fixture from serving as their own compatibility oracle.
        expected_profile_components: tuple[tuple[str, str], ...] = (
            ("value_model_identity", "cpn.value_model_identity"),
            (
                "control_record_representation_identity",
                "cpn.control_record_representation_identity",
            ),
            ("expression_grammar_identity", "cpn.expression_grammar_identity"),
            (
                "payload_reference_representation_identity",
                "cpn.payload_reference_representation_identity",
            ),
            (
                "definition_representation_identity",
                "cpn.definition_representation_identity",
            ),
            ("definition_decoder_identity", "cpn.definition_decoder_identity"),
            (
                "marking_representation_identity",
                "cpn.marking_representation_identity",
            ),
            (
                "transition_binding_representation_identity",
                "cpn.transition_binding_representation_identity",
            ),
            (
                "directive_representation_identity",
                "cpn.directive_representation_identity",
            ),
            (
                "result_representation_identity",
                "cpn.result_representation_identity",
            ),
            (
                "definition_validator_identity",
                "projectkoios.petrinet.cpn.definition-validator:1",
            ),
            (
                "marking_validator_identity",
                "projectkoios.petrinet.cpn.marking-validator:1",
            ),
            (
                "control_record_schema_validator_identity",
                "cpn.control_record_schema_validator_identity",
            ),
            (
                "expression_evaluator_identity",
                "colored-petri-net-expression-evaluator-v1",
            ),
            (
                "constructor_evaluator_identity",
                "cpn.constructor_evaluator_identity",
            ),
            (
                "enabled_binding_enumerator_identity",
                "colored-petri-net-transition-enabler-v1",
            ),
            (
                "enabled_binding_ordering_identity",
                "colored-petri-net-enablement-order-v1",
            ),
            (
                "binding_selector_identity",
                "colored-petri-net-binding-selector-v1",
            ),
            (
                "external_output_validator_identity",
                "cpn.external_output_validator_identity",
            ),
            (
                "transition_firer_identity",
                "colored-petri-net-transition-firer-v1",
            ),
        )
        actual_profile_components: tuple[tuple[str, str], ...] = tuple(
            (name, identity.value)
            for name, identity in admitted.execution_profile.component_items()
        )
        assert actual_profile_components == expected_profile_components
        assert admitted.contract_version == (
            "projectkoios.workflow.effectful-plan-admission:1"
        )
        assert len(admitted.effectful_binding_index) == 1
        assert (
            admitted.effectful_binding_index[0][1]
            is (root.effectful_task_method_bindings[0])
        )
        assert admitted.effectful_binding_index[0][0].value == (
            "effectful-workflow/run"
        )

        selected: CpnBinding = CpnBinding(
            transition_name=admitted.effectful_binding_index[0][0],
            variables=(),
        )
        assert (
            admitted.effectful_task_method_binding(binding=selected)
            is (root.effectful_task_method_bindings[0])
        )

    def test__admission__rejects_pure_only_route_partition(
        self,
    ) -> None:
        """Reject a compiler root with no effectful method binding.

        Notes
        -----
        The public compiler produces the pure-only negative partition. The
        literal diagnostic distinguishes missing effectful admission from mixed
        or child-route rejection.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.pure_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        with pytest.raises(ValueError, match="requires effectful bindings"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(plan=root),
                ),
            )

    def test__admission__rejects_mixed_route_partition(
        self,
    ) -> None:
        """Reject a compiler root mixing pure and effectful bindings.

        Notes
        -----
        The exact mixed compiler result is a distinct EEA-2 exclusion; neither
        retained implementation is invoked.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.mixed_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        with pytest.raises(ValueError, match="rejects pure bindings"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(plan=root),
                ),
            )

    def test__admission__rejects_child_plan_partition(
        self,
    ) -> None:
        """Reject a compiler root retaining a child Workflow binding.

        Notes
        -----
        The exact hierarchical compiler result is a distinct EEA-2 exclusion;
        no child run is created or observed.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.child_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        with pytest.raises(ValueError, match="rejects child plan bindings"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(plan=root),
                ),
            )

    @pytest.mark.parametrize(
        "component_name",
        (
            pytest.param("value_model_identity", id="substituted-value-model"),
            pytest.param(
                "control_record_representation_identity",
                id="substituted-control-record-representation",
            ),
            pytest.param(
                "expression_grammar_identity",
                id="substituted-expression-grammar",
            ),
            pytest.param(
                "payload_reference_representation_identity",
                id="substituted-payload-reference-representation",
            ),
            pytest.param(
                "definition_representation_identity",
                id="substituted-definition-representation",
            ),
            pytest.param(
                "definition_decoder_identity",
                id="substituted-definition-decoder",
            ),
            pytest.param(
                "marking_representation_identity",
                id="substituted-marking-representation",
            ),
            pytest.param(
                "transition_binding_representation_identity",
                id="substituted-transition-binding-representation",
            ),
            pytest.param(
                "directive_representation_identity",
                id="substituted-directive-representation",
            ),
            pytest.param(
                "result_representation_identity",
                id="substituted-result-representation",
            ),
            pytest.param(
                "definition_validator_identity",
                id="substituted-definition-validator",
            ),
            pytest.param(
                "marking_validator_identity",
                id="substituted-marking-validator",
            ),
            pytest.param(
                "control_record_schema_validator_identity",
                id="substituted-control-record-schema-validator",
            ),
            pytest.param(
                "expression_evaluator_identity",
                id="substituted-expression-evaluator",
            ),
            pytest.param(
                "constructor_evaluator_identity",
                id="substituted-constructor-evaluator",
            ),
            pytest.param(
                "enabled_binding_enumerator_identity",
                id="substituted-enabled-binding-enumerator",
            ),
            pytest.param(
                "enabled_binding_ordering_identity",
                id="substituted-enabled-binding-ordering",
            ),
            pytest.param(
                "binding_selector_identity",
                id="substituted-binding-selector",
            ),
            pytest.param(
                "external_output_validator_identity",
                id="substituted-external-output-validator",
            ),
            pytest.param(
                "transition_firer_identity",
                id="substituted-transition-firer",
            ),
        ),
    )
    def test__admission__rejects_complete_execution_profile_substitution(
        self,
        component_name: str,
    ) -> None:
        """Reject every substituted component in the complete profile.

        Parameters
        ----------
        component_name
            Exact execution-profile field independently selected by pytest.

        Notes
        -----
        Every unrelated profile field remains unchanged. Reconstructed public
        records must still fail admission before the fixed installed kernel can
        observe a marking.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        substitution: WorkflowCpnProfileComponentIdentity = (
            WorkflowCpnProfileComponentIdentity(f"substituted.{component_name}")
        )
        substituted_profile: WorkflowCpnExecutionProfile = (
            self._substituted_profile(
                profile=root.cpn_execution_profile,
                component_name=component_name,
                substitution=substitution,
            )
        )
        substituted_root: WorkflowExecutionPlan = replace(
            root,
            cpn_execution_profile=substituted_profile,
        )
        substituted_closure: WorkflowExecutionPlanClosure = (
            WorkflowExecutionPlanClosure(
                root_execution_plan_identity=substituted_root.identity,
                plans=(substituted_root,),
                contract_version=closure.contract_version,
            )
        )

        with pytest.raises(ValueError, match=component_name):
            WorkflowEffectfulPlan(
                execution_plan_closure=substituted_closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
                        plan=substituted_root
                    ),
                ),
            )

    def test__admission__rejects_scheduling_semantic_version_substitution(
        self,
    ) -> None:
        """Reject a profile whose semantic version differs from the kernel.

        Notes
        -----
        Component identities and definition representation remain unchanged so
        the literal failure isolates the semantic-version compatibility fence.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        substituted_root: WorkflowExecutionPlan = replace(
            root,
            cpn_execution_profile=replace(
                root.cpn_execution_profile,
                semantic_version="1.0.1",
            ),
        )
        substituted_closure: WorkflowExecutionPlanClosure = (
            WorkflowExecutionPlanClosure(
                root_execution_plan_identity=substituted_root.identity,
                plans=(substituted_root,),
                contract_version=closure.contract_version,
            )
        )

        with pytest.raises(ValueError, match="semantic_version"):
            WorkflowEffectfulPlan(
                execution_plan_closure=substituted_closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
                        plan=substituted_root
                    ),
                ),
            )

    def test__admission__rejects_compiled_definition_profile_substitution(
        self,
    ) -> None:
        """Reject a reconstructed root whose CPN profile identity differs.

        Notes
        -----
        The mutation changes only the compiled definition's representation
        profile identity. Rebuilding the root and closure through public records
        must not make the mismatch admissible.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        substituted_definition: WorkflowCompiledCpnDefinition = replace(
            root.compiled_cpn_definition,
            representation_profile_identity=(
                WorkflowCpnProfileComponentIdentity(
                    "cpn.substituted-definition-representation"
                )
            ),
        )
        substituted_root: WorkflowExecutionPlan = replace(
            root,
            compiled_cpn_definition=substituted_definition,
        )
        substituted_closure: WorkflowExecutionPlanClosure = (
            WorkflowExecutionPlanClosure(
                root_execution_plan_identity=substituted_root.identity,
                plans=(substituted_root,),
                contract_version=closure.contract_version,
            )
        )

        with pytest.raises(ValueError, match="representation differs"):
            WorkflowEffectfulPlan(
                execution_plan_closure=substituted_closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
                        plan=substituted_root
                    ),
                ),
            )

    def test__admission__rejects_wrong_closure_nominal_type(
        self,
    ) -> None:
        """Reject a non-closure at the public admission boundary.

        Notes
        -----
        The closed union makes the invalid runtime partition explicit; the
        narrow call-site suppression does not weaken production typing.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        terminal: CpnPlaceName = WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
            plan=root
        )
        invalid_closure: WorkflowExecutionPlanClosure | str = "not-a-closure"

        with pytest.raises(TypeError, match="execution_plan_closure must be"):
            WorkflowEffectfulPlan(
                execution_plan_closure=invalid_closure,  # type: ignore[arg-type]
                terminal_place_names=(terminal,),
            )

    def test__admission__rejects_wrong_terminal_collection_type(
        self,
    ) -> None:
        """Reject a list in place of the exact terminal tuple.

        Notes
        -----
        The closed union isolates collection representation from terminal-member
        nominality and preserves the literal type diagnostic.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        terminal: CpnPlaceName = WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
            plan=root
        )
        invalid_terminals: tuple[CpnPlaceName, ...] | list[CpnPlaceName] = [
            terminal
        ]

        with pytest.raises(TypeError, match="terminal_place_names must be"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=invalid_terminals,  # type: ignore[arg-type]
            )

    def test__admission__rejects_wrong_terminal_member_type(
        self,
    ) -> None:
        """Reject a non-place member inside the exact terminal tuple.

        Notes
        -----
        The closed member union isolates nominal member validation from tuple
        representation and other terminal invariants.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        invalid_terminal: CpnPlaceName | str = "not-a-place"

        with pytest.raises(TypeError, match="terminal_place_names must be"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(invalid_terminal,),  # type: ignore[arg-type]
            )

    def test__admission__rejects_empty_terminal_inventory(
        self,
    ) -> None:
        """Reject an empty terminal-place inventory.

        Notes
        -----
        This partition isolates the required nonempty settlement declaration.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )

        with pytest.raises(ValueError, match="must not be empty"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(),
            )

    def test__admission__rejects_duplicate_terminal_place(
        self,
    ) -> None:
        """Reject a duplicate valid terminal place.

        Notes
        -----
        Both members belong to the definition, isolating uniqueness from
        membership and ordering.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        terminal: CpnPlaceName = WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(
            plan=root
        )

        with pytest.raises(ValueError, match="must be unique"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(terminal, terminal),
            )

    def test__admission__rejects_excessive_terminal_inventory(
        self,
    ) -> None:
        """Reject a terminal inventory beyond the admission bound.

        Notes
        -----
        Distinct nominal names prevent the bound oracle from being conflated
        with duplicate validation.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        excessive: tuple[CpnPlaceName, ...] = tuple(
            CpnPlaceName(value=f"excessive-{index:05d}")
            for index in range(10_001)
        )

        with pytest.raises(ValueError, match="exceeds the admission bound"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=excessive,
            )

    def test__admission__rejects_absent_terminal_place(
        self,
    ) -> None:
        """Reject a canonical terminal name absent from the definition.

        Notes
        -----
        The one-item tuple isolates definition membership from ordering,
        uniqueness, and representation bounds.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )

        with pytest.raises(ValueError, match="absent from the compiled"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(CpnPlaceName(value="absent-terminal"),),
            )

    def test__admission__rejects_routing_external_output_requirement(
        self,
    ) -> None:
        """Reject an internal route that requires owner-supplied output.

        Notes
        -----
        The compiler retains the transition as routing; only its external-output
        declaration differs, isolating the effectful admission fence.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.routing_closure(
                route_requires_external_output=True
            )
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )

        with pytest.raises(
            ValueError,
            match="routing transitions must not require external output",
        ):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(
                    WORKFLOW_EXECUTION_PLAN_FIXTURE.terminal_place(plan=root),
                ),
            )

    def test__admission__requires_canonical_terminal_place_order(
        self,
    ) -> None:
        """Reject valid place names supplied in noncanonical order.

        Notes
        -----
        Two actual compiled place names are reversed relative to their literal
        lexical order. This isolates ordering from membership validation.
        """
        closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        root: WorkflowExecutionPlan = WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(
            closure=closure
        )
        ordered: tuple[CpnPlaceName, ...] = tuple(
            sorted(
                (
                    item.name
                    for item in root.compiled_cpn_definition.definition.places
                ),
                key=lambda item: item.value,
            )
        )

        with pytest.raises(ValueError, match="canonically ordered"):
            WorkflowEffectfulPlan(
                execution_plan_closure=closure,
                terminal_place_names=(ordered[1], ordered[0]),
            )
