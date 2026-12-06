"""Strict canonical serialization for child Workflow run creation evidence."""

from __future__ import annotations

from ._child_workflow_run_common import (
    canonical_bytes,
    decode_object,
    exact_keys,
    exact_type,
    optional_string_value,
    string_value,
)
from ._child_workflow_run_creation_records import (
    ExperimentalWorkflowChildRunCreationAttempt,
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationAttemptKind,
    ExperimentalWorkflowChildRunCreationObservation,
    ExperimentalWorkflowChildRunCreationObservationStatus,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunIdentity,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildRunCreationPermitIdentity,
    ExperimentalWorkflowChildRunIdempotencyIdentity,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskAttemptIdentity,
)

ATTEMPT_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-attempt:1"
)
OBSERVATION_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "creation-observation:1"
)


class ExperimentalWorkflowChildRunCreationAttemptJsonCodec:
    """Encode one child Workflow run creation attempt."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowChildRunCreationAttemptJsonCodec is not "
            "subclassable"
        )

    def encode(
        self, value: ExperimentalWorkflowChildRunCreationAttempt
    ) -> bytes:
        exact_type(value, ExperimentalWorkflowChildRunCreationAttempt, "value")
        return canonical_bytes(
            {
                "expected_child_execution_plan_identity": (
                    value.expected_child_execution_plan_identity.value
                ),
                "expected_child_run_identity": (
                    value.expected_child_run_identity.value
                ),
                "expected_child_workflow_definition_identity": (
                    value.expected_child_workflow_definition_identity.value
                ),
                "creation_request_identity": (
                    value.creation_request_identity.value
                ),
                "identity": value.identity.value,
                "intent_idempotency_identity": (
                    value.intent_idempotency_identity.value
                ),
                "intent_identity": value.intent_identity.value,
                "kind": value.kind.value,
                "operation_identity": value.operation_identity.value,
                "permit_identity": value.permit_identity.value,
                "schema": ATTEMPT_SCHEMA,
                "task_attempt_identity": value.task_attempt_identity.value,
            },
            overflow="encoded child Workflow run record exceeds its bound",
        )

    def decode(
        self, payload: bytes
    ) -> ExperimentalWorkflowChildRunCreationAttempt:
        item = decode_object(payload, "attempt")
        exact_keys(
            item,
            {
                "expected_child_execution_plan_identity",
                "expected_child_run_identity",
                "expected_child_workflow_definition_identity",
                "creation_request_identity",
                "identity",
                "intent_idempotency_identity",
                "intent_identity",
                "kind",
                "operation_identity",
                "permit_identity",
                "schema",
                "task_attempt_identity",
            },
            "attempt",
        )
        if string_value(item, "schema") != ATTEMPT_SCHEMA:
            raise ValueError(
                "unsupported child Workflow run creation attempt schema"
            )
        try:
            kind = ExperimentalWorkflowChildRunCreationAttemptKind(
                string_value(item, "kind")
            )
        except ValueError as error:
            raise ValueError(
                "unsupported child Workflow run creation attempt kind"
            ) from error
        attempt = ExperimentalWorkflowChildRunCreationAttempt(
            kind=kind,
            intent_identity=ExperimentalWorkflowChildRunIntentIdentity(
                string_value(item, "intent_identity")
            ),
            intent_idempotency_identity=(
                ExperimentalWorkflowChildRunIdempotencyIdentity(
                    string_value(item, "intent_idempotency_identity")
                )
            ),
            permit_identity=ExperimentalWorkflowChildRunCreationPermitIdentity(
                string_value(item, "permit_identity")
            ),
            task_attempt_identity=ExperimentalWorkflowTaskAttemptIdentity(
                string_value(item, "task_attempt_identity")
            ),
            expected_child_run_identity=ExperimentalWorkflowChildRunIdentity(
                string_value(item, "expected_child_run_identity")
            ),
            expected_child_workflow_definition_identity=(
                ExperimentalWorkflowChildDefinitionIdentity(
                    string_value(
                        item,
                        "expected_child_workflow_definition_identity",
                    )
                )
            ),
            expected_child_execution_plan_identity=(
                ExperimentalWorkflowExecutionPlanIdentity(
                    string_value(item, "expected_child_execution_plan_identity")
                )
            ),
        )
        if attempt.identity.value != string_value(item, "identity"):
            raise ValueError(
                "child Workflow run creation attempt identity is inconsistent"
            )
        if attempt.creation_request_identity.value != string_value(
            item, "creation_request_identity"
        ):
            raise ValueError(
                "child Workflow run creation request identity is inconsistent"
            )
        if attempt.operation_identity.value != string_value(
            item, "operation_identity"
        ):
            raise ValueError(
                "child Workflow run creation operation identity is inconsistent"
            )
        if self.encode(attempt) != payload:
            raise ValueError(
                "child Workflow run creation attempt payload is not canonical"
            )
        return attempt


class ExperimentalWorkflowChildRunCreationObservationJsonCodec:
    """Encode one child Workflow run creation observation."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowChildRunCreationObservationJsonCodec is not "
            "subclassable"
        )

    def encode(
        self, value: ExperimentalWorkflowChildRunCreationObservation
    ) -> bytes:
        exact_type(
            value, ExperimentalWorkflowChildRunCreationObservation, "value"
        )
        return canonical_bytes(
            {
                "attempt_identity": value.attempt_identity.value,
                "attempt_operation_identity": (
                    value.attempt_operation_identity.value
                ),
                "identity": value.identity.value,
                "observed_child_execution_plan_identity": (
                    None
                    if value.observed_child_execution_plan_identity is None
                    else value.observed_child_execution_plan_identity.value
                ),
                "observed_child_run_identity": (
                    None
                    if value.observed_child_run_identity is None
                    else value.observed_child_run_identity.value
                ),
                "observed_child_workflow_definition_identity": (
                    None
                    if value.observed_child_workflow_definition_identity is None
                    else value.observed_child_workflow_definition_identity.value
                ),
                "schema": OBSERVATION_SCHEMA,
                "status": value.status.value,
            },
            overflow="encoded child Workflow run record exceeds its bound",
        )

    def decode(
        self, payload: bytes
    ) -> ExperimentalWorkflowChildRunCreationObservation:
        item = decode_object(payload, "observation")
        exact_keys(
            item,
            {
                "attempt_identity",
                "attempt_operation_identity",
                "identity",
                "observed_child_execution_plan_identity",
                "observed_child_run_identity",
                "observed_child_workflow_definition_identity",
                "schema",
                "status",
            },
            "observation",
        )
        if string_value(item, "schema") != OBSERVATION_SCHEMA:
            raise ValueError(
                "unsupported child Workflow run creation observation schema"
            )
        try:
            status = ExperimentalWorkflowChildRunCreationObservationStatus(
                string_value(item, "status")
            )
        except ValueError as error:
            raise ValueError(
                "unsupported child Workflow run creation observation status"
            ) from error
        observation = ExperimentalWorkflowChildRunCreationObservation(
            attempt_identity=ExperimentalWorkflowChildRunCreationAttemptIdentity(
                string_value(item, "attempt_identity")
            ),
            attempt_operation_identity=(
                ExperimentalWorkflowChildRunCreationOperationIdentity(
                    string_value(item, "attempt_operation_identity")
                )
            ),
            status=status,
            observed_child_run_identity=_optional_run_identity(
                item,
                "observed_child_run_identity",
            ),
            observed_child_workflow_definition_identity=(
                _optional_definition_identity(
                    item,
                    "observed_child_workflow_definition_identity",
                )
            ),
            observed_child_execution_plan_identity=(
                _optional_execution_plan_identity(
                    item,
                    "observed_child_execution_plan_identity",
                )
            ),
        )
        if observation.identity.value != string_value(item, "identity"):
            raise ValueError(
                "child Workflow run creation observation identity is "
                "inconsistent"
            )
        if self.encode(observation) != payload:
            raise ValueError(
                "child Workflow run creation observation payload is not "
                "canonical"
            )
        return observation


def _optional_run_identity(
    item: dict[str, object], name: str
) -> ExperimentalWorkflowChildRunIdentity | None:
    value = optional_string_value(item, name)
    return (
        None if value is None else ExperimentalWorkflowChildRunIdentity(value)
    )


def _optional_definition_identity(
    item: dict[str, object], name: str
) -> ExperimentalWorkflowChildDefinitionIdentity | None:
    value = optional_string_value(item, name)
    return (
        None
        if value is None
        else ExperimentalWorkflowChildDefinitionIdentity(value)
    )


def _optional_execution_plan_identity(
    item: dict[str, object], name: str
) -> ExperimentalWorkflowExecutionPlanIdentity | None:
    value = optional_string_value(item, name)
    return (
        None
        if value is None
        else ExperimentalWorkflowExecutionPlanIdentity(value)
    )
