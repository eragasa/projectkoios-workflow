"""Canonical serialization for child coordination dispatch and evidence."""

from __future__ import annotations

from projectkoios.workflow.core.identities import (
    WorkflowDefinitionIdentity,
    WorkflowExternalReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowSubjectIdentity,
)

from ._child_workflow_run_common import (
    canonical_bytes,
    decode_object,
    exact_keys,
    exact_type,
    object_value,
    string_value,
)
from ._child_workflow_run_coordination_records import (
    ExperimentalWorkflowChildRunCoordinationEvidence,
    ExperimentalWorkflowChildRunCoordinationEvidenceStatus,
    ExperimentalWorkflowChildRunCoordinationSourceKind,
    ExperimentalWorkflowChildRunCreationDispatch,
    ExperimentalWorkflowChildRunCreationDispatchIdentity,
    ExperimentalWorkflowChildRunRuntimeRelation,
)
from ._child_workflow_run_creation_records import (
    ExperimentalWorkflowChildRunCreationAttemptIdentity,
    ExperimentalWorkflowChildRunCreationOperationIdentity,
    ExperimentalWorkflowChildRunCreationRequestIdentity,
    ExperimentalWorkflowChildRunIdentity,
)
from ._child_workflow_run_intent_records import (
    ExperimentalWorkflowChildDefinitionIdentity,
    ExperimentalWorkflowChildRunCreationPermitIdentity,
    ExperimentalWorkflowChildRunIntentIdentity,
    ExperimentalWorkflowExecutionPlanIdentity,
)

DISPATCH_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-creation-dispatch:1"
)
EVIDENCE_SCHEMA = (
    "projectkoios.workflow.experimental-child-workflow-run-"
    "coordination-evidence:1"
)


class ExperimentalWorkflowChildRunCreationDispatchJsonCodec:
    """Strict canonical codec for one pre-effect dispatch claim."""

    __slots__ = ()

    def encode(
        self, value: ExperimentalWorkflowChildRunCreationDispatch
    ) -> bytes:
        exact_type(value, ExperimentalWorkflowChildRunCreationDispatch, "value")
        return canonical_bytes(
            {
                "child_subject_identity": value.child_subject_identity.value,
                "creation_request_identity": (
                    value.creation_request_identity.value
                ),
                "creator_authority_identity": (
                    value.creator_authority_identity.value
                ),
                "expected_child_definition_identity": (
                    value.expected_child_definition_identity.value
                ),
                "expected_child_execution_plan_identity": (
                    value.expected_child_execution_plan_identity.value
                ),
                "expected_child_run_identity": (
                    value.expected_child_run_identity.value
                ),
                "identity": value.identity.value,
                "initial_attempt_identity": (
                    value.initial_attempt_identity.value
                ),
                "initial_operation_identity": (
                    value.initial_operation_identity.value
                ),
                "intent_identity": value.intent_identity.value,
                "parent_run_identity": value.parent_run_identity.value,
                "permit_identity": value.permit_identity.value,
                "schema": DISPATCH_SCHEMA,
            },
            overflow="encoded child dispatch exceeds its bound",
        )

    def decode(
        self, payload: bytes
    ) -> ExperimentalWorkflowChildRunCreationDispatch:
        item = decode_object(payload, "dispatch")
        exact_keys(
            item,
            {
                "child_subject_identity",
                "creation_request_identity",
                "creator_authority_identity",
                "expected_child_definition_identity",
                "expected_child_execution_plan_identity",
                "expected_child_run_identity",
                "identity",
                "initial_attempt_identity",
                "initial_operation_identity",
                "intent_identity",
                "parent_run_identity",
                "permit_identity",
                "schema",
            },
            "dispatch",
        )
        if string_value(item, "schema") != DISPATCH_SCHEMA:
            raise ValueError("unsupported child dispatch schema")
        dispatch = ExperimentalWorkflowChildRunCreationDispatch(
            creation_request_identity=(
                ExperimentalWorkflowChildRunCreationRequestIdentity(
                    string_value(item, "creation_request_identity")
                )
            ),
            initial_attempt_identity=(
                ExperimentalWorkflowChildRunCreationAttemptIdentity(
                    string_value(item, "initial_attempt_identity")
                )
            ),
            initial_operation_identity=(
                ExperimentalWorkflowChildRunCreationOperationIdentity(
                    string_value(item, "initial_operation_identity")
                )
            ),
            intent_identity=ExperimentalWorkflowChildRunIntentIdentity(
                string_value(item, "intent_identity")
            ),
            permit_identity=ExperimentalWorkflowChildRunCreationPermitIdentity(
                string_value(item, "permit_identity")
            ),
            creator_authority_identity=WorkflowExternalReferenceIdentity(
                string_value(item, "creator_authority_identity")
            ),
            parent_run_identity=WorkflowRunIdentity(
                string_value(item, "parent_run_identity")
            ),
            child_subject_identity=WorkflowSubjectIdentity(
                string_value(item, "child_subject_identity")
            ),
            expected_child_run_identity=ExperimentalWorkflowChildRunIdentity(
                string_value(item, "expected_child_run_identity")
            ),
            expected_child_definition_identity=(
                ExperimentalWorkflowChildDefinitionIdentity(
                    string_value(item, "expected_child_definition_identity")
                )
            ),
            expected_child_execution_plan_identity=(
                ExperimentalWorkflowExecutionPlanIdentity(
                    string_value(item, "expected_child_execution_plan_identity")
                )
            ),
        )
        if dispatch.identity.value != string_value(item, "identity"):
            raise ValueError("child dispatch identity is inconsistent")
        if self.encode(dispatch) != payload:
            raise ValueError("child dispatch payload is not canonical")
        return dispatch


class ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec:
    """Strict canonical codec for authoritative coordination evidence."""

    __slots__ = ()

    def encode(
        self, value: ExperimentalWorkflowChildRunCoordinationEvidence
    ) -> bytes:
        exact_type(
            value,
            ExperimentalWorkflowChildRunCoordinationEvidence,
            "value",
        )
        return canonical_bytes(
            {
                "attempt_identity": value.attempt_identity.value,
                "attempt_operation_identity": (
                    value.attempt_operation_identity.value
                ),
                "authority_identity": value.authority_identity.value,
                "creation_request_identity": (
                    value.creation_request_identity.value
                ),
                "dispatch_identity": value.dispatch_identity.value,
                "identity": value.identity.value,
                "relation": (
                    None
                    if value.relation is None
                    else _relation_state(value.relation)
                ),
                "schema": EVIDENCE_SCHEMA,
                "source_kind": value.source_kind.value,
                "status": value.status.value,
            },
            overflow="encoded child coordination evidence exceeds its bound",
        )

    def decode(
        self, payload: bytes
    ) -> ExperimentalWorkflowChildRunCoordinationEvidence:
        item = decode_object(payload, "coordination evidence")
        exact_keys(
            item,
            {
                "attempt_identity",
                "attempt_operation_identity",
                "authority_identity",
                "creation_request_identity",
                "dispatch_identity",
                "identity",
                "relation",
                "schema",
                "source_kind",
                "status",
            },
            "coordination evidence",
        )
        if string_value(item, "schema") != EVIDENCE_SCHEMA:
            raise ValueError("unsupported child coordination evidence schema")
        try:
            source_kind = ExperimentalWorkflowChildRunCoordinationSourceKind(
                string_value(item, "source_kind")
            )
            status = ExperimentalWorkflowChildRunCoordinationEvidenceStatus(
                string_value(item, "status")
            )
        except ValueError as error:
            raise ValueError(
                "unsupported child coordination evidence enum"
            ) from error
        relation_value = item["relation"]
        relation = (
            None
            if relation_value is None
            else _decode_relation(
                object_value(relation_value, "child Workflow runtime relation")
            )
        )
        evidence = ExperimentalWorkflowChildRunCoordinationEvidence(
            dispatch_identity=ExperimentalWorkflowChildRunCreationDispatchIdentity(
                string_value(item, "dispatch_identity")
            ),
            attempt_identity=ExperimentalWorkflowChildRunCreationAttemptIdentity(
                string_value(item, "attempt_identity")
            ),
            attempt_operation_identity=(
                ExperimentalWorkflowChildRunCreationOperationIdentity(
                    string_value(item, "attempt_operation_identity")
                )
            ),
            creation_request_identity=(
                ExperimentalWorkflowChildRunCreationRequestIdentity(
                    string_value(item, "creation_request_identity")
                )
            ),
            source_kind=source_kind,
            authority_identity=WorkflowExternalReferenceIdentity(
                string_value(item, "authority_identity")
            ),
            status=status,
            relation=relation,
        )
        if evidence.identity.value != string_value(item, "identity"):
            raise ValueError(
                "child coordination evidence identity is inconsistent"
            )
        if self.encode(evidence) != payload:
            raise ValueError(
                "child coordination evidence payload is not canonical"
            )
        return evidence


def _relation_state(
    value: ExperimentalWorkflowChildRunRuntimeRelation,
) -> dict[str, object]:
    return {
        "actual_child_run_identity": value.actual_child_run_identity.value,
        "actual_definition_identity": value.actual_definition_identity.value,
        "child_definition_identity": value.child_definition_identity.value,
        "child_execution_plan_identity": (
            value.child_execution_plan_identity.value
        ),
        "child_subject_identity": value.child_subject_identity.value,
        "creation_request_identity": value.creation_request_identity.value,
        "identity": value.identity.value,
        "parent_run_identity": value.parent_run_identity.value,
        "preallocated_child_run_identity": (
            value.preallocated_child_run_identity.value
        ),
    }


def _decode_relation(
    item: dict[str, object],
) -> ExperimentalWorkflowChildRunRuntimeRelation:
    exact_keys(
        item,
        {
            "actual_child_run_identity",
            "actual_definition_identity",
            "child_definition_identity",
            "child_execution_plan_identity",
            "child_subject_identity",
            "creation_request_identity",
            "identity",
            "parent_run_identity",
            "preallocated_child_run_identity",
        },
        "child Workflow runtime relation",
    )
    relation = ExperimentalWorkflowChildRunRuntimeRelation(
        creation_request_identity=(
            ExperimentalWorkflowChildRunCreationRequestIdentity(
                string_value(item, "creation_request_identity")
            )
        ),
        preallocated_child_run_identity=ExperimentalWorkflowChildRunIdentity(
            string_value(item, "preallocated_child_run_identity")
        ),
        actual_child_run_identity=WorkflowRunIdentity(
            string_value(item, "actual_child_run_identity")
        ),
        child_definition_identity=ExperimentalWorkflowChildDefinitionIdentity(
            string_value(item, "child_definition_identity")
        ),
        actual_definition_identity=WorkflowDefinitionIdentity(
            string_value(item, "actual_definition_identity")
        ),
        child_execution_plan_identity=ExperimentalWorkflowExecutionPlanIdentity(
            string_value(item, "child_execution_plan_identity")
        ),
        parent_run_identity=WorkflowRunIdentity(
            string_value(item, "parent_run_identity")
        ),
        child_subject_identity=WorkflowSubjectIdentity(
            string_value(item, "child_subject_identity")
        ),
    )
    if relation.identity.value != string_value(item, "identity"):
        raise ValueError(
            "child Workflow runtime relation identity is inconsistent"
        )
    return relation
