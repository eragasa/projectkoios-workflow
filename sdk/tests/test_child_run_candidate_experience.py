from __future__ import annotations

import ast
import gc
import inspect
import weakref
from dataclasses import FrozenInstanceError, fields, replace
from pathlib import Path
from typing import assert_never, get_args

import projectkoios.workflow_sdk as sdk_root
import projectkoios.workflow_sdk.child_run as child_run_package
import projectkoios.workflow_sdk.child_run._codec._records as codec_records
import projectkoios.workflow_sdk.child_run.creation as creation_module
import projectkoios.workflow_sdk.child_run.observation as observation_module
import pytest
import test_task_contract_slice_4_child_run as slice4
from child_run_owner_fixture import (
    CreatedChildEvidence,
    FakeSimulationChildAction,
    FakeSimulationObservationAction,
    FakeSimulationProviderClient,
    ObservedExactEvidence,
    SimulationChildAction,
    SimulationObservationAction,
)
from projectkoios.workflow_sdk.child_run._codec._encoding import (
    encode_child_run_record,
)
from projectkoios.workflow_sdk.child_run._codec._records import ChildRunRecord
from projectkoios.workflow_sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
    ChildRunCreateOutcome,
    ChildRunCreateRejected,
    ChildRunCreateResult,
    ChildRunCreateResults,
    ChildRunCreator,
    ChildRunCreatorDeploymentBinding,
    narrow_child_run_create_result,
)
from projectkoios.workflow_sdk.child_run.observation import (
    ChildRunObservedAbsent,
    ChildRunObservedConflict,
    ChildRunObservedExactExisting,
    ChildRunObserveError,
    ChildRunObserveIndeterminate,
    ChildRunObserveOutcome,
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
    ChildRunRegistryObserver,
    narrow_child_run_observe_result,
)
from projectkoios.workflow_sdk.child_run.structure import (
    ChildRunConflictObservation,
    ChildRunRuntimeRelation,
)
from projectkoios.workflow_sdk.identities import (
    WorkflowChildCreatorImplementationIdentity,
    WorkflowChildRegistrySnapshotIdentity,
    WorkflowDeploymentIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowNetInstanceIdentity,
    WorkflowRetainedObservationReferenceIdentity,
    WorkflowRunIdentity,
    WorkflowWorkerEnvironmentIdentity,
)

_VERSION = "0.2.0a1"


def _fixture() -> slice4._Fixture:
    return slice4._fixture()


def _snapshot(fixture: slice4._Fixture) -> WorkflowChildRegistrySnapshotIdentity:
    snapshot = fixture.query.requested_registry_snapshot_identity
    assert snapshot is not None
    return snapshot


def _observation_reference(
    suffix: str = "1",
) -> WorkflowRetainedObservationReferenceIdentity:
    return WorkflowRetainedObservationReferenceIdentity(f"observation-{suffix}")


def _conflict(fixture: slice4._Fixture) -> ChildRunConflictObservation:
    for value in slice4._all_profile_records(fixture):
        if type(value) is ChildRunConflictObservation:
            assert isinstance(value, ChildRunConflictObservation)
            return value
    raise AssertionError("fixture conflict is missing")


def _canonical(value: ChildRunRecord) -> bytes:
    return encode_child_run_record(value)


def _binding(fixture: slice4._Fixture, suffix: str) -> ChildRunCreatorDeploymentBinding:
    return ChildRunCreatorDeploymentBinding(
        creator_implementation_identity=WorkflowChildCreatorImplementationIdentity(
            f"creator-{suffix}"
        ),
        creator_manifest_identity=fixture.binding.creator_manifest_identity,
        deployment_identity=WorkflowDeploymentIdentity(f"deployment-{suffix}"),
        worker_environment_identity=WorkflowWorkerEnvironmentIdentity(
            f"worker-{suffix}"
        ),
        contract_version=_VERSION,
    )


def _command(
    fixture: slice4._Fixture,
    binding: ChildRunCreatorDeploymentBinding,
) -> ChildRunCreateCommand:
    source = fixture.command
    return ChildRunCreateCommand(
        creation_dispatch_identity=source.creation_dispatch_identity,
        creation_request_identity=source.creation_request_identity,
        parent_workflow_run_identity=source.parent_workflow_run_identity,
        parent_task_invocation_identity=source.parent_task_invocation_identity,
        parent_task_occurrence_identity=source.parent_task_occurrence_identity,
        preallocated_child_target_identity=source.preallocated_child_target_identity,
        child_definition_revision_identity=source.child_definition_revision_identity,
        child_execution_plan_identity=source.child_execution_plan_identity,
        child_subject_identity=source.child_subject_identity,
        admitted_inputs=source.admitted_inputs,
        export_declarations=source.export_declarations,
        creator_authority_identity=source.creator_authority_identity,
        creator_manifest_identity=binding.creator_manifest_identity,
        creator_deployment_binding_identity=binding.identity,
        contract_version=source.contract_version,
        child_definition=fixture.definition,
        creator_deployment_binding=binding,
    )


def _relation(
    *,
    command: ChildRunCreateCommand,
    run: str,
    net: str,
) -> ChildRunRuntimeRelation:
    return ChildRunRuntimeRelation(
        creation_request_identity=command.creation_request_identity,
        parent_workflow_run_identity=command.parent_workflow_run_identity,
        parent_task_invocation_identity=command.parent_task_invocation_identity,
        parent_task_occurrence_identity=command.parent_task_occurrence_identity,
        preallocated_child_target_identity=command.preallocated_child_target_identity,
        actual_child_run_identity=WorkflowRunIdentity(run),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity(net),
        child_definition_revision_identity=command.child_definition_revision_identity,
        child_execution_plan_identity=command.child_execution_plan_identity,
        child_subject_identity=command.child_subject_identity,
        contract_version=command.contract_version,
    )


