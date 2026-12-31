"""One verified pure request, its owner response and durable projection."""

from __future__ import annotations

import annotationlib
import dataclasses
import inspect
import types
from collections.abc import Callable
from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.execution.pure import firing as transitions
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import (
    _journal,
    descriptor,
    events,
    failures,
    firing,
    observations,
    references,
    runtime,
    state,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads

__all__ = ()


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ValidatedTaskDeployment:
    """Keep the checked adapter and the same captured SDK object for one call.

    Parameters
    ----------
    adapter, firer
        Nominal deployment and captured compiler-selected owner.
    materialize_inputs_replay_safely, lookup_admission
        Captured predecessor materializer and read-only authority lookup.
    admit_success_idempotently
        Bound success admission. Never resolved again after preflight.
    """

    adapter: dataclasses.InitVar[runtime.DurableTaskRuntime]
    firer: sdk.Firer
    materialize_inputs_replay_safely: Callable[
        ..., tuple[payloads.WorkflowInlinePayload, ...]
    ]
    lookup_admission: Callable[..., runtime.AdmissionLookup]
    admit_success_idempotently: Callable[..., references.AdmittedTaskOutputs]

    def __post_init__(self, adapter: runtime.DurableTaskRuntime) -> None:
        """Verify each complete keyword call without entering the adapter.

        Parameters
        ----------
        adapter
            Required receiver for every method in this deployment.

        Raises
        ------
        TypeError, ValueError
            A method is unverifiable or cannot accept the intended call.
        """
        operation: Callable[..., object]
        keywords: tuple[str, ...]
        for operation, keywords in (
            (self.materialize_inputs_replay_safely, ("state", "decision")),
            (self.lookup_admission, ("run_id", "pending_request")),
            (
                self.admit_success_idempotently,
                ("state", "decision", "request", "result"),
            ),
        ):
            if (
                type(operation) is not types.MethodType
                or operation.__self__ is not adapter
                or type(operation.__func__) is not types.FunctionType
                or hasattr(operation.__func__, "__signature__")
                or hasattr(operation.__func__, "__text_signature__")
                or inspect.iscoroutinefunction(obj=operation)
                or inspect.isgeneratorfunction(obj=operation)
                or inspect.isasyncgenfunction(obj=operation)
            ):
                raise TypeError("expected a synchronous bound runtime method")
            # Bind the receiver too: hiding the first parameter could miss a
            # collision between its name and a supplied keyword.
            inspect.signature(
                obj=operation.__func__,
                follow_wrapped=False,
                annotation_format=annotationlib.Format.STRING,
            ).bind(adapter, **dict.fromkeys(keywords))


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class PreparedTaskInvocation:
    """Hold inline inputs only for the current call, outside durable state.

    Parameters
    ----------
    view, decision
        Unchanged committed predecessor and fresh compiler selection.
    deployment
        Checked runtime and captured firer.
    request, compact
        Inline request and the projection to match before invoking.
    """

    view: state.RunState
    decision: records.WorkflowPureTaskDecision
    deployment: ValidatedTaskDeployment
    request: sdk.WorkflowFiringRequest
    compact: firing.TaskRequested

    def execute_and_commit(
        self,
        *,
        plan: records.WorkflowPurePlan,
        journal: _journal.RunJournal,
        previous: runtime.AdmissionReceipt | None,
    ) -> state.RunState | observations.RunObservation:
        """Invoke once after fresh confirmation or an explicit recovery lookup.

        Parameters
        ----------
        plan, journal
            Compiler root and action-local prefix ending at this request.
        previous
            Prior admission from FOUND. None only for a fresh request or a
            definitive ABSENT. A contradictory repeat cannot settle the run.

        Returns
        -------
        RunState or RunObservation
            A freshly committed successor or a decision ending this call.
        """
        if journal.head.payload != self.compact:
            return self._recovery_error()
        check: descriptor.FiringContractValidator = (
            descriptor.FiringContractValidator(
                descriptor=self.decision.implementation_binding.firer_descriptor
            )
        )
        if previous is not None:
            original: references.AdmittedTaskOutputs = previous.admitted_outputs
            if (
                previous.run_id != self.view.run_id
                or previous.request != self.compact
                or original.external_output_binding.transition_name
                != self.decision.selected_binding.transition_name
            ):
                return self._recovery_error()
            try:
                check.validate_result(
                    request=self.compact, result=previous.result
                )
            except TypeError, ValueError:
                return self._recovery_error()
        try:
            # Only the SDK can check the actual dispatch descriptor. Never
            # fall back to request-only firing, even on a signature error.
            result: sdk.WorkflowFiringResult = sdk.Firer.fire(
                self=self.deployment.firer,
                request=self.request,
                expected_descriptor=check.descriptor,
            )
        except sdk.Firer.DeploymentError:
            return observations.ErrorObservation(
                run_id=self.view.run_id,
                reason=observations.RunErrorReason.DEPLOYMENT,
            )
        except sdk.Firer.InvocationError:
            if previous is not None:
                return self._recovery_error()
            return self._settle_failure(
                journal=journal,
                phase=failures.FailurePhase.INVOCATION,
                code="owner_invocation_error",
            )
        except Exception:
            # InvalidResultError and unclassified errors are not evidence
            # of an owner exception. Leave the request unanswered.
            return self._recovery_error()
        if not isinstance(
            result,
            (
                sdk.WorkflowFiringSucceeded,
                sdk.WorkflowFiringRejected,
                sdk.WorkflowFiringFailed,
            ),
        ):
            return self._recovery_error()
        try:
            summary: firing.FiringResultSummary = (
                firing.FiringResultSummary.from_result(result=result)
            )
            check.validate_result(request=self.compact, result=summary)
        except Exception:
            # Even a correlated response may lack a field needed to compact
            # it. Projection faults are not evidence of an owner failure.
            return self._recovery_error()
        if previous is not None and summary != previous.result:
            return self._recovery_error()
        if type(result) is not sdk.WorkflowFiringSucceeded:
            return self._settle_failure(
                journal=journal,
                phase=failures.FailurePhase.OWNER,
                code=f"owner_{summary.outcome.value}",
                summary=summary,
            )
        try:
            admitted: references.AdmittedTaskOutputs = (
                self.deployment.admit_success_idempotently(
                    state=self.view,
                    decision=self.decision,
                    request=self.request,
                    result=result,
                )
            )
        except runtime.AdmissionRefused:
            if previous is not None:
                return self._recovery_error()
            return self._settle_failure(
                journal=journal,
                phase=failures.FailurePhase.OUTPUT,
                code="output_admission_error",
                summary=summary,
            )
        except runtime.AdmissionConflict:
            return self._recovery_error()
        except Exception:
            # Includes AdmissionUnconfirmed. An unclassified exception cannot
            # establish that the authority did not retain this success.
            return observations.IndeterminateObservation(
                run_id=self.view.run_id
            )
        if type(admitted) is not references.AdmittedTaskOutputs:
            return self._recovery_error()
        try:
            admitted = admitted.checked_copy()
            admitted.validate_payload_metadata(result=summary)
            if previous is not None and admitted != previous.admitted_outputs:
                return self._recovery_error()
            external: markings.CpnBinding = (
                admitted.external_output_binding.to_binding()
            )
        except TypeError, ValueError:
            # The write may have succeeded. A damaged response cannot prove
            # refusal or justify advancing or settling the pending request.
            return self._recovery_error()
        if (
            external.transition_name
            != self.decision.selected_binding.transition_name
        ):
            return self._settle_failure(
                journal=journal,
                phase=failures.FailurePhase.OUTPUT,
                code="output_binding_transition_mismatch",
                summary=summary,
            )
        return self._commit(
            plan=plan,
            journal=journal,
            summary=summary,
            admitted=admitted,
            external=external,
        )

    def _commit(
        self,
        *,
        plan: records.WorkflowPurePlan,
        journal: _journal.RunJournal,
        summary: firing.FiringResultSummary,
        admitted: references.AdmittedTaskOutputs,
        external: markings.CpnBinding,
    ) -> state.RunState | observations.RunObservation:
        """Refire with the exact accepted binding and publish only on APPENDED.

        Parameters
        ----------
        plan, journal
            Current compiler root and confirmed pending head.
        summary, admitted, external
            Checked success, complete receipt projection and decoded binding.

        Returns
        -------
        RunState or RunObservation
            New compact state only on a fresh commit, otherwise a stop result.
        """
        request: events.RunEvent = journal.head
        fired: record.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=plan,
                marking=self.view.marking,
                decision=self.decision,
                external_output_binding=external,
            )
        )
        if fired.failure is not None:
            return self._settle_failure(
                journal=journal,
                phase=failures.FailurePhase.TASK_FIRING,
                code=f"task_firing:{fired.failure.code.value}",
                summary=summary,
                admitted=admitted,
                failed_firing=fired,
            )
        assert fired.successor_marking is not None
        stop: observations.RunObservation | None = journal.propose(
            payload=events.TaskCommitted(
                request_event_digest=request.digest,
                firing_result=summary,
                admitted_outputs=admitted,
                firing_digest=fired.identity,
                successor_marking_identifier=fired.successor_marking.identifier,
            )
        )
        if stop is not None:
            return stop
        step: state.CommittedTaskStep = state.CommittedTaskStep(
            request_event=request, commit_event=journal.head
        )
        return state.RunState(
            run_id=self.view.run_id,
            marking=fired.successor_marking,
            marking_revision=journal.head.marking_revision,
            task_steps=(*self.view.task_steps, step),
        )

    def _settle_failure(
        self,
        *,
        journal: _journal.RunJournal,
        phase: failures.FailurePhase,
        code: str,
        summary: firing.FiringResultSummary | None = None,
        admitted: references.AdmittedTaskOutputs | None = None,
        failed_firing: record.CpnFiringResult | None = None,
    ) -> observations.RunObservation:
        """Link a definite post-request failure without advancing the marking.

        Parameters
        ----------
        journal, phase, code
            Confirmed pending request and exact public classification.
        summary, admitted, failed_firing
            Only nominal responses retain a summary. Only a failed CPN firing
            retains the admission and digest required for owner-free refiring.

        Returns
        -------
        RunObservation
            The settlement or a non-continuing append/readback observation.
        """
        return journal.settle(
            view=self.view,
            kind=records.WorkflowPureResultKind.FAILED,
            details=failures.ExecutionFailureDetails(
                phase=phase,
                code=code,
                request_event_digest=journal.head.digest,
                implementation_binding_id=self.compact.implementation_binding_id,
                occurrence_id=self.compact.context.occurrence_identity,
                attempt_id=self.compact.context.attempt_identity,
                firing_result=summary,
                admitted_outputs=admitted,
                firing_digest=None
                if failed_firing is None
                else failed_firing.identity,
            ),
        )

    def _recovery_error(self) -> observations.ErrorObservation:
        """Leave the original request pending without new workflow evidence."""
        return observations.ErrorObservation(
            run_id=self.view.run_id, reason=observations.RunErrorReason.RECOVERY
        )
