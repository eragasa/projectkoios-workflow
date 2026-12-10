"""Software verification for effectful Task method lifecycle records."""

import hashlib

import pytest

from projectkoios.workflow.sdk.identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
    EffectfulTaskMethodOutcomeKind,
    construct_effectful_task_method_intent,
    effectful_task_method_outcome_blocks_automatic_redispatch,
    effectful_task_method_success_payload,
    validate_effectful_task_method_outcome,
)
from projectkoios.workflow.sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodErrorContract,
    EffectfulTaskMethodImplementationBounds,
    EffectfulTaskMethodImplementationDescriptor,
)

pytestmark = pytest.mark.software_verification


def _contract(role: str) -> WorkflowPayloadContract:
    return WorkflowPayloadContract(
        role=role,
        owner_identity=WorkflowPayloadOwnerIdentity("owner:test"),
        payload_type_identity=WorkflowPayloadTypeIdentity(f"payload:{role}"),
        schema_identity=WorkflowPayloadSchemaIdentity(f"schema:{role}:1"),
        codec_identity=WorkflowPayloadCodecIdentity(f"codec:{role}:1"),
        representation_identity=WorkflowPayloadRepresentationIdentity(
            f"representation:{role}:1"
        ),
        media_type="application/json",
        maximum_byte_length=128,
    )


def _payload(contract: WorkflowPayloadContract, value: bytes) -> WorkflowInlinePayload:
    return WorkflowInlinePayload(
        role=contract.role,
        owner_identity=contract.owner_identity,
        payload_type_identity=contract.payload_type_identity,
        schema_identity=contract.schema_identity,
        codec_identity=contract.codec_identity,
        representation_identity=contract.representation_identity,
        media_type=contract.media_type,
        payload=value,
        byte_length=len(value),
        payload_sha256=hashlib.sha256(value).hexdigest(),
    )


def _descriptor() -> EffectfulTaskMethodImplementationDescriptor:
    input_contract = _contract("request")
    output_contract = _contract("result")
    error_contract = _contract("provider-error")
    evidence_contract = _contract("receipt")
    return EffectfulTaskMethodImplementationDescriptor(
        operation_name="references.fetch-source",
        implementation_revision="references.fetch-source.v1",
        input_contracts=(input_contract,),
        output_contracts=(output_contract,),
        error_contracts=(
            EffectfulTaskMethodErrorContract(
                error_code="provider-failed",
                payload_contract=error_contract,
            ),
        ),
        evidence_contracts=(evidence_contract,),
        bounds=EffectfulTaskMethodImplementationBounds(
            maximum_input_count=1,
            maximum_output_count=1,
            maximum_error_count=1,
            maximum_evidence_count=1,
            maximum_input_bytes=128,
            maximum_output_bytes=128,
            maximum_error_bytes=128,
            maximum_evidence_bytes=128,
            maximum_total_bytes=256,
            maximum_reason_count=4,
        ),
    )


def _intent() -> tuple[
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodIntent,
]:
    descriptor = _descriptor()
    intent = construct_effectful_task_method_intent(
        descriptor=descriptor,
        binding_content_identity=(
            "projectkoios.workflow."
            "effectful-task-method-implementation-binding:1:" + "a" * 64
        ),
        occurrence_identifier="run-1:occurrence-1",
        attempt_identifier="run-1:attempt-1",
        attempt_ordinal=0,
        inputs=(_payload(descriptor.input_contracts[0], b'{"id":1}'),),
    )
    return descriptor, intent


class TestEffectfulTaskMethodLifecycle:
    """Own deterministic intent, outcome, admission, and replay behavior."""

    def test__intent__round_trips_with_derived_content_identity(self) -> None:
        _, intent = _intent()

        assert type(intent).from_json(intent.to_json()) == intent
        assert intent.content_identity.startswith(
            "projectkoios.workflow.effectful-task-method-intent:1:"
        )

    def test__outcome__succeeded_supplies_only_declared_result(self) -> None:
        descriptor, intent = _intent()
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
            outputs=(_payload(descriptor.output_contracts[0], b'{"ok":true}'),),
            error_code=None,
            error_payload=None,
            reason_codes=(),
            evidence=(_payload(descriptor.evidence_contracts[0], b'{"receipt":1}'),),
        )

        assert type(outcome).from_json(outcome.to_json()) == outcome
        assert (
            effectful_task_method_success_payload(
                descriptor=descriptor,
                intent=intent,
                outcome=outcome,
            )
            == outcome.outputs[0]
        )
        assert effectful_task_method_outcome_blocks_automatic_redispatch(outcome)

    def test__outcome__failed_after_apply_retains_declared_error(self) -> None:
        descriptor, intent = _intent()
        error = descriptor.error_contracts[0]
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY,
            outputs=(),
            error_code=error.error_code,
            error_payload=_payload(error.payload_contract, b'{"failed":true}'),
            reason_codes=(),
            evidence=(_payload(descriptor.evidence_contracts[0], b'{"receipt":1}'),),
        )

        validate_effectful_task_method_outcome(
            descriptor=descriptor,
            intent=intent,
            outcome=outcome,
        )
        with pytest.raises(ValueError, match="only SUCCEEDED"):
            effectful_task_method_success_payload(
                descriptor=descriptor,
                intent=intent,
                outcome=outcome,
            )
        assert effectful_task_method_outcome_blocks_automatic_redispatch(outcome)

    def test__outcome__known_not_applied_does_not_block_authorized_attempt(
        self,
    ) -> None:
        descriptor, intent = _intent()
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("provider-confirmed-not-applied",),
            evidence=(_payload(descriptor.evidence_contracts[0], b'{"receipt":1}'),),
        )

        validate_effectful_task_method_outcome(
            descriptor=descriptor,
            intent=intent,
            outcome=outcome,
        )
        assert not effectful_task_method_outcome_blocks_automatic_redispatch(outcome)

    def test__outcome__ambiguous_blocks_automatic_redispatch(self) -> None:
        descriptor, intent = _intent()
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("provider-state-unknown",),
            evidence=(_payload(descriptor.evidence_contracts[0], b'{"receipt":1}'),),
        )

        validate_effectful_task_method_outcome(
            descriptor=descriptor,
            intent=intent,
            outcome=outcome,
        )
        assert effectful_task_method_outcome_blocks_automatic_redispatch(outcome)

    def test__outcome__rejects_mismatched_intent_correlation(self) -> None:
        descriptor, intent = _intent()
        outcome = EffectfulTaskMethodOutcome(
            intent_content_identity=(
                "projectkoios.workflow.effectful-task-method-intent:1:" + "b" * 64
            ),
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
            outputs=(),
            error_code=None,
            error_payload=None,
            reason_codes=("provider-state-unknown",),
            evidence=(_payload(descriptor.evidence_contracts[0], b'{"receipt":1}'),),
        )

        with pytest.raises(ValueError, match="intent correlation"):
            validate_effectful_task_method_outcome(
                descriptor=descriptor,
                intent=intent,
                outcome=outcome,
            )

    def test__outcome__rejects_result_values_for_ambiguous_state(self) -> None:
        descriptor, intent = _intent()

        with pytest.raises(ValueError, match="must not contain result values"):
            EffectfulTaskMethodOutcome(
                intent_content_identity=intent.content_identity,
                occurrence_identifier=intent.occurrence_identifier,
                attempt_identifier=intent.attempt_identifier,
                kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
                outputs=(_payload(descriptor.output_contracts[0], b"{}"),),
                error_code=None,
                error_payload=None,
                reason_codes=("provider-state-unknown",),
                evidence=(),
            )
