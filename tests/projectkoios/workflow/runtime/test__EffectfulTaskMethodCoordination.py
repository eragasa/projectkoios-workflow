"""Software verification for plan-bound effectful method coordination."""

import pytest
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.runtime.effectful_task_methods import (
    admit_effectful_task_method_success,
    construct_effectful_task_method_intent,
    validate_effectful_task_method_outcome,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodOutcome,
    EffectfulTaskMethodOutcomeKind,
)
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity

pytestmark = pytest.mark.software_verification


def _binding() -> WorkflowEffectfulTaskMethodImplementationBinding:
    descriptor = EffectfulTaskMethodImplementationDescriptor(
        operation_name="references.refresh-index",
        implementation_revision="references.refresh-index.v1",
        input_contracts=(),
        output_contracts=(),
        error_contracts=(),
        evidence_contracts=(),
        bounds=EffectfulTaskMethodImplementationBounds(
            maximum_input_count=0,
            maximum_output_count=0,
            maximum_error_count=0,
            maximum_evidence_count=0,
            maximum_input_bytes=0,
            maximum_output_bytes=0,
            maximum_error_bytes=0,
            maximum_evidence_bytes=0,
            maximum_total_bytes=0,
            maximum_reason_count=1,
        ),
    )
    manifest = EffectfulTaskMethodImplementationManifest(
        package_name="projectkoios-references",
        package_version="1.0.0",
        distribution_sha256="c" * 64,
        descriptors=(descriptor,),
    )
    return WorkflowEffectfulTaskMethodImplementationBinding(
        task_identity=TaskContentIdentity(
            "projectkoios.workflow.task:1:" + "a" * 64
        ),
        method_boundary_identity=TaskMethodBoundaryIdentity(
            "projectkoios.workflow.task-method-boundary:1:" + "b" * 64
        ),
        task_path=("root-workflow", "refresh-index"),
        transition_name=CpnTransitionName("root-workflow/refresh-index/run"),
        descriptor=descriptor,
        manifest=manifest,
        contract_version="0.2.0a1",
    )


class TestEffectfulTaskMethodCoordination:
    """Own exact binding correlation and deterministic success admission."""

    def test__success__replays_without_host_reinvocation(self) -> None:
        binding = _binding()
        intent = construct_effectful_task_method_intent(
            binding=binding,
            occurrence_identifier="run-1:occurrence-1",
            attempt_identifier="run-1:attempt-1",
            attempt_ordinal=0,
            inputs=(),
        )
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=(),
            evidence=(),
        )

        first = admit_effectful_task_method_success(
            binding=binding,
            intent=intent,
            outcome=outcome,
        )
        replayed = admit_effectful_task_method_success(
            binding=binding,
            intent=intent,
            outcome=outcome,
        )

        assert first is None
        assert replayed is None

    def test__outcome__rejects_substituted_plan_binding(self) -> None:
        binding = _binding()
        intent = construct_effectful_task_method_intent(
            binding=binding,
            occurrence_identifier="run-1:occurrence-1",
            attempt_identifier="run-1:attempt-1",
            attempt_ordinal=0,
            inputs=(),
        )
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("provider-state-unknown",),
            evidence=(),
        )
        changed = WorkflowEffectfulTaskMethodImplementationBinding(
            task_identity=binding.task_identity,
            method_boundary_identity=binding.method_boundary_identity,
            task_path=("different-root", "refresh-index"),
            transition_name=binding.transition_name,
            descriptor=binding.descriptor,
            manifest=binding.manifest,
            contract_version=binding.contract_version,
        )

        with pytest.raises(ValueError, match="binding correlation"):
            validate_effectful_task_method_outcome(
                binding=changed,
                intent=intent,
                outcome=outcome,
            )

    def test__ambiguous__cannot_supply_a_cpn_success(self) -> None:
        binding = _binding()
        intent = construct_effectful_task_method_intent(
            binding=binding,
            occurrence_identifier="run-1:occurrence-1",
            attempt_identifier="run-1:attempt-1",
            attempt_ordinal=0,
            inputs=(),
        )
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("provider-state-unknown",),
            evidence=(),
        )

        with pytest.raises(ValueError, match="only SUCCEEDED"):
            admit_effectful_task_method_success(
                binding=binding,
                intent=intent,
                outcome=outcome,
            )
