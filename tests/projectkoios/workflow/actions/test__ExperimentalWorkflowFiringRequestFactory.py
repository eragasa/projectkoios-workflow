from __future__ import annotations

import hashlib
import inspect
from dataclasses import replace

import pytest
from projectkoios.petrinet.cpn.binding.selector.version import (
    CpnBindingSelectorVersion,
)
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnSelectionPolicy,
)
from projectkoios.petrinet.cpn.enablement.result.identity import (
    CpnEnablementResultContentIdentity,
)
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.expression.evaluator.version import (
    CpnExpressionEvaluatorVersion,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnBindingAssignment,
)
from projectkoios.petrinet.cpn.ordering.policy.version import (
    CpnOrderingPolicyVersion,
)
from projectkoios.petrinet.cpn.selection.result.record import (
    CpnSelectionOutcomeKind,
    CpnSelectionResult,
)
from projectkoios.petrinet.cpn.transition.enabler.version import (
    CpnTransitionEnablerVersion,
)
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.values import (
    CpnValue,
    CpnValueKind,
)
from projectkoios.workflow.actions import (
    ExperimentalWorkflowFiringRequestCoordinates,
    ExperimentalWorkflowFiringRequestFactory,
    ExperimentalWorkflowSelectedBindingEncoder,
    ExperimentalWorkflowSelectedBindingEvidence,
    ExperimentalWorkflowSelectedBindingEvidenceIdentity,
    ExperimentalWorkflowSelectedBindingRepresentationProfileIdentity,
)
from projectkoios.workflow_sdk.firing import (
    WorkflowFirerDescriptor,
    WorkflowFiringBounds,
    WorkflowFiringRequest,
    WorkflowTransitionFirerBinding,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowDefinitionIdentity,
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowMarkingIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
    WorkflowTransitionIdentity,
)
from projectkoios.workflow_sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow_sdk.serialization import (
    WorkflowFiringRequestJsonCodec,
)


def _contract(role: str, maximum: int = 128) -> WorkflowPayloadContract:
    return WorkflowPayloadContract(
        role=role,
        owner_identity=WorkflowPayloadOwnerIdentity("fixture.owner"),
        payload_type_identity=WorkflowPayloadTypeIdentity(f"fixture.{role}"),
        schema_identity=WorkflowPayloadSchemaIdentity(f"fixture.{role}:1"),
        codec_identity=WorkflowPayloadCodecIdentity(f"fixture.{role}-json:1"),
        representation_identity=WorkflowPayloadRepresentationIdentity(
            "canonical-json:1"
        ),
        media_type=f"application/vnd.fixture.{role}.v1+json",
        maximum_byte_length=maximum,
    )


def _descriptor() -> WorkflowFirerDescriptor:
    return WorkflowFirerDescriptor(
        identity=WorkflowFirerIdentity("fixture.firer"),
        implementation_identity=WorkflowFirerImplementationIdentity(
            "fixture.firer:1"
        ),
        input_contracts=(_contract("projection_request"),),
        output_contracts=(_contract("artifact_set_identity", 256),),
        evidence_contracts=(_contract("artifact_set", 1024),),
        bounds=WorkflowFiringBounds(
            maximum_input_count=1,
            maximum_output_count=1,
            maximum_evidence_count=1,
            maximum_input_bytes=128,
            maximum_output_bytes=256,
            maximum_total_bytes=1280,
            maximum_reason_count=1,
        ),
    )


def _transition_binding(
    descriptor: WorkflowFirerDescriptor,
) -> WorkflowTransitionFirerBinding:
    return WorkflowTransitionFirerBinding(
        definition_identity=WorkflowDefinitionIdentity("fixture.definition"),
        transition_identity=WorkflowTransitionIdentity("fixture.transition"),
        firer_identity=descriptor.identity,
        input_roles=("projection_request",),
        output_roles=("artifact_set_identity",),
        binding_version="fixture.1",
    )


def _selected_binding(
    *,
    count: int = 7,
    label_kind: CpnValueKind = CpnValueKind.STRING,
    label: str | int = "alpha",
    reverse: bool = False,
) -> CpnBinding:
    assignments = (
        CpnBindingAssignment(
            variable_identity=CpnBindingVariableName("count"),
            value=CpnValue(
                kind=CpnValueKind.INTEGER,
                value=count,
            ),
        ),
        CpnBindingAssignment(
            variable_identity=CpnBindingVariableName("label"),
            value=CpnValue(kind=label_kind, value=label),
        ),
    )
    return CpnBinding(
        transition_identity=CpnTransitionIdentifier("fixture.transition"),
        assignments=tuple(reversed(assignments)) if reverse else assignments,
    )


