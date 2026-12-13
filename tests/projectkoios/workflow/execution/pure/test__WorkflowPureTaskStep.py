"""Software verification owned by `WorkflowPureTaskStep`.

The tests exercise intrinsic request/result/marking/firing correlation and the
exact relationship between successful owner outputs and retained domain payload
references. They do not establish owner storage durability, external-owner
adoption, replay recovery, release, or deployment acceptance.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from _support import PureExecutionFixture  # type: ignore[import-not-found]
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnBindingVariable
from projectkoios.petrinet.cpn.values import CpnValue, CpnValueKind
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution.pure import (
    WorkflowPureExecutionResult,
    WorkflowPureExecutor,
    WorkflowPureTaskStep,
)
from projectkoios.workflow.sdk.firing import WorkflowFiringSucceeded
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowFirerIdentity,
    WorkflowFiringRequestIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadSchemaIdentity,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
)
from projectkoios.workflow.sdk.workflow.identities import WorkflowRunIdentity


class TestWorkflowPureTaskStep:
    """Own immutable successful pure Task-step correlation behavior.

    The tests start from one real compiler/executor step and apply isolated
    record substitutions. This owner verifies the record boundary directly;
    replay behavior remains in `TestWorkflowPureReplay`.
    """

    def test__construction__rejects_correlation_identity_substitution(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject substituted identities across retained correlation fields.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        Each replacement substitutes one independently meaningful correlation
        coordinate while retaining the remaining valid evidence. Construction
        must reject every partition before replay or persistence.
        """
        step: WorkflowPureTaskStep = self._live_step(
            pure_execution_fixture=pure_execution_fixture,
            run_identity=WorkflowRunIdentity(value="correlation-run"),
        )
        result: WorkflowFiringSucceeded = step.result

        with pytest.raises(ValueError, match="predecessor differs"):
            replace(
                step,
                predecessor_marking_identifier=CpnMarkingIdentifier(
                    value="substituted-marking"
                ),
            )
        with pytest.raises(ValueError, match="retained request"):
            replace(
                step,
                result=replace(
                    result,
                    request_identity=WorkflowFiringRequestIdentity(
                        value="0" * 64
                    ),
                ),
            )
        with pytest.raises(ValueError, match="occurrence identity"):
            replace(
                step,
                result=replace(
                    result,
                    occurrence_identity=WorkflowOccurrenceIdentity(
                        value="substituted-occurrence"
                    ),
                ),
            )
        with pytest.raises(ValueError, match="attempt identity"):
            replace(
                step,
                result=replace(
                    result,
                    attempt_identity=WorkflowAttemptIdentity(
                        value="substituted-attempt"
                    ),
                ),
            )
        with pytest.raises(ValueError, match="firer identity"):
            replace(
                step,
                result=replace(
                    result,
                    firer_identity=WorkflowFirerIdentity(value="1" * 64),
                ),
            )

    def test__construction__rejects_output_binding_substitution(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Reject admitted outputs that differ from retained CPN firing input.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The substituted binding preserves the selected transition but adds one
        unadmitted output variable. Construction must reject it; this test does
        not independently validate owner storage.
        """
        step: WorkflowPureTaskStep = self._live_step(
            pure_execution_fixture=pure_execution_fixture,
            run_identity=WorkflowRunIdentity(value="output-binding-run"),
        )
        substituted_binding: CpnBinding = self._external_output_binding(
            step=step
        )

        with pytest.raises(ValueError, match="CPN firing outputs differ"):
            replace(
                step,
                admitted_outputs=replace(
                    step.admitted_outputs,
                    external_output_binding=substituted_binding,
                ),
            )

    def test__construction__accepts_exact_nonempty_output_reference(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> None:
        """Accept an exact retained reference for one nonempty owner output.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Notes
        -----
        The inline output and reference are independently authored with equal
        schema, media type, SHA-256, and byte size. Acceptance proves the record
        correlation boundary only, not durable payload availability.
        """
        step: WorkflowPureTaskStep = self._step_with_output(
            pure_execution_fixture=pure_execution_fixture
        )
        output: WorkflowInlinePayload = step.result.outputs[0]
        reference: WorkflowDomainPayloadReference = (
            step.admitted_outputs.payload_references[0]
        )

        assert reference.schema_identity == output.schema_identity
        assert reference.media_type == output.media_type
        assert reference.sha256 == output.payload_sha256
        assert reference.byte_size == output.byte_length

    @pytest.mark.parametrize(
        argnames="partition",
        argvalues=(
            pytest.param("digest", id="substituted-digest"),
            pytest.param("size", id="substituted-size"),
            pytest.param("schema", id="substituted-schema"),
            pytest.param("media_type", id="substituted-media-type"),
        ),
    )
    def test__construction__rejects_same_count_unrelated_reference(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
        partition: str,
    ) -> None:
        """Reject a same-count reference differing from the owner output.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.
        partition
            Exact digest, size, schema, or media-type substitution partition.

        Notes
        -----
        Every case preserves a valid reference record and the one-to-one tuple
        count. The independent oracle requires exact equality to the inline
        output on all four fields defined by the payload-reference contract.
        """
        step: WorkflowPureTaskStep = self._step_with_output(
            pure_execution_fixture=pure_execution_fixture
        )
        reference: WorkflowDomainPayloadReference = (
            step.admitted_outputs.payload_references[0]
        )
        substituted: WorkflowDomainPayloadReference = (
            self._substituted_reference(
                reference=reference,
                partition=partition,
            )
        )

        with pytest.raises(ValueError, match="differs from owner output"):
            replace(
                step,
                admitted_outputs=replace(
                    step.admitted_outputs,
                    payload_references=(substituted,),
                ),
            )

    def _live_step(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
        run_identity: WorkflowRunIdentity,
    ) -> WorkflowPureTaskStep:
        """Return one successful empty-output step from public live execution.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.
        run_identity
            Exact isolated run identity for the fixture execution.

        Returns
        -------
        WorkflowPureTaskStep
            Sole successful Task step retained by the authored one-step plan.
        """
        compiled: tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan] = (
            pure_execution_fixture.compile()
        )
        plan: WorkflowExecutionPlan = compiled[1]
        live: WorkflowPureExecutionResult = WorkflowPureExecutor(
            task_runtimes=pure_execution_fixture.runtimes(plan=plan)
        ).execute(
            plan=pure_execution_fixture.admitted_plan(closure=compiled[0]),
            run_identity=run_identity,
            initial_marking=pure_execution_fixture.marking(
                plan=plan,
                token_place_suffix="/request",
            ),
        )
        return live.final_state.task_steps[0]

    def _step_with_output(
        self,
        *,
        pure_execution_fixture: PureExecutionFixture,
    ) -> WorkflowPureTaskStep:
        """Return one intrinsically correlated step with a nonempty output.

        Parameters
        ----------
        pure_execution_fixture
            Shared compiler-backed synthetic construction support.

        Returns
        -------
        WorkflowPureTaskStep
            Step whose result, retained reference, and CPN firing input share
            one exact nonempty output contract.

        Notes
        -----
        The canonical CPN engine is not refired with this synthetic variable;
        this helper isolates `WorkflowPureTaskStep` record validation.
        """
        step: WorkflowPureTaskStep = self._live_step(
            pure_execution_fixture=pure_execution_fixture,
            run_identity=WorkflowRunIdentity(value="nonempty-output-run"),
        )
        output: WorkflowInlinePayload = pure_execution_fixture.output_payload()
        reference: WorkflowDomainPayloadReference = (
            pure_execution_fixture.output_reference(output=output)
        )
        output_binding: CpnBinding = self._external_output_binding(step=step)
        return replace(
            step,
            result=replace(step.result, outputs=(output,)),
            admitted_outputs=replace(
                step.admitted_outputs,
                payload_references=(reference,),
                external_output_binding=output_binding,
            ),
            cpn_firing_result=replace(
                step.cpn_firing_result,
                firing_input=replace(
                    step.cpn_firing_result.firing_input,
                    external_output_binding=output_binding,
                ),
            ),
        )

    def _external_output_binding(
        self,
        *,
        step: WorkflowPureTaskStep,
    ) -> CpnBinding:
        """Return one synthetic external CPN output binding for the step.

        Parameters
        ----------
        step
            Exact Task step supplying the selected transition name.

        Returns
        -------
        CpnBinding
            One string-valued output variable for record-correlation tests.
        """
        del self
        return CpnBinding(
            transition_name=(
                step.admitted_outputs.external_output_binding.transition_name
            ),
            variables=(
                CpnBindingVariable(
                    name=CpnBindingVariableName(value="admitted-output"),
                    value=CpnValue(
                        kind=CpnValueKind.STRING,
                        value="fixture-output-payload",
                    ),
                ),
            ),
        )

    def _substituted_reference(
        self,
        *,
        reference: WorkflowDomainPayloadReference,
        partition: str,
    ) -> WorkflowDomainPayloadReference:
        """Return one valid reference with exactly one substituted field.

        Parameters
        ----------
        reference
            Exact reference corresponding to the owner output.
        partition
            Digest, size, schema, or media-type substitution partition.

        Returns
        -------
        WorkflowDomainPayloadReference
            Valid same-count reference that must fail Task-step correlation.

        Raises
        ------
        ValueError
            `partition` is outside the test's closed parameter inventory.
        """
        del self
        if partition == "digest":
            return replace(reference, sha256="0" * 64)
        if partition == "size":
            return replace(reference, byte_size=reference.byte_size + 1)
        if partition == "schema":
            return replace(
                reference,
                schema_identity=WorkflowPayloadSchemaIdentity(
                    value="substituted-schema"
                ),
            )
        if partition == "media_type":
            return replace(reference, media_type="application/problem+json")
        raise ValueError("partition must name one reference substitution")
