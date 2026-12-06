"""Immutable Task/Workflow compiler and execution-plan candidate records."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import InitVar, dataclass, field
from typing import Any, cast

from projectkoios.serialization.mapping_json import TypedJsonMappingDeserializer
from projectkoios.workflow_sdk._candidate_no_pickle import CandidateNoPickle
from projectkoios.workflow_sdk.definitions import (
    WorkflowAtomicTaskDefinition,
    WorkflowDefinition,
    WorkflowDefinitionClosure,
    WorkflowInputMapping,
    WorkflowPureTaskRoute,
    WorkflowTaskConnection,
    WorkflowTaskPortDeclaration,
    WorkflowTaskPortKind,
)
from projectkoios.workflow_sdk.firing import WorkflowFirerDescriptor
from projectkoios.workflow_sdk.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowChildPlanBindingIdentity,
    WorkflowCompilerDescriptorIdentity,
    WorkflowCompilerIdentity,
    WorkflowCpnExecutionProfileIdentity,
    WorkflowCpnPlaceIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowCpnTransitionIdentity,
    WorkflowDefinitionClosureIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowExportMappingIdentity,
    WorkflowInitialMarkingContractIdentity,
    WorkflowInputMappingIdentity,
    WorkflowPayloadColorBindingIdentity,
    WorkflowTaskActionContractIdentity,
    WorkflowTaskConnectionIdentity,
    WorkflowTaskDefinitionRevisionIdentity,
    WorkflowTaskImplementationBindingIdentity,
    WorkflowTaskInstanceIdentity,
    WorkflowTaskPayloadContractIdentity,
    WorkflowTaskPortDeclarationIdentity,
    WorkflowTaskResultMappingIdentity,
    WorkflowTaskRouteIdentity,
    WorkflowTaskSourceMappingIdentity,
)
from projectkoios.workflow_sdk.integration import WorkflowIntegrationManifest

from ._task_workflow_plan_serialization import (
    CANONICAL_CPN_DEFINITION_PREFIX,
    CHILD_PLAN_BINDING_PREFIX,
    COMPILER_DESCRIPTOR_PREFIX,
    CPN_EXECUTION_PROFILE_PREFIX,
    CPN_PLACE_PREFIX,
    CPN_TRANSITION_PREFIX,
    EXECUTION_PLAN_CLOSURE_PREFIX,
    EXECUTION_PLAN_PREFIX,
    INITIAL_MARKING_CONTRACT_PREFIX,
    PAYLOAD_COLOR_BINDING_PREFIX,
    TASK_IMPLEMENTATION_BINDING_PREFIX,
    TASK_RESULT_MAPPING_PREFIX,
    TASK_SOURCE_MAPPING_PREFIX,
    canonical_cpn_definition_identity_bytes,
    canonical_flat_cpn_context,
    child_plan_binding_identity_bytes,
    compiler_descriptor_identity_bytes,
    content_identity_value,
    cpn_execution_profile_identity_bytes,
    cpn_place_identity_bytes,
    cpn_transition_identity_bytes,
    execution_plan_closure_identity_bytes,
    execution_plan_identity_bytes,
    initial_marking_contract_identity_bytes,
    payload_color_binding_identity_bytes,
    task_implementation_binding_identity_bytes,
    task_result_mapping_identity_bytes,
    task_source_mapping_identity_bytes,
    validate_canonical_flat_cpn_bytes,
)
from ._task_workflow_plan_validation import (
    MAX_PLAN_ITEMS,
    require_exact_tuple,
    require_exact_type,
    require_same_length,
    require_sorted,
    require_unique,
    validate_contract_version,
    validate_plan_ordinal,
    validate_plan_sha256,
    validate_pure_compatibility,
    validate_version,
    validate_workflow_expansion_bounds,
)

_TYPED_JSON_DESERIALIZER = TypedJsonMappingDeserializer()


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCompilerDescriptor(CandidateNoPickle):
    identity: WorkflowCompilerDescriptorIdentity = field(init=False)
    compiler_identity: WorkflowCompilerIdentity
    compiler_version: str
    compiler_distribution_sha256: str
    contract_version: str

    def __post_init__(self) -> None:
        _exact(
            self.compiler_identity,
            WorkflowCompilerIdentity,
            "compiler_identity",
        )
        validate_version(self.compiler_version, "compiler_version")
        validate_plan_sha256(
            self.compiler_distribution_sha256, "compiler_distribution_sha256"
        )
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowCompilerDescriptorIdentity,
            COMPILER_DESCRIPTOR_PREFIX,
            compiler_descriptor_identity_bytes(
                compiler_identity=self.compiler_identity.value,
                compiler_version=self.compiler_version,
                compiler_distribution_sha256=self.compiler_distribution_sha256,
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCpnExecutionProfile(CandidateNoPickle):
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
            _exact(component, WorkflowCpnProfileComponentIdentity, name)
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowCpnExecutionProfileIdentity,
            CPN_EXECUTION_PROFILE_PREFIX,
            cpn_execution_profile_identity_bytes(
                semantic_version=self.semantic_version,
                component_identities=tuple(
                    (name, component.value)
                    for name, component in self.component_items()
                ),
                contract_version=self.contract_version,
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


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPayloadColorBinding(CandidateNoPickle):
    identity: WorkflowPayloadColorBindingIdentity = field(init=False)
    port_declaration_identity: WorkflowTaskPortDeclarationIdentity
    payload_contract_identity: WorkflowTaskPayloadContractIdentity
    port_kind: WorkflowTaskPortKind
    payload_reference_representation_identity: (
        WorkflowCpnProfileComponentIdentity
    )
    contract_version: str

    def __post_init__(self) -> None:
        _exact(
            self.port_declaration_identity,
            WorkflowTaskPortDeclarationIdentity,
            "port_declaration_identity",
        )
        _exact(
            self.payload_contract_identity,
            WorkflowTaskPayloadContractIdentity,
            "payload_contract_identity",
        )
        _exact(self.port_kind, WorkflowTaskPortKind, "port_kind")
        _exact(
            self.payload_reference_representation_identity,
            WorkflowCpnProfileComponentIdentity,
            "payload_reference_representation_identity",
        )
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowPayloadColorBindingIdentity,
            PAYLOAD_COLOR_BINDING_PREFIX,
            payload_color_binding_identity_bytes(
                port_declaration_identity=self.port_declaration_identity.value,
                payload_contract_identity=self.payload_contract_identity.value,
                port_kind=self.port_kind.value,
                payload_reference_representation_identity=(
                    self.payload_reference_representation_identity.value
                ),
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowInitialMarkingContract(CandidateNoPickle):
    identity: WorkflowInitialMarkingContractIdentity = field(init=False)
    workflow_input_port_identities: tuple[
        WorkflowTaskPortDeclarationIdentity, ...
    ]
    workflow_input_place_identities: tuple[WorkflowCpnPlaceIdentity, ...]
    payload_color_binding_identities: tuple[
        WorkflowPayloadColorBindingIdentity, ...
    ]
    contract_version: str

    def __post_init__(self) -> None:
        _tuple(
            self,
            "workflow_input_port_identities",
            WorkflowTaskPortDeclarationIdentity,
        )
        _tuple(
            self, "workflow_input_place_identities", WorkflowCpnPlaceIdentity
        )
        _tuple(
            self,
            "payload_color_binding_identities",
            WorkflowPayloadColorBindingIdentity,
        )
        require_same_length(
            "initial marking",
            self.workflow_input_port_identities,
            self.workflow_input_place_identities,
            self.payload_color_binding_identities,
        )
        _unique_values(
            self.workflow_input_port_identities, "Workflow input ports"
        )
        _unique_values(
            self.workflow_input_place_identities, "Workflow input places"
        )
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowInitialMarkingContractIdentity,
            INITIAL_MARKING_CONTRACT_PREFIX,
            initial_marking_contract_identity_bytes(
                workflow_input_port_identities=_values(
                    self.workflow_input_port_identities
                ),
                workflow_input_place_identities=_values(
                    self.workflow_input_place_identities
                ),
                payload_color_binding_identities=_values(
                    self.payload_color_binding_identities
                ),
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskSourceMapping(CandidateNoPickle):
    identity: WorkflowTaskSourceMappingIdentity = field(init=False)
    source_mapping_identity: (
        WorkflowInputMappingIdentity | WorkflowTaskConnectionIdentity
    )
    consumer_task_instance_identity: WorkflowTaskInstanceIdentity
    consumer_input_port_identity: WorkflowTaskPortDeclarationIdentity
    consumer_input_ordinal: int
    source_place_identity: WorkflowCpnPlaceIdentity
    target_place_identity: WorkflowCpnPlaceIdentity
    payload_color_binding_identity: WorkflowPayloadColorBindingIdentity
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.source_mapping_identity) is WorkflowInputMappingIdentity:
            source_kind = "WORKFLOW_INPUT"
        elif (
            type(self.source_mapping_identity) is WorkflowTaskConnectionIdentity
        ):
            source_kind = "TASK_OUTPUT"
        else:
            raise TypeError(
                "source_mapping_identity has an unsupported nominal type"
            )
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.consumer_task_instance_identity,
                WorkflowTaskInstanceIdentity,
                "consumer_task_instance_identity",
            ),
            (
                self.consumer_input_port_identity,
                WorkflowTaskPortDeclarationIdentity,
                "consumer_input_port_identity",
            ),
            (
                self.source_place_identity,
                WorkflowCpnPlaceIdentity,
                "source_place_identity",
            ),
            (
                self.target_place_identity,
                WorkflowCpnPlaceIdentity,
                "target_place_identity",
            ),
            (
                self.payload_color_binding_identity,
                WorkflowPayloadColorBindingIdentity,
                "payload_color_binding_identity",
            ),
        )
        _checks(checks)
        validate_plan_ordinal(
            self.consumer_input_ordinal, "consumer_input_ordinal"
        )
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowTaskSourceMappingIdentity,
            TASK_SOURCE_MAPPING_PREFIX,
            task_source_mapping_identity_bytes(
                source_kind=source_kind,
                source_mapping_identity=self.source_mapping_identity.value,
                consumer_task_instance_identity=self.consumer_task_instance_identity.value,
                consumer_input_port_identity=self.consumer_input_port_identity.value,
                consumer_input_ordinal=self.consumer_input_ordinal,
                source_place_identity=self.source_place_identity.value,
                target_place_identity=self.target_place_identity.value,
                payload_color_binding_identity=self.payload_color_binding_identity.value,
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskResultMapping(CandidateNoPickle):
    identity: WorkflowTaskResultMappingIdentity = field(init=False)
    task_instance_identity: WorkflowTaskInstanceIdentity
    output_port_identity: WorkflowTaskPortDeclarationIdentity
    output_ordinal: int
    source_place_identity: WorkflowCpnPlaceIdentity
    consumer_connection_identities: tuple[WorkflowTaskConnectionIdentity, ...]
    export_mapping_identities: tuple[WorkflowExportMappingIdentity, ...]
    payload_color_binding_identity: WorkflowPayloadColorBindingIdentity
    contract_version: str

    def __post_init__(self) -> None:
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.task_instance_identity,
                WorkflowTaskInstanceIdentity,
                "task_instance_identity",
            ),
            (
                self.output_port_identity,
                WorkflowTaskPortDeclarationIdentity,
                "output_port_identity",
            ),
            (
                self.source_place_identity,
                WorkflowCpnPlaceIdentity,
                "source_place_identity",
            ),
            (
                self.payload_color_binding_identity,
                WorkflowPayloadColorBindingIdentity,
                "payload_color_binding_identity",
            ),
        )
        _checks(checks)
        validate_plan_ordinal(self.output_ordinal, "output_ordinal")
        _tuple(
            self,
            "consumer_connection_identities",
            WorkflowTaskConnectionIdentity,
        )
        _tuple(self, "export_mapping_identities", WorkflowExportMappingIdentity)
        _unique_values(
            self.consumer_connection_identities, "consumer connections"
        )
        _unique_values(self.export_mapping_identities, "export mappings")
        _sorted_values(
            self.consumer_connection_identities, "consumer connections"
        )
        _sorted_values(self.export_mapping_identities, "export mappings")
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowTaskResultMappingIdentity,
            TASK_RESULT_MAPPING_PREFIX,
            task_result_mapping_identity_bytes(
                task_instance_identity=self.task_instance_identity.value,
                output_port_identity=self.output_port_identity.value,
                output_ordinal=self.output_ordinal,
                source_place_identity=self.source_place_identity.value,
                consumer_connection_identities=_values(
                    self.consumer_connection_identities
                ),
                export_mapping_identities=_values(
                    self.export_mapping_identities
                ),
                payload_color_binding_identity=self.payload_color_binding_identity.value,
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPureTaskImplementationSelection(CandidateNoPickle):
    task_instance_identity: WorkflowTaskInstanceIdentity
    firer_descriptor: WorkflowFirerDescriptor
    integration_manifest: WorkflowIntegrationManifest

    def __post_init__(self) -> None:
        _exact(
            self.task_instance_identity,
            WorkflowTaskInstanceIdentity,
            "task_instance_identity",
        )
        _exact(
            self.firer_descriptor, WorkflowFirerDescriptor, "firer_descriptor"
        )
        _exact(
            self.integration_manifest,
            WorkflowIntegrationManifest,
            "integration_manifest",
        )
        matches = tuple(
            descriptor
            for descriptor in self.integration_manifest.firer_descriptors
            if descriptor == self.firer_descriptor
        )
        if len(matches) != 1:
            raise ValueError(
                "manifest must contain the exact firer descriptor once"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowTaskImplementationBinding(CandidateNoPickle):
    identity: WorkflowTaskImplementationBindingIdentity = field(init=False)
    task_instance_identity: WorkflowTaskInstanceIdentity
    task_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    route_identity: WorkflowTaskRouteIdentity
    action_contract_identity: WorkflowTaskActionContractIdentity
    cpn_transition_identity: WorkflowCpnTransitionIdentity
    firer_descriptor: WorkflowFirerDescriptor
    integration_manifest: WorkflowIntegrationManifest
    source_mapping_identities: tuple[WorkflowTaskSourceMappingIdentity, ...]
    result_mapping_identities: tuple[WorkflowTaskResultMappingIdentity, ...]
    contract_version: str

    def __post_init__(self) -> None:
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.task_instance_identity,
                WorkflowTaskInstanceIdentity,
                "task_instance_identity",
            ),
            (
                self.task_definition_revision_identity,
                WorkflowTaskDefinitionRevisionIdentity,
                "task_definition_revision_identity",
            ),
            (self.route_identity, WorkflowTaskRouteIdentity, "route_identity"),
            (
                self.action_contract_identity,
                WorkflowTaskActionContractIdentity,
                "action_contract_identity",
            ),
            (
                self.cpn_transition_identity,
                WorkflowCpnTransitionIdentity,
                "cpn_transition_identity",
            ),
            (
                self.firer_descriptor,
                WorkflowFirerDescriptor,
                "firer_descriptor",
            ),
            (
                self.integration_manifest,
                WorkflowIntegrationManifest,
                "integration_manifest",
            ),
        )
        _checks(checks)
        if (
            self.firer_descriptor
            not in self.integration_manifest.firer_descriptors
        ):
            raise ValueError(
                "manifest does not contain the selected descriptor"
            )
        _tuple(
            self, "source_mapping_identities", WorkflowTaskSourceMappingIdentity
        )
        _tuple(
            self, "result_mapping_identities", WorkflowTaskResultMappingIdentity
        )
        _unique_values(self.source_mapping_identities, "source mappings")
        _unique_values(self.result_mapping_identities, "result mappings")
        _sorted_values(self.source_mapping_identities, "source mappings")
        _sorted_values(self.result_mapping_identities, "result mappings")
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowTaskImplementationBindingIdentity,
            TASK_IMPLEMENTATION_BINDING_PREFIX,
            task_implementation_binding_identity_bytes(
                task_instance_identity=self.task_instance_identity.value,
                task_definition_revision_identity=self.task_definition_revision_identity.value,
                route_identity=self.route_identity.value,
                action_contract_identity=self.action_contract_identity.value,
                cpn_transition_identity=self.cpn_transition_identity.value,
                firer_identity=self.firer_descriptor.identity.value,
                firer_implementation_identity=self.firer_descriptor.implementation_identity.value,
                integration_manifest_identity=self.integration_manifest.identity.value,
                source_mapping_identities=_values(
                    self.source_mapping_identities
                ),
                result_mapping_identities=_values(
                    self.result_mapping_identities
                ),
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowChildPlanBinding(CandidateNoPickle):
    identity: WorkflowChildPlanBindingIdentity = field(init=False)
    task_instance_identity: WorkflowTaskInstanceIdentity
    child_definition_revision_identity: WorkflowTaskDefinitionRevisionIdentity
    child_execution_plan_identity: WorkflowExecutionPlanIdentity
    cpn_transition_identity: WorkflowCpnTransitionIdentity
    source_mapping_identities: tuple[WorkflowTaskSourceMappingIdentity, ...]
    result_mapping_identities: tuple[WorkflowTaskResultMappingIdentity, ...]
    contract_version: str

    def __post_init__(self) -> None:
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.task_instance_identity,
                WorkflowTaskInstanceIdentity,
                "task_instance_identity",
            ),
            (
                self.child_definition_revision_identity,
                WorkflowTaskDefinitionRevisionIdentity,
                "child_definition_revision_identity",
            ),
            (
                self.child_execution_plan_identity,
                WorkflowExecutionPlanIdentity,
                "child_execution_plan_identity",
            ),
            (
                self.cpn_transition_identity,
                WorkflowCpnTransitionIdentity,
                "cpn_transition_identity",
            ),
        )
        _checks(checks)
        _tuple(
            self, "source_mapping_identities", WorkflowTaskSourceMappingIdentity
        )
        _tuple(
            self, "result_mapping_identities", WorkflowTaskResultMappingIdentity
        )
        _unique_values(self.source_mapping_identities, "source mappings")
        _unique_values(self.result_mapping_identities, "result mappings")
        _sorted_values(self.source_mapping_identities, "source mappings")
        _sorted_values(self.result_mapping_identities, "result mappings")
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowChildPlanBindingIdentity,
            CHILD_PLAN_BINDING_PREFIX,
            child_plan_binding_identity_bytes(
                task_instance_identity=self.task_instance_identity.value,
                child_definition_revision_identity=self.child_definition_revision_identity.value,
                child_execution_plan_identity=self.child_execution_plan_identity.value,
                cpn_transition_identity=self.cpn_transition_identity.value,
                source_mapping_identities=_values(
                    self.source_mapping_identities
                ),
                result_mapping_identities=_values(
                    self.result_mapping_identities
                ),
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCanonicalFlatCpnDefinition(CandidateNoPickle):
    identity: WorkflowCanonicalCpnDefinitionIdentity = field(init=False)
    workflow_definition_revision_identity: (
        WorkflowTaskDefinitionRevisionIdentity
    )
    representation_profile_identity: WorkflowCpnProfileComponentIdentity
    canonical_bytes: bytes
    sha256: str = field(init=False)
    byte_size: int = field(init=False)
    contract_version: str

    def __post_init__(self) -> None:
        _exact(
            self.workflow_definition_revision_identity,
            WorkflowTaskDefinitionRevisionIdentity,
            "workflow_definition_revision_identity",
        )
        _exact(
            self.representation_profile_identity,
            WorkflowCpnProfileComponentIdentity,
            "representation_profile_identity",
        )
        validated = validate_canonical_flat_cpn_bytes(self.canonical_bytes)
        encoded_revision, encoded_version = canonical_flat_cpn_context(
            validated
        )
        if encoded_revision != self.workflow_definition_revision_identity.value:
            raise ValueError("canonical CPN revision differs from record")
        if encoded_version != self.contract_version:
            raise ValueError(
                "canonical CPN contract version differs from record"
            )
        digest = hashlib.sha256(validated).hexdigest()
        size = len(validated)
        object.__setattr__(self, "sha256", digest)
        object.__setattr__(self, "byte_size", size)
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowCanonicalCpnDefinitionIdentity,
            CANONICAL_CPN_DEFINITION_PREFIX,
            canonical_cpn_definition_identity_bytes(
                workflow_definition_revision_identity=self.workflow_definition_revision_identity.value,
                representation_profile_identity=self.representation_profile_identity.value,
                sha256=digest,
                byte_size=size,
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionPlan(CandidateNoPickle):
    identity: WorkflowExecutionPlanIdentity = field(init=False)
    workflow_definition_revision_identity: (
        WorkflowTaskDefinitionRevisionIdentity
    )
    definition_closure_identity: WorkflowDefinitionClosureIdentity
    canonical_cpn_definition: WorkflowCanonicalFlatCpnDefinition
    cpn_execution_profile: WorkflowCpnExecutionProfile
    initial_marking_contract: WorkflowInitialMarkingContract
    payload_color_bindings: tuple[WorkflowPayloadColorBinding, ...]
    source_mappings: tuple[WorkflowTaskSourceMapping, ...]
    result_mappings: tuple[WorkflowTaskResultMapping, ...]
    task_implementation_bindings: tuple[WorkflowTaskImplementationBinding, ...]
    child_plan_bindings: tuple[WorkflowChildPlanBinding, ...]
    compiler_descriptor: WorkflowCompilerDescriptor
    contract_version: str
    definition_closure: InitVar[WorkflowDefinitionClosure]

    def __post_init__(
        self, definition_closure: WorkflowDefinitionClosure
    ) -> None:
        checks: tuple[tuple[object, type[object], str], ...] = (
            (
                self.workflow_definition_revision_identity,
                WorkflowTaskDefinitionRevisionIdentity,
                "workflow_definition_revision_identity",
            ),
            (
                self.definition_closure_identity,
                WorkflowDefinitionClosureIdentity,
                "definition_closure_identity",
            ),
            (
                self.canonical_cpn_definition,
                WorkflowCanonicalFlatCpnDefinition,
                "canonical_cpn_definition",
            ),
            (
                self.cpn_execution_profile,
                WorkflowCpnExecutionProfile,
                "cpn_execution_profile",
            ),
            (
                self.initial_marking_contract,
                WorkflowInitialMarkingContract,
                "initial_marking_contract",
            ),
            (
                self.compiler_descriptor,
                WorkflowCompilerDescriptor,
                "compiler_descriptor",
            ),
            (
                definition_closure,
                WorkflowDefinitionClosure,
                "definition_closure",
            ),
        )
        _checks(checks)
        tuple_checks: tuple[tuple[str, type[object]], ...] = (
            ("payload_color_bindings", WorkflowPayloadColorBinding),
            ("source_mappings", WorkflowTaskSourceMapping),
            ("result_mappings", WorkflowTaskResultMapping),
            ("task_implementation_bindings", WorkflowTaskImplementationBinding),
            ("child_plan_bindings", WorkflowChildPlanBinding),
        )
        for name, expected in tuple_checks:
            _tuple(self, name, expected)
            _unique_records(getattr(self, name), name)
            _sorted_records(getattr(self, name), name)
        if (
            definition_closure.root_definition_revision_identity
            != self.workflow_definition_revision_identity
        ):
            raise ValueError(
                "plan revision differs from definition-closure root"
            )
        if definition_closure.identity != self.definition_closure_identity:
            raise ValueError("plan definition-closure identity mismatch")
        if (
            self.canonical_cpn_definition.workflow_definition_revision_identity
            != self.workflow_definition_revision_identity
        ):
            raise ValueError("canonical CPN revision differs from plan")
        if (
            self.canonical_cpn_definition.representation_profile_identity
            != self.cpn_execution_profile.definition_representation_identity
        ):
            raise ValueError(
                "canonical CPN representation differs from profile"
            )
        payload_representation = (
            self.cpn_execution_profile.payload_reference_representation_identity
        )
        if any(
            binding.payload_reference_representation_identity
            != payload_representation
            for binding in self.payload_color_bindings
        ):
            raise ValueError(
                "payload color representation differs from profile"
            )
        _validate_plan_components(self, definition_closure)
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowExecutionPlanIdentity,
            EXECUTION_PLAN_PREFIX,
            execution_plan_identity_bytes(
                workflow_definition_revision_identity=self.workflow_definition_revision_identity.value,
                definition_closure_identity=self.definition_closure_identity.value,
                canonical_cpn_definition_identity=self.canonical_cpn_definition.identity.value,
                cpn_execution_profile_identity=self.cpn_execution_profile.identity.value,
                initial_marking_contract_identity=self.initial_marking_contract.identity.value,
                payload_color_binding_identities=_record_values(
                    self.payload_color_bindings
                ),
                source_mapping_identities=_record_values(self.source_mappings),
                result_mapping_identities=_record_values(self.result_mappings),
                task_implementation_binding_identities=_record_values(
                    self.task_implementation_bindings
                ),
                child_plan_binding_identities=_record_values(
                    self.child_plan_bindings
                ),
                compiler_descriptor_identity=self.compiler_descriptor.identity.value,
                contract_version=self.contract_version,
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionPlanClosure(CandidateNoPickle):
    identity: WorkflowExecutionPlanClosureIdentity = field(init=False)
    root_execution_plan_identity: WorkflowExecutionPlanIdentity
    plans: tuple[WorkflowExecutionPlan, ...]
    contract_version: str

    def __post_init__(self) -> None:
        _exact(
            self.root_execution_plan_identity,
            WorkflowExecutionPlanIdentity,
            "root_execution_plan_identity",
        )
        _tuple(self, "plans", WorkflowExecutionPlan)
        if not self.plans:
            raise ValueError("plans must not be empty")
        _unique_records(self.plans, "plans")
        _sorted_records(self.plans, "plans")
        by_identity = {plan.identity: plan for plan in self.plans}
        if self.root_execution_plan_identity not in by_identity:
            raise ValueError("plan closure does not contain its root")
        reached: set[WorkflowExecutionPlanIdentity] = set()
        visiting: set[WorkflowExecutionPlanIdentity] = set()
        stack: list[tuple[WorkflowExecutionPlanIdentity, bool]] = [
            (self.root_execution_plan_identity, False)
        ]
        while stack:
            identity, exiting = stack.pop()
            if exiting:
                visiting.remove(identity)
                reached.add(identity)
                continue
            if identity in visiting:
                raise ValueError("plan closure contains a child-plan cycle")
            if identity in reached:
                continue
            plan = by_identity.get(identity)
            if plan is None:
                raise ValueError("plan closure is incomplete")
            visiting.add(identity)
            stack.append((identity, True))
            for binding in reversed(plan.child_plan_bindings):
                child = by_identity.get(binding.child_execution_plan_identity)
                if child is None:
                    raise ValueError("plan closure is incomplete")
                if (
                    child.workflow_definition_revision_identity
                    != binding.child_definition_revision_identity
                ):
                    raise ValueError(
                        "child plan revision differs from child binding"
                    )
                stack.append((binding.child_execution_plan_identity, False))
        if reached != set(by_identity):
            raise ValueError("plan closure contains an extra plan")
        validate_contract_version(self.contract_version)
        _derive(
            self,
            WorkflowExecutionPlanClosureIdentity,
            EXECUTION_PLAN_CLOSURE_PREFIX,
            execution_plan_closure_identity_bytes(
                root_execution_plan_identity=self.root_execution_plan_identity.value,
                execution_plan_identities=_record_values(self.plans),
                contract_version=self.contract_version,
            ),
        )


def _validate_plan_components(
    plan: WorkflowExecutionPlan,
    definition_closure: WorkflowDefinitionClosure,
) -> None:
    definitions = {
        definition.revision_identity: definition
        for definition in definition_closure.definitions
    }
    root = definitions[plan.workflow_definition_revision_identity]
    if type(root) is not WorkflowDefinition:
        raise TypeError("plan-local definition closure root must be a Workflow")
    validate_workflow_expansion_bounds(root, definitions)
    instances = {item.identity: item for item in root.task_instances}
    implementation_instances = {
        binding.task_instance_identity
        for binding in plan.task_implementation_bindings
    }
    child_instances = {
        binding.task_instance_identity for binding in plan.child_plan_bindings
    }
    semantic_bindings: tuple[
        WorkflowTaskImplementationBinding | WorkflowChildPlanBinding, ...
    ] = (
        *plan.task_implementation_bindings,
        *plan.child_plan_bindings,
    )
    all_binding_instances = tuple(
        binding.task_instance_identity for binding in semantic_bindings
    )
    if len(all_binding_instances) != len(set(all_binding_instances)):
        raise ValueError("one Task instance has multiple bindings")
    if implementation_instances & child_instances:
        raise ValueError("one Task instance has multiple binding variants")
    if len(all_binding_instances) != len(
        instances
    ) or implementation_instances | child_instances != set(instances):
        raise ValueError(
            "plan bindings do not cover every direct Task instance"
        )

    for implementation_binding in plan.task_implementation_bindings:
        instance = instances[implementation_binding.task_instance_identity]
        definition = definitions[instance.task_definition_revision_identity]
        if type(definition) is not WorkflowAtomicTaskDefinition:
            raise ValueError(
                "implementation binding does not reference an atomic Task"
            )
        if (
            implementation_binding.task_definition_revision_identity
            != definition.revision_identity
        ):
            raise ValueError(
                "implementation binding revision differs from instance"
            )
        if implementation_binding.route_identity != definition.route.identity:
            raise ValueError(
                "implementation binding route differs from definition"
            )
        if type(definition.route) is not WorkflowPureTaskRoute:
            raise ValueError("effectful implementation binding is unsupported")
        validate_pure_compatibility(
            definition, implementation_binding.firer_descriptor
        )
        expected_transition = _cpn_transition_identity(
            plan, instance.identity, definition
        )
        if (
            implementation_binding.cpn_transition_identity
            != expected_transition
        ):
            raise ValueError(
                "implementation binding transition differs from Task instance"
            )
        if (
            implementation_binding.action_contract_identity
            != definition.route.action_contract_identity
        ):
            raise ValueError(
                "implementation action contract differs from definition"
            )
    for child_binding in plan.child_plan_bindings:
        instance = instances[child_binding.task_instance_identity]
        definition = definitions[instance.task_definition_revision_identity]
        if type(definition) is not WorkflowDefinition:
            raise ValueError("child binding does not reference a Workflow")
        if (
            child_binding.child_definition_revision_identity
            != definition.revision_identity
        ):
            raise ValueError("child binding revision differs from instance")
        expected_transition = _cpn_transition_identity(
            plan, instance.identity, definition
        )
        if child_binding.cpn_transition_identity != expected_transition:
            raise ValueError(
                "child binding transition differs from Task instance"
            )

    source_ids = tuple(mapping.identity for mapping in plan.source_mappings)
    result_ids = tuple(mapping.identity for mapping in plan.result_mappings)
    expected_source_origins = {
        item.identity for item in root.input_mappings
    } | {item.identity for item in root.connections}
    source_origins = tuple(
        mapping.source_mapping_identity for mapping in plan.source_mappings
    )
    if (
        len(source_origins) != len(set(source_origins))
        or len(source_origins) != len(expected_source_origins)
        or set(source_origins) != expected_source_origins
    ):
        raise ValueError("source mappings differ from Workflow graph mappings")
    source_by_origin = {
        mapping.source_mapping_identity: mapping
        for mapping in plan.source_mappings
    }
    color_by_port = {
        binding.port_declaration_identity: binding
        for binding in plan.payload_color_bindings
    }
    graph_mappings: tuple[
        WorkflowInputMapping | WorkflowTaskConnection, ...
    ] = (*root.input_mappings, *root.connections)
    input_ordinals: dict[
        tuple[WorkflowTaskInstanceIdentity, str], set[int]
    ] = {}
    input_sources: dict[
        tuple[WorkflowTaskInstanceIdentity, str], set[tuple[object, ...]]
    ] = {}
    edges: dict[
        WorkflowTaskInstanceIdentity, set[WorkflowTaskInstanceIdentity]
    ] = {identity: set() for identity in instances}
    indegree = {identity: 0 for identity in instances}
    for graph_mapping in graph_mappings:
        source_mapping = source_by_origin[graph_mapping.identity]
        consumer_instance = instances[
            graph_mapping.consumer_task_instance_identity
        ]
        consumer_definition = cast(
            Any,
            definitions[consumer_instance.task_definition_revision_identity],
        )
        consumer_port = _port_by_role(
            consumer_definition.input_ports,
            graph_mapping.consumer_input_role,
            "consumer input",
        )
        _validate_ordinal_within(
            graph_mapping.consumer_input_ordinal,
            consumer_port.maximum_count,
            "consumer input ordinal",
        )
        expected_source_place: WorkflowCpnPlaceIdentity
        if type(graph_mapping) is WorkflowInputMapping:
            workflow_port = _port_by_role(
                root.input_ports,
                graph_mapping.workflow_input_role,
                "Workflow input",
            )
            _validate_ordinal_within(
                graph_mapping.workflow_input_ordinal,
                workflow_port.maximum_count,
                "Workflow input ordinal",
            )
            _require_port_compatibility(workflow_port, consumer_port)
            expected_source_place = _cpn_place_identity(
                plan, "WORKFLOW_INPUT", workflow_port, None
            )
            source_endpoint: tuple[object, ...] = (
                "WORKFLOW_INPUT",
                workflow_port.identity,
                graph_mapping.workflow_input_ordinal,
            )
        else:
            connection = cast(WorkflowTaskConnection, graph_mapping)
            producer_instance = instances[
                connection.producer_task_instance_identity
            ]
            producer_definition = cast(
                Any,
                definitions[
                    producer_instance.task_definition_revision_identity
                ],
            )
            producer_port = _port_by_role(
                producer_definition.output_ports,
                connection.producer_output_role,
                "producer output",
            )
            _validate_ordinal_within(
                connection.producer_output_ordinal,
                producer_port.maximum_count,
                "producer output ordinal",
            )
            _require_port_compatibility(producer_port, consumer_port)
            expected_source_place = _cpn_place_identity(
                plan,
                "TASK_OUTPUT",
                producer_port,
                producer_instance.identity,
            )
            source_endpoint = (
                "TASK_OUTPUT",
                producer_instance.identity,
                producer_port.identity,
                connection.producer_output_ordinal,
            )
        expected_target_place = _cpn_place_identity(
            plan,
            "TASK_INPUT",
            consumer_port,
            consumer_instance.identity,
        )
        consumer_key = (consumer_instance.identity, consumer_port.role)
        _claim_ordinal(
            input_ordinals.setdefault(consumer_key, set()),
            graph_mapping.consumer_input_ordinal,
            "consumer input",
        )
        _claim_source_endpoint(
            input_sources.setdefault(consumer_key, set()),
            source_endpoint,
            consumer_port,
            "consumer input",
        )
        if type(graph_mapping) is WorkflowTaskConnection:
            if (
                consumer_instance.identity
                not in edges[producer_instance.identity]
            ):
                edges[producer_instance.identity].add(
                    consumer_instance.identity
                )
                indegree[consumer_instance.identity] += 1
        if (
            source_mapping.consumer_task_instance_identity
            != consumer_instance.identity
            or source_mapping.consumer_input_port_identity
            != consumer_port.identity
            or source_mapping.consumer_input_ordinal
            != graph_mapping.consumer_input_ordinal
            or source_mapping.source_place_identity != expected_source_place
            or source_mapping.target_place_identity != expected_target_place
            or source_mapping.payload_color_binding_identity
            != color_by_port[consumer_port.identity].identity
        ):
            raise ValueError(
                "source mapping differs from Workflow graph semantics"
            )
    for instance in root.task_instances:
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        for port in definition.input_ports:
            _validate_ordinal_coverage(
                input_ordinals.get((instance.identity, port.role), set()),
                port,
                "consumer input",
            )
    ready = [identity for identity, count in indegree.items() if count == 0]
    visited = 0
    while ready:
        identity = ready.pop()
        visited += 1
        for downstream in edges[identity]:
            indegree[downstream] -= 1
            if indegree[downstream] == 0:
                ready.append(downstream)
    if visited != len(instances):
        raise ValueError("Task instance graph contains a cycle")
    all_bindings: tuple[
        WorkflowTaskImplementationBinding | WorkflowChildPlanBinding, ...
    ] = (*plan.task_implementation_bindings, *plan.child_plan_bindings)
    bound_source_ids = tuple(
        identity
        for task_binding in all_bindings
        for identity in task_binding.source_mapping_identities
    )
    bound_result_ids = tuple(
        identity
        for task_binding in all_bindings
        for identity in task_binding.result_mapping_identities
    )
    if len(bound_source_ids) != len(set(bound_source_ids)) or set(
        bound_source_ids
    ) != set(source_ids):
        raise ValueError("source mappings are not covered exactly once")
    if len(bound_result_ids) != len(set(bound_result_ids)) or set(
        bound_result_ids
    ) != set(result_ids):
        raise ValueError("result mappings are not covered exactly once")
    for task_binding in all_bindings:
        if any(
            mapping.consumer_task_instance_identity
            != task_binding.task_instance_identity
            for mapping in plan.source_mappings
            if mapping.identity in task_binding.source_mapping_identities
        ):
            raise ValueError(
                "source mapping is bound to the wrong Task instance"
            )
        if any(
            mapping.task_instance_identity
            != task_binding.task_instance_identity
            for mapping in plan.result_mappings
            if mapping.identity in task_binding.result_mapping_identities
        ):
            raise ValueError(
                "result mapping is bound to the wrong Task instance"
            )

    expected_results: set[
        tuple[
            WorkflowTaskInstanceIdentity,
            WorkflowTaskPortDeclarationIdentity,
            int,
        ]
    ] = set()
    for instance in root.task_instances:
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        for port in definition.output_ports:
            expected_results.update(
                (instance.identity, port.identity, ordinal)
                for ordinal in range(port.maximum_count)
            )
    actual_results = {
        (
            mapping.task_instance_identity,
            mapping.output_port_identity,
            mapping.output_ordinal,
        )
        for mapping in plan.result_mappings
    }
    if actual_results != expected_results:
        raise ValueError("result mappings do not cover every output ordinal")
    for result_mapping in plan.result_mappings:
        instance = instances[result_mapping.task_instance_identity]
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        matching_ports = tuple(
            port
            for port in definition.output_ports
            if port.identity == result_mapping.output_port_identity
        )
        if len(matching_ports) != 1:
            raise ValueError("result mapping output port is not exact")
        output_port = matching_ports[0]
        output_role = output_port.role
        expected_source_place = _cpn_place_identity(
            plan,
            "TASK_OUTPUT",
            output_port,
            result_mapping.task_instance_identity,
        )
        if (
            result_mapping.source_place_identity != expected_source_place
            or result_mapping.payload_color_binding_identity
            != color_by_port[output_port.identity].identity
        ):
            raise ValueError(
                "result mapping differs from Task output semantics"
            )
        expected_connections = tuple(
            sorted(
                (
                    item.identity
                    for item in root.connections
                    if item.producer_task_instance_identity
                    == result_mapping.task_instance_identity
                    and item.producer_output_ordinal
                    == result_mapping.output_ordinal
                    and item.producer_output_role == output_role
                ),
                key=lambda identity: identity.value.encode("ascii"),
            )
        )
        expected_exports = tuple(
            sorted(
                (
                    item.identity
                    for item in root.export_mappings
                    if item.producer_task_instance_identity
                    == result_mapping.task_instance_identity
                    and item.producer_output_ordinal
                    == result_mapping.output_ordinal
                    and item.producer_output_role == output_role
                ),
                key=lambda identity: identity.value.encode("ascii"),
            )
        )
        if (
            result_mapping.consumer_connection_identities
            != expected_connections
            or result_mapping.export_mapping_identities != expected_exports
        ):
            raise ValueError(
                "result mapping fan-out differs from Workflow graph"
            )

    output_ordinals: dict[str, set[int]] = {}
    output_sources: dict[str, set[tuple[object, ...]]] = {}
    for export in root.export_mappings:
        producer_instance = instances[export.producer_task_instance_identity]
        producer_definition = cast(
            Any,
            definitions[producer_instance.task_definition_revision_identity],
        )
        producer_port = _port_by_role(
            producer_definition.output_ports,
            export.producer_output_role,
            "export producer output",
        )
        workflow_output = _port_by_role(
            root.output_ports,
            export.workflow_output_role,
            "Workflow output",
        )
        _validate_ordinal_within(
            export.producer_output_ordinal,
            producer_port.maximum_count,
            "export producer ordinal",
        )
        _validate_ordinal_within(
            export.workflow_output_ordinal,
            workflow_output.maximum_count,
            "Workflow output ordinal",
        )
        _require_port_compatibility(producer_port, workflow_output)
        _claim_ordinal(
            output_ordinals.setdefault(workflow_output.role, set()),
            export.workflow_output_ordinal,
            "Workflow output",
        )
        _claim_source_endpoint(
            output_sources.setdefault(workflow_output.role, set()),
            (
                "TASK_OUTPUT",
                producer_instance.identity,
                producer_port.identity,
                export.producer_output_ordinal,
            ),
            workflow_output,
            "Workflow output",
        )
    for port in root.output_ports:
        _validate_ordinal_coverage(
            output_ordinals.get(port.role, set()),
            port,
            "Workflow output",
        )

    contextual_ports: dict[
        WorkflowTaskPortDeclarationIdentity,
        tuple[WorkflowTaskPayloadContractIdentity, WorkflowTaskPortKind],
    ] = {}
    for port in root.input_ports:
        _retain_port_context(contextual_ports, port, port.kind)
    for port in root.output_ports:
        _retain_port_context(contextual_ports, port, port.kind)
    for instance in root.task_instances:
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        for port in definition.input_ports:
            _retain_port_context(contextual_ports, port, port.kind)
        for port in definition.output_ports:
            _retain_port_context(contextual_ports, port, port.kind)
    color_by_port = {
        binding.port_declaration_identity: binding
        for binding in plan.payload_color_bindings
    }
    if set(color_by_port) != set(contextual_ports):
        raise ValueError("payload color bindings do not cover exact plan ports")
    for port_identity, (payload_identity, kind) in contextual_ports.items():
        color_binding = color_by_port[port_identity]
        if (
            color_binding.payload_contract_identity != payload_identity
            or color_binding.port_kind != kind
        ):
            raise ValueError(
                "payload color binding differs from port declaration"
            )

    if plan.initial_marking_contract.workflow_input_port_identities != tuple(
        port.identity for port in root.input_ports
    ):
        raise ValueError("initial-marking ports differ from Workflow inputs")
    if plan.initial_marking_contract.payload_color_binding_identities != tuple(
        color_by_port[port.identity].identity for port in root.input_ports
    ):
        raise ValueError("initial-marking colors differ from Workflow inputs")

    cpn = cast(
        dict[str, Any],
        dict(
            _TYPED_JSON_DESERIALIZER.deserialize(
                plan.canonical_cpn_definition.canonical_bytes
            )
        ),
    )
    expected_transitions = []
    expected_places = []
    for place_kind, ports in (
        ("WORKFLOW_INPUT", root.input_ports),
        ("WORKFLOW_OUTPUT", root.output_ports),
    ):
        for port in ports:
            expected_places.append(
                {
                    "payload_color_binding_identity": color_by_port[
                        port.identity
                    ].identity.value,
                    "place_identity": _cpn_place_identity(
                        plan, place_kind, port, None
                    ).value,
                    "place_kind": place_kind,
                    "port_declaration_identity": port.identity.value,
                }
            )
    for instance in root.task_instances:
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        route_kind = (
            "PURE_ATOMIC"
            if type(definition) is WorkflowAtomicTaskDefinition
            else "WORKFLOW_BACKED"
        )
        transition_identity = _cpn_transition_identity(
            plan, instance.identity, definition
        )
        expected_transitions.append(
            {
                "route_kind": route_kind,
                "task_definition_revision_identity": (
                    definition.revision_identity.value
                ),
                "task_instance_identity": instance.identity.value,
                "transition_identity": transition_identity.value,
            }
        )
        for place_kind, ports in (
            ("TASK_INPUT", definition.input_ports),
            ("TASK_OUTPUT", definition.output_ports),
        ):
            for port in ports:
                expected_places.append(
                    {
                        "payload_color_binding_identity": color_by_port[
                            port.identity
                        ].identity.value,
                        "place_identity": _cpn_place_identity(
                            plan, place_kind, port, instance.identity
                        ).value,
                        "place_kind": place_kind,
                        "port_declaration_identity": port.identity.value,
                        "task_instance_identity": instance.identity.value,
                    }
                )
    expected_places.sort(
        key=lambda item: str(item["place_identity"]).encode("ascii")
    )
    if cpn["places"] != expected_places:
        raise ValueError("canonical CPN places differ from plan context")
    if cpn["transitions"] != expected_transitions:
        raise ValueError(
            "canonical CPN transitions differ from Task instance order"
        )
    place_ids = {item["place_identity"] for item in cpn["places"]}
    graph_arcs = {
        item["mapping_identity"]: item
        for item in cpn["arcs"]
        if "mapping_identity" in item
    }
    transition_ids = {
        item["transition_identity"] for item in cpn["transitions"]
    }
    cpn_color_ids = {
        item["payload_color_binding_identity"] for item in cpn["places"]
    }
    if cpn_color_ids != {
        binding.identity.value for binding in plan.payload_color_bindings
    }:
        raise ValueError("canonical CPN colors differ from plan bindings")
    expected_arcs: list[dict[str, str]] = []
    for graph_mapping in root.input_mappings:
        source_mapping = source_by_origin[graph_mapping.identity]
        expected_arcs.append(
            {
                "arc_kind": "WORKFLOW_INPUT_MAPPING",
                "mapping_identity": graph_mapping.identity.value,
                "source_place_identity": (
                    source_mapping.source_place_identity.value
                ),
                "target_place_identity": (
                    source_mapping.target_place_identity.value
                ),
            }
        )
    for instance in root.task_instances:
        definition = cast(
            Any, definitions[instance.task_definition_revision_identity]
        )
        transition = _cpn_transition_identity(
            plan, instance.identity, definition
        )
        for port in definition.input_ports:
            expected_arcs.append(
                {
                    "arc_kind": "TASK_ROUTE_INPUT",
                    "port_declaration_identity": port.identity.value,
                    "source_place_identity": _cpn_place_identity(
                        plan, "TASK_INPUT", port, instance.identity
                    ).value,
                    "target_transition_identity": transition.value,
                }
            )
        for port in definition.output_ports:
            expected_arcs.append(
                {
                    "arc_kind": "TASK_ROUTE_OUTPUT",
                    "port_declaration_identity": port.identity.value,
                    "source_transition_identity": transition.value,
                    "target_place_identity": _cpn_place_identity(
                        plan, "TASK_OUTPUT", port, instance.identity
                    ).value,
                }
            )
    for graph_mapping in root.connections:
        source_mapping = source_by_origin[graph_mapping.identity]
        expected_arcs.append(
            {
                "arc_kind": "TASK_CONNECTION",
                "mapping_identity": graph_mapping.identity.value,
                "source_place_identity": (
                    source_mapping.source_place_identity.value
                ),
                "target_place_identity": (
                    source_mapping.target_place_identity.value
                ),
            }
        )
    for export in root.export_mappings:
        producer_result = next(
            mapping
            for mapping in plan.result_mappings
            if export.identity in mapping.export_mapping_identities
        )
        workflow_output = _port_by_role(
            root.output_ports,
            export.workflow_output_role,
            "Workflow output",
        )
        expected_arcs.append(
            {
                "arc_kind": "WORKFLOW_EXPORT_MAPPING",
                "mapping_identity": export.identity.value,
                "source_place_identity": (
                    producer_result.source_place_identity.value
                ),
                "target_place_identity": _cpn_place_identity(
                    plan, "WORKFLOW_OUTPUT", workflow_output, None
                ).value,
            }
        )
    arc_ranks = {
        "WORKFLOW_INPUT_MAPPING": 0,
        "TASK_ROUTE_INPUT": 1,
        "TASK_ROUTE_OUTPUT": 2,
        "TASK_CONNECTION": 3,
        "WORKFLOW_EXPORT_MAPPING": 4,
    }
    expected_arcs.sort(key=lambda item: _cpn_arc_key(item, arc_ranks))
    if cpn["arcs"] != expected_arcs:
        raise ValueError("canonical CPN arcs differ from plan context")
    expected_initial_places = tuple(
        _cpn_place_identity(plan, "WORKFLOW_INPUT", port, None)
        for port in root.input_ports
    )
    if (
        plan.initial_marking_contract.workflow_input_place_identities
        != expected_initial_places
    ):
        raise ValueError("initial-marking places differ from CPN inputs")
    for source_mapping in plan.source_mappings:
        if (
            source_mapping.source_place_identity.value not in place_ids
            or source_mapping.target_place_identity.value not in place_ids
        ):
            raise ValueError(
                "source mapping references a place outside the CPN"
            )
        arc = graph_arcs.get(source_mapping.source_mapping_identity.value)
        if arc is None or (
            arc["source_place_identity"]
            != source_mapping.source_place_identity.value
            or arc["target_place_identity"]
            != source_mapping.target_place_identity.value
        ):
            raise ValueError(
                "source mapping endpoints differ from canonical CPN"
            )
    for result_mapping in plan.result_mappings:
        if result_mapping.source_place_identity.value not in place_ids:
            raise ValueError(
                "result mapping references a place outside the CPN"
            )
    for task_binding in all_bindings:
        if task_binding.cpn_transition_identity.value not in transition_ids:
            raise ValueError(
                "Task binding references a transition outside the CPN"
            )


def _cpn_place_identity(
    plan: WorkflowExecutionPlan,
    place_kind: str,
    port: WorkflowTaskPortDeclaration,
    task_instance_identity: WorkflowTaskInstanceIdentity | None,
) -> WorkflowCpnPlaceIdentity:
    return WorkflowCpnPlaceIdentity(
        content_identity_value(
            CPN_PLACE_PREFIX,
            cpn_place_identity_bytes(
                workflow_definition_revision_identity=(
                    plan.workflow_definition_revision_identity.value
                ),
                place_kind=place_kind,
                task_instance_identity=(
                    None
                    if task_instance_identity is None
                    else task_instance_identity.value
                ),
                port_declaration_identity=port.identity.value,
                contract_version=plan.contract_version,
            ),
        )
    )


def _cpn_transition_identity(
    plan: WorkflowExecutionPlan,
    task_instance_identity: WorkflowTaskInstanceIdentity,
    definition: WorkflowAtomicTaskDefinition | WorkflowDefinition,
) -> WorkflowCpnTransitionIdentity:
    route_kind = (
        "PURE_ATOMIC"
        if type(definition) is WorkflowAtomicTaskDefinition
        else "WORKFLOW_BACKED"
    )
    return WorkflowCpnTransitionIdentity(
        content_identity_value(
            CPN_TRANSITION_PREFIX,
            cpn_transition_identity_bytes(
                workflow_definition_revision_identity=(
                    plan.workflow_definition_revision_identity.value
                ),
                task_instance_identity=task_instance_identity.value,
                task_definition_revision_identity=(
                    definition.revision_identity.value
                ),
                route_kind=route_kind,
                contract_version=plan.contract_version,
            ),
        )
    )


def _port_by_role(
    ports: tuple[WorkflowTaskPortDeclaration, ...], role: str, label: str
) -> WorkflowTaskPortDeclaration:
    matches = tuple(port for port in ports if port.role == role)
    if len(matches) != 1:
        raise ValueError(f"{label} role is not exact")
    return matches[0]


def _validate_ordinal_within(
    ordinal: int, maximum_count: int, label: str
) -> None:
    if ordinal >= maximum_count:
        raise ValueError(f"{label} exceeds its declared cardinality")


def _claim_ordinal(ordinals: set[int], ordinal: int, label: str) -> None:
    if ordinal in ordinals:
        raise ValueError(f"{label} ordinal has more than one producer")
    ordinals.add(ordinal)


def _claim_source_endpoint(
    endpoints: set[tuple[object, ...]],
    endpoint: tuple[object, ...],
    target_port: WorkflowTaskPortDeclaration,
    label: str,
) -> None:
    if (
        endpoint in endpoints
        and not target_port.allow_repeated_payload_reference
    ):
        raise ValueError(f"{label} forbids repeated payload references")
    endpoints.add(endpoint)


def _validate_ordinal_coverage(
    ordinals: set[int],
    port: WorkflowTaskPortDeclaration,
    label: str,
) -> None:
    if (
        ordinals != set(range(len(ordinals)))
        or len(ordinals) < port.minimum_count
        or len(ordinals) > port.maximum_count
    ):
        raise ValueError(
            f"{label} ordinal coverage is not contiguous and within bounds"
        )


def _require_port_compatibility(
    source: WorkflowTaskPortDeclaration,
    target: WorkflowTaskPortDeclaration,
) -> None:
    if source.kind is not target.kind:
        raise ValueError("connected port kinds differ")
    if source.payload_contract.identity != target.payload_contract.identity:
        raise ValueError("connected payload contracts differ")


def _cpn_arc_key(
    item: dict[str, str], ranks: dict[str, int]
) -> tuple[int, bytes, bytes, bytes]:
    kind = item["arc_kind"]
    semantic = (
        item["mapping_identity"]
        if "mapping_identity" in item
        else item["port_declaration_identity"]
    )
    source = (
        item["source_place_identity"]
        if "source_place_identity" in item
        else item["source_transition_identity"]
    )
    target = (
        item["target_place_identity"]
        if "target_place_identity" in item
        else item["target_transition_identity"]
    )
    return (
        ranks[kind],
        semantic.encode("ascii"),
        source.encode("ascii"),
        target.encode("ascii"),
    )


def _retain_port_context(
    contexts: dict[
        WorkflowTaskPortDeclarationIdentity,
        tuple[WorkflowTaskPayloadContractIdentity, WorkflowTaskPortKind],
    ],
    port: Any,
    kind: WorkflowTaskPortKind,
) -> None:
    context = (port.payload_contract.identity, kind)
    prior = contexts.get(port.identity)
    if prior is not None and prior != context:
        raise ValueError("port declaration has conflicting contextual use")
    contexts[port.identity] = context


def _exact(value: object, expected: type[object], label: str) -> None:
    require_exact_type(value, expected, label)


def _checks(checks: tuple[tuple[object, type[object], str], ...]) -> None:
    for value, expected, label in checks:
        _exact(value, expected, label)


def _tuple(owner: object, name: str, expected: type[object]) -> None:
    require_exact_tuple(
        getattr(owner, name),
        item_type=expected,
        label=name,
        maximum=MAX_PLAN_ITEMS,
    )


def _values(values: tuple[Any, ...]) -> tuple[str, ...]:
    return tuple(item.value for item in values)


def _record_values(values: tuple[Any, ...]) -> tuple[str, ...]:
    return tuple(item.identity.value for item in values)


def _unique_values(values: tuple[Any, ...], label: str) -> None:
    require_unique(values, label, key=lambda item: item.value)


def _sorted_values(values: tuple[Any, ...], label: str) -> None:
    require_sorted(values, label, key=lambda item: item.value.encode("ascii"))


def _unique_records(values: tuple[Any, ...], label: str) -> None:
    require_unique(values, label, key=lambda item: item.identity.value)


def _sorted_records(values: tuple[Any, ...], label: str) -> None:
    require_sorted(
        values,
        label,
        key=lambda item: item.identity.value.encode("ascii"),
    )


def _derive(
    owner: object,
    identity_type: Callable[[str], object],
    prefix: str,
    semantic_bytes: bytes,
) -> None:
    object.__setattr__(
        owner,
        "identity",
        identity_type(content_identity_value(prefix, semantic_bytes)),
    )


__all__: tuple[str, ...] = ()
