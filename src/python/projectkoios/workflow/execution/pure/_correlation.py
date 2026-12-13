"""Deterministic request correlation for pure Workflow Task invocations."""

from __future__ import annotations

from projectkoios.petrinet.cpn.binding.state import binding_state
from projectkoios.petrinet.cpn.content.digest import content_digest
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.firing import (
    WorkflowFirerDescriptor,
    WorkflowOccurrenceContext,
    WorkflowTransitionFirerBinding,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowDefinitionIdentity,
    WorkflowMarkingIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowTransitionIdentity,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity

from .records import (
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureTaskDecision,
)


class WorkflowPureInvocationCorrelator:
    """Derive deterministic SDK binding and occurrence correlation records."""

    __slots__: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject alternate invocation-correlation semantics.

        Raises
        ------
        TypeError
            Always; correlation derivation is closed for this execution slice.
        """
        del kwargs
        raise TypeError("WorkflowPureInvocationCorrelator is not subclassable")

    def transition_binding(
        self,
        *,
        plan: WorkflowPurePlan,
        decision: WorkflowPureTaskDecision,
    ) -> WorkflowTransitionFirerBinding:
        """Derive the exact SDK transition binding for one Task decision.

        Parameters
        ----------
        plan
            Exact admitted compiler closure and root plan.
        decision
            Exact compiler-bound selected Task decision.

        Returns
        -------
        WorkflowTransitionFirerBinding
            Content-identified SDK binding used by the owner request.
        """
        descriptor: WorkflowFirerDescriptor = (
            decision.implementation_binding.firer_descriptor
        )
        return WorkflowTransitionFirerBinding(
            definition_identity=self._definition_identity(plan=plan),
            transition_identity=self._transition_identity(
                plan=plan,
                decision=decision,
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
        plan: WorkflowPurePlan,
        run_identity: WorkflowRunIdentity,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureTaskDecision,
    ) -> WorkflowOccurrenceContext:
        """Derive exact occurrence and attempt correlation for one Task call.

        Parameters
        ----------
        plan
            Exact admitted compiler closure and root plan.
        run_identity
            Exact Workflow run identity.
        state
            Immutable predecessor execution state.
        decision
            Exact selected Task decision.

        Returns
        -------
        WorkflowOccurrenceContext
            Deterministic context bound to run, marking, revision, transition,
            selected CPN binding, occurrence, and first attempt.
        """
        selected_digest: str = content_digest(
            state=binding_state(binding=decision.selected_binding)
        )
        common: dict[str, SerializableValue] = {
            "run": run_identity.value,
            "plan": plan.execution_plan.identity.value,
            "marking": state.marking.identifier.value,
            "revision": state.marking_revision,
            "transition": decision.selected_binding.transition_name.value,
            "binding": selected_digest,
            "task_step_ordinal": state.next_task_step_ordinal,
        }
        occurrence: WorkflowOccurrenceIdentity = WorkflowOccurrenceIdentity(
            value=(
                "projectkoios.workflow.pure-occurrence:1:"
                + content_digest(state={"domain": "occurrence", **common})
            )
        )
        return WorkflowOccurrenceContext(
            definition_identity=self._definition_identity(plan=plan),
            net_instance_identity=WorkflowNetInstanceIdentity(
                value=(
                    "projectkoios.workflow.pure-net:1:"
                    + content_digest(
                        state={
                            "run": run_identity.value,
                            "plan": plan.execution_plan.identity.value,
                        }
                    )
                )
            ),
            transition_identity=self._transition_identity(
                plan=plan,
                decision=decision,
            ),
            predecessor_marking_identity=WorkflowMarkingIdentity(
                value=(
                    "projectkoios.workflow.marking:1:"
                    + content_digest(
                        state={
                            "plan": plan.execution_plan.identity.value,
                            "marking": state.marking.identifier.value,
                            "revision": state.marking_revision,
                        }
                    )
                )
            ),
            predecessor_revision=state.marking_revision,
            selected_binding_sha256=selected_digest,
            occurrence_identity=occurrence,
            attempt_identity=WorkflowAttemptIdentity(
                value=(
                    "projectkoios.workflow.pure-attempt:1:"
                    + content_digest(
                        state={
                            "occurrence": occurrence.value,
                            "attempt_ordinal": 0,
                        }
                    )
                )
            ),
            attempt_ordinal=0,
        )

    def _definition_identity(
        self,
        *,
        plan: WorkflowPurePlan,
    ) -> WorkflowDefinitionIdentity:
        """Return the deterministic SDK definition identity for one plan.

        Parameters
        ----------
        plan
            Exact admitted compiler closure and root plan.

        Returns
        -------
        WorkflowDefinitionIdentity
            Identity correlated to Workflow and root-plan identities.
        """
        del self
        return WorkflowDefinitionIdentity(
            value=(
                "projectkoios.workflow.definition:1:"
                + content_digest(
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
        plan: WorkflowPurePlan,
        decision: WorkflowPureTaskDecision,
    ) -> WorkflowTransitionIdentity:
        """Return the deterministic SDK identity for one CPN transition.

        Parameters
        ----------
        plan
            Exact admitted compiler closure and root plan.
        decision
            Exact selected Task decision.

        Returns
        -------
        WorkflowTransitionIdentity
            Identity correlated to root plan and selected transition name.
        """
        del self
        return WorkflowTransitionIdentity(
            value=(
                "projectkoios.workflow.transition:1:"
                + content_digest(
                    state={
                        "plan": plan.execution_plan.identity.value,
                        "transition": (
                            decision.selected_binding.transition_name.value
                        ),
                    }
                )
            )
        )


__all__: tuple[str, ...] = ()
