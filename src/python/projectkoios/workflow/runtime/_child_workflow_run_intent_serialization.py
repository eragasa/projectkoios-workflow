"""Serialize workflow-backed Task child Workflow run intent."""

from __future__ import annotations

from projectkoios.workflow.core.identities import (
    WorkflowDefinitionIdentity,
    WorkflowExternalReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowStateIdentity,
    WorkflowSubjectIdentity,
)

from ._child_workflow_run_common import (
    canonical_bytes,
    decode_object,
    exact_keys,
    exact_type,
    integer_value,
    object_value,
    string_list_value,
    string_value,
)
from ._child_workflow_run_intent_records import (
    MAX_EXPORTS,
    MAX_OWNER_CORRELATIONS,
    ExperimentalWorkflowBackedTaskBinding,
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildExportDeclaration,
    ExperimentalWorkflowChildExportKind,
    ExperimentalWorkflowChildRunIntent,
    ExperimentalWorkflowExecutionPlanIdentity,
    ExperimentalWorkflowTaskDefinitionIdentity,
    ExperimentalWorkflowTaskInstanceIdentity,
    ExperimentalWorkflowTaskInvocationIdentity,
    ExperimentalWorkflowTaskOccurrenceIdentity,
)

SCHEMA = "projectkoios.workflow.experimental-child-workflow-run-intent:1"


class ExperimentalWorkflowChildRunIntentJsonCodec:
    """Encode one bounded child Workflow run intent."""

    __slots__ = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowChildRunIntentJsonCodec is not subclassable"
        )

    def encode(self, value: ExperimentalWorkflowChildRunIntent) -> bytes:
        """Encode one exact intent to canonical UTF-8 JSON bytes."""
        exact_type(value, ExperimentalWorkflowChildRunIntent, "value")
        return canonical_bytes(
            _intent_state(value),
            overflow="encoded child intent exceeds its bound",
        )

    def decode(self, payload: bytes) -> ExperimentalWorkflowChildRunIntent:
        """Decode only the exact child Workflow run intent schema."""
        item = decode_object(payload, "intent")
        exact_keys(
            item,
            {
                "binding",
                "child_subject_identity",
                "idempotency_identity",
                "identity",
                "owner_correlation_identities",
                "parent_run_identity",
                "parent_state_identity",
                "parent_state_revision",
                "schema",
                "task_invocation_identity",
                "task_occurrence_identity",
            },
            "intent",
        )
        if string_value(item, "schema") != SCHEMA:
            raise ValueError("unsupported child intent schema")
        intent = ExperimentalWorkflowChildRunIntent(
            binding=_decode_binding(object_value(item["binding"], "binding")),
            parent_run_identity=WorkflowRunIdentity(
                string_value(item, "parent_run_identity")
            ),
            parent_state_identity=WorkflowStateIdentity(
                string_value(item, "parent_state_identity")
            ),
            parent_state_revision=integer_value(item, "parent_state_revision"),
            task_invocation_identity=(
                ExperimentalWorkflowTaskInvocationIdentity(
                    string_value(item, "task_invocation_identity")
                )
            ),
            task_occurrence_identity=(
                ExperimentalWorkflowTaskOccurrenceIdentity(
                    string_value(item, "task_occurrence_identity")
                )
            ),
            child_subject_identity=WorkflowSubjectIdentity(
                string_value(item, "child_subject_identity")
            ),
            owner_correlation_identities=tuple(
                WorkflowExternalReferenceIdentity(value)
                for value in string_list_value(
                    item,
                    "owner_correlation_identities",
                    MAX_OWNER_CORRELATIONS,
                )
            ),
        )
        if intent.identity.value != string_value(item, "identity"):
            raise ValueError("child intent identity is inconsistent")
        if intent.idempotency_identity.value != string_value(
            item, "idempotency_identity"
        ):
            raise ValueError(
                "child intent idempotency identity is inconsistent"
            )
        if self.encode(intent) != payload:
            raise ValueError("child intent payload is not canonical")
        return intent


