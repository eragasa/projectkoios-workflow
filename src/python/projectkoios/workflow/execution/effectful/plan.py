"""Exact compiler-plan admission for effectful-only Workflow execution.

Admission validates root membership, complete installed-profile compatibility,
compiler route coverage, effectful binding membership, and terminal places. It
constructs no owner, host, repository, marking, run, effect, or deployment
resource and grants no permission to execute an effect.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowCompiledCpnDefinition,
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.execution._scheduling import (
    WorkflowSequentialSchedulingKernel,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCpnProfileComponentIdentity,
)

_EFFECTFUL_PLAN_CONTRACT_VERSION: str = (
    "projectkoios.workflow.effectful-plan-admission:1"
)
_MAX_TERMINAL_PLACES: int = 10_000


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulPlan:
    """Admit one compiler-emitted effectful-only execution plan.

    Parameters
    ----------
    execution_plan_closure
        Exact compiler-emitted closure whose declared root is admitted.
    terminal_place_names
        Canonically ordered nonempty terminal-place names for settlement.
    contract_version
        Private Workflow effectful-plan admission contract version.
    effectful_binding_index
        Derived transition-name index over exact root-plan binding objects.
    """

    execution_plan_closure: WorkflowExecutionPlanClosure
    terminal_place_names: tuple[CpnPlaceName, ...]
    contract_version: str = field(
        init=False,
        default=_EFFECTFUL_PLAN_CONTRACT_VERSION,
    )
    effectful_binding_index: tuple[
        tuple[
            CpnTransitionName,
            WorkflowEffectfulTaskMethodImplementationBinding,
        ],
        ...,
    ] = field(init=False)

    def __post_init__(self) -> None:
        """Validate the closed effectful-only admission boundary.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Root membership, profile compatibility, route partitioning,
            transition membership, terminal places, or ordering differs.
        """
        if (
            type(self.execution_plan_closure)
            is not WorkflowExecutionPlanClosure
        ):
            raise TypeError(
                "execution_plan_closure must be WorkflowExecutionPlanClosure"
            )
        if type(self.terminal_place_names) is not tuple or any(
            type(item) is not CpnPlaceName for item in self.terminal_place_names
        ):
            raise TypeError(
                "terminal_place_names must be a tuple of CpnPlaceName"
            )
        if not self.terminal_place_names:
            raise ValueError("terminal_place_names must not be empty")
        if len(self.terminal_place_names) > _MAX_TERMINAL_PLACES:
            raise ValueError("terminal_place_names exceeds the admission bound")
        if len(set(self.terminal_place_names)) != len(
            self.terminal_place_names
        ):
            raise ValueError("terminal_place_names must be unique")
        if self.terminal_place_names != tuple(
            sorted(self.terminal_place_names, key=lambda item: item.value)
        ):
            raise ValueError("terminal_place_names must be canonically ordered")

        execution_plan: WorkflowExecutionPlan = self.execution_plan
        effectful_bindings: tuple[
            WorkflowEffectfulTaskMethodImplementationBinding, ...
        ] = execution_plan.effectful_task_method_bindings
        if execution_plan.contract_version != (
            self.execution_plan_closure.contract_version
        ):
            raise ValueError("root plan and closure contract versions differ")
        if execution_plan.compiled_cpn_definition.contract_version != (
            execution_plan.contract_version
        ):
            raise ValueError(
                "compiled CPN and root plan contract versions differ"
            )
        if execution_plan.cpn_execution_profile.contract_version != (
            execution_plan.contract_version
        ):
            raise ValueError(
                "execution profile and root plan contract versions differ"
            )
        compiled_definition: WorkflowCompiledCpnDefinition = (
            execution_plan.compiled_cpn_definition
        )
        execution_profile: WorkflowCpnExecutionProfile = (
            execution_plan.cpn_execution_profile
        )
        WorkflowSequentialSchedulingKernel().validate_execution_profile(
            execution_profile=execution_profile
        )
        compiled_representation: WorkflowCpnProfileComponentIdentity = (
            compiled_definition.representation_profile_identity
        )
        profile_representation: WorkflowCpnProfileComponentIdentity = (
            execution_profile.definition_representation_identity
        )
        if compiled_representation != profile_representation:
            raise ValueError(
                "compiled CPN representation differs from the execution profile"
            )
        if not effectful_bindings:
            raise ValueError(
                "effectful Workflow execution requires effectful bindings"
            )
        if execution_plan.task_implementation_bindings:
            raise ValueError(
                "effectful Workflow execution rejects pure bindings"
            )
        if execution_plan.child_plan_bindings:
            raise ValueError(
                "effectful Workflow execution rejects child plan bindings"
            )

        definition: CpnDefinition = self.definition
        place_names: set[CpnPlaceName] = {
            item.name for item in definition.places
        }
        if any(item not in place_names for item in self.terminal_place_names):
            raise ValueError(
                "terminal place is absent from the compiled definition"
            )
        transition_names: set[CpnTransitionName] = {
            item.name for item in definition.transitions
        }
        binding_names: tuple[CpnTransitionName, ...] = tuple(
            item.transition_name for item in effectful_bindings
        )
        if len(set(binding_names)) != len(binding_names):
            raise ValueError(
                "effectful Task method transition bindings must be unique"
            )
        if any(item not in transition_names for item in binding_names):
            raise ValueError(
                "effectful Task method binding names an absent transition"
            )
        binding: WorkflowEffectfulTaskMethodImplementationBinding
        for binding in effectful_bindings:
            expected_prefix: str = "/".join(binding.task_path) + "/"
            if not binding.transition_name.value.startswith(expected_prefix):
                raise ValueError(
                    "effectful Task method binding differs from its task path"
                )
        routing_name_set: set[CpnTransitionName] = set(
            execution_plan.routing_transition_names
        )
        if any(
            transition.name in routing_name_set
            and transition.external_output_variable_names
            for transition in definition.transitions
        ):
            raise ValueError(
                "routing transitions must not require external output values"
            )

        # Retain exact compiler-owned binding objects; a later materializer or
        # host must use identity membership rather than reconstructed equality.
        object.__setattr__(
            self,
            "effectful_binding_index",
            tuple(
                sorted(
                    (
                        (item.transition_name, item)
                        for item in effectful_bindings
                    ),
                    key=lambda item: item[0].value,
                )
            ),
        )

    @property
    def execution_plan(self) -> WorkflowExecutionPlan:
        """Return the exact compiler-closure root execution plan.

        Returns
        -------
        WorkflowExecutionPlan
            Plan named by the closure's root execution-plan identity.
        """
        return next(
            item
            for item in self.execution_plan_closure.plans
            if item.identity
            == self.execution_plan_closure.root_execution_plan_identity
        )

    @property
    def definition(self) -> CpnDefinition:
        """Return the exact compiler-emitted root CPN definition.

        Returns
        -------
        CpnDefinition
            Definition retained by the admitted root execution plan.
        """
        return self.execution_plan.compiled_cpn_definition.definition

    @property
    def execution_profile(self) -> WorkflowCpnExecutionProfile:
        """Return the exact compiler-emitted CPN execution profile.

        Returns
        -------
        WorkflowCpnExecutionProfile
            Semantic profile retained by the root execution plan.
        """
        return self.execution_plan.cpn_execution_profile

    def effectful_task_method_binding(
        self,
        *,
        binding: CpnBinding,
    ) -> WorkflowEffectfulTaskMethodImplementationBinding | None:
        """Return the exact effectful implementation for a selected binding.

        Parameters
        ----------
        binding
            Exact selected CPN binding.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationBinding | None
            Exact compiler binding, or ``None`` for internal routing.

        Raises
        ------
        TypeError
            ``binding`` is not an exact ``CpnBinding``.
        """
        if type(binding) is not CpnBinding:
            raise TypeError("binding must be CpnBinding")
        return next(
            (
                implementation
                for transition_name, implementation in (
                    self.effectful_binding_index
                )
                if transition_name == binding.transition_name
            ),
            None,
        )


__all__: tuple[str, ...] = ()
