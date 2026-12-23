"""Private deterministic CPN scheduling kernel shared by Workflow routes.

The kernel is the sole Workflow importer of canonical CPN enablement and
selection services. It owns common one-observation policy while route-specific
public schedulers retain their pure-only and effectful-only decision types.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from projectkoios.petrinet.cpn.binding.selector.service import (
    CpnBindingSelector,
)
from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.selection.directive.record import (
    CpnSelectionDirective,
)
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
    CpnSelectionResult,
)
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WORKFLOW_CPN_EXECUTION_PROFILE_V1,
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCpnProfileComponentIdentity,
)


class WorkflowSequentialSchedulingRouteKind(StrEnum):
    """Internal compiler-route categories understood by the shared kernel.

    Attributes
    ----------
    ROUTING
        Internal CPN transition with no Task or child owner boundary.
    PURE_TASK
        Pure Task method implementation boundary.
    EFFECTFUL_TASK
        Effectful Task method implementation boundary.
    CHILD_WORKFLOW
        Separate child Workflow plan boundary.
    """

    ROUTING = "routing"
    PURE_TASK = "pure_task"
    EFFECTFUL_TASK = "effectful_task"
    CHILD_WORKFLOW = "child_workflow"


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowSequentialSchedulingFailed:
    """Retain one common scheduling failure without changing the marking.

    Parameters
    ----------
    code
        Stable nonempty structural failure code.
    enablement_result
        Exact canonical enablement evidence.
    selection_result
        Optional correlated selection evidence when enablement succeeded.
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
            The code is empty or selection evidence is not correlated.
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


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowSequentialSchedulingSettled:
    """Retain successful enablement with a canonical empty selection.

    Parameters
    ----------
    enablement_result
        Exact successful canonical enablement evidence.
    selection_result
        Exact correlated canonical empty-selection evidence.
    """

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult

    def __post_init__(self) -> None:
        """Validate exact nominal fields and settled evidence.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            Evidence is uncorrelated or selection is not empty.
        """
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if (
            self.selection_result.enablement_result_identity
            != self.enablement_result.identity
        ):
            raise ValueError(
                "settled selection substituted enablement evidence"
            )
        if self.selection_result.outcome is not CpnSelectionOutcomeKind.EMPTY:
            raise ValueError("settled scheduling requires an empty selection")


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowSequentialSchedulingSelected:
    """Retain one selected binding and its compiler route category.

    Parameters
    ----------
    enablement_result
        Exact successful canonical enablement evidence.
    selection_result
        Exact correlated canonical selected evidence.
    selected_binding
        Exact binding selected by canonical policy.
    route_kind
        Exact compiler-emitted route category for the transition.
    """

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    selected_binding: CpnBinding
    route_kind: WorkflowSequentialSchedulingRouteKind

    def __post_init__(self) -> None:
        """Validate exact nominal fields and selected evidence.

        Raises
        ------
        TypeError
            A field does not use its exact nominal type.
        ValueError
            Evidence, binding, or route category is inconsistent.
        """
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if type(self.selected_binding) is not CpnBinding:
            raise TypeError("selected_binding must be CpnBinding")
        if type(self.route_kind) is not WorkflowSequentialSchedulingRouteKind:
            raise TypeError(
                "route_kind must be WorkflowSequentialSchedulingRouteKind"
            )
        if (
            self.selection_result.enablement_result_identity
            != self.enablement_result.identity
        ):
            raise ValueError(
                "selected scheduling substituted enablement evidence"
            )
        if (
            self.selection_result.outcome
            is not CpnSelectionOutcomeKind.SELECTED
            or self.selection_result.selected_binding != self.selected_binding
        ):
            raise ValueError("selected scheduling substituted selected binding")


type WorkflowSequentialSchedulingObservation = (
    WorkflowSequentialSchedulingFailed
    | WorkflowSequentialSchedulingSettled
    | WorkflowSequentialSchedulingSelected
)


