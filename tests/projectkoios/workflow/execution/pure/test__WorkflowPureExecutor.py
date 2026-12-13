"""Software verification owned by `WorkflowPureExecutor`.

The tests exercise explicit in-memory routing, compiler-bound pure owner
invocation, immutable Task-step retention, closed owner non-success outcomes,
settled-state classification, and bounded repetition. They do not establish
external-owner adoption, durable recovery, effects, child runs, production
readiness, release, or deployment acceptance.
"""

import pytest
from _support import (  # type: ignore[import-not-found]
    PureExecutionFixture,
    PureExecutionFixtureRuntime,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution.pure import (
    WorkflowPureExecutionResult,
    WorkflowPureExecutor,
    WorkflowPureResultKind,
    WorkflowPureTaskStep,
)
from projectkoios.workflow.sdk.firing import WorkflowFiringRequest
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
)
from projectkoios.workflow.sdk.task.source import Workflow
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity


class TestWorkflowPureExecutor:
    """Own visible live pure Workflow execution behavior.

    Supported usage supplies one admitted compiler plan, exact binding adapters,
    a run identity, and an initial marking. The executor advances one transition
    per loop iteration and retains only successful Task steps.
    """

    def test__constructor__rejects_a_boolean_transition_limit(self) -> None:
        """Reject the Boolean-versus-integer transition-bound lookalike.

        Notes
        -----
        Python Boolean values are integer subclasses, but the public bound
        requires an exact built-in integer. Acceptance is the exact fail-closed
        `ValueError`; no runtime or owner boundary is constructed.
        """
        with pytest.raises(ValueError, match="must be in 1..100000"):
            WorkflowPureExecutor(
                task_runtimes=(),
                maximum_transition_count=True,
            )

    def test__execute__invokes_one_compiler_bound_task_and_retains_the_step(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Retain exact correlated evidence for one successful pure Task.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The real compiler, SDK `Firer` template, scheduler, and CPN firer are
        exercised. The independent acceptance oracle requires one marking
        revision, one Task step, exact request/result correlations, one
        admission, and one owner invocation. Empty payload contracts do not
        prove nonempty
        payload materialization or durable owner storage.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        adapters: tuple[PureExecutionFixtureRuntime, ...] = (
            pure_execution_fixture.runtimes(plan=plan)
        )

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=adapters
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="pure-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.COMPLETED
        assert result.final_state.marking_revision == 1
        assert result.final_state.next_task_step_ordinal == 1
        assert len(result.final_state.task_steps) == 1
        selected_runtime: PureExecutionFixtureRuntime = next(
            item for item in adapters if item.observed_requests
        )
        assert selected_runtime.admission_count == 1
        request: WorkflowFiringRequest = selected_runtime.observed_requests[0]
        step: WorkflowPureTaskStep = result.final_state.task_steps[0]
        assert step.request is request
        assert step.result.request_identity == request.identity
        assert (
            step.result.occurrence_identity
            == request.context.occurrence_identity
        )
        assert step.result.attempt_identity == request.context.attempt_identity
        assert step.result.firer_identity == request.firer_identity
        assert request.context.predecessor_revision == 0
        assert request.context.attempt_ordinal == 0
        assert len(request.context.selected_binding_sha256) == 64
        assert step.admitted_outputs.payload_references == ()
        assert sum(len(item.observed_requests) for item in adapters) == 1

    def test__execute__retains_an_exact_nonempty_output_reference(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Retain exact reference correlation for one nonempty owner output.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The compiler descriptor admits the authored JSON output contract, the
        real SDK `Firer` validates the result, and output admission retains one
        independently constructed reference. Acceptance requires exact schema,
        media type, digest, and byte-size equality.
        """
        output: WorkflowInlinePayload = pure_execution_fixture.output_payload()
        reference: WorkflowDomainPayloadReference = (
            pure_execution_fixture.output_reference(output=output)
        )
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(
                workflow=pure_execution_fixture.payload_output_workflow(
                    output=output
                ),
                output_contract=pure_execution_fixture.output_contract(
                    output=output
                ),
            )
        )
        plan: WorkflowExecutionPlan = compiled[1]

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(
                plan=plan,
                outputs=(output,),
                payload_references=(reference,),
            )
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="nonempty-output-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )
        step: WorkflowPureTaskStep = result.final_state.task_steps[0]

        assert result.kind is WorkflowPureResultKind.COMPLETED
        assert step.result.outputs == (output,)
        assert step.admitted_outputs.payload_references == (reference,)
        assert reference.schema_identity == output.schema_identity
        assert reference.media_type == output.media_type
        assert reference.sha256 == output.payload_sha256
        assert reference.byte_size == output.byte_length

    def test__execute__rejects_runtime_binding_substitution(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject runtime coverage containing a binding from another plan.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The substituted adapter serves an exact compiler binding, but that
        binding comes from a different compiler plan. Acceptance requires a
        fail-closed coverage `ValueError` before scheduling or owner invocation.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        other_source: Workflow = pure_execution_fixture.routing_workflow()
        other_compiled: tuple[
            WorkflowExecutionPlanClosure, WorkflowExecutionPlan
        ] = pure_execution_fixture.compile(workflow=other_source)
        other_plan: WorkflowExecutionPlan = other_compiled[1]
        expected_adapters: tuple[PureExecutionFixtureRuntime, ...] = (
            pure_execution_fixture.runtimes(plan=plan)
        )
        foreign_adapter: PureExecutionFixtureRuntime = (
            pure_execution_fixture.runtimes(plan=other_plan)[0]
        )
        substituted: tuple[PureExecutionFixtureRuntime, ...] = (
            foreign_adapter,
            expected_adapters[1],
        )

        with pytest.raises(ValueError, match="exactly cover"):
            WorkflowPureExecutor(task_runtimes=substituted).execute(
                plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
                run_identity=WorkflowRunIdentity(
                    value="binding-substitution-run"
                ),
                initial_marking=pure_execution_fixture.marking(
                    plan=plan,
                    token_place_suffix="/request",
                ),
            )

        assert all(not item.observed_requests for item in substituted)

    def test__execute__advances_routing_then_invokes_the_task(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Advance one internal route before one compiler-bound Task.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The authored route and method form an independent two-transition oracle.
        Acceptance requires two marking revisions, one retained Task step, and
        an owner request correlated to predecessor revision one. No separate
        fired
        set or queue is observable or asserted.
        """
        source: Workflow = pure_execution_fixture.routing_workflow()
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(workflow=source)
        )
        plan: WorkflowExecutionPlan = compiled[1]
        adapters: tuple[PureExecutionFixtureRuntime, ...] = (
            pure_execution_fixture.runtimes(plan=plan)
        )

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=adapters
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="routing-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.COMPLETED
        assert result.final_state.marking_revision == 2
        assert len(result.final_state.task_steps) == 1
        adapter: PureExecutionFixtureRuntime = next(
            item for item in adapters if item.observed_requests
        )
        assert adapter.observed_requests[0].context.predecessor_revision == 1

    @pytest.mark.parametrize(
        argnames=("outcome", "failure_code"),
        argvalues=(
            pytest.param("rejected", "owner_rejected", id="owner-rejected"),
            pytest.param("failed", "owner_failed", id="owner-failed"),
        ),
    )
    def test__execute__owner_non_success_does_not_advance_the_marking(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
        outcome: str,
        failure_code: str,
    ) -> None:
        """Preserve the predecessor marking for closed owner non-success.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.
        outcome
            Semantic owner partition: rejected before output or known failed.
        failure_code
            Exact executor failure classification expected for that partition.

        Notes
        -----
        Both cases share the same request method, zero-advance oracle, and
        failure interpretation. Passing does not establish retry or redispatch
        policy.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(allow_reason_codes=True)
        )
        plan: WorkflowExecutionPlan = compiled[1]

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(
                plan=plan,
                outcome=outcome,
            )
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value=f"{outcome}-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.FAILED
        assert result.failure_code == failure_code
        assert result.final_state.marking_revision == 0
        assert result.final_state.task_steps == ()

    def test__execute__input_materialization_failure_does_not_invoke_owner(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Fail before owner invocation when input materialization fails.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The fixture raises only at the explicit input-authority boundary. Exact
        acceptance requires the input failure classification, zero marking
        revisions, zero retained Task steps, and zero observed owner requests.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        adapters: tuple[PureExecutionFixtureRuntime, ...] = (
            pure_execution_fixture.runtimes(plan=plan, fail_input=True)
        )

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=adapters
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="input-failure-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.FAILED
        assert result.failure_code == "input_materialization_error"
        assert result.final_state.marking_revision == 0
        assert result.final_state.task_steps == ()
        assert all(not item.observed_requests for item in adapters)

    def test__execute__output_admission_failure_does_not_fire_the_cpn(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Fail after owner success but before CPN firing on admission failure.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The owner result remains successful, but the explicit output authority
        raises. Acceptance requires one owner request, the admission failure
        classification, zero marking revisions, and no retained Task step.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        adapters: tuple[PureExecutionFixtureRuntime, ...] = (
            pure_execution_fixture.runtimes(plan=plan, fail_admission=True)
        )

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=adapters
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="admission-failure-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.FAILED
        assert result.failure_code == "output_admission_error"
        assert result.final_state.marking_revision == 0
        assert result.final_state.task_steps == ()
        assert sum(len(item.observed_requests) for item in adapters) == 1

    @pytest.mark.parametrize(
        argnames=("token_place_suffix", "expected_kind"),
        argvalues=(
            pytest.param(
                None,
                WorkflowPureResultKind.QUIESCENT,
                id="empty-marking-is-quiescent",
            ),
            pytest.param(
                "/ready",
                WorkflowPureResultKind.DEADLOCKED,
                id="stranded-token-is-deadlocked",
            ),
        ),
    )
    def test__execute__classifies_a_settled_marking(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
        token_place_suffix: str | None,
        expected_kind: WorkflowPureResultKind,
    ) -> None:
        """Classify one settled marking from its exact token partition.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.
        token_place_suffix
            Empty marking or one token in the unconnected ready place.
        expected_kind
            Exact closed terminal classification for the partition.

        Notes
        -----
        An empty complete marking is the quiescent oracle. One token in an
        unconnected ready place is the deadlocked oracle. Both share the same
        scheduler method, zero-step acceptance, and operational limitation.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(
                value=f"settled-{expected_kind.value}-run"
            ),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix=token_place_suffix,
            ),
        )

        assert result.kind is expected_kind
        assert result.final_state.task_steps == ()

    def test__execute__completes_exactly_at_the_transition_limit(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Classify a terminal successor before enforcing the firing limit.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The authored Workflow has one enabled Task transition from request to
        result. With a limit of one, execution must observe the successor as
        settled and return `COMPLETED`, not `STEP_LIMIT_REACHED`.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan),
            maximum_transition_count=1,
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="exact-limit-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.COMPLETED
        assert result.final_state.marking_revision == 1
        assert len(result.final_state.task_steps) == 1

    def test__execute__keeps_repetition_explicit_with_a_transition_limit(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Stop after one exact transition when the configured bound is one.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The two-transition authored source provides the independent oracle. The
        first routing transition advances revision one; the Task remains
        uninvoked and unretained when the bound is reached.
        """
        source: Workflow = pure_execution_fixture.routing_workflow()
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile(workflow=source)
        )
        plan: WorkflowExecutionPlan = compiled[1]

        result: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan),
            maximum_transition_count=1,
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=WorkflowRunIdentity(value="bounded-run"),
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )

        assert result.kind is WorkflowPureResultKind.STEP_LIMIT_REACHED
        assert result.final_state.marking_revision == 1
        assert result.final_state.task_steps == ()
