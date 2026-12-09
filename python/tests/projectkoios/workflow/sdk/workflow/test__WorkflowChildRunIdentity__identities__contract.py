from __future__ import annotations

from dataclasses import fields

import pytest

import projectkoios.workflow.sdk as sdk_root
import projectkoios.workflow.sdk.identities as frozen_identities
from projectkoios.workflow.sdk.workflow import identities

_NOMINAL_NAMES = (
    "WorkflowRunIdentity",
    "WorkflowSubjectIdentity",
    "WorkflowChildCreatorAuthorityIdentity",
    "WorkflowChildCreatorImplementationIdentity",
    "WorkflowChildRegistryObserverAuthorityIdentity",
    "WorkflowChildRegistrySourceIdentity",
    "WorkflowChildRegistrySnapshotIdentity",
    "WorkflowRetainedObservationReferenceIdentity",
    "WorkflowAdmissionProvenanceIdentity",
    "WorkflowAdmissionEvidenceIdentity",
)
_CONTENT_PREFIXES = {
    "WorkflowTaskInvocationIdentity": "projectkoios.workflow.task-invocation:1:",
    "WorkflowTaskOccurrenceIdentity": "projectkoios.workflow.task-occurrence:1:",
    "WorkflowChildRunTargetIdentity": "projectkoios.workflow.child-run-target:1:",
    "WorkflowChildRunCreationRequestIdentity": (
        "projectkoios.workflow.child-run-creation-request:1:"
    ),
    "WorkflowChildRunCreationDispatchIdentity": (
        "projectkoios.workflow.child-run-creation-dispatch:1:"
    ),
    "WorkflowChildInputAdmissionIdentity": (
        "projectkoios.workflow.child-input-admission:1:"
    ),
    "WorkflowChildCreatorDeploymentBindingIdentity": (
        "projectkoios.workflow.child-creator-deployment-binding:1:"
    ),
    "WorkflowChildRunExportDeclarationIdentity": (
        "projectkoios.workflow.child-run-export-declaration:1:"
    ),
    "WorkflowChildRunRuntimeRelationIdentity": (
        "projectkoios.workflow.child-run-runtime-relation:1:"
    ),
    "WorkflowChildRunConflictObservationIdentity": (
        "projectkoios.workflow.child-run-conflict-observation:1:"
    ),
    "WorkflowChildRunCreateCommandIdentity": (
        "projectkoios.workflow.child-run-create-command:1:"
    ),
    "WorkflowChildRunCreateResultIdentity": (
        "projectkoios.workflow.child-run-create-result:1:"
    ),
    "WorkflowChildRunObserveQueryIdentity": (
        "projectkoios.workflow.child-run-observe-query:1:"
    ),
    "WorkflowChildRunObserveResultIdentity": (
        "projectkoios.workflow.child-run-observe-result:1:"
    ),
}


def test_slice_4_identity_types_are_nominal_exact_and_private() -> None:
    values = []
    for name in _NOMINAL_NAMES:
        identity_type = getattr(identities, name)
        assert [item.name for item in fields(identity_type)] == ["value"]
        values.append(identity_type("same"))
        assert name not in frozen_identities.__all__
        assert not hasattr(sdk_root, name)
        for invalid in (
            "",
            " spaced",
            "../path",
            "a/b",
            "a\\b",
            "a\x00b",
            "a\nb",
            "é",
            True,
        ):
            with pytest.raises((TypeError, ValueError)):
                identity_type(invalid)
        with pytest.raises(ValueError):
            identity_type("a" * 513)
    assert len(set(values)) == len(values)


def test_slice_4_content_identity_profiles_are_exact_and_private() -> None:
    for name, prefix in _CONTENT_PREFIXES.items():
        identity_type = getattr(identities, name)
        value = identity_type(prefix + "a" * 64)
        assert type(value) is identity_type
        assert value.value == prefix + "a" * 64
        assert [item.name for item in fields(identity_type)] == ["value"]
        assert name not in frozen_identities.__all__
        assert not hasattr(sdk_root, name)
        for invalid in (
            prefix + "A" * 64,
            prefix + "a" * 63,
            "wrong:" + "a" * 64,
            prefix + "a" * 63 + "\x00",
            7,
            True,
        ):
            with pytest.raises((TypeError, ValueError)):
                identity_type(invalid)


def test_existing_identity_all_remains_frozen() -> None:
    assert frozen_identities.__all__ == [
        "WorkflowAttemptIdentity",
        "WorkflowDefinitionIdentity",
        "WorkflowFirerIdentity",
        "WorkflowFirerImplementationIdentity",
        "WorkflowFiringRequestIdentity",
        "WorkflowFiringResultIdentity",
        "WorkflowIntegrationIdentity",
        "WorkflowIntegrationManifestIdentity",
        "WorkflowMarkingIdentity",
        "WorkflowNetInstanceIdentity",
        "WorkflowOccurrenceIdentity",
        "WorkflowPayloadCodecIdentity",
        "WorkflowPayloadOwnerIdentity",
        "WorkflowPayloadRepresentationIdentity",
        "WorkflowPayloadSchemaIdentity",
        "WorkflowPayloadTypeIdentity",
        "WorkflowTransitionBindingIdentity",
        "WorkflowTransitionIdentity",
    ]