class WorkflowSequentialSchedulingKernel:
    """Observe and classify one marking through canonical CPN semantics.

    Notes
    -----
    This internal service owns enablement, selection, common failure handling,
    settled recognition, and compiler-route classification. It performs no CPN
    firing, marking mutation, owner invocation, persistence, retry, or loop.
    """

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate scheduling semantics.

        Parameters
        ----------
        **kwargs
            Ignored subclass-construction arguments.

        Raises
        ------
        TypeError
            Always; the shared scheduling kernel is closed.
        """
        del kwargs
        raise TypeError(
            "WorkflowSequentialSchedulingKernel is not subclassable"
        )

    def validate_execution_profile(
        self,
        *,
        execution_profile: WorkflowCpnExecutionProfile,
    ) -> None:
        """Fail closed unless a plan names the installed complete profile.

        Parameters
        ----------
        execution_profile
            Exact compiler-retained CPN execution profile.

        Raises
        ------
        TypeError
            ``execution_profile`` is not the exact nominal profile type.
        ValueError
            Its semantic version, contract, or component identity differs.

        Notes
        -----
        The expected immutable profile consumes canonical CPN-owner scheduling
        identities and Workflow-owner representation identities from one
        versioned descriptor. No local copy of service version strings is used.
        """
        if type(execution_profile) is not WorkflowCpnExecutionProfile:
            raise TypeError(
                "execution_profile must be WorkflowCpnExecutionProfile"
            )
        expected: WorkflowCpnExecutionProfile = (
            WORKFLOW_CPN_EXECUTION_PROFILE_V1
        )
        if execution_profile.semantic_version != expected.semantic_version:
            raise ValueError(
                "execution profile semantic_version is unsupported"
            )
        if execution_profile.contract_version != expected.contract_version:
            raise ValueError(
                "execution profile contract_version is unsupported"
            )
        supplied_components: dict[str, WorkflowCpnProfileComponentIdentity] = (
            dict(execution_profile.component_items())
        )
        for name, expected_identity in expected.component_items():
            if supplied_components[name] != expected_identity:
                raise ValueError(f"execution profile {name} is unsupported")

    def enable(
        self,
        *,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> CpnEnablementResult:
        """Return complete canonical enablement for one marking.

        Parameters
        ----------
        definition
            Exact compiler-emitted CPN definition.
        marking
            Exact immutable marking that is the sole scheduling truth.

        Returns
        -------
        CpnEnablementResult
            Complete canonical enablement evidence.

        Raises
        ------
        TypeError
            A public argument uses an invalid exact nominal type.
        """
        if type(definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        return CpnTransitionEnabler().execute(
            definition=definition,
            marking=marking,
        )

    def select(
        self,
        *,
        definition: CpnDefinition,
        enablement: CpnEnablementResult,
        directive: CpnSelectionDirective | None = None,
    ) -> CpnSelectionResult:
        """Return canonical or directed selection for exact enablement.

        Parameters
        ----------
        definition
            Exact compiler-emitted CPN definition.
        enablement
            Exact complete enablement evidence.
        directive
            Optional exact retained directive used only by pure replay.

        Returns
        -------
        CpnSelectionResult
            Selection evidence correlated to ``enablement``.

        Raises
        ------
        TypeError
            A public argument uses an invalid exact nominal type.
        ValueError
            Selection is requested for failed enablement evidence.
        """
        if type(definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        if type(enablement) is not CpnEnablementResult:
            raise TypeError("enablement must be CpnEnablementResult")
        if not enablement.is_success:
            raise ValueError("selection requires successful enablement")
        if (
            directive is not None
            and type(directive) is not CpnSelectionDirective
        ):
            raise TypeError("directive must be CpnSelectionDirective or None")
        return CpnBindingSelector().execute(
            definition=definition,
            enablement=enablement,
            directive=directive,
        )

    def execute(
        self,
        *,
        definition: CpnDefinition,
        marking: CpnMarking,
        routing_transition_names: tuple[CpnTransitionName, ...],
        pure_task_transition_names: tuple[CpnTransitionName, ...],
        effectful_task_transition_names: tuple[CpnTransitionName, ...],
        child_workflow_transition_names: tuple[CpnTransitionName, ...],
    ) -> WorkflowSequentialSchedulingObservation:
        """Return one common classified observation without advancing state.

        Parameters
        ----------
        definition
            Exact compiler-emitted CPN definition.
        marking
            Exact immutable marking that is the sole scheduling truth.
        routing_transition_names
            Exact compiler-emitted internal routing transitions.
        pure_task_transition_names
            Exact compiler-emitted pure Task transitions.
        effectful_task_transition_names
            Exact compiler-emitted effectful Task transitions.
        child_workflow_transition_names
            Exact compiler-emitted child Workflow transitions.

        Returns
        -------
        WorkflowSequentialSchedulingObservation
            Failure, settled, or selected observation with one route category.

        Raises
        ------
        TypeError
            Definition, marking, route collection, or route item has an
            invalid exact nominal type.
        ValueError
            Route categories overlap or do not cover the exact definition.
        """
        if type(definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        route_groups: tuple[
            tuple[
                WorkflowSequentialSchedulingRouteKind,
                tuple[CpnTransitionName, ...],
            ],
            ...,
        ] = (
            (
                WorkflowSequentialSchedulingRouteKind.ROUTING,
                routing_transition_names,
            ),
            (
                WorkflowSequentialSchedulingRouteKind.PURE_TASK,
                pure_task_transition_names,
            ),
            (
                WorkflowSequentialSchedulingRouteKind.EFFECTFUL_TASK,
                effectful_task_transition_names,
            ),
            (
                WorkflowSequentialSchedulingRouteKind.CHILD_WORKFLOW,
                child_workflow_transition_names,
            ),
        )
        all_route_names: list[CpnTransitionName] = []
        for label, names in route_groups:
            if type(names) is not tuple or any(
                type(item) is not CpnTransitionName for item in names
            ):
                raise TypeError(
                    f"{label.value}_transition_names must be a tuple of "
                    "CpnTransitionName"
                )
            all_route_names.extend(names)
        if len(set(all_route_names)) != len(all_route_names):
            raise ValueError("scheduling route categories must not overlap")
        definition_transition_names: set[CpnTransitionName] = {
            item.name for item in definition.transitions
        }
        if set(all_route_names) != definition_transition_names:
            raise ValueError(
                "scheduling route categories must cover the exact definition"
            )

        enablement: CpnEnablementResult = self.enable(
            definition=definition,
            marking=marking,
        )
        if not enablement.is_success:
            code: str = (
                "enablement:missing_failure"
                if enablement.failure is None
                else f"enablement:{enablement.failure.code.value}"
            )
            return WorkflowSequentialSchedulingFailed(
                code=code,
                enablement_result=enablement,
            )
        # Selection consumes this exact complete enablement result only after
        # enablement succeeds, so no discarded selector policy runs on failure.
        selection: CpnSelectionResult = self.select(
            definition=definition,
            enablement=enablement,
        )
        if selection.outcome is CpnSelectionOutcomeKind.EMPTY:
            return WorkflowSequentialSchedulingSettled(
                enablement_result=enablement,
                selection_result=selection,
            )
        if selection.outcome is not CpnSelectionOutcomeKind.SELECTED:
            suffix: str = (
                "unknown"
                if selection.failure_code is None
                else selection.failure_code.value
            )
            return WorkflowSequentialSchedulingFailed(
                code=f"selection:{selection.outcome.value}:{suffix}",
                enablement_result=enablement,
                selection_result=selection,
            )
        selected_binding: CpnBinding | None = selection.selected_binding
        if selected_binding is None:
            return WorkflowSequentialSchedulingFailed(
                code="selection:selected_binding_missing",
                enablement_result=enablement,
                selection_result=selection,
            )
        matching_route_kinds: tuple[
            WorkflowSequentialSchedulingRouteKind, ...
        ] = tuple(
            label
            for label, names in route_groups
            if selected_binding.transition_name in names
        )
        if len(matching_route_kinds) != 1:
            return WorkflowSequentialSchedulingFailed(
                code="route:unclassified_selected_transition",
                enablement_result=enablement,
                selection_result=selection,
            )
        return WorkflowSequentialSchedulingSelected(
            enablement_result=enablement,
            selection_result=selection,
            selected_binding=selected_binding,
            route_kind=matching_route_kinds[0],
        )


__all__: tuple[str, ...] = ()
