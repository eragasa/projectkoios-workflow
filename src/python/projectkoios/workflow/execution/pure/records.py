"""Immutable records for one current-contract pure Workflow run."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from projectkoios.petrinet.cpn.definitions import (
    CpnDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
    CpnSelectionResult,
)
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnToken
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.sdk.firing import (
    WorkflowFiringRequest,
    WorkflowFiringSucceeded,
    WorkflowOccurrenceContext,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.task.identities import (
    WorkflowDomainPayloadReferenceIdentity,
)
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
)
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowRunIdentity,
    WorkflowTaskImplementationBindingIdentity,
)

MAX_TRANSITIONS: int = 100_000


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPurePlan:
    """Admit one compiler-emitted pure-only execution plan."""

    execution_plan_closure: WorkflowExecutionPlanClosure
    terminal_place_names: tuple[CpnPlaceName, ...]

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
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
        if len(set(self.terminal_place_names)) != len(
            self.terminal_place_names
        ):
            raise ValueError("terminal_place_names must be unique")
        if self.execution_plan.effectful_task_method_bindings:
            raise ValueError(
                "pure Workflow execution rejects effectful bindings"
            )
        if self.execution_plan.child_plan_bindings:
            raise ValueError(
                "pure Workflow execution rejects child plan bindings"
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
        task_names: tuple[CpnTransitionName, ...] = tuple(
            item.transition_name
            for item in self.execution_plan.task_implementation_bindings
        )
        if len(set(task_names)) != len(task_names):
            raise ValueError("pure Task transition bindings must be unique")
        if any(item not in transition_names for item in task_names):
            raise ValueError("pure Task binding names an absent transition")
        task_name_set: set[CpnTransitionName] = set(task_names)
        transition: CpnTransitionDefinition
        for transition in definition.transitions:
            if (
                transition.name not in task_name_set
                and transition.external_output_variable_names
            ):
                raise ValueError(
                    "routing transitions must not require external "
                    "output values"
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

    def task_binding(
        self, *, binding: CpnBinding
    ) -> WorkflowTaskImplementationBinding | None:
        """Return the pure Task implementation for one selected binding.

        Parameters
        ----------
        binding
            Exact selected CPN binding.

        Returns
        -------
        WorkflowTaskImplementationBinding | None
            Compiler binding for the transition, or `None` for internal routing.

        Raises
        ------
        TypeError
            `binding` is not an exact `CpnBinding`.
        """
        if type(binding) is not CpnBinding:
            raise TypeError("binding must be CpnBinding")
        return next(
            (
                item
                for item in self.execution_plan.task_implementation_bindings
                if item.transition_name == binding.transition_name
            ),
            None,
        )

    def classify_settled_state(
        self, *, state: WorkflowPureExecutionState
    ) -> WorkflowPureResultKind:
        """Classify one marking after selection reports no enabled binding.

        Parameters
        ----------
        state
            Exact settled immutable execution state.

        Returns
        -------
        WorkflowPureResultKind
            Completed when every terminal place is marked, quiescent when every
            place is empty, otherwise deadlocked.

        Raises
        ------
        TypeError
            `state` is not an exact `WorkflowPureExecutionState`.
        ValueError
            The state marking belongs to another CPN definition.
        """
        if type(state) is not WorkflowPureExecutionState:
            raise TypeError("state must be WorkflowPureExecutionState")
        return self.classify_settled_marking(marking=state.marking)

    def classify_settled_marking(
        self, *, marking: CpnMarking
    ) -> WorkflowPureResultKind:
        """Apply the terminal policy after the scheduler finds no binding.

        Parameters
        ----------
        marking
            Complete settled marking. This operation does not schedule it.

        Returns
        -------
        WorkflowPureResultKind
            Completed, quiescent or deadlocked, independent of Task history.

        Raises
        ------
        TypeError
            The marking is not an exact CPN marking.
        ValueError
            The marking belongs to another definition or omits a terminal.
        """
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        if marking.definition_name != self.definition.name:
            raise ValueError("state marking belongs to another definition")
        by_name: dict[CpnPlaceName, tuple[CpnToken, ...]] = {
            item.place_name: item.tokens for item in marking.places
        }
        if not set(self.terminal_place_names).issubset(by_name):
            raise ValueError("marking omits a terminal place")
        if all(by_name[item] for item in self.terminal_place_names):
            return WorkflowPureResultKind.COMPLETED
        if not any(tokens for tokens in by_name.values()):
            return WorkflowPureResultKind.QUIESCENT
        return WorkflowPureResultKind.DEADLOCKED


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureAdmittedOutputs:
    """Retain admitted owner-output references and their CPN projection."""

    payload_references: tuple[WorkflowDomainPayloadReference, ...]
    external_output_binding: CpnBinding

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
        """
        if type(self.payload_references) is not tuple or any(
            type(item) is not WorkflowDomainPayloadReference
            for item in self.payload_references
        ):
            raise TypeError(
                "payload_references must be a tuple of "
                "WorkflowDomainPayloadReference"
            )
        identities: tuple[WorkflowDomainPayloadReferenceIdentity, ...] = tuple(
            item.identity for item in self.payload_references
        )
        if len(set(identities)) != len(identities):
            raise ValueError("payload references must be unique")
        if type(self.external_output_binding) is not CpnBinding:
            raise TypeError("external_output_binding must be CpnBinding")


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskStep:
    """Retain one correlated successful pure Task advancement."""

    ordinal: int
    implementation_binding_identity: WorkflowTaskImplementationBindingIdentity
    predecessor_marking_identifier: CpnMarkingIdentifier
    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    request: WorkflowFiringRequest
    result: WorkflowFiringSucceeded
    admitted_outputs: WorkflowPureAdmittedOutputs
    cpn_firing_result: CpnFiringResult

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
        """
        if (
            type(self.ordinal) is not int
            or not 0 <= self.ordinal < MAX_TRANSITIONS
        ):
            raise ValueError("ordinal must be a bounded nonnegative integer")
        if type(self.implementation_binding_identity) is not (
            WorkflowTaskImplementationBindingIdentity
        ):
            raise TypeError(
                "implementation_binding_identity must be "
                "WorkflowTaskImplementationBindingIdentity"
            )
        if (
            type(self.predecessor_marking_identifier)
            is not CpnMarkingIdentifier
        ):
            raise TypeError(
                "predecessor_marking_identifier must be CpnMarkingIdentifier"
            )
        if type(self.enablement_result) is not CpnEnablementResult:
            raise TypeError("enablement_result must be CpnEnablementResult")
        if type(self.selection_result) is not CpnSelectionResult:
            raise TypeError("selection_result must be CpnSelectionResult")
        if type(self.request) is not WorkflowFiringRequest:
            raise TypeError("request must be WorkflowFiringRequest")
        if type(self.result) is not WorkflowFiringSucceeded:
            raise TypeError("result must be WorkflowFiringSucceeded")
        if type(self.admitted_outputs) is not WorkflowPureAdmittedOutputs:
            raise TypeError(
                "admitted_outputs must be WorkflowPureAdmittedOutputs"
            )
        if type(self.cpn_firing_result) is not CpnFiringResult:
            raise TypeError("cpn_firing_result must be CpnFiringResult")
        if self.result.request_identity != self.request.identity:
            raise ValueError("owner result differs from the retained request")
        context: WorkflowOccurrenceContext = self.request.context
        if self.result.occurrence_identity != context.occurrence_identity:
            raise ValueError("owner result substituted the occurrence identity")
        if self.result.attempt_identity != context.attempt_identity:
            raise ValueError("owner result substituted the attempt identity")
        if self.result.firer_identity != self.request.firer_identity:
            raise ValueError("owner result substituted the firer identity")
        if len(self.admitted_outputs.payload_references) != len(
            self.result.outputs
        ):
            raise ValueError(
                "admitted references must correspond to owner outputs"
            )
        output: WorkflowInlinePayload
        payload_reference: WorkflowDomainPayloadReference
        for output, payload_reference in zip(
            self.result.outputs,
            self.admitted_outputs.payload_references,
            strict=True,
        ):
            if (
                payload_reference.schema_identity != output.schema_identity
                or payload_reference.media_type != output.media_type
                or payload_reference.sha256 != output.payload_sha256
                or payload_reference.byte_size != output.byte_length
            ):
                raise ValueError(
                    "admitted payload reference differs from owner output"
                )
        firing_input: CpnFiringInput = self.cpn_firing_result.firing_input
        if firing_input.predecessor_marking.identifier != (
            self.predecessor_marking_identifier
        ):
            raise ValueError(
                "CPN firing predecessor differs from the retained step"
            )
        if firing_input.enablement_result != self.enablement_result:
            raise ValueError(
                "CPN firing enablement differs from the retained step"
            )
        if firing_input.selection_result != self.selection_result:
            raise ValueError(
                "CPN firing selection differs from the retained step"
            )
        if firing_input.external_output_binding != (
            self.admitted_outputs.external_output_binding
        ):
            raise ValueError("CPN firing outputs differ from admitted outputs")
        if self.cpn_firing_result.outcome is not CpnFiringOutcomeKind.SUCCESS:
            raise ValueError(
                "retained Task step requires successful CPN firing"
            )
        if self.cpn_firing_result.successor_marking is None:
            raise ValueError(
                "successful CPN firing requires a successor marking"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureExecutionState:
    """Retain immutable semantic progress for one pure Workflow run."""

    marking: CpnMarking
    marking_revision: int
    task_steps: tuple[WorkflowPureTaskStep, ...]
    next_task_step_ordinal: int

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
        """
        if type(self.marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        if type(self.marking_revision) is not int or not (
            0 <= self.marking_revision <= MAX_TRANSITIONS
        ):
            raise ValueError(
                "marking_revision must be a bounded nonnegative integer"
            )
        if type(self.task_steps) is not tuple or any(
            type(item) is not WorkflowPureTaskStep for item in self.task_steps
        ):
            raise TypeError(
                "task_steps must be a tuple of WorkflowPureTaskStep"
            )
        if tuple(item.ordinal for item in self.task_steps) != tuple(
            range(len(self.task_steps))
        ):
            raise ValueError("Task step ordinals must be contiguous from zero")
        if type(self.next_task_step_ordinal) is not int or not (
            0 <= self.next_task_step_ordinal <= MAX_TRANSITIONS
        ):
            raise ValueError(
                "next_task_step_ordinal must be a bounded nonnegative integer"
            )
        if self.next_task_step_ordinal != len(self.task_steps):
            raise ValueError(
                "next Task step ordinal must equal retained step count"
            )
        if self.marking_revision < self.next_task_step_ordinal:
            raise ValueError(
                "marking revision must cover every retained Task step"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureSettledDecision:
    """Report that the current marking has no enabled binding."""

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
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
class WorkflowPureRoutingDecision:
    """Select one pure routing transition without owner invocation."""

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    selected_binding: CpnBinding

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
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
class WorkflowPureTaskDecision:
    """Select one compiler-bound pure Task implementation."""

    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult
    selected_binding: CpnBinding
    implementation_binding: WorkflowTaskImplementationBinding

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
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
            WorkflowTaskImplementationBinding
        ):
            raise TypeError(
                "implementation_binding must be "
                "WorkflowTaskImplementationBinding"
            )
        if (
            self.implementation_binding.transition_name
            != self.selected_binding.transition_name
        ):
            raise ValueError(
                "implementation binding differs from selected transition"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureSchedulingFailed:
    """Fail one scheduling observation without mutating the marking."""

    code: str
    enablement_result: CpnEnablementResult
    selection_result: CpnSelectionResult | None = None

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
        """
        if type(self.code) is not str or not self.code:
            raise ValueError(
                "scheduling failure code must be a nonempty string"
            )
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


type WorkflowPureSchedulingDecision = (
    WorkflowPureSettledDecision
    | WorkflowPureRoutingDecision
    | WorkflowPureTaskDecision
    | WorkflowPureSchedulingFailed
)


class WorkflowPureResultKind(StrEnum):
    """Closed terminal classifications for a pure Workflow run."""

    COMPLETED = "completed"
    QUIESCENT = "quiescent"
    DEADLOCKED = "deadlocked"
    FAILED = "failed"
    STEP_LIMIT_REACHED = "step_limit_reached"


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureExecutionResult:
    """Return one closed run result and its exact final immutable state."""

    run_identity: WorkflowRunIdentity
    kind: WorkflowPureResultKind
    final_state: WorkflowPureExecutionState
    failure_code: str | None = None

    def __post_init__(self) -> None:
        """Validate exact nominal fields and closed record invariants.

        Raises
        ------
        TypeError
            A field does not use its exact owner-local nominal type.
        ValueError
            Correlated fields, bounds, or closed variants are inconsistent.
        """
        if type(self.run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        if type(self.kind) is not WorkflowPureResultKind:
            raise TypeError("kind must be WorkflowPureResultKind")
        if type(self.final_state) is not WorkflowPureExecutionState:
            raise TypeError("final_state must be WorkflowPureExecutionState")
        failed: bool = self.kind in {
            WorkflowPureResultKind.FAILED,
            WorkflowPureResultKind.STEP_LIMIT_REACHED,
        }
        if failed:
            if type(self.failure_code) is not str or not self.failure_code:
                raise ValueError("failed result requires a failure code")
        elif self.failure_code is not None:
            raise ValueError("non-failed result prohibits a failure code")


__all__: tuple[str, ...] = ()
