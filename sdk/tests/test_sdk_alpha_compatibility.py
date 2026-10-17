from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tomllib
from pathlib import Path
from typing import Any, cast

import projectkoios.workflow_sdk as sdk_root
import projectkoios.workflow_sdk.identities as identities_module
import projectkoios.workflow_sdk.payloads as payloads_module
from projectkoios.workflow_sdk.firing import (
    WorkflowFirerDescriptor,
    WorkflowFiringBounds,
    WorkflowFiringFailed,
    WorkflowFiringRejected,
    WorkflowFiringRequest,
    WorkflowFiringSucceeded,
    WorkflowOccurrenceContext,
    WorkflowTransitionFirerBinding,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowDefinitionIdentity,
    WorkflowFirerIdentity,
    WorkflowFirerImplementationIdentity,
    WorkflowIntegrationIdentity,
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
from projectkoios.workflow_sdk.integration import WorkflowIntegrationManifest
from projectkoios.workflow_sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow_sdk.serialization import (
    WorkflowFirerDescriptorJsonCodec,
    WorkflowFiringRequestJsonCodec,
    WorkflowFiringResultJsonCodec,
    WorkflowIntegrationManifestJsonCodec,
    WorkflowTransitionFirerBindingJsonCodec,
)

_SDK_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_PATH = _SDK_ROOT / "tests" / "fixtures" / "workflow_sdk_0_1_0a1_vectors.json"


def _fixture() -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads(_FIXTURE_PATH.read_text(encoding="utf-8")),
    )


def _frozen_source_repository() -> Path:
    candidate = _SDK_ROOT.parent
    if (candidate / ".git").exists():
        return candidate
    configured = os.environ.get("WORKFLOW_FROZEN_SOURCE_REPOSITORY")
    if configured is None:
        raise AssertionError(
            "WORKFLOW_FROZEN_SOURCE_REPOSITORY is required outside a Git checkout"
        )
    repository = Path(configured)
    if not (repository / ".git").exists():
        raise AssertionError(
            "configured frozen-source repository is not a Git checkout"
        )
    return repository


def _contract(role: str, fixture: dict[str, Any]) -> WorkflowPayloadContract:
    descriptor = fixture["descriptor"]
    return WorkflowPayloadContract(
        role=role,
        owner_identity=WorkflowPayloadOwnerIdentity(
            descriptor["contract_owner_identity"]
        ),
        payload_type_identity=WorkflowPayloadTypeIdentity(f"payload:{role}"),
        schema_identity=WorkflowPayloadSchemaIdentity(f"schema:{role}:1"),
        codec_identity=WorkflowPayloadCodecIdentity(f"codec:{role}:1"),
        representation_identity=WorkflowPayloadRepresentationIdentity(
            descriptor["contract_representation_identity"]
        ),
        media_type=descriptor["contract_media_type"],
        maximum_byte_length=descriptor["contract_maximum_byte_length"],
    )


def _payload(
    contract: WorkflowPayloadContract,
    text: str,
) -> WorkflowInlinePayload:
    value = text.encode("utf-8")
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


