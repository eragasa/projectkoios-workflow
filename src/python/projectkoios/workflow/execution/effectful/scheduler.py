"""Effectful-only decision mapping over the shared scheduling kernel.

The module defines immutable EEA-2 decisions and one closed wrapper that maps a
common observation to an admitted effectful binding or internal routing choice.
It performs no CPN firing, owner invocation, history append, persistence, retry,
settlement, release, or deployment behavior.
"""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
    CpnSelectionResult,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.execution._scheduling import (
    WorkflowSequentialSchedulingFailed,
    WorkflowSequentialSchedulingKernel,
    WorkflowSequentialSchedulingObservation,
    WorkflowSequentialSchedulingRouteKind,
    WorkflowSequentialSchedulingSelected,
    WorkflowSequentialSchedulingSettled,
)
from projectkoios.workflow.execution.effectful.plan import WorkflowEffectfulPlan


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulSettledDecision:
    """Report that the current effectful-plan marking has no enabled binding.

    Parameters
    ----------
    enablement_result
        Complete successful enablement evidence for the observed marking.
    selection_result
        Correlated empty canonical selection evidence.
    """

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult

    def __post_init__(self) -> None:
        """Validate exact nominal fields and correlated empty selection.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            Selection evidence differs or is not empty.
        """
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if (
            self.selection_result.enablement_result_identity
            != self.enablement_result.identity
        ):
            raise ValueError("settled decision substituted enablement evidence")
        if self.selection_result.outcome is not CpnSelectionOutcomeKind.EMPTY:
            raise ValueError("settled decision requires empty selection")


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulRoutingDecision:
    """Select one internal routing transition without advancing the CPN.

    Parameters
    ----------
    enablement_result
        Complete successful enablement evidence for the observed marking.
    selection_result
        Correlated selected canonical binding evidence.
    selected_binding
        Exact unbound compiler-definition transition binding.
    """

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    selected_binding: CpnBinding

    def __post_init__(self) -> None:
        """Validate exact nominal fields and selected-binding correlation.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            Selection evidence or the selected binding differs.
        """
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if type(self.selected_binding) is not CpnBinding:
            raise TypeError("selected_binding must be CpnBinding")
        if (
            self.selection_result.enablement_result_identity
            != self.enablement_result.identity
        ):
            raise ValueError("routing decision substituted enablement evidence")
        if (
            self.selection_result.outcome
            is not CpnSelectionOutcomeKind.SELECTED
        ):
            raise ValueError("routing decision requires selected outcome")
        if self.selection_result.selected_binding != self.selected_binding:
            raise ValueError(
                "routing decision substituted the selected binding"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulTaskDecision:
    """Select one exact compiler-bound effectful Task method.

    Parameters
    ----------
    enablement_result
        Complete successful enablement evidence for the observed marking.
    selection_result
        Correlated selected canonical binding evidence.
    selected_binding
        Exact selected CPN binding.
    implementation_binding
        Exact compiler-owned effectful implementation binding.
    """

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    selected_binding: CpnBinding
    implementation_binding: WorkflowEffectfulTaskMethodImplementationBinding

    def __post_init__(self) -> None:
        """Validate exact nominal fields and implementation correlation.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            Selection or implementation evidence differs.
        """
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if type(self.selected_binding) is not CpnBinding:
            raise TypeError("selected_binding must be CpnBinding")
        if (
            self.selection_result.enablement_result_identity
            != self.enablement_result.identity
        ):
            raise ValueError("Task decision substituted enablement evidence")
        if (
            self.selection_result.outcome
            is not CpnSelectionOutcomeKind.SELECTED
        ):
            raise ValueError("Task decision requires selected outcome")
        if self.selection_result.selected_binding != self.selected_binding:
            raise ValueError("Task decision substituted the selected binding")
        if type(self.implementation_binding) is not (
            WorkflowEffectfulTaskMethodImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowEffectfulTaskMethodImplementationBinding"
            )
        if (
            self.implementation_binding.transition_name
            != self.selected_binding.transition_name
        ):
            raise ValueError(
                "implementation binding differs from selected transition"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowEffectfulSchedulingFailed:
    """Fail one effectful scheduling observation without changing the marking.

    Parameters
    ----------
    code
        Stable nonempty structural failure code.
    enablement_result
        Exact canonical enablement evidence.
    selection_result
        Optional correlated selection evidence.
    """

    code: str
    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult | None = None

    def __post_init__(self) -> None:
        """Validate exact nominal fields and evidence correlation.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            The code is empty or selection evidence differs.
        """
        if type(self.code) is not str:
            raise TypeError("scheduling failure code must be a string")
        if not self.code:
            raise ValueError("scheduling failure code must not be empty")
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if self.selection_result is not None:
            if type(self.selection_result) is not CpnSelectionResult:
                raise TypeError(
                    "selection_result must be CpnSelectionResult or None"
                )
            if (
                self.selection_result.enablement_result_identity
                != self.enablement_result.identity
            ):
                raise ValueError(
                    "scheduling failure substituted enablement evidence"
                )


type WorkflowEffectfulSchedulingDecision = (
    WorkflowEffectfulSettledDecision
    | WorkflowEffectfulRoutingDecision
    | WorkflowEffectfulTaskDecision
    | WorkflowEffectfulSchedulingFailed
)


class WorkflowEffectfulScheduler:
    """Map one shared observation to an effectful-only public decision.

    Notes
    -----
    Common enablement, selection, failure, empty, and compiler-route semantics
    belong to `WorkflowSequentialSchedulingKernel`. This wrapper resolves only
    the exact effectful binding retained by `WorkflowEffectfulPlan` and never
    advances the marking or enters an owner boundary.
    """

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate effectful scheduling classification.

        Parameters
        ----------
        **kwargs
            Ignored subclass-construction arguments.

        Raises
        ------
        TypeError
            Always; this classifier is closed over admitted plan semantics.
        """
        del kwargs
        raise TypeError("WorkflowEffectfulScheduler is not subclassable")

    def execute(
        self,
        *,
        plan: WorkflowEffectfulPlan,
        marking: CpnMarking,
    ) -> WorkflowEffectfulSchedulingDecision:
        """Return one closed effectful scheduling decision.

        Parameters
        ----------
        plan
            Exact admitted effectful-only compiler plan.
        marking
            Immutable CPN marking that is the sole scheduling truth.

        Returns
        -------
        WorkflowEffectfulSchedulingDecision
            Settled, routing, effectful Task, or structured failure decision.

        Raises
        ------
        TypeError
            A public argument uses an invalid exact nominal type.
        RuntimeError
            The private shared kernel returns an unsupported observation type.

        Notes
        -----
        The method does not fire a transition, derive an occurrence, prepare or
        invoke an owner, persist history, or mutate the supplied marking.
        """
        if type(plan) is not WorkflowEffectfulPlan:
            raise TypeError("plan must be WorkflowEffectfulPlan")
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        scheduling_kernel: WorkflowSequentialSchedulingKernel = (
            WorkflowSequentialSchedulingKernel()
        )
        observation: WorkflowSequentialSchedulingObservation
        observation = scheduling_kernel.execute(
            definition=plan.definition,
            marking=marking,
            routing_transition_names=(
                plan.execution_plan.routing_transition_names
            ),
            pure_task_transition_names=(),
            effectful_task_transition_names=tuple(
                item.transition_name
                for item in plan.execution_plan.effectful_task_method_bindings
            ),
            child_workflow_transition_names=(),
        )
        if type(observation) is WorkflowSequentialSchedulingFailed:
            return WorkflowEffectfulSchedulingFailed(
                code=observation.code,
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        if type(observation) is WorkflowSequentialSchedulingSettled:
            return WorkflowEffectfulSettledDecision(
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        if type(observation) is not WorkflowSequentialSchedulingSelected:
            raise RuntimeError(
                "shared scheduling kernel returned an unsupported observation"
            )
        if (
            observation.route_kind
            is WorkflowSequentialSchedulingRouteKind.ROUTING
        ):
            return WorkflowEffectfulRoutingDecision(
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
                selected_binding=observation.selected_binding,
            )
        if observation.route_kind is not (
            WorkflowSequentialSchedulingRouteKind.EFFECTFUL_TASK
        ):
            return WorkflowEffectfulSchedulingFailed(
                code=f"route:unsupported:{observation.route_kind.value}",
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        implementation: WorkflowEffectfulTaskMethodImplementationBinding | None
        implementation = plan.effectful_task_method_binding(
            binding=observation.selected_binding
        )
        if implementation is None:
            return WorkflowEffectfulSchedulingFailed(
                code="route:effectful_binding_missing",
                enablement_result=observation.enablement_result,
                selection_result=observation.selection_result,
            )
        return WorkflowEffectfulTaskDecision(
            enablement_result=observation.enablement_result,
            selection_result=observation.selection_result,
            selected_binding=observation.selected_binding,
            implementation_binding=implementation,
        )


__all__: tuple[str, ...] = ()
