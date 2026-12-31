"""Derive SDK correlations without retaining or materializing Task bodies.

Both execution paths use the original pure invocation digest domains. The
marking revision counts routing as well as Task firings; the ordinal does not.
"""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.binding import state as binding_state
from projectkoios.petrinet.cpn.content import digest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure import records, scheduler
from projectkoios.workflow.sdk import firing, identities
from projectkoios.workflow.sdk.workflow import identities as workflow_ids

__all__ = ("TaskInvocationCorrelator",)


@final
class TaskInvocationCorrelator:
    """Bind one selected Task to its compiler plan and run position."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternative derivations.

        Raises
        ------
        TypeError
            Always; correlation is a closed execution policy.
        """
        raise TypeError("TaskInvocationCorrelator is not subclassable")

    def transition_binding(
        self,
        *,
        plan: records.WorkflowPurePlan,
        decision: records.WorkflowPureTaskDecision,
    ) -> firing.WorkflowTransitionFirerBinding:
        """Derive the binding from the selected compiler descriptor.

        Parameters
        ----------
        plan, decision
            Admitted plan and its selected pure Task.

        Returns
        -------
        WorkflowTransitionFirerBinding
            SDK binding with the descriptor's original role order.

        Raises
        ------
        TypeError, ValueError
            The decision is not a Task belonging to this plan.
        """
        self._validate_selection(plan=plan, decision=decision)
        descriptor: firing.WorkflowFirerDescriptor = (
            decision.implementation_binding.firer_descriptor
        )
        return firing.WorkflowTransitionFirerBinding(
            definition_identity=self._definition_identity(plan=plan),
            transition_identity=self._transition_identity(
                plan=plan, decision=decision
            ),
            firer_identity=descriptor.identity,
            input_roles=tuple(item.role for item in descriptor.input_contracts),
            output_roles=tuple(
                item.role for item in descriptor.output_contracts
            ),
            binding_version=plan.execution_plan.contract_version,
        )

    def occurrence_context(
        self,
        *,
        plan: records.WorkflowPurePlan,
        run_id: workflow_ids.WorkflowRunIdentity,
        marking: markings.CpnMarking,
        marking_revision: int,
        next_task_step_ordinal: int,
        decision: records.WorkflowPureTaskDecision,
    ) -> firing.WorkflowOccurrenceContext:
        """Derive the same first attempt on reconstruction and live execution.

        Parameters
        ----------
        plan, run_id
            Exact compiler plan and caller-issued run identifier.
        marking, marking_revision
            Predecessor marking and total number of committed firings.
        next_task_step_ordinal
            Number of committed Tasks before this selection.
        decision
            Task selected from this marking. Recheck the full decision before
            deriving a context. Callers enforce the admitted run budget.

        Returns
        -------
        WorkflowOccurrenceContext
            SDK occurrence and attempt zero, with no owner input dependency.

        Raises
        ------
        TypeError, ValueError
            A nominal type, selection, marking or position is inconsistent.
        """
        self._validate_selection(plan=plan, decision=decision)
        if type(run_id) is not workflow_ids.WorkflowRunIdentity:
            raise TypeError("run_id must be WorkflowRunIdentity")
        if type(marking) is not markings.CpnMarking:
            raise TypeError("marking must be CpnMarking")
        if (
            type(marking_revision) is not int
            or type(next_task_step_ordinal) is not int
        ):
            raise TypeError("revision and Task ordinal must be integers")
        if (
            not 0
            <= next_task_step_ordinal
            <= marking_revision
            < records.MAX_TRANSITIONS
        ):
            raise ValueError("invalid Task invocation position")
        # A marking identifier can be reused even when token counts change.
        # Verify all selection evidence, not just the chosen binding. This
        # observes the predecessor without firing or advancing either counter.
        current: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=marking
            )
        )
        if current != decision:
            raise ValueError("Task selection belongs to another marking")
        selected_digest: str = digest.content_digest(
            state=binding_state.binding_state(binding=decision.selected_binding)
        )
        common: dict[str, typed_values.SerializableValue] = {
            "run": run_id.value,
            "plan": plan.execution_plan.identity.value,
            "marking": marking.identifier.value,
            "revision": marking_revision,
            "transition": decision.selected_binding.transition_name.value,
            "binding": selected_digest,
            "task_step_ordinal": next_task_step_ordinal,
        }
        occurrence: identities.WorkflowOccurrenceIdentity = (
            identities.WorkflowOccurrenceIdentity(
                value=(
                    "projectkoios.workflow.pure-occurrence:1:"
                    + digest.content_digest(
                        state={"domain": "occurrence", **common}
                    )
                )
            )
        )
        return firing.WorkflowOccurrenceContext(
            definition_identity=self._definition_identity(plan=plan),
            net_instance_identity=identities.WorkflowNetInstanceIdentity(
                value=(
                    "projectkoios.workflow.pure-net:1:"
                    + digest.content_digest(
                        state={
                            "run": run_id.value,
                            "plan": plan.execution_plan.identity.value,
                        }
                    )
                )
            ),
            transition_identity=self._transition_identity(
                plan=plan, decision=decision
            ),
            predecessor_marking_identity=identities.WorkflowMarkingIdentity(
                value=(
                    "projectkoios.workflow.marking:1:"
                    + digest.content_digest(
                        state={
                            "plan": plan.execution_plan.identity.value,
                            "marking": marking.identifier.value,
                            "revision": marking_revision,
                        }
                    )
                )
            ),
            predecessor_revision=marking_revision,
            selected_binding_sha256=selected_digest,
            occurrence_identity=occurrence,
            attempt_identity=identities.WorkflowAttemptIdentity(
                value=(
                    "projectkoios.workflow.pure-attempt:1:"
                    + digest.content_digest(
                        state={
                            "occurrence": occurrence.value,
                            "attempt_ordinal": 0,
                        }
                    )
                )
            ),
            attempt_ordinal=0,
        )

    def _validate_selection(
        self,
        *,
        plan: records.WorkflowPurePlan,
        decision: records.WorkflowPureTaskDecision,
    ) -> None:
        """Require the exact compiler binding, not just a transition name.

        Parameters
        ----------
        plan, decision
            Pure plan and selected Task supplied by either execution path.

        Raises
        ------
        TypeError, ValueError
            The selection is invalid or substituted.
        """
        if type(plan) is not records.WorkflowPurePlan:
            raise TypeError("expected a pure plan")
        if type(decision) is not records.WorkflowPureTaskDecision:
            raise TypeError("expected a Task decision")
        if (
            decision.enablement_result.definition_name != plan.definition.name
            or plan.task_binding(binding=decision.selected_binding)
            != decision.implementation_binding
        ):
            raise ValueError("Task selection differs from compiler plan")

    def _definition_identity(
        self, *, plan: records.WorkflowPurePlan
    ) -> identities.WorkflowDefinitionIdentity:
        """Correlate the SDK definition to the root plan.

        Parameters
        ----------
        plan
            Admitted compiler root.

        Returns
        -------
        WorkflowDefinitionIdentity
            Commitment to the Workflow and plan together.
        """
        return identities.WorkflowDefinitionIdentity(
            value=(
                "projectkoios.workflow.definition:1:"
                + digest.content_digest(
                    state={
                        "workflow": plan.execution_plan.workflow_identity.value,
                        "plan": plan.execution_plan.identity.value,
                    }
                )
            )
        )

    def _transition_identity(
        self,
        *,
        plan: records.WorkflowPurePlan,
        decision: records.WorkflowPureTaskDecision,
    ) -> identities.WorkflowTransitionIdentity:
        """Bind a selected transition name to its plan.

        Parameters
        ----------
        plan, decision
            Compiler root and its exact Task selection.

        Returns
        -------
        WorkflowTransitionIdentity
            SDK identifier shared by the occurrence and transition binding.
        """
        return identities.WorkflowTransitionIdentity(
            value=(
                "projectkoios.workflow.transition:1:"
                + digest.content_digest(
                    state={
                        "plan": plan.execution_plan.identity.value,
                        "transition": (
                            decision.selected_binding.transition_name.value
                        ),
                    }
                )
            )
        )