def _selected_binding_evidence(
    binding: CpnBinding | None = None,
) -> ExperimentalWorkflowSelectedBindingEvidence:
    selected_binding = binding or _selected_binding()
    ordering_identity = CpnOrderingPolicyVersion("fixture.ordering")
    enablement = CpnEnablementResult(
        identity=CpnEnablementResultContentIdentity("1" * 64),
        definition_identity=CpnDefinitionIdentifier("fixture.definition"),
        selection_policy=CpnSelectionPolicy.DETERMINISTIC_ONLY,
        marking_identity=CpnMarkingIdentifier("fixture.marking"),
        expression_evaluator_identity=CpnExpressionEvaluatorVersion(
            "fixture.expression"
        ),
        ordering_policy_identity=ordering_identity,
        transition_enabler_identity=CpnTransitionEnablerVersion(
            "fixture.enabler"
        ),
        enabled_bindings=(selected_binding,),
    )
    selection = CpnSelectionResult(
        enablement_result_identity=enablement.identity,
        selector_identity=CpnBindingSelectorVersion("fixture.selector"),
        ordering_policy_identity=ordering_identity,
        outcome=CpnSelectionOutcomeKind.SELECTED,
        selected_binding=selected_binding,
    )
    return ExperimentalWorkflowSelectedBindingEvidence(
        enablement_result=enablement,
        selection_result=selection,
    )


def _coordinates(
    predecessor_revision: int = 7,
) -> ExperimentalWorkflowFiringRequestCoordinates:
    return ExperimentalWorkflowFiringRequestCoordinates(
        net_instance_identity=WorkflowNetInstanceIdentity("fixture.net"),
        predecessor_marking_identity=WorkflowMarkingIdentity("fixture.marking"),
        predecessor_revision=predecessor_revision,
        occurrence_identity=WorkflowOccurrenceIdentity("fixture.occurrence"),
        attempt_identity=WorkflowAttemptIdentity("fixture.attempt"),
        attempt_ordinal=0,
    )


def _input(
    contract: WorkflowPayloadContract,
    *,
    role: str | None = None,
    codec_identity: WorkflowPayloadCodecIdentity | None = None,
    payload: bytes = b"{}",
) -> WorkflowInlinePayload:
    return WorkflowInlinePayload(
        role=role or contract.role,
        owner_identity=contract.owner_identity,
        payload_type_identity=contract.payload_type_identity,
        schema_identity=contract.schema_identity,
        codec_identity=codec_identity or contract.codec_identity,
        representation_identity=contract.representation_identity,
        media_type=contract.media_type,
        payload=payload,
        byte_length=len(payload),
        payload_sha256=hashlib.sha256(payload).hexdigest(),
    )


def _factory_request(
    *,
    selected_binding_evidence: (
        ExperimentalWorkflowSelectedBindingEvidence | None
    ) = None,
    coordinates: ExperimentalWorkflowFiringRequestCoordinates | None = None,
    inputs: tuple[WorkflowInlinePayload, ...] | None = None,
) -> WorkflowFiringRequest:
    descriptor = _descriptor()
    transition_binding = _transition_binding(descriptor)
    return ExperimentalWorkflowFiringRequestFactory().execute(
        transition_binding=transition_binding,
        firer_descriptor=descriptor,
        selected_binding_evidence=(
            selected_binding_evidence or _selected_binding_evidence()
        ),
        coordinates=coordinates or _coordinates(),
        inputs=(
            inputs
            if inputs is not None
            else (_input(descriptor.input_contracts[0]),)
        ),
    )


def test_selected_binding_encoder_is_exact_ordered_and_type_tagged() -> None:
    encoder = ExperimentalWorkflowSelectedBindingEncoder()
    binding = _selected_binding()

    payload = encoder.encode(binding)

    assert payload == (
        b'{"assignments":[{"kind":"integer","value":"7",'
        b'"variable_identity":"count"},{"kind":"string","value":"alpha",'
        b'"variable_identity":"label"}],"schema_identity":'
        b'"projectkoios.workflow.experimental-selected-binding:1",'
        b'"transition_identity":"fixture.transition"}'
    )
    assert encoder.sha256(binding) == hashlib.sha256(payload).hexdigest()
    assert encoder.profile_identity == (
        "projectkoios.workflow.experimental-selected-binding-canonical-json:1"
    )