def _client(
    *,
    relation: ChildRunRuntimeRelation,
    snapshot: WorkflowChildRegistrySnapshotIdentity,
    observation: WorkflowRetainedObservationReferenceIdentity,
    create_error: Exception | None = None,
    observe_error: Exception | None = None,
) -> FakeSimulationProviderClient:
    return FakeSimulationProviderClient(
        created_evidence=CreatedChildEvidence(
            run_identity=relation.actual_child_run_identity,
            net_instance_identity=relation.actual_child_net_instance_identity,
            observation_reference_identity=observation,
        ),
        observed_evidence=ObservedExactEvidence(
            relation=relation,
            snapshot_identity=snapshot,
            observation_reference_identity=observation,
        ),
        create_error=create_error,
        observe_error=observe_error,
    )


def compose_simulation_creator(
    *,
    binding: ChildRunCreatorDeploymentBinding,
    action: SimulationChildAction,
) -> ChildRunCreator:
    if type(binding) is not ChildRunCreatorDeploymentBinding:
        raise TypeError("binding must be exact")
    if not isinstance(action, SimulationChildAction):
        raise TypeError("action must implement the nominal owner action")

    class ConfiguredSimulationChildCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateResult:
            created = action.create_child(command=command)
            return ChildRunCreateResults(command=command).created(
                actual_child_run_identity=created.run_identity,
                actual_child_net_instance_identity=created.net_instance_identity,
                observation_reference_identity=(created.observation_reference_identity),
            )

    return ConfiguredSimulationChildCreator()


def compose_simulation_observer(
    *, action: SimulationObservationAction
) -> ChildRunRegistryObserver:
    if not isinstance(action, SimulationObservationAction):
        raise TypeError("action must implement the nominal owner action")

    class ConfiguredSimulationChildObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
            observed = action.observe_exact(query=query)
            return ChildRunObserveResults(query=query).exact_existing(
                relation=observed.relation,
                observed_registry_snapshot_identity=observed.snapshot_identity,
                observation_reference_identity=(
                    observed.observation_reference_identity
                ),
            )

    return ConfiguredSimulationChildObserver()


def _consume_create(*, creator: ChildRunCreator, command: ChildRunCreateCommand) -> str:
    outcome = narrow_child_run_create_result(result=creator.create(command=command))
    match outcome:
        case ChildRunCreated():
            return "created"
        case ChildRunCreateExactExisting():
            return "exact-existing"
        case ChildRunCreateConflict():
            return "conflict"
        case ChildRunCreateRejected():
            return "rejected"
        case ChildRunCreateIndeterminate():
            return "indeterminate"
        case ChildRunCreateError():
            return "error"
        case unreachable:
            assert_never(unreachable)


def _consume_observe(
    *, observer: ChildRunRegistryObserver, query: ChildRunObserveQuery
) -> str:
    outcome = narrow_child_run_observe_result(result=observer.observe(query=query))
    match outcome:
        case ChildRunObservedExactExisting():
            return "exact-existing"
        case ChildRunObservedAbsent():
            return "absent"
        case ChildRunObservedConflict():
            return "conflict"
        case ChildRunObserveIndeterminate():
            return "indeterminate"
        case ChildRunObserveError():
            return "error"
        case unreachable:
            assert_never(unreachable)


def _invoke(function: object, /, *args: object, **kwargs: object) -> object:
    if not callable(function):
        raise TypeError("test target must be callable")
    return function(*args, **kwargs)


def _parameter_names(value: object) -> tuple[str, ...]:
    if not callable(value):
        raise TypeError("signature target must be callable")
    return tuple(inspect.signature(value).parameters)


def _runtime_annotation(value: object) -> str | None:
    if value is inspect.Signature.empty:
        return None
    if isinstance(value, str):
        return value
    if value is None:
        return "None"
    if isinstance(value, type):
        return value.__name__
    return str(value)


def _assert_runtime_signature(
    value: object,
    *,
    has_self: bool,
    keyword_only: tuple[tuple[str, str], ...],
    returns: str,
) -> None:
    if not callable(value):
        raise TypeError("signature target must be callable")
    signature = inspect.signature(value)
    parameters = tuple(signature.parameters.values())
    offset = 1 if has_self else 0
    assert len(parameters) == len(keyword_only) + offset
    if has_self:
        self_parameter = parameters[0]
        assert self_parameter.name == "self"
        assert self_parameter.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert self_parameter.default is inspect.Parameter.empty
        assert _runtime_annotation(self_parameter.annotation) is None
    for parameter, (name, annotation) in zip(
        parameters[offset:], keyword_only, strict=True
    ):
        assert parameter.name == name
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is inspect.Parameter.empty
        assert _runtime_annotation(parameter.annotation) == annotation
    assert _runtime_annotation(signature.return_annotation) == returns


