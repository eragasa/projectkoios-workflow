"""Plan-bound effectful Task method intent and outcome coordination."""

from __future__ import annotations

from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
    effectful_task_method_success_payload,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    construct_effectful_task_method_intent as construct_sdk_intent,
)
from projectkoios.workflow.sdk.lifecycle.effectful import (
    validate_effectful_task_method_outcome as validate_sdk_outcome,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload


def construct_effectful_task_method_intent(
    *,
    binding: WorkflowEffectfulTaskMethodImplementationBinding,
    occurrence_identifier: str,
    attempt_identifier: str,
    attempt_ordinal: int,
    inputs: tuple[WorkflowInlinePayload, ...],
) -> EffectfulTaskMethodIntent:
    """Construct one immutable intent from an exact semantic plan binding."""
    if type(binding) is not WorkflowEffectfulTaskMethodImplementationBinding:
        raise TypeError(
            "binding must be WorkflowEffectfulTaskMethodImplementationBinding"
        )
    return construct_sdk_intent(
        descriptor=binding.descriptor,
        binding_content_identity=binding.content_identity,
        occurrence_identifier=occurrence_identifier,
        attempt_identifier=attempt_identifier,
        attempt_ordinal=attempt_ordinal,
        inputs=inputs,
    )


def validate_effectful_task_method_outcome(
    *,
    binding: WorkflowEffectfulTaskMethodImplementationBinding,
    intent: EffectfulTaskMethodIntent,
    outcome: EffectfulTaskMethodOutcome,
) -> None:
    """Validate one retained outcome against its plan binding and intent."""
    if type(binding) is not WorkflowEffectfulTaskMethodImplementationBinding:
        raise TypeError(
            "binding must be WorkflowEffectfulTaskMethodImplementationBinding"
        )
    if intent.binding_content_identity != binding.content_identity:
        raise ValueError("intent binding correlation differs from plan binding")
    validate_sdk_outcome(
        descriptor=binding.descriptor,
        intent=intent,
        outcome=outcome,
    )


def admit_effectful_task_method_success(
    *,
    binding: WorkflowEffectfulTaskMethodImplementationBinding,
    intent: EffectfulTaskMethodIntent,
    outcome: EffectfulTaskMethodOutcome,
) -> WorkflowInlinePayload | None:
    """Return one validated payload or unit success for CPN result admission."""
    validate_effectful_task_method_outcome(
        binding=binding,
        intent=intent,
        outcome=outcome,
    )
    return effectful_task_method_success_payload(
        descriptor=binding.descriptor,
        intent=intent,
        outcome=outcome,
    )


__all__: tuple[str, ...] = ()