def test_selected_binding_digest_changes_with_order_kind_or_value() -> None:
    encoder = ExperimentalWorkflowSelectedBindingEncoder()
    original = encoder.sha256(_selected_binding())

    assert encoder.sha256(_selected_binding(reverse=True)) != original
    assert encoder.sha256(_selected_binding(count=8)) != original
    assert (
        encoder.sha256(
            _selected_binding(
                label_kind=CpnValueKind.INTEGER,
                label=1,
            )
        )
        != original
    )


def test_selected_binding_evidence_closes_selection_profile_and_bytes() -> None:
    binding = _selected_binding()
    first = _selected_binding_evidence(binding)
    replay = _selected_binding_evidence(binding)

    assert first == replay
    assert first.identity == replay.identity
    assert first.selected_binding == binding
    assert first.selection_result.selected_binding == binding
    assert first.profile_identity.value == (
        "projectkoios.workflow.experimental-selected-binding-canonical-json:1"
    )
    assert first.selected_binding_bytes == (
        ExperimentalWorkflowSelectedBindingEncoder().encode(binding)
    )
    assert (
        first.selected_binding_sha256
        == hashlib.sha256(first.selected_binding_bytes).hexdigest()
    )


def test_selected_binding_evidence_rejects_nonselected_or_absent_binding() -> (
    None
):
    evidence = _selected_binding_evidence()
    empty_selection = replace(
        evidence.selection_result,
        outcome=CpnSelectionOutcomeKind.EMPTY,
        selected_binding=None,
    )
    changed_selection = replace(
        evidence.selection_result,
        selected_binding=_selected_binding(count=8),
    )

    with pytest.raises(ValueError, match="selected result"):
        ExperimentalWorkflowSelectedBindingEvidence(
            enablement_result=evidence.enablement_result,
            selection_result=empty_selection,
        )
    with pytest.raises(ValueError, match="absent from enablement"):
        ExperimentalWorkflowSelectedBindingEvidence(
            enablement_result=evidence.enablement_result,
            selection_result=changed_selection,
        )


def test_selected_binding_evidence_identities_are_nominal_and_strict() -> None:
    with pytest.raises(TypeError):
        ExperimentalWorkflowSelectedBindingRepresentationProfileIdentity(  # type: ignore[arg-type]
            1
        )
    with pytest.raises(ValueError):
        ExperimentalWorkflowSelectedBindingRepresentationProfileIdentity("")
    with pytest.raises(ValueError):
        ExperimentalWorkflowSelectedBindingEvidenceIdentity("A" * 64)


def test_selected_binding_evidence_rejects_changed_enablement_link() -> None:
    evidence = _selected_binding_evidence()
    changed_selection = replace(
        evidence.selection_result,
        enablement_result_identity=CpnEnablementResultContentIdentity("2" * 64),
    )

    with pytest.raises(ValueError, match="differs from enablement"):
        ExperimentalWorkflowSelectedBindingEvidence(
            enablement_result=evidence.enablement_result,
            selection_result=changed_selection,
        )


def test_selected_binding_evidence_rejects_changed_ordering_policy() -> None:
    evidence = _selected_binding_evidence()
    changed_selection = replace(
        evidence.selection_result,
        ordering_policy_identity=CpnOrderingPolicyVersion("other.ordering"),
    )

    with pytest.raises(ValueError, match="ordering differs"):
        ExperimentalWorkflowSelectedBindingEvidence(
            enablement_result=evidence.enablement_result,
            selection_result=changed_selection,
        )


def test_factory_revalidates_selected_binding_evidence() -> None:
    evidence = _selected_binding_evidence()
    object.__setattr__(
        evidence,
        "profile_identity",
        ExperimentalWorkflowSelectedBindingRepresentationProfileIdentity(
            "substituted.profile:1"
        ),
    )

    with pytest.raises(ValueError, match="differs after validation"):
        _factory_request(selected_binding_evidence=evidence)