def _intent_state(
    value: ExperimentalWorkflowChildRunIntent,
) -> dict[str, object]:
    return {
        "binding": _binding_state(value.binding),
        "child_subject_identity": value.child_subject_identity.value,
        "idempotency_identity": value.idempotency_identity.value,
        "identity": value.identity.value,
        "owner_correlation_identities": [
            identity.value for identity in value.owner_correlation_identities
        ],
        "parent_run_identity": value.parent_run_identity.value,
        "parent_state_identity": value.parent_state_identity.value,
        "parent_state_revision": value.parent_state_revision,
        "schema": SCHEMA,
        "task_invocation_identity": value.task_invocation_identity.value,
        "task_occurrence_identity": value.task_occurrence_identity.value,
    }


def _binding_state(
    value: ExperimentalWorkflowBackedTaskBinding,
) -> dict[str, object]:
    return {
        "child_execution_plan_identity": (
            value.child_execution_plan_identity.value
        ),
        "child_workflow_definition_identity": (
            value.child_workflow_definition_identity.value
        ),
        "export_declarations": [
            {
                "identity": declaration.identity.value,
                "kind": declaration.kind.value,
                "maximum_bytes": declaration.maximum_bytes,
                "name": declaration.name,
                "owner_contract_identity": (
                    declaration.owner_contract_identity.value
                ),
            }
            for declaration in value.export_declarations
        ],
        "identity": value.identity.value,
        "parent_workflow_definition_identity": (
            value.parent_workflow_definition_identity.value
        ),
        "task_definition_identity": value.task_definition_identity.value,
        "task_instance_identity": value.task_instance_identity.value,
    }


def _decode_binding(
    item: dict[str, object],
) -> ExperimentalWorkflowBackedTaskBinding:
    exact_keys(
        item,
        {
            "child_execution_plan_identity",
            "child_workflow_definition_identity",
            "export_declarations",
            "identity",
            "parent_workflow_definition_identity",
            "task_definition_identity",
            "task_instance_identity",
        },
        "binding",
    )
    declarations_value = item["export_declarations"]
    if type(declarations_value) is not list:
        raise TypeError("export_declarations must be a list")
    if len(declarations_value) > MAX_EXPORTS:
        raise ValueError("export_declarations exceed their bound")
    declarations = tuple(
        _decode_export(object_value(value, "export declaration"))
        for value in declarations_value
    )
    binding = ExperimentalWorkflowBackedTaskBinding(
        parent_workflow_definition_identity=WorkflowDefinitionIdentity(
            string_value(item, "parent_workflow_definition_identity")
        ),
        task_definition_identity=ExperimentalWorkflowTaskDefinitionIdentity(
            string_value(item, "task_definition_identity")
        ),
        task_instance_identity=ExperimentalWorkflowTaskInstanceIdentity(
            string_value(item, "task_instance_identity")
        ),
        child_workflow_definition_identity=(
            ExperimentalWorkflowChildDefinitionIdentity(
                string_value(item, "child_workflow_definition_identity")
            )
        ),
        child_execution_plan_identity=ExperimentalWorkflowExecutionPlanIdentity(
            string_value(item, "child_execution_plan_identity")
        ),
        export_declarations=declarations,
    )
    if binding.identity.value != string_value(item, "identity"):
        raise ValueError(
            "workflow-backed Task binding identity is inconsistent"
        )
    return binding


def _decode_export(
    item: dict[str, object],
) -> ExperimentalWorkflowChildExportDeclaration:
    exact_keys(
        item,
        {
            "identity",
            "kind",
            "maximum_bytes",
            "name",
            "owner_contract_identity",
        },
        "export declaration",
    )
    try:
        kind = ExperimentalWorkflowChildExportKind(string_value(item, "kind"))
    except ValueError as error:
        raise ValueError("unsupported child export kind") from error
    declaration = ExperimentalWorkflowChildExportDeclaration(
        name=string_value(item, "name"),
        kind=kind,
        owner_contract_identity=WorkflowExternalReferenceIdentity(
            string_value(item, "owner_contract_identity")
        ),
        maximum_bytes=integer_value(item, "maximum_bytes"),
    )
    if declaration.identity.value != string_value(item, "identity"):
        raise ValueError("child export declaration identity is inconsistent")
    return declaration
