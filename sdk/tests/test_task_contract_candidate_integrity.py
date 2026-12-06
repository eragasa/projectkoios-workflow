from __future__ import annotations

import copy
import inspect
import pickle
from importlib.metadata import requires
from pathlib import Path
from types import ModuleType

import projectkoios.workflow_sdk.child_run.creation as creation_module
import projectkoios.workflow_sdk.child_run.observation as observation_module
import projectkoios.workflow_sdk.child_run.structure as structure_module
import projectkoios.workflow_sdk.definitions as definition_module
import projectkoios.workflow_sdk.identities as identity_module
import projectkoios.workflow_sdk.payloads as payload_module
import projectkoios.workflow_sdk.source as source_module
import pytest
from projectkoios.workflow_sdk._candidate_no_pickle import CandidateNoPickle
from projectkoios.workflow_sdk.definitions import (
    WorkflowTaskPortKind,
    WorkflowTaskRouteKind,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowPayloadOwnerIdentity,
    WorkflowTaskDefinitionIdentity,
)

_FROZEN_ALPHA_IDENTITIES = {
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
}


def _public_local_classes(module: ModuleType) -> dict[str, type[object]]:
    module_name = module.__name__
    return {
        name: value
        for name, value in vars(module).items()
        if not name.startswith("_")
        and inspect.isclass(value)
        and value.__module__ == module_name
    }


def test_sdk_declares_exact_mothership_dependency_and_pinned_uv_source() -> None:
    declared = requires("projectkoios-workflow-sdk") or []
    assert "projectkoios==0.0.0" in declared

    source_pin = (
        'projectkoios = { git = "https://github.com/eragasa/projectkoios.git", '
        'rev = "eef4c16a32b8e2acc2ffef8724ea81cad4566c03" }'
    )
    sdk_pyproject = (Path(__file__).parents[1] / "pyproject.toml").read_text()
    assert source_pin in sdk_pyproject

    repository_pyproject = Path(__file__).parents[2] / "pyproject.toml"
    if repository_pyproject.exists():
        root_text = repository_pyproject.read_text()
        assert '"projectkoios==0.0.0"' in root_text
        assert source_pin in root_text


def test_every_unreleased_sdk_candidate_class_owns_no_pickle_boundary() -> None:
    candidate_identities = {
        name: value
        for name, value in _public_local_classes(identity_module).items()
        if name not in _FROZEN_ALPHA_IDENTITIES
    }
    candidate_payloads = {
        name: value
        for name, value in _public_local_classes(payload_module).items()
        if name
        in {
            "WorkflowDomainPayloadReference",
            "WorkflowTaskPayloadContract",
        }
    }
    candidate_definitions = {
        name: value
        for name, value in _public_local_classes(definition_module).items()
        if name not in {"WorkflowTaskPortKind", "WorkflowTaskRouteKind"}
    }
    candidate_sources = _public_local_classes(source_module)
    candidate_child_run = {
        **_public_local_classes(structure_module),
        **_public_local_classes(creation_module),
        **_public_local_classes(observation_module),
    }
    candidates = {
        **candidate_identities,
        **candidate_payloads,
        **candidate_definitions,
        **candidate_sources,
        **candidate_child_run,
    }
    assert candidates
    missing = {
        name
        for name, candidate_type in candidates.items()
        if not issubclass(candidate_type, CandidateNoPickle)
    }
    assert missing == set()


def test_candidate_pickle_fails_explicitly_while_frozen_alpha_is_unchanged() -> None:
    candidate = WorkflowTaskDefinitionIdentity("candidate")
    with pytest.raises(TypeError, match="does not support pickle.*canonical JSON"):
        pickle.dumps(candidate)
    with pytest.raises(TypeError, match="does not support pickle.*canonical JSON"):
        pickle.dumps(candidate, protocol=pickle.HIGHEST_PROTOCOL)
    for candidate_enum in (
        WorkflowTaskPortKind.OWNER_VALUE,
        WorkflowTaskRouteKind.PURE_ATOMIC,
    ):
        with pytest.raises(TypeError, match="does not support pickle.*canonical JSON"):
            pickle.dumps(candidate_enum)
    assert copy.copy(candidate) is candidate
    assert copy.deepcopy(candidate) is candidate

    frozen_alpha = WorkflowPayloadOwnerIdentity("owner")
    assert pickle.loads(pickle.dumps(frozen_alpha)) == frozen_alpha