def test_creation_helper_dataclass_and_method_signatures_are_exact() -> None:
    fixture = _fixture()
    helper = ChildRunCreateResults(command=fixture.command)
    assert tuple(field.name for field in fields(ChildRunCreateResults)) == ("command",)
    assert helper.command is fixture.command
    assert not hasattr(helper, "__dict__")
    pytest.raises(FrozenInstanceError, setattr, helper, "command", fixture.command)
    with pytest.raises(TypeError):
        _invoke(ChildRunCreateResults, fixture.command)
    assert _parameter_names(ChildRunCreateResults.created) == (
        "self",
        "actual_child_run_identity",
        "actual_child_net_instance_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunCreateResults.exact_existing) == (
        "self",
        "actual_child_run_identity",
        "actual_child_net_instance_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunCreateResults.conflict) == (
        "self",
        "conflicts",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunCreateResults.rejected) == (
        "self",
        "reason_codes",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunCreateResults.indeterminate) == (
        "self",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunCreateResults.error) == (
        "self",
        "failure_codes",
    )
    assert _parameter_names(ChildRunCreateResults.error_with_observation) == (
        "self",
        "failure_codes",
        "observation_reference_identity",
    )
    creation_signatures = {
        ChildRunCreateResults.__post_init__: ((), "None"),
        ChildRunCreateResults.created: (
            (
                ("actual_child_run_identity", "WorkflowRunIdentity"),
                (
                    "actual_child_net_instance_identity",
                    "WorkflowNetInstanceIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreated",
        ),
        ChildRunCreateResults.exact_existing: (
            (
                ("actual_child_run_identity", "WorkflowRunIdentity"),
                (
                    "actual_child_net_instance_identity",
                    "WorkflowNetInstanceIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreateExactExisting",
        ),
        ChildRunCreateResults.conflict: (
            (
                ("conflicts", "tuple[ChildRunConflictObservation, ...]"),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreateConflict",
        ),
        ChildRunCreateResults.rejected: (
            (
                ("reason_codes", "tuple[str, ...]"),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreateRejected",
        ),
        ChildRunCreateResults.indeterminate: (
            (
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreateIndeterminate",
        ),
        ChildRunCreateResults.error: (
            (("failure_codes", "tuple[str, ...]"),),
            "ChildRunCreateError",
        ),
        ChildRunCreateResults.error_with_observation: (
            (
                ("failure_codes", "tuple[str, ...]"),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunCreateError",
        ),
    }
    for method, (keyword_only, returns) in creation_signatures.items():
        _assert_runtime_signature(
            method,
            has_self=True,
            keyword_only=keyword_only,
            returns=returns,
        )


def test_observation_helper_dataclass_and_method_signatures_are_exact() -> None:
    fixture = _fixture()
    helper = ChildRunObserveResults(query=fixture.query)
    assert tuple(field.name for field in fields(ChildRunObserveResults)) == ("query",)
    assert helper.query is fixture.query
    assert not hasattr(helper, "__dict__")
    pytest.raises(FrozenInstanceError, setattr, helper, "query", fixture.query)
    with pytest.raises(TypeError):
        _invoke(ChildRunObserveResults, fixture.query)
    assert _parameter_names(ChildRunObserveResults.exact_existing) == (
        "self",
        "relation",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunObserveResults.absent) == (
        "self",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunObserveResults.conflict) == (
        "self",
        "conflicts",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunObserveResults.indeterminate) == (
        "self",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    )
    assert _parameter_names(ChildRunObserveResults.error) == (
        "self",
        "failure_codes",
    )
    assert _parameter_names(ChildRunObserveResults.error_with_observation) == (
        "self",
        "failure_codes",
        "observed_registry_snapshot_identity",
        "observation_reference_identity",
    )
    observation_signatures = {
        ChildRunObserveResults.__post_init__: ((), "None"),
        ChildRunObserveResults.exact_existing: (
            (
                ("relation", "ChildRunRuntimeRelation"),
                (
                    "observed_registry_snapshot_identity",
                    "WorkflowChildRegistrySnapshotIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunObservedExactExisting",
        ),
        ChildRunObserveResults.absent: (
            (
                (
                    "observed_registry_snapshot_identity",
                    "WorkflowChildRegistrySnapshotIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunObservedAbsent",
        ),
        ChildRunObserveResults.conflict: (
            (
                ("conflicts", "tuple[ChildRunConflictObservation, ...]"),
                (
                    "observed_registry_snapshot_identity",
                    "WorkflowChildRegistrySnapshotIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunObservedConflict",
        ),
        ChildRunObserveResults.indeterminate: (
            (
                (
                    "observed_registry_snapshot_identity",
                    "WorkflowChildRegistrySnapshotIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunObserveIndeterminate",
        ),
        ChildRunObserveResults.error: (
            (("failure_codes", "tuple[str, ...]"),),
            "ChildRunObserveError",
        ),
        ChildRunObserveResults.error_with_observation: (
            (
                ("failure_codes", "tuple[str, ...]"),
                (
                    "observed_registry_snapshot_identity",
                    "WorkflowChildRegistrySnapshotIdentity",
                ),
                (
                    "observation_reference_identity",
                    "WorkflowRetainedObservationReferenceIdentity",
                ),
            ),
            "ChildRunObserveError",
        ),
    }
    for method, (keyword_only, returns) in observation_signatures.items():
        _assert_runtime_signature(
            method,
            has_self=True,
            keyword_only=keyword_only,
            returns=returns,
        )


def test_create_outcome_alias_members_and_bridge_signature_are_exact() -> None:
    assert get_args(ChildRunCreateOutcome.__value__) == (
        ChildRunCreated,
        ChildRunCreateExactExisting,
        ChildRunCreateConflict,
        ChildRunCreateRejected,
        ChildRunCreateIndeterminate,
        ChildRunCreateError,
    )
    assert creation_module._CreateResultValue.__value__ is ChildRunCreateOutcome
    assert _parameter_names(narrow_child_run_create_result) == ("result",)
    assert inspect.signature(narrow_child_run_create_result).return_annotation in {
        "ChildRunCreateOutcome",
        ChildRunCreateOutcome,
    }
    _assert_runtime_signature(
        narrow_child_run_create_result,
        has_self=False,
        keyword_only=(("result", "ChildRunCreateResult"),),
        returns="ChildRunCreateOutcome",
    )


def test_observe_outcome_alias_members_and_bridge_signature_are_exact() -> None:
    assert get_args(ChildRunObserveOutcome.__value__) == (
        ChildRunObservedExactExisting,
        ChildRunObservedAbsent,
        ChildRunObservedConflict,
        ChildRunObserveIndeterminate,
        ChildRunObserveError,
    )
    assert observation_module._ObserveResultValue.__value__ is ChildRunObserveOutcome
    assert _parameter_names(narrow_child_run_observe_result) == ("result",)
    assert inspect.signature(narrow_child_run_observe_result).return_annotation in {
        "ChildRunObserveOutcome",
        ChildRunObserveOutcome,
    }
    _assert_runtime_signature(
        narrow_child_run_observe_result,
        has_self=False,
        keyword_only=(("result", "ChildRunObserveResult"),),
        returns="ChildRunObserveOutcome",
    )


def test_create_helpers_equal_direct_constructors_for_all_methods() -> None:
    fixture = _fixture()
    helper = ChildRunCreateResults(command=fixture.command)
    common = slice4._create_common(fixture)
    observation = _observation_reference()
    conflict = _conflict(fixture)
    pairs: tuple[tuple[ChildRunRecord, ChildRunRecord], ...] = (
        (
            helper.created(
                actual_child_run_identity=fixture.relation.actual_child_run_identity,
                actual_child_net_instance_identity=(
                    fixture.relation.actual_child_net_instance_identity
                ),
                observation_reference_identity=observation,
            ),
            ChildRunCreated(
                **common,
                relation=fixture.relation,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.exact_existing(
                actual_child_run_identity=fixture.relation.actual_child_run_identity,
                actual_child_net_instance_identity=(
                    fixture.relation.actual_child_net_instance_identity
                ),
                observation_reference_identity=observation,
            ),
            ChildRunCreateExactExisting(
                **common,
                relation=fixture.relation,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.conflict(
                conflicts=(conflict,),
                observation_reference_identity=observation,
            ),
            ChildRunCreateConflict(
                **common,
                conflicts=(conflict,),
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.rejected(
                reason_codes=("POLICY",),
                observation_reference_identity=observation,
            ),
            ChildRunCreateRejected(
                **common,
                reason_codes=("POLICY",),
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.indeterminate(observation_reference_identity=observation),
            ChildRunCreateIndeterminate(
                **common,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.error(failure_codes=("OWNER_FAILURE",)),
            ChildRunCreateError(
                **common,
                failure_codes=("OWNER_FAILURE",),
                observation_reference_identity=None,
            ),
        ),
        (
            helper.error_with_observation(
                failure_codes=("OWNER_FAILURE",),
                observation_reference_identity=observation,
            ),
            ChildRunCreateError(
                **common,
                failure_codes=("OWNER_FAILURE",),
                observation_reference_identity=observation,
            ),
        ),
    )
    for actual, direct in pairs:
        assert type(actual) is type(direct)
        assert actual == direct
        assert actual.identity == direct.identity
        assert _canonical(actual) == _canonical(direct)


def test_observe_helpers_equal_direct_constructors_for_all_methods() -> None:
    fixture = _fixture()
    helper = ChildRunObserveResults(query=fixture.query)
    common = slice4._observe_common(fixture)
    observation = _observation_reference()
    snapshot = _snapshot(fixture)
    conflict = _conflict(fixture)
    pairs: tuple[tuple[ChildRunRecord, ChildRunRecord], ...] = (
        (
            helper.exact_existing(
                relation=fixture.relation,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            ChildRunObservedExactExisting(
                **common,
                relation=fixture.relation,
                registry_source_identity=fixture.query.registry_source_identity,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.absent(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            ChildRunObservedAbsent(
                **common,
                registry_source_identity=fixture.query.registry_source_identity,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.conflict(
                conflicts=(conflict,),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            ChildRunObservedConflict(
                **common,
                conflicts=(conflict,),
                registry_source_identity=fixture.query.registry_source_identity,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.indeterminate(
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            ChildRunObserveIndeterminate(
                **common,
                registry_source_identity=fixture.query.registry_source_identity,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        ),
        (
            helper.error(failure_codes=("REGISTRY_FAILURE",)),
            ChildRunObserveError(
                **common,
                failure_codes=("REGISTRY_FAILURE",),
                registry_source_identity=None,
                observed_registry_snapshot_identity=None,
                observation_reference_identity=None,
            ),
        ),
        (
            helper.error_with_observation(
                failure_codes=("REGISTRY_FAILURE",),
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
            ChildRunObserveError(
                **common,
                failure_codes=("REGISTRY_FAILURE",),
                registry_source_identity=fixture.query.registry_source_identity,
                observed_registry_snapshot_identity=snapshot,
                observation_reference_identity=observation,
            ),
        ),
    )
    for actual, direct in pairs:
        assert type(actual) is type(direct)
        assert actual == direct
        assert actual.identity == direct.identity
        assert _canonical(actual) == _canonical(direct)


def test_create_relation_field_sources_and_parent_child_invariant() -> None:
    fixture = _fixture()
    helper = ChildRunCreateResults(command=fixture.command)
    result = helper.created(
        actual_child_run_identity=WorkflowRunIdentity("actual-run-x"),
        actual_child_net_instance_identity=WorkflowNetInstanceIdentity("actual-net-x"),
        observation_reference_identity=_observation_reference(),
    )
    relation = result.relation
    command = fixture.command
    assert relation.creation_request_identity == command.creation_request_identity
    assert relation.parent_workflow_run_identity == command.parent_workflow_run_identity
    assert relation.parent_task_invocation_identity == (
        command.parent_task_invocation_identity
    )
    assert relation.parent_task_occurrence_identity == (
        command.parent_task_occurrence_identity
    )
    assert relation.preallocated_child_target_identity == (
        command.preallocated_child_target_identity
    )
    assert relation.child_definition_revision_identity == (
        command.child_definition_revision_identity
    )
    assert (
        relation.child_execution_plan_identity == command.child_execution_plan_identity
    )
    assert relation.child_subject_identity == command.child_subject_identity
    assert relation.actual_child_run_identity == WorkflowRunIdentity("actual-run-x")
    assert relation.actual_child_net_instance_identity == WorkflowNetInstanceIdentity(
        "actual-net-x"
    )
    with pytest.raises(
        ValueError, match="parent and actual child run identities must differ"
    ):
        helper.created(
            actual_child_run_identity=command.parent_workflow_run_identity,
            actual_child_net_instance_identity=WorkflowNetInstanceIdentity("net"),
            observation_reference_identity=_observation_reference(),
        )


def test_create_conflict_code_and_evidence_validation_matrix() -> None:
    fixture = _fixture()
    helper = ChildRunCreateResults(command=fixture.command)
    matching = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=(
            fixture.command.child_definition_revision_identity
        ),
        observed_execution_plan_identity=fixture.command.child_execution_plan_identity,
        contract_version=_VERSION,
    )
    with pytest.raises(
        ValueError, match="create conflicts are not demonstrable against command"
    ):
        helper.conflict(
            conflicts=(matching,),
            observation_reference_identity=_observation_reference(),
        )
    for codes in ((), ("B", "A"), ("A", "A")):
        with pytest.raises(ValueError):
            helper.rejected(
                reason_codes=codes,
                observation_reference_identity=_observation_reference(),
            )
    with pytest.raises(TypeError):
        _invoke(
            helper.conflict,
            conflicts=[_conflict(fixture)],
            observation_reference_identity=_observation_reference(),
        )
    with pytest.raises(TypeError):
        _invoke(
            helper.indeterminate,
            observation_reference_identity="observation",
        )


def test_observe_relation_conflict_source_and_snapshot_matrix() -> None:
    fixture = _fixture()
    helper = ChildRunObserveResults(query=fixture.query)
    observation = _observation_reference()
    wrong_snapshot = WorkflowChildRegistrySnapshotIdentity("snapshot-wrong")
    with pytest.raises(
        ValueError, match="observed registry snapshot differs from requested snapshot"
    ):
        helper.absent(
            observed_registry_snapshot_identity=wrong_snapshot,
            observation_reference_identity=observation,
        )
    wrong_relation = replace(
        fixture.relation,
        child_execution_plan_identity=WorkflowExecutionPlanIdentity(
            "projectkoios.workflow.execution-plan:1:" + "d" * 64
        ),
    )
    with pytest.raises(
        ValueError, match="child runtime relation differs from observe query"
    ):
        helper.exact_existing(
            relation=wrong_relation,
            observed_registry_snapshot_identity=_snapshot(fixture),
            observation_reference_identity=observation,
        )
    matching = ChildRunConflictObservation(
        observed_child_run_identity=None,
        observed_child_net_instance_identity=None,
        observed_definition_revision_identity=(
            fixture.query.expected_child_definition_revision_identity
        ),
        observed_execution_plan_identity=(
            fixture.query.expected_child_execution_plan_identity
        ),
        contract_version=_VERSION,
    )
    with pytest.raises(
        ValueError, match="observed conflicts are not demonstrable against query"
    ):
        helper.conflict(
            conflicts=(matching,),
            observed_registry_snapshot_identity=_snapshot(fixture),
            observation_reference_identity=observation,
        )
    result = helper.absent(
        observed_registry_snapshot_identity=_snapshot(fixture),
        observation_reference_identity=observation,
    )
    assert result.registry_source_identity == fixture.query.registry_source_identity


def test_create_error_methods_split_absent_and_explicit_evidence() -> None:
    fixture = _fixture()
    helper = ChildRunCreateResults(command=fixture.command)
    absent = helper.error(failure_codes=("OWNER_FAILURE",))
    explicit = helper.error_with_observation(
        failure_codes=("OWNER_FAILURE",),
        observation_reference_identity=_observation_reference(),
    )
    assert absent.observation_reference_identity is None
    assert explicit.observation_reference_identity == _observation_reference()
    assert (
        "observation_reference_identity"
        not in inspect.signature(ChildRunCreateResults.error).parameters
    )
    assert (
        inspect.signature(ChildRunCreateResults.error_with_observation)
        .parameters["observation_reference_identity"]
        .default
        is inspect.Parameter.empty
    )


def test_observe_error_methods_split_absent_and_complete_evidence() -> None:
    fixture = _fixture()
    helper = ChildRunObserveResults(query=fixture.query)
    absent = helper.error(failure_codes=("REGISTRY_FAILURE",))
    explicit = helper.error_with_observation(
        failure_codes=("REGISTRY_FAILURE",),
        observed_registry_snapshot_identity=_snapshot(fixture),
        observation_reference_identity=_observation_reference(),
    )
    assert (
        absent.registry_source_identity,
        absent.observed_registry_snapshot_identity,
        absent.observation_reference_identity,
    ) == (None, None, None)
    assert explicit.registry_source_identity == fixture.query.registry_source_identity
    assert explicit.observed_registry_snapshot_identity == _snapshot(fixture)
    assert explicit.observation_reference_identity == _observation_reference()
    parameters = inspect.signature(
        ChildRunObserveResults.error_with_observation
    ).parameters
    assert parameters["observed_registry_snapshot_identity"].default is (
        inspect.Parameter.empty
    )
    assert parameters["observation_reference_identity"].default is (
        inspect.Parameter.empty
    )


def test_helper_binding_rejects_broad_runtime_misuse() -> None:
    fixture = _fixture()
    unsupported: tuple[object, ...] = (
        fixture.query,
        {},
        [],
        lambda: None,
        inspect,
        ChildRunCreateCommand,
        property(lambda _: None),
        object(),
    )
    for value in unsupported:
        with pytest.raises(TypeError):
            _invoke(ChildRunCreateResults, command=value)
    unsupported_observe: tuple[object, ...] = (
        fixture.command,
        {},
        [],
        lambda: None,
        inspect,
        ChildRunObserveQuery,
        property(lambda _: None),
        object(),
    )
    for value in unsupported_observe:
        with pytest.raises(TypeError):
            _invoke(ChildRunObserveResults, query=value)


def test_helper_methods_reject_broad_and_cross_family_misuse() -> None:
    fixture = _fixture()
    create = ChildRunCreateResults(command=fixture.command)
    observe = ChildRunObserveResults(query=fixture.query)
    unsupported: tuple[object, ...] = (
        "identity",
        fixture.query,
        {},
        [],
        lambda: None,
        inspect,
        WorkflowRunIdentity,
        property(lambda _: None),
    )
    for value in unsupported:
        with pytest.raises(TypeError):
            _invoke(
                create.created,
                actual_child_run_identity=value,
                actual_child_net_instance_identity=WorkflowNetInstanceIdentity("net"),
                observation_reference_identity=_observation_reference(),
            )
        with pytest.raises(TypeError):
            _invoke(
                observe.exact_existing,
                relation=value,
                observed_registry_snapshot_identity=_snapshot(fixture),
                observation_reference_identity=_observation_reference(),
            )


def test_create_bridge_preserves_identity_and_rejects_every_other_family() -> None:
    fixture = _fixture()
    create_results = tuple(
        value
        for value in slice4._all_profile_records(fixture)
        if isinstance(value, ChildRunCreateResult)
    )
    assert len(create_results) == 6
    for result in create_results:
        assert narrow_child_run_create_result(result=result) is result
    unsupported: tuple[object, ...] = (
        fixture.query,
        fixture.relation,
        {},
        [],
        lambda: None,
        inspect,
        ChildRunCreated,
        property(lambda _: None),
        object(),
    )
    for value in unsupported:
        with pytest.raises(TypeError) as caught:
            _invoke(narrow_child_run_create_result, result=value)
        assert str(caught.value) == "unsupported child-run create result type"


def test_observe_bridge_preserves_identity_and_rejects_every_other_family() -> None:
    fixture = _fixture()
    observe_results = tuple(
        value
        for value in slice4._all_profile_records(fixture)
        if isinstance(value, ChildRunObserveResult)
    )
    assert len(observe_results) == 5
    for result in observe_results:
        assert narrow_child_run_observe_result(result=result) is result
    unsupported: tuple[object, ...] = (
        fixture.command,
        fixture.relation,
        {},
        [],
        lambda: None,
        inspect,
        ChildRunObservedAbsent,
        property(lambda _: None),
        object(),
    )
    for value in unsupported:
        with pytest.raises(TypeError) as caught:
            _invoke(narrow_child_run_observe_result, result=value)
        assert str(caught.value) == "unsupported child-run observe result type"


def test_result_family_tuple_ownership_and_object_identity_are_exact() -> None:
    assert codec_records.__dict__["_CREATE_RESULT_TYPES"] is (
        creation_module._CREATE_RESULT_TYPES
    )
    assert codec_records.__dict__["_OBSERVE_RESULT_TYPES"] is (
        observation_module._OBSERVE_RESULT_TYPES
    )
    assert (
        ChildRunCreated,
        ChildRunCreateExactExisting,
        ChildRunCreateConflict,
        ChildRunCreateRejected,
        ChildRunCreateIndeterminate,
        ChildRunCreateError,
    ) == creation_module._CREATE_RESULT_TYPES
    assert (
        ChildRunObservedExactExisting,
        ChildRunObservedAbsent,
        ChildRunObservedConflict,
        ChildRunObserveIndeterminate,
        ChildRunObserveError,
    ) == observation_module._OBSERVE_RESULT_TYPES


def test_owner_fixture_is_a_normal_single_nominal_definition_site() -> None:
    import child_run_owner_fixture as fixture_module

    assert fixture_module.CreatedChildEvidence is CreatedChildEvidence
    assert fixture_module.ObservedExactEvidence is ObservedExactEvidence
    assert fixture_module.SimulationChildAction is SimulationChildAction
    assert fixture_module.SimulationObservationAction is SimulationObservationAction
    assert fixture_module.FakeSimulationProviderClient is (FakeSimulationProviderClient)
    source = Path(__file__).read_text()
    tree = ast.parse(source)
    forbidden = {
        "CreatedChildEvidence",
        "ObservedExactEvidence",
        "SimulationChildAction",
        "SimulationObservationAction",
        "FakeSimulationProviderClient",
        "FakeSimulationChildAction",
        "FakeSimulationObservationAction",
    }
    assert not any(
        isinstance(node, ast.ClassDef) and node.name in forbidden for node in tree.body
    )


def test_fake_actions_are_nominal_exact_and_keep_distinct_client_state() -> None:
    fixture = _fixture()
    client_a = _client(
        relation=fixture.relation,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("a"),
    )
    relation_b = _relation(command=fixture.command, run="child-b", net="net-b")
    client_b = _client(
        relation=relation_b,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("b"),
    )
    child_a = FakeSimulationChildAction(client=client_a)
    child_b = FakeSimulationChildAction(client=client_b)
    observer_a = FakeSimulationObservationAction(client=client_a)
    observer_b = FakeSimulationObservationAction(client=client_b)
    assert isinstance(child_a, SimulationChildAction)
    assert isinstance(child_b, SimulationChildAction)
    assert isinstance(observer_a, SimulationObservationAction)
    assert isinstance(observer_b, SimulationObservationAction)
    assert tuple(field.name for field in fields(FakeSimulationChildAction)) == (
        "client",
    )
    assert tuple(field.name for field in fields(FakeSimulationObservationAction)) == (
        "client",
    )
    child_a.create_child(command=fixture.command)
    observer_b.observe_exact(query=fixture.query)
    assert client_a.create_commands == [fixture.command]
    assert client_a.observe_queries == []
    assert client_b.create_commands == []
    assert client_b.observe_queries == [fixture.query]

    class RunIdentitySubclass(WorkflowRunIdentity):
        pass

    class SnapshotIdentitySubclass(WorkflowChildRegistrySnapshotIdentity):
        pass

    class IdentityLookalike:
        __slots__ = ("value",)

        def __init__(self, value: str) -> None:
            self.value = value

    invalid_created_values: tuple[object, ...] = (
        "child-run",
        RunIdentitySubclass("child-run"),
        IdentityLookalike("child-run"),
        fixture.query,
    )
    for value in invalid_created_values:
        with pytest.raises(TypeError):
            _invoke(
                CreatedChildEvidence,
                run_identity=value,
                net_instance_identity=fixture.relation.actual_child_net_instance_identity,
                observation_reference_identity=_observation_reference(),
            )
    with pytest.raises(TypeError):
        _invoke(
            CreatedChildEvidence,
            run_identity=fixture.relation.actual_child_run_identity,
            net_instance_identity=fixture.relation.actual_child_run_identity,
            observation_reference_identity=_observation_reference(),
        )
    with pytest.raises(TypeError):
        _invoke(
            CreatedChildEvidence,
            run_identity=fixture.relation.actual_child_run_identity,
            net_instance_identity=fixture.relation.actual_child_net_instance_identity,
            observation_reference_identity=_snapshot(fixture),
        )
    with pytest.raises(TypeError):
        _invoke(
            ObservedExactEvidence,
            relation=fixture.query,
            snapshot_identity=_snapshot(fixture),
            observation_reference_identity=_observation_reference(),
        )
    with pytest.raises(TypeError):
        _invoke(
            ObservedExactEvidence,
            relation=fixture.relation,
            snapshot_identity=SnapshotIdentitySubclass("snapshot-1"),
            observation_reference_identity=_observation_reference(),
        )
    with pytest.raises(TypeError):
        _invoke(
            ObservedExactEvidence,
            relation=fixture.relation,
            snapshot_identity=_snapshot(fixture),
            observation_reference_identity=fixture.relation.actual_child_run_identity,
        )
    with pytest.raises(TypeError, match="binding must be exact"):
        _invoke(compose_simulation_creator, binding=object(), action=child_a)
    with pytest.raises(
        TypeError, match="action must implement the nominal owner action"
    ):
        _invoke(compose_simulation_observer, action=object())


def test_creator_closures_interleave_with_exact_bindings_and_no_cross_talk() -> None:
    fixture = _fixture()
    binding_a = fixture.binding
    binding_b = _binding(fixture, "b")
    command_a = fixture.command
    command_b = _command(fixture, binding_b)
    relation_a = fixture.relation
    relation_b = _relation(command=command_b, run="child-b", net="net-b")
    client_a = _client(
        relation=relation_a,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("a"),
    )
    client_b = _client(
        relation=relation_b,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("b"),
    )
    creator_a = compose_simulation_creator(
        binding=binding_a,
        action=FakeSimulationChildAction(client=client_a),
    )
    creator_b = compose_simulation_creator(
        binding=binding_b,
        action=FakeSimulationChildAction(client=client_b),
    )
    first = creator_a.create(command=command_a)
    second = creator_b.create(command=command_b)
    third = creator_a.create(command=command_a)
    assert isinstance(first, ChildRunCreated)
    assert isinstance(second, ChildRunCreated)
    assert isinstance(third, ChildRunCreated)
    assert creator_a.deployment_binding is binding_a
    assert creator_b.deployment_binding is binding_b
    assert type(creator_a) is not type(creator_b)
    assert first.relation.actual_child_run_identity == WorkflowRunIdentity("child-run")
    assert second.relation.actual_child_run_identity == WorkflowRunIdentity("child-b")
    assert client_a.create_commands == [command_a, command_a]
    assert client_b.create_commands == [command_b]


def test_observer_closures_interleave_without_cross_talk() -> None:
    fixture = _fixture()
    relation_b = _relation(command=fixture.command, run="child-b", net="net-b")
    client_a = _client(
        relation=fixture.relation,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("a"),
    )
    client_b = _client(
        relation=relation_b,
        snapshot=_snapshot(fixture),
        observation=_observation_reference("b"),
    )
    observer_a = compose_simulation_observer(
        action=FakeSimulationObservationAction(client=client_a)
    )
    observer_b = compose_simulation_observer(
        action=FakeSimulationObservationAction(client=client_b)
    )
    first = observer_a.observe(query=fixture.query)
    second = observer_b.observe(query=fixture.query)
    third = observer_a.observe(query=fixture.query)
    assert isinstance(first, ChildRunObservedExactExisting)
    assert isinstance(second, ChildRunObservedExactExisting)
    assert isinstance(third, ChildRunObservedExactExisting)
    assert type(observer_a) is not type(observer_b)
    assert first.relation.actual_child_run_identity == WorkflowRunIdentity("child-run")
    assert second.relation.actual_child_run_identity == WorkflowRunIdentity("child-b")
    assert client_a.observe_queries == [fixture.query, fixture.query]
    assert client_b.observe_queries == [fixture.query]


def test_invalid_port_inputs_precede_actions_and_valid_hooks_run_once() -> None:
    fixture = _fixture()
    client = _client(
        relation=fixture.relation,
        snapshot=_snapshot(fixture),
        observation=_observation_reference(),
    )
    creator = compose_simulation_creator(
        binding=fixture.binding,
        action=FakeSimulationChildAction(client=client),
    )
    observer = compose_simulation_observer(
        action=FakeSimulationObservationAction(client=client)
    )
    with pytest.raises(TypeError):
        _invoke(creator.create, command=fixture.query)
    with pytest.raises(TypeError):
        _invoke(observer.observe, query=fixture.command)
    assert client.create_commands == []
    assert client.observe_queries == []
    creator.create(command=fixture.command)
    observer.observe(query=fixture.query)
    assert client.create_commands == [fixture.command]
    assert client.observe_queries == [fixture.query]


def test_owner_exception_identity_propagates_and_helpers_do_not_call_actions() -> None:
    fixture = _fixture()
    create_error = RuntimeError("create failed")
    observe_error = RuntimeError("observe failed")
    client = _client(
        relation=fixture.relation,
        snapshot=_snapshot(fixture),
        observation=_observation_reference(),
        create_error=create_error,
        observe_error=observe_error,
    )
    creator = compose_simulation_creator(
        binding=fixture.binding,
        action=FakeSimulationChildAction(client=client),
    )
    observer = compose_simulation_observer(
        action=FakeSimulationObservationAction(client=client)
    )
    with pytest.raises(RuntimeError) as caught_create:
        creator.create(command=fixture.command)
    with pytest.raises(RuntimeError) as caught_observe:
        observer.observe(query=fixture.query)
    assert caught_create.value is create_error
    assert caught_observe.value is observe_error
    before = (tuple(client.create_commands), tuple(client.observe_queries))
    ChildRunCreateResults(command=fixture.command).error(
        failure_codes=("OWNER_FAILURE",)
    )
    ChildRunObserveResults(query=fixture.query).error(
        failure_codes=("REGISTRY_FAILURE",)
    )
    assert (tuple(client.create_commands), tuple(client.observe_queries)) == before


def test_closure_namespaces_free_variables_finality_and_release_are_exact() -> None:
    fixture = _fixture()

    def make_creator() -> tuple[
        ChildRunCreator, weakref.ReferenceType[FakeSimulationProviderClient]
    ]:
        client = _client(
            relation=fixture.relation,
            snapshot=_snapshot(fixture),
            observation=_observation_reference("creator-release"),
        )
        action = FakeSimulationChildAction(client=client)
        return (
            compose_simulation_creator(binding=fixture.binding, action=action),
            weakref.ref(client),
        )

    def make_observer() -> tuple[
        ChildRunRegistryObserver,
        weakref.ReferenceType[FakeSimulationProviderClient],
    ]:
        client = _client(
            relation=fixture.relation,
            snapshot=_snapshot(fixture),
            observation=_observation_reference("observer-release"),
        )
        action = FakeSimulationObservationAction(client=client)
        return compose_simulation_observer(action=action), weakref.ref(client)

    creator, creator_client_reference = make_creator()
    observer, observer_client_reference = make_observer()
    creator_namespace = type(creator).__dict__
    observer_namespace = type(observer).__dict__
    common_namespace = {
        "__abstractmethods__",
        "__annotations__",
        "__annotations_cache__",
        "__doc__",
        "__firstlineno__",
        "__module__",
        "__qualname__",
        "__slots__",
        "__static_attributes__",
        "_abc_impl",
        "_child_port_final",
        "_child_port_sealed",
    }
    assert set(creator_namespace) <= common_namespace | {
        "_create",
        "deployment_binding",
    }
    assert set(observer_namespace) <= common_namespace | {"_observe"}
    binding_property = creator_namespace["deployment_binding"]
    assert isinstance(binding_property, property)
    assert binding_property.fget is not None
    assert binding_property.fget.__code__.co_freevars == ("binding",)
    creator_hook = creator_namespace["_create"]
    observer_hook = observer_namespace["_observe"]
    assert inspect.isfunction(creator_hook)
    assert inspect.isfunction(observer_hook)
    assert creator_hook.__code__.co_freevars == ("action",)
    assert observer_hook.__code__.co_freevars == ("action",)
    with pytest.raises(TypeError, match="concrete child-run port classes are final"):
        type("SecondLevelCreator", (type(creator),), {"__slots__": ()})
    with pytest.raises(TypeError, match="concrete child-run port classes are final"):
        type("SecondLevelObserver", (type(observer),), {"__slots__": ()})
    assert type(creator) is not type(
        compose_simulation_creator(
            binding=fixture.binding,
            action=FakeSimulationChildAction(
                client=_client(
                    relation=fixture.relation,
                    snapshot=_snapshot(fixture),
                    observation=_observation_reference("distinct-creator"),
                )
            ),
        )
    )
    assert type(observer) is not type(
        compose_simulation_observer(
            action=FakeSimulationObservationAction(
                client=_client(
                    relation=fixture.relation,
                    snapshot=_snapshot(fixture),
                    observation=_observation_reference("distinct-observer"),
                )
            )
        )
    )
    assert creator_client_reference() is not None
    assert observer_client_reference() is not None
    del (
        binding_property,
        creator_hook,
        observer_hook,
        creator_namespace,
        observer_namespace,
        creator,
        observer,
    )
    gc.collect()
    assert creator_client_reference() is None
    assert observer_client_reference() is None


def test_actual_ports_narrow_exhaustively_and_candidate_privacy_stays_exact() -> None:
    fixture = _fixture()
    client = _client(
        relation=fixture.relation,
        snapshot=_snapshot(fixture),
        observation=_observation_reference(),
    )
    creator: ChildRunCreator = compose_simulation_creator(
        binding=fixture.binding,
        action=FakeSimulationChildAction(client=client),
    )
    observer: ChildRunRegistryObserver = compose_simulation_observer(
        action=FakeSimulationObservationAction(client=client)
    )
    assert _consume_create(creator=creator, command=fixture.command) == "created"
    assert _consume_observe(observer=observer, query=fixture.query) == "exact-existing"
    assert child_run_package.__all__ == ()
    assert creation_module.__all__ == ()
    assert observation_module.__all__ == ()
    assert sdk_root.__all__ == [
        "WORKFLOW_SDK_CONTRACT_ID",
        "WORKFLOW_SDK_VERSION",
    ]
    for name in (
        "ChildRunCreateOutcome",
        "ChildRunCreateResults",
        "ChildRunObserveOutcome",
        "ChildRunObserveResults",
        "narrow_child_run_create_result",
        "narrow_child_run_observe_result",
    ):
        assert not hasattr(child_run_package, name)
        assert not hasattr(sdk_root, name)