def test_factory_derives_context_digest_and_canonical_sdk_request() -> None:
    selected_binding = _selected_binding()
    evidence = _selected_binding_evidence(selected_binding)
    request = _factory_request(selected_binding_evidence=evidence)

    assert request.context.selected_binding_sha256 == (
        ExperimentalWorkflowSelectedBindingEncoder().sha256(selected_binding)
    )
    assert request.context.definition_identity.value == "fixture.definition"
    assert request.context.transition_identity.value == "fixture.transition"
    assert (
        request.binding_identity == _transition_binding(_descriptor()).identity
    )
    codec = WorkflowFiringRequestJsonCodec()
    assert codec.decode(codec.encode(request)) == request
    signature = inspect.signature(
        ExperimentalWorkflowFiringRequestFactory.execute
    )
    assert "selected_binding_sha256" not in signature.parameters
    assert "selected_binding" not in signature.parameters


def test_factory_rejects_selected_binding_for_another_transition() -> None:
    selected = _selected_binding()
    wrong = CpnBinding(
        transition_identity=CpnTransitionIdentifier("other"),
        assignments=selected.assignments,
    )

    with pytest.raises(ValueError, match="wrong transition"):
        _factory_request(
            selected_binding_evidence=_selected_binding_evidence(wrong)
        )


def test_factory_rejects_wrong_selected_definition_or_predecessor() -> None:
    evidence = _selected_binding_evidence()
    wrong_definition = ExperimentalWorkflowSelectedBindingEvidence(
        enablement_result=replace(
            evidence.enablement_result,
            definition_identity=CpnDefinitionIdentifier("other"),
        ),
        selection_result=evidence.selection_result,
    )
    wrong_predecessor = ExperimentalWorkflowSelectedBindingEvidence(
        enablement_result=replace(
            evidence.enablement_result,
            marking_identity=CpnMarkingIdentifier("other"),
        ),
        selection_result=evidence.selection_result,
    )

    with pytest.raises(ValueError, match="wrong definition"):
        _factory_request(selected_binding_evidence=wrong_definition)
    with pytest.raises(ValueError, match="wrong predecessor marking"):
        _factory_request(selected_binding_evidence=wrong_predecessor)


def test_factory_rejects_wrong_input_role_codec_or_bound() -> None:
    descriptor = _descriptor()
    contract = descriptor.input_contracts[0]
    wrong_codec = WorkflowPayloadCodecIdentity("fixture.wrong-codec:1")
    for value in (
        _input(contract, role="wrong_role"),
        _input(contract, codec_identity=wrong_codec),
    ):
        with pytest.raises(ValueError, match="metadata differs"):
            _factory_request(inputs=(value,))

    with pytest.raises(ValueError, match="contract byte bound"):
        _factory_request(inputs=(_input(contract, payload=b"x" * 129),))


def test_predecessor_change_cannot_reuse_the_same_request_identity() -> None:
    selected = _selected_binding()
    evidence = _selected_binding_evidence(selected)
    first = _factory_request(
        selected_binding_evidence=evidence,
        coordinates=_coordinates(predecessor_revision=7),
    )
    stale = _factory_request(
        selected_binding_evidence=evidence,
        coordinates=_coordinates(predecessor_revision=8),
    )

    assert first.context.selected_binding_sha256 == (
        stale.context.selected_binding_sha256
    )
    assert first.context.predecessor_revision == 7
    assert stale.context.predecessor_revision == 8
    assert first.identity != stale.identity


def test_encoder_rejects_oversized_values_and_identities() -> None:
    oversized_string = CpnBinding(
        transition_identity=CpnTransitionIdentifier("fixture.transition"),
        assignments=(
            CpnBindingAssignment(
                variable_identity=CpnBindingVariableName("value"),
                value=CpnValue(
                    CpnValueKind.STRING,
                    "x" * 4097,
                ),
            ),
        ),
    )
    oversized_identity = CpnBinding(
        transition_identity=CpnTransitionIdentifier("x" * 513),
        assignments=(),
    )

    encoder = ExperimentalWorkflowSelectedBindingEncoder()
    with pytest.raises(ValueError, match="4096 UTF-8 bytes"):
        encoder.encode(oversized_string)
    with pytest.raises(ValueError, match="512 UTF-8 bytes"):
        encoder.encode(oversized_identity)


def test_factory_and_encoder_are_non_subclassable() -> None:
    with pytest.raises(TypeError, match="not subclassable"):

        class _InvalidFactory(ExperimentalWorkflowFiringRequestFactory):
            pass

    with pytest.raises(TypeError, match="not subclassable"):

        class _InvalidEncoder(ExperimentalWorkflowSelectedBindingEncoder):
            pass