def _frozen_values() -> tuple[tuple[str, object, Any], ...]:
    fixture = _fixture()
    descriptor_data = fixture["descriptor"]
    bounds = descriptor_data["bounds"]
    descriptor = WorkflowFirerDescriptor(
        identity=WorkflowFirerIdentity(descriptor_data["identity"]),
        implementation_identity=WorkflowFirerImplementationIdentity(
            descriptor_data["implementation_identity"]
        ),
        input_contracts=(_contract(descriptor_data["input_role"], fixture),),
        output_contracts=(_contract(descriptor_data["output_role"], fixture),),
        evidence_contracts=(_contract(descriptor_data["evidence_role"], fixture),),
        bounds=WorkflowFiringBounds(**bounds),
    )
    context_data = fixture["context"]
    context = WorkflowOccurrenceContext(
        definition_identity=WorkflowDefinitionIdentity(
            context_data["definition_identity"]
        ),
        net_instance_identity=WorkflowNetInstanceIdentity(
            context_data["net_instance_identity"]
        ),
        transition_identity=WorkflowTransitionIdentity(
            context_data["transition_identity"]
        ),
        predecessor_marking_identity=WorkflowMarkingIdentity(
            context_data["predecessor_marking_identity"]
        ),
        predecessor_revision=context_data["predecessor_revision"],
        selected_binding_sha256=context_data["selected_binding_sha256"],
        occurrence_identity=WorkflowOccurrenceIdentity(
            context_data["occurrence_identity"]
        ),
        attempt_identity=WorkflowAttemptIdentity(context_data["attempt_identity"]),
        attempt_ordinal=context_data["attempt_ordinal"],
    )
    binding = WorkflowTransitionFirerBinding(
        definition_identity=context.definition_identity,
        transition_identity=context.transition_identity,
        firer_identity=descriptor.identity,
        input_roles=(descriptor_data["input_role"],),
        output_roles=(descriptor_data["output_role"],),
        binding_version=fixture["binding_version"],
    )
    request = WorkflowFiringRequest(
        context=context,
        binding_identity=binding.identity,
        firer_identity=descriptor.identity,
        inputs=(
            _payload(
                descriptor.input_contracts[0],
                fixture["request_payload_utf8"],
            ),
        ),
    )
    succeeded = WorkflowFiringSucceeded(
        request_identity=request.identity,
        occurrence_identity=context.occurrence_identity,
        attempt_identity=context.attempt_identity,
        firer_identity=request.firer_identity,
        outputs=(
            _payload(
                descriptor.output_contracts[0],
                fixture["result_payload_utf8"],
            ),
        ),
        evidence=(
            _payload(
                descriptor.evidence_contracts[0],
                fixture["evidence_payload_utf8"],
            ),
        ),
    )
    rejected = WorkflowFiringRejected(
        request_identity=request.identity,
        occurrence_identity=context.occurrence_identity,
        attempt_identity=context.attempt_identity,
        firer_identity=request.firer_identity,
        reason_codes=(fixture["rejected_reason"],),
        evidence=(),
    )
    failed = WorkflowFiringFailed(
        request_identity=request.identity,
        occurrence_identity=context.occurrence_identity,
        attempt_identity=context.attempt_identity,
        firer_identity=request.firer_identity,
        failure_codes=(fixture["failed_reason"],),
        evidence=(),
    )
    manifest_data = fixture["manifest"]
    manifest = WorkflowIntegrationManifest(
        integration_identity=WorkflowIntegrationIdentity(
            manifest_data["integration_identity"]
        ),
        package_name=manifest_data["package_name"],
        package_version=manifest_data["package_version"],
        distribution_sha256=manifest_data["distribution_sha256"],
        sdk_contract_version=fixture["sdk_contract_version"],
        firer_descriptors=(descriptor,),
    )
    return (
        ("firer_descriptor", descriptor, WorkflowFirerDescriptorJsonCodec()),
        ("transition_binding", binding, WorkflowTransitionFirerBindingJsonCodec()),
        ("firing_request", request, WorkflowFiringRequestJsonCodec()),
        ("firing_succeeded", succeeded, WorkflowFiringResultJsonCodec()),
        ("firing_rejected", rejected, WorkflowFiringResultJsonCodec()),
        ("firing_failed", failed, WorkflowFiringResultJsonCodec()),
        ("integration_manifest", manifest, WorkflowIntegrationManifestJsonCodec()),
    )


def test_frozen_alpha_source_manifest_matches_accepted_revision() -> None:
    fixture = _fixture()
    frozen = cast(dict[str, Any], fixture["frozen_source"])
    revision = cast(str, frozen["revision"])
    expected_hashes = cast(dict[str, str], frozen["sha256"])
    assert revision == "a103687d472ff37d367c150ef565b01d4df23e4a"
    assert (
        expected_hashes["sdk/tests/test_sdk_alpha.py"]
        == fixture["frozen_test_source_sha256"]
    )
    repository = _frozen_source_repository()
    for path, expected_sha256 in expected_hashes.items():
        content = subprocess.check_output(
            ["git", "-C", str(repository), "show", f"{revision}:{path}"]
        )
        assert hashlib.sha256(content).hexdigest() == expected_sha256


def test_candidate_distribution_keeps_frozen_alpha_root_contract() -> None:
    pyproject = tomllib.loads(
        (_SDK_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    assert pyproject["project"]["version"] == "0.2.0a1"
    assert sdk_root.WORKFLOW_SDK_VERSION == "0.1.0a1"
    assert sdk_root.__all__ == [
        "WORKFLOW_SDK_CONTRACT_ID",
        "WORKFLOW_SDK_VERSION",
    ]


def test_candidate_types_are_not_promoted_into_frozen_module_exports() -> None:
    assert "WorkflowTaskPayloadContractIdentity" not in identities_module.__all__
    assert "WorkflowDomainPayloadReferenceIdentity" not in identities_module.__all__
    assert "WorkflowTaskPayloadContract" not in payloads_module.__all__
    assert "WorkflowDomainPayloadReference" not in payloads_module.__all__


def test_all_frozen_canonical_vectors_remain_byte_identical() -> None:
    expectations = _fixture()["vectors"]
    for name, value, codec in _frozen_values():
        encoded: bytes = codec.encode(value)
        assert len(encoded) == expectations[name]["byte_length"]
        assert hashlib.sha256(encoded).hexdigest() == expectations[name]["sha256"]
        reconstructed = codec.decode(encoded)
        assert reconstructed == value
        assert codec.encode(reconstructed) == encoded
