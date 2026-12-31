"""Explicit sequential start and recovery for durable pure Workflow runs.

One active caller per run is a precondition, not a lease. A fresh request
receipt permits one immediate invocation. Only a later explicit resume can
recover a pending request, after verifying the entire observed history.
"""

from __future__ import annotations

import annotationlib
import inspect
import types
from collections.abc import Callable
from typing import final

from projectkoios.petrinet.cpn import markings
from projectkoios.petrinet.cpn.binding import state as bindings
from projectkoios.petrinet.cpn.firing.result import record
from projectkoios.workflow.compilation import (
    execution_plan_bindings as compiler,
)
from projectkoios.workflow.execution.pure import correlation, records, scheduler
from projectkoios.workflow.execution.pure import firing as transitions
from projectkoios.workflow.execution.pure.durable import (
    _journal,
    _task,
    descriptor,
    errors,
    events,
    failures,
    firing,
    header,
    observations,
    replay,
    runtime,
    state,
)
from projectkoios.workflow.execution.pure.durable import repository as storage
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.workflow import identities

__all__ = ("RunExecutor",)

type _Deployments = dict[
    identities.WorkflowTaskImplementationBindingIdentity, _task.TaskDeployment
]


@final
class RunExecutor:
    """Coordinate durable pure work against one nominal repository.

    Parameters
    ----------
    repository
        Source of checked complete loads and exact append receipts.
    task_runtimes
        Nominal adapters. Deployment is consulted only for new or continuing
        execution, never to observe existing progress or a settlement.
    """

    __slots__ = ("_repository", "_runtimes")

    def __init__(
        self,
        *,
        repository: storage.RunRepository,
        task_runtimes: tuple[runtime.DurableTaskRuntime, ...] = (),
    ) -> None:
        """Check nominal boundaries without touching deployment properties.

        Parameters
        ----------
        repository, task_runtimes
            Checked repository and immutable deployment inventory.

        Raises
        ------
        TypeError
            The repository or any adapter lacks its nominal contract.
        """
        if storage.RunRepository not in type(repository).__mro__:
            raise TypeError("expected a RunRepository")
        if type(task_runtimes) is not tuple or any(
            runtime.DurableTaskRuntime not in type(adapter).__mro__
            for adapter in task_runtimes
        ):
            raise TypeError("expected a tuple of DurableTaskRuntime adapters")
        self._repository: storage.RunRepository = repository
        self._runtimes: tuple[runtime.DurableTaskRuntime, ...] = task_runtimes

    def start(
        self,
        *,
        plan: records.WorkflowPurePlan,
        run_id: identities.WorkflowRunIdentity,
        initial_marking: markings.CpnMarking,
        maximum_transition_count: int,
    ) -> observations.RunObservation:
        """Create only an absent run; an identical start never resumes.

        Parameters
        ----------
        plan, run_id
            Compiler admission and caller-issued run key.
        initial_marking, maximum_transition_count
            Exact starting tokens and run-specific firing budget.

        Returns
        -------
        RunObservation
            Verified progress, settlement, or a nonsettling action outcome.

        Raises
        ------
        TypeError
            The plan, run identifier, initial marking or transition limit has
            the wrong nominal type.
        """
        if (
            type(initial_marking) is not markings.CpnMarking
            or type(maximum_transition_count) is not int
        ):
            raise TypeError(
                "expected a CPN marking and integer transition limit"
            )
        read: replay.RunSnapshot | observations.WorkflowDurablePureError = (
            self._read(plan=plan, run_id=run_id)
        )
        if isinstance(read, observations.WorkflowDurablePureError):
            return read
        if read.result.outcome is not storage.LoadOutcome.ABSENT:
            if read.result.outcome is storage.LoadOutcome.LOADED:
                retained: events.EventPayload = read.result.events[0].payload
                assert type(retained) is header.RunHeader
                if (
                    initial_marking != retained.initial_marking
                    or maximum_transition_count
                    != retained.maximum_transition_count
                ):
                    return observations.WorkflowDurablePureConflict(
                        run_id=run_id
                    )
            return replay.RunReplay(repository=self._repository).replay(
                plan=plan, run_id=run_id, snapshot=read
            )
        try:
            admission: header.RunHeader = header.RunHeader.from_plan(
                plan=plan,
                run_id=run_id,
                initial_marking=initial_marking,
                maximum_transition_count=maximum_transition_count,
            )
        except errors.IncompatibleProfile:
            return observations.WorkflowDurablePureError(
                run_id=run_id, reason=observations.RunErrorReason.INCOMPATIBLE
            )
        except TypeError, ValueError:
            return observations.WorkflowDurablePureError(
                run_id=run_id, reason=observations.RunErrorReason.ADMISSION
            )
        deployments: _Deployments | None = self._deployments(plan=plan)
        if deployments is None:
            return observations.WorkflowDurablePureError(
                run_id=run_id, reason=observations.RunErrorReason.DEPLOYMENT
            )
        journal: _journal.RunJournal = _journal.RunJournal(
            snapshot=read, plan=plan
        )
        stop: observations.RunObservation | None = journal.propose(
            payload=admission
        )
        if stop is not None:
            return stop
        view: state.RunState = state.RunState(
            run_id=run_id,
            marking=initial_marking,
            marking_revision=0,
            task_steps=(),
        )
        while True:
            step: state.RunState | observations.RunObservation = (
                self._advance_one(
                    plan=plan,
                    admission=admission,
                    journal=journal,
                    view=view,
                    deployments=deployments,
                )
            )
            if not isinstance(step, state.RunState):
                return step
            view = step

    def resume(
        self,
        *,
        plan: records.WorkflowPurePlan,
        run_id: identities.WorkflowRunIdentity,
    ) -> observations.RunObservation:
        """Verify the entire stream, then continue only its confirmed head.

        Parameters
        ----------
        plan, run_id
            Original compiler admission and run key. Initial tokens and the
            limit come from the retained start, never current defaults.

        Returns
        -------
        RunObservation
            Already settled or newly confirmed observation, or a stop result.
            Uncertain admission never authorizes another invocation.

        Raises
        ------
        TypeError
            The plan or run identifier has the wrong nominal type.
        """
        read: replay.RunSnapshot | observations.WorkflowDurablePureError = (
            self._read(plan=plan, run_id=run_id)
        )
        if isinstance(read, observations.WorkflowDurablePureError):
            return read
        observed: observations.RunObservation = replay.RunReplay(
            repository=self._repository
        ).replay(plan=plan, run_id=run_id, snapshot=read)
        if not isinstance(observed, observations.WorkflowDurablePureInProgress):
            return observed
        deployments: _Deployments | None = self._deployments(plan=plan)
        if deployments is None:
            return observations.WorkflowDurablePureError(
                run_id=run_id, reason=observations.RunErrorReason.DEPLOYMENT
            )
        journal: _journal.RunJournal = _journal.RunJournal(
            snapshot=read, plan=plan
        )
        admission: events.EventPayload = observed.start.payload
        assert type(admission) is header.RunHeader
        view: state.RunState = observed.state
        if observed.pending_request is not None:
            decision: records.WorkflowPureSchedulingDecision = (
                scheduler.SequentialCpnScheduler().decide_for_marking(
                    plan=plan, marking=view.marking
                )
            )
            if type(decision) is not records.WorkflowPureTaskDecision:
                return observations.WorkflowDurablePureError(
                    run_id=run_id, reason=observations.RunErrorReason.CORRUPT
                )
            prepared: _task.PreparedTask | observations.RunObservation = (
                self._prepare_task(
                    plan=plan,
                    decision=decision,
                    deployment=deployments[
                        decision.implementation_binding.identity
                    ],
                    view=view,
                    journal=journal,
                )
            )
            if not isinstance(prepared, _task.PreparedTask):
                return prepared
            if prepared.compact != observed.pending_request.payload:
                return observations.WorkflowDurablePureError(
                    run_id=run_id, reason=observations.RunErrorReason.RECOVERY
                )
            try:
                lookup: runtime.AdmissionLookup = (
                    prepared.deployment.lookup_admission(
                        run_id=run_id, pending_request=prepared.compact
                    )
                )
            except Exception:
                # No response cannot establish that an earlier write is absent.
                return observations.WorkflowDurablePureIndeterminate(
                    run_id=run_id
                )
            try:
                checked: runtime.AdmissionLookup = (
                    runtime.AdmissionLookup.checked_copy(self=lookup)
                )
            except Exception:
                # A malformed response is not an uncertain transport outcome.
                return observations.WorkflowDurablePureError(
                    run_id=run_id, reason=observations.RunErrorReason.RECOVERY
                )
            if checked.outcome is runtime.AdmissionOutcome.INDETERMINATE:
                return observations.WorkflowDurablePureIndeterminate(
                    run_id=run_id
                )
            if (
                checked.outcome is not runtime.AdmissionOutcome.ABSENT
                and checked.outcome is not runtime.AdmissionOutcome.FOUND
            ):
                return observations.WorkflowDurablePureError(
                    run_id=run_id, reason=observations.RunErrorReason.RECOVERY
                )
            recovered: state.RunState | observations.RunObservation = (
                prepared.invoke(
                    plan=plan, journal=journal, previous=checked.receipt
                )
            )
            if not isinstance(recovered, state.RunState):
                return recovered
            view = recovered
        while True:
            step: state.RunState | observations.RunObservation = (
                self._advance_one(
                    plan=plan,
                    admission=admission,
                    journal=journal,
                    view=view,
                    deployments=deployments,
                )
            )
            if not isinstance(step, state.RunState):
                return step
            view = step

    def _read(
        self,
        *,
        plan: records.WorkflowPurePlan,
        run_id: identities.WorkflowRunIdentity,
    ) -> replay.RunSnapshot | observations.WorkflowDurablePureError:
        """Check caller types before the first repository operation.

        Parameters
        ----------
        plan, run_id
            Exact pure plan and stream key.

        Returns
        -------
        RunSnapshot or WorkflowDurablePureError
            Single checked read or a rejected adapter response.
        """
        if (
            type(plan) is not records.WorkflowPurePlan
            or type(run_id) is not identities.WorkflowRunIdentity
        ):
            raise TypeError("expected an exact pure plan and run identifier")
        try:
            return replay.RunSnapshot(
                repository=self._repository, run_id=run_id
            )
        except TypeError, ValueError:
            return observations.WorkflowDurablePureError(
                run_id=run_id, reason=observations.RunErrorReason.CORRUPT
            )

    def _deployments(
        self, *, plan: records.WorkflowPurePlan
    ) -> _Deployments | None:
        """Capture the exact firers once and check complete binding coverage.

        Parameters
        ----------
        plan
            Sole source of permitted implementations and descriptors.

        Returns
        -------
        dict or None
            Per-call deployment or no usable configuration. Adapter properties
            may fail; no such failure is a workflow outcome.
        """
        selected: _Deployments = {}
        expected: dict[
            identities.WorkflowTaskImplementationBindingIdentity,
            compiler.WorkflowTaskImplementationBinding,
        ] = {
            item.identity: item
            for item in plan.execution_plan.task_implementation_bindings
        }
        if len(self._runtimes) != len(expected):
            return None
        try:
            # Older installations have the same wire version. Verify the
            # SDK surface here, never at import time or by a trial call.
            if not self._supports_bound_firing():
                return None
            for adapter in self._runtimes:
                binding: compiler.WorkflowTaskImplementationBinding = (
                    adapter.implementation_binding
                )
                if (
                    type(binding)
                    is not compiler.WorkflowTaskImplementationBinding
                    or binding.identity in selected
                    or expected.get(binding.identity) != binding
                ):
                    return None
                owner: sdk.Firer = adapter.firer
                if (
                    sdk.Firer not in type(owner).__mro__
                    or type(owner).fire is not sdk.Firer.fire
                ):
                    return None
                declared: sdk.WorkflowFirerDescriptor = owner.descriptor
                if (
                    type(declared) is not sdk.WorkflowFirerDescriptor
                    or declared != binding.firer_descriptor
                ):
                    return None
                selected[binding.identity] = _task.TaskDeployment(
                    adapter=adapter,
                    firer=owner,
                    materialize_inputs_replay_safely=adapter.materialize_inputs_replay_safely,
                    lookup_admission=adapter.lookup_admission,
                    admit_success_idempotently=adapter.admit_success_idempotently,
                )
        except Exception:
            return None
        return selected

    def _supports_bound_firing(self) -> bool:
        """Check the installed SDK template and three distinct failure stages.

        Returns
        -------
        bool
            Whether the base template explicitly declares bound dispatch.

        Raises
        ------
        AttributeError, TypeError, ValueError, KeyError
            An incomplete or uninspectable SDK fails deployment preflight.
        """
        template: Callable[..., sdk.WorkflowFiringResult] = sdk.Firer.fire
        if (
            type(template) is not types.FunctionType
            or hasattr(template, "__signature__")
            or hasattr(template, "__text_signature__")
            or inspect.iscoroutinefunction(obj=template)
            or inspect.isgeneratorfunction(obj=template)
            or inspect.isasyncgenfunction(obj=template)
        ):
            return False
        signature: inspect.Signature = inspect.signature(
            obj=template,
            follow_wrapped=False,
            annotation_format=annotationlib.Format.STRING,
        )
        expected: inspect.Parameter = signature.parameters[
            "expected_descriptor"
        ]
        if (
            expected.kind is not inspect.Parameter.KEYWORD_ONLY
            or expected.default is not inspect.Parameter.empty
            or signature.parameters["request"].kind
            is not inspect.Parameter.KEYWORD_ONLY
        ):
            return False
        signature.bind(self=None, request=None, expected_descriptor=None)
        signals: tuple[type[Exception], ...] = (
            sdk.Firer.DeploymentError,
            sdk.Firer.InvocationError,
            sdk.Firer.InvalidResultError,
        )
        return (
            all(
                type(signal) is type and signal.__bases__ == (Exception,)
                for signal in signals
            )
            and len(set(signals)) == 3
        )

    def _advance_one(
        self,
        *,
        plan: records.WorkflowPurePlan,
        admission: header.RunHeader,
        journal: _journal.RunJournal,
        view: state.RunState,
        deployments: _Deployments,
    ) -> state.RunState | observations.RunObservation:
        """Classify or commit one decision with no pending request.

        Parameters
        ----------
        plan, admission, journal, view, deployments
            Compiler policy, retained budget, confirmed prefix, committed state
            and checked runtime coverage for this action.

        Returns
        -------
        RunState or RunObservation
            Only an exact fresh commit yields a state for the next iteration.
        """
        decision: records.WorkflowPureSchedulingDecision = (
            scheduler.SequentialCpnScheduler().decide_for_marking(
                plan=plan, marking=view.marking
            )
        )
        if type(decision) is records.WorkflowPureSchedulingFailed:
            details: failures.ExecutionFailureDetails
            if decision.selection_result is None:
                details = failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.ENABLEMENT,
                    code=decision.code,
                    enablement_digest=decision.enablement_result.identity,
                )
            else:
                details = failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.SELECTION,
                    code=decision.code,
                    selection_digest=decision.selection_result.identity,
                )
            return journal.settle(
                view=view,
                kind=records.WorkflowPureResultKind.FAILED,
                details=details,
            )
        if type(decision) is records.WorkflowPureSettledDecision:
            return journal.settle(
                view=view,
                kind=plan.classify_settled_marking(marking=view.marking),
            )
        if view.marking_revision >= admission.maximum_transition_count:
            return journal.settle(
                view=view,
                kind=records.WorkflowPureResultKind.STEP_LIMIT_REACHED,
                details=failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.LIMIT,
                    code="transition_limit_reached",
                ),
            )
        if type(decision) is records.WorkflowPureRoutingDecision:
            return self._route(
                plan=plan, journal=journal, view=view, decision=decision
            )
        if type(decision) is not records.WorkflowPureTaskDecision:
            raise RuntimeError("unsupported pure decision")
        prepared: _task.PreparedTask | observations.RunObservation = (
            self._prepare_task(
                plan=plan,
                decision=decision,
                deployment=deployments[
                    decision.implementation_binding.identity
                ],
                view=view,
                journal=journal,
            )
        )
        if not isinstance(prepared, _task.PreparedTask):
            return prepared
        stop: observations.RunObservation | None = journal.propose(
            payload=prepared.compact
        )
        if stop is not None:
            return stop
        return prepared.invoke(plan=plan, journal=journal, previous=None)

    def _route(
        self,
        *,
        plan: records.WorkflowPurePlan,
        journal: _journal.RunJournal,
        view: state.RunState,
        decision: records.WorkflowPureRoutingDecision,
    ) -> state.RunState | observations.RunObservation:
        """Keep a routing successor speculative until its exact commit.

        Parameters
        ----------
        plan, journal, view, decision
            Compiler policy, prefix, predecessor and selected routing binding.

        Returns
        -------
        RunState or RunObservation
            Confirmed route or final action result, with no new Task step.
        """
        fired: record.CpnFiringResult = (
            transitions.PureTransitionFirer().fire_selected(
                plan=plan, marking=view.marking, decision=decision
            )
        )
        if fired.failure is not None:
            return journal.settle(
                view=view,
                kind=records.WorkflowPureResultKind.FAILED,
                details=failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.ROUTING,
                    code=f"routing_firing:{fired.failure.code.value}",
                    firing_digest=fired.identity,
                ),
            )
        assert fired.successor_marking is not None
        stop: observations.RunObservation | None = journal.propose(
            payload=events.RoutingCommitted(
                selected_binding=bindings.BindingState.from_binding(
                    binding=decision.selected_binding
                ),
                selection_digest=decision.selection_result.identity,
                firing_digest=fired.identity,
                successor_marking_identifier=fired.successor_marking.identifier,
            )
        )
        if stop is not None:
            return stop
        return state.RunState(
            run_id=view.run_id,
            marking=fired.successor_marking,
            marking_revision=journal.head.marking_revision,
            task_steps=view.task_steps,
        )

    def _prepare_task(
        self,
        *,
        plan: records.WorkflowPurePlan,
        decision: records.WorkflowPureTaskDecision,
        deployment: _task.TaskDeployment,
        view: state.RunState,
        journal: _journal.RunJournal,
    ) -> _task.PreparedTask | observations.RunObservation:
        """Materialize against the committed predecessor, never a request step.

        Parameters
        ----------
        plan, decision, deployment, view, journal
            Compiler selection, checked runtime and the exact current prefix.

        Returns
        -------
        PreparedTask or RunObservation
            Verified SDK request and compact projection, or a stop result.
            Only a failure before the first request can settle as INPUT.
        """
        correlator: correlation.TaskInvocationCorrelator = (
            correlation.TaskInvocationCorrelator()
        )
        context: sdk.WorkflowOccurrenceContext = correlator.occurrence_context(
            plan=plan,
            run_id=view.run_id,
            marking=view.marking,
            marking_revision=view.marking_revision,
            next_task_step_ordinal=view.next_task_step_ordinal,
            decision=decision,
        )
        binding: sdk.WorkflowTransitionFirerBinding = (
            correlator.transition_binding(plan=plan, decision=decision)
        )
        try:
            inputs: tuple[payloads.WorkflowInlinePayload, ...] = (
                deployment.materialize_inputs_replay_safely(
                    state=view, decision=decision
                )
            )
            request: sdk.WorkflowFiringRequest = sdk.WorkflowFiringRequest(
                context=context,
                binding_identity=binding.identity,
                firer_identity=binding.firer_identity,
                inputs=inputs,
            )
            compact: firing.TaskRequested = firing.TaskRequested.from_request(
                task_step_ordinal=view.next_task_step_ordinal,
                implementation_binding_id=decision.implementation_binding.identity,
                request=request,
            )
            descriptor.FiringDescriptorValidator(
                descriptor=decision.implementation_binding.firer_descriptor
            ).validate_request(request=compact)
        except Exception:
            if journal.head.kind is events.EventKind.TASK_REQUESTED:
                return observations.WorkflowDurablePureError(
                    run_id=view.run_id,
                    reason=observations.RunErrorReason.RECOVERY,
                )
            return journal.settle(
                view=view,
                kind=records.WorkflowPureResultKind.FAILED,
                details=failures.ExecutionFailureDetails(
                    phase=failures.FailurePhase.INPUT,
                    code="input_materialization_error",
                    implementation_binding_id=decision.implementation_binding.identity,
                    occurrence_id=context.occurrence_identity,
                    attempt_id=context.attempt_identity,
                ),
            )
        return _task.PreparedTask(
            view=view,
            decision=decision,
            deployment=deployment,
            request=request,
            compact=compact,
        )
