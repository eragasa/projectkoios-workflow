"""Immutable CPN semantic profile closed by Workflow execution plans."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCpnExecutionProfileIdentity,
    WorkflowCpnProfileComponentIdentity,
)

from ._execution_plan_validation import (
    validate_contract_version,
    validate_version,
)

_SERIALIZER = TypedJsonMappingSerializer()
_CPN_EXECUTION_PROFILE_PREFIX = "projectkoios.workflow.cpn-execution-profile:1:"


def _content_identity(values: dict[str, SerializableValue]) -> str:
    return (
        _CPN_EXECUTION_PROFILE_PREFIX
        + hashlib.sha256(_SERIALIZER.serialize(values)).hexdigest()
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCpnExecutionProfile:
    """Close the exact CPN semantic components required by a plan."""

    identity: WorkflowCpnExecutionProfileIdentity = field(init=False)
    semantic_version: str
    value_model_identity: WorkflowCpnProfileComponentIdentity
    control_record_representation_identity: WorkflowCpnProfileComponentIdentity
    expression_grammar_identity: WorkflowCpnProfileComponentIdentity
    payload_reference_representation_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    definition_representation_identity: WorkflowCpnProfileComponentIdentity
    definition_decoder_identity: WorkflowCpnProfileComponentIdentity
    marking_representation_identity: WorkflowCpnProfileComponentIdentity
    transition_binding_representation_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    directive_representation_identity: WorkflowCpnProfileComponentIdentity
    result_representation_identity: WorkflowCpnProfileComponentIdentity
    definition_validator_identity: WorkflowCpnProfileComponentIdentity
    marking_validator_identity: WorkflowCpnProfileComponentIdentity
    control_record_schema_validator_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    expression_evaluator_identity: WorkflowCpnProfileComponentIdentity
    constructor_evaluator_identity: WorkflowCpnProfileComponentIdentity
    enabled_binding_enumerator_identity: WorkflowCpnProfileComponentIdentity
    enabled_binding_ordering_identity: WorkflowCpnProfileComponentIdentity
    binding_selector_identity: WorkflowCpnProfileComponentIdentity
    external_output_validator_identity: WorkflowCpnProfileComponentIdentity
    transition_firer_identity: WorkflowCpnProfileComponentIdentity
    contract_version: str

    def __post_init__(self) -> None:
        validate_version(self.semantic_version, "semantic_version")
        for name, component in self.component_items():
            if type(component) is not WorkflowCpnProfileComponentIdentity:
                raise TypeError(
                    f"{name} must be WorkflowCpnProfileComponentIdentity"
                )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowCpnExecutionProfileIdentity(
                _content_identity(
                    {
                        "semantic_version": self.semantic_version,
                        "components": tuple(
                            (name, component.value)
                            for name, component in self.component_items()
                        ),
                        "contract_version": self.contract_version,
                    }
                )
            ),
        )

    def component_items(
        self,
    ) -> tuple[tuple[str, WorkflowCpnProfileComponentIdentity], ...]:
        names = (
            "value_model_identity",
            "control_record_representation_identity",
            "expression_grammar_identity",
            "payload_reference_representation_identity",
            "definition_representation_identity",
            "definition_decoder_identity",
            "marking_representation_identity",
            "transition_binding_representation_identity",
            "directive_representation_identity",
            "result_representation_identity",
            "definition_validator_identity",
            "marking_validator_identity",
            "control_record_schema_validator_identity",
            "expression_evaluator_identity",
            "constructor_evaluator_identity",
            "enabled_binding_enumerator_identity",
            "enabled_binding_ordering_identity",
            "binding_selector_identity",
            "external_output_validator_identity",
            "transition_firer_identity",
        )
        return tuple((name, getattr(self, name)) for name in names)


__all__: tuple[str, ...] = ()
