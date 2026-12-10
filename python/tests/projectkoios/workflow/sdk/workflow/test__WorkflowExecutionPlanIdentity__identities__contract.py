from __future__ import annotations

from collections.abc import Callable
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

import projectkoios.workflow.sdk as sdk
import projectkoios.workflow.sdk.identities as frozen_identities
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowChildPlanBindingIdentity,
    WorkflowChildPlanDeploymentBindingIdentity,
    WorkflowCompilerDescriptorIdentity,
    WorkflowCompilerIdentity,
    WorkflowCpnExecutionProfileIdentity,
    WorkflowCpnPlaceIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowCpnTransitionIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionBindingsClosureIdentity,
    WorkflowExecutionBindingsIdentity,
    WorkflowExecutionPlanClosureIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowInitialMarkingContractIdentity,
    WorkflowPayloadColorBindingIdentity,
    WorkflowPureTaskDeploymentBindingIdentity,
    WorkflowTaskImplementationBindingIdentity,
    WorkflowTaskResultMappingIdentity,
    WorkflowTaskSourceMappingIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

_NOMINAL: tuple[Callable[[str], Any], ...] = (
    WorkflowCompilerIdentity,
    WorkflowCpnProfileComponentIdentity,
    WorkflowDeploymentIdentity,
    WorkflowWorkerEnvironmentIdentity,
)
_CONTENT: tuple[tuple[Callable[[str], Any], str], ...] = (
    (
        WorkflowCompilerDescriptorIdentity,
        "projectkoios.workflow.compiler-descriptor:1:",
    ),
    (
        WorkflowCpnExecutionProfileIdentity,
        "projectkoios.workflow.cpn-execution-profile:1:",
    ),
    (WorkflowCpnPlaceIdentity, "projectkoios.workflow.cpn-place:1:"),
    (WorkflowCpnTransitionIdentity, "projectkoios.workflow.cpn-transition:1:"),
    (
        WorkflowCanonicalCpnDefinitionIdentity,
        "projectkoios.workflow.canonical-cpn-definition:1:",
    ),
    (
        WorkflowInitialMarkingContractIdentity,
        "projectkoios.workflow.initial-marking-contract:1:",
    ),
    (
        WorkflowPayloadColorBindingIdentity,
        "projectkoios.workflow.payload-color-binding:1:",
    ),
    (
        WorkflowTaskSourceMappingIdentity,
        "projectkoios.workflow.task-source-mapping:1:",
    ),
    (
        WorkflowTaskResultMappingIdentity,
        "projectkoios.workflow.task-result-mapping:1:",
    ),
    (
        WorkflowTaskImplementationBindingIdentity,
        "projectkoios.workflow.task-implementation-binding:1:",
    ),
    (
        WorkflowChildPlanBindingIdentity,
        "projectkoios.workflow.child-plan-binding:1:",
    ),
    (
        WorkflowExecutionPlanIdentity,
        "projectkoios.workflow.execution-plan:1:",
    ),
    (
        WorkflowExecutionPlanClosureIdentity,
        "projectkoios.workflow.execution-plan-closure:1:",
    ),
    (
        WorkflowPureTaskDeploymentBindingIdentity,
        "projectkoios.workflow.pure-task-deployment-binding:1:",
    ),
    (
        WorkflowChildPlanDeploymentBindingIdentity,
        "projectkoios.workflow.child-plan-deployment-binding:1:",
    ),
    (
        WorkflowExecutionBindingsIdentity,
        "projectkoios.workflow.execution-bindings:1:",
    ),
    (
        WorkflowExecutionBindingsClosureIdentity,
        "projectkoios.workflow.execution-bindings-closure:1:",
    ),
)


@pytest.mark.parametrize("identity_type", _NOMINAL)
def test_nominal_plan_identities_share_the_bounded_lexical_profile(
    identity_type: Callable[[str], Any],
) -> None:
    identity = identity_type("candidate.identity")
    assert identity.value == "candidate.identity"
    assert not hasattr(identity, "__dict__")
    with pytest.raises(FrozenInstanceError):
        identity.value = "changed"
    with pytest.raises(ValueError, match="machine path"):
        identity_type("/tmp/generated.py")
    with pytest.raises(TypeError):
        identity_type(1)  # type: ignore[arg-type]


@pytest.mark.parametrize(("identity_type", "prefix"), _CONTENT)
def test_content_plan_identities_require_exact_prefix_and_digest(
    identity_type: Callable[[str], Any], prefix: str
) -> None:
    value = prefix + "a" * 64
    identity = identity_type(value)
    assert identity.value == value
    with pytest.raises(ValueError):
        identity_type(prefix + "A" * 64)
    with pytest.raises(ValueError):
        identity_type(prefix + "a" * 63)
    with pytest.raises(ValueError):
        identity_type("wrong:" + "a" * 64)


def test_candidate_identities_are_not_sdk_root_exports() -> None:
    assert sdk.__all__ == ["WORKFLOW_SDK_CONTRACT_ID", "WORKFLOW_SDK_VERSION"]
    for identity_type in (
        *_NOMINAL,
        *(item[0] for item in _CONTENT),
    ):
        assert identity_type.__name__ not in frozen_identities.__all__
        assert not hasattr(sdk, identity_type.__name__)
