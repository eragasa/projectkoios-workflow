from __future__ import annotations

import ast
from importlib import metadata
from pathlib import Path
from typing import assert_never

import child_run_candidate_example_fixture as example_fixture
import child_run_owner_fixture as owner_fixture
import projectkoios.workflow_sdk as sdk_root
import projectkoios.workflow_sdk.child_run as child_run_package
import projectkoios.workflow_sdk.child_run.creation as creation_module
import projectkoios.workflow_sdk.child_run.observation as observation_module
from child_run_candidate_example_fixture import (
    make_create_result_examples,
    make_creator_example_inputs,
    make_observe_result_examples,
    make_observer_example_inputs,
)
from child_run_owner_fixture import (
    FakeSimulationChildAction,
    FakeSimulationObservationAction,
    SimulationChildAction,
    SimulationObservationAction,
)
from projectkoios.workflow_sdk.child_run.creation import (
    ChildRunCreateCommand,
    ChildRunCreateConflict,
    ChildRunCreated,
    ChildRunCreateError,
    ChildRunCreateExactExisting,
    ChildRunCreateIndeterminate,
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
    ChildRunObserveQuery,
    ChildRunObserveResult,
    ChildRunObserveResults,
    ChildRunRegistryObserver,
    narrow_child_run_observe_result,
)

# dx3-example: creator-composition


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


# dx3-example: observer-composition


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


# dx3-example: exhaustive-create


def consume_create(
    *, creator: ChildRunCreator, command: ChildRunCreateCommand
) -> ChildRunCreateResult:
    outcome = narrow_child_run_create_result(result=creator.create(command=command))
    match outcome:
        case ChildRunCreated():
            return outcome
        case ChildRunCreateExactExisting():
            return outcome
        case ChildRunCreateConflict():
            return outcome
        case ChildRunCreateRejected():
            return outcome
        case ChildRunCreateIndeterminate():
            return outcome
        case ChildRunCreateError():
            return outcome
        case unreachable:
            assert_never(unreachable)


# dx3-example: exhaustive-observe


def consume_observation(
    *, observer: ChildRunRegistryObserver, query: ChildRunObserveQuery
) -> ChildRunObserveResult:
    outcome = narrow_child_run_observe_result(result=observer.observe(query=query))
    match outcome:
        case ChildRunObservedExactExisting():
            return outcome
        case ChildRunObservedAbsent():
            return outcome
        case ChildRunObservedConflict():
            return outcome
        case ChildRunObserveIndeterminate():
            return outcome
        case ChildRunObserveError():
            return outcome
        case unreachable:
            assert_never(unreachable)


_SDK_ROOT = Path(__file__).parents[1]
_README = _SDK_ROOT / "README.md"
_GUIDE = _SDK_ROOT / "docs" / "child_run_candidate.md"
_TEST_SOURCE = Path(__file__)
_BUILDER_SOURCE = Path(example_fixture.__file__)
_PRODUCTION_SOURCE = _SDK_ROOT / "src" / "python" / "projectkoios" / "workflow_sdk"
_MARKERS = (
    "creator-composition",
    "observer-composition",
    "exhaustive-create",
    "exhaustive-observe",
)
_FUNCTIONS = {
    "creator-composition": "compose_simulation_creator",
    "observer-composition": "compose_simulation_observer",
    "exhaustive-create": "consume_create",
    "exhaustive-observe": "consume_observation",
}
_HEADINGS = (
    "# Child-run candidate guide",
    "## Status and non-adoption boundary",
    "## Direct-import surface",
    "## Nominal owner fixture used by executable evidence",
    "## Compose a creator",
    "## Compose an observer",
    "## Handle create results exhaustively",
    "## Handle observe results exhaustively",
    "## Platform and owner responsibility split",
    "## Validation and failure timing",
    "## What this candidate does not provide",
    "## Promotion remains separate",
)


def _guide_blocks() -> dict[str, str]:
    lines = _GUIDE.read_text().splitlines()
    blocks: dict[str, str] = {}
    index = 0
    while index < len(lines):
        if lines[index] != "```python":
            index += 1
            continue
        end = index + 1
        while end < len(lines) and lines[end] != "```":
            end += 1
        assert end < len(lines)
        body = lines[index + 1 : end]
        assert body
        prefix = "# dx3-example: "
        assert body[0].startswith(prefix)
        marker = body[0][len(prefix) :]
        assert marker not in blocks
        blocks[marker] = "\n".join(body[1:]) + "\n"
        index = end + 1
    return blocks


def _import_map(tree: ast.Module) -> dict[str, str]:
    imports: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom):
            assert node.module is not None
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return imports


def _function(tree: ast.Module, name: str) -> ast.FunctionDef:
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    assert len(matches) == 1
    return matches[0]


def _loaded_names(node: ast.AST) -> set[str]:
    return {
        item.id
        for item in ast.walk(node)
        if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)
    }


def _fixed_result_creator(
    *,
    binding: ChildRunCreatorDeploymentBinding,
    result: ChildRunCreateResult,
) -> ChildRunCreator:
    class FixedResultCreator(ChildRunCreator):
        __slots__ = ()

        @property
        def deployment_binding(self) -> ChildRunCreatorDeploymentBinding:
            return binding

        def _create(self, *, command: ChildRunCreateCommand) -> ChildRunCreateResult:
            return result

    return FixedResultCreator()


def _fixed_result_observer(
    *, result: ChildRunObserveResult
) -> ChildRunRegistryObserver:
    class FixedResultObserver(ChildRunRegistryObserver):
        __slots__ = ()

        def _observe(self, *, query: ChildRunObserveQuery) -> ChildRunObserveResult:
            return result

    return FixedResultObserver()


def test_readme_routes_to_unreleased_non_adopted_candidate_guide() -> None:
    readme = _README.read_text()
    normalized = " ".join(readme.split())
    assert "### Child-run candidate guide" in readme
    assert "[child-run candidate guide](docs/child_run_candidate.md)" in readme
    assert "**unreleased candidate direct imports**" in readme
    assert "executable conformance evidence" in normalized
    assert "not a supported public API" in normalized
    assert "does not authorize owner adoption" in normalized


def test_guide_shape_labels_and_fences_are_exact() -> None:
    guide = _GUIDE.read_text()
    headings: list[str] = []
    in_fence = False
    for line in guide.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and line.startswith(("# ", "## ")):
            headings.append(line)
    assert tuple(headings) == _HEADINGS
    assert guide.count("**unreleased candidate direct imports**") == 5
    assert guide.count("```python") == 4
    assert guide.count("# dx3-example: ") == 4
    assert tuple(_guide_blocks()) == _MARKERS
    test_tree = ast.parse(_TEST_SOURCE.read_text())
    assert (
        len(
            [
                node
                for node in test_tree.body
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
            ]
        )
        == 10
    )
    for forbidden in (
        "This candidate is stable",
        "This candidate is supported",
        "production-ready",
        "owners must adopt",
        "safe to deploy",
    ):
        assert forbidden not in guide


def test_documented_examples_match_checked_source_ast() -> None:
    source_tree = ast.parse(_TEST_SOURCE.read_text())
    source_imports = _import_map(source_tree)
    blocks = _guide_blocks()
    assert tuple(blocks) == _MARKERS
    for marker, function_name in _FUNCTIONS.items():
        documented_tree = ast.parse(blocks[marker])
        documented_function = _function(documented_tree, function_name)
        checked_function = _function(source_tree, function_name)
        assert ast.dump(documented_function, include_attributes=False) == ast.dump(
            checked_function,
            include_attributes=False,
        )
        documented_imports = _import_map(documented_tree)
        required_imports = {
            name: source_imports[name]
            for name in _loaded_names(documented_function) & source_imports.keys()
        }
        assert documented_imports == required_imports


def test_creator_example_preserves_nominal_evidence() -> None:
    binding, command, action = make_creator_example_inputs()
    creator = compose_simulation_creator(binding=binding, action=action)
    assert creator.deployment_binding is binding
    result = creator.create(command=command)
    assert type(result) is ChildRunCreated
    assert result.command_identity == command.identity
    assert (
        result.relation.creation_request_identity == command.creation_request_identity
    )
    assert action.client.create_commands == [command]


def test_observer_example_preserves_nominal_evidence() -> None:
    query, action = make_observer_example_inputs()
    observer = compose_simulation_observer(action=action)
    result = observer.observe(query=query)
    assert type(result) is ChildRunObservedExactExisting
    assert result.query_identity == query.identity
    assert result.relation.creation_request_identity == query.creation_request_identity
    assert result.observed_registry_snapshot_identity is (
        query.requested_registry_snapshot_identity
    )
    assert action.client.observe_queries == [query]


def test_create_consumer_preserves_each_exact_nominal_result() -> None:
    binding, command, results = make_create_result_examples()
    assert tuple(type(result) for result in results) == (
        ChildRunCreated,
        ChildRunCreateExactExisting,
        ChildRunCreateConflict,
        ChildRunCreateRejected,
        ChildRunCreateIndeterminate,
        ChildRunCreateError,
    )
    for result in results:
        returned = consume_create(
            creator=_fixed_result_creator(binding=binding, result=result),
            command=command,
        )
        assert returned is result


def test_observe_consumer_preserves_each_exact_nominal_result() -> None:
    query, results = make_observe_result_examples()
    assert tuple(type(result) for result in results) == (
        ChildRunObservedExactExisting,
        ChildRunObservedAbsent,
        ChildRunObservedConflict,
        ChildRunObserveIndeterminate,
        ChildRunObserveError,
    )
    for result in results:
        returned = consume_observation(
            observer=_fixed_result_observer(result=result),
            query=query,
        )
        assert returned is result


def test_builder_reuses_fixture_types_and_allocates_distinct_state() -> None:
    assert owner_fixture.FakeSimulationChildAction is FakeSimulationChildAction
    assert (
        owner_fixture.FakeSimulationObservationAction is FakeSimulationObservationAction
    )
    first_binding, first_command, first_action = make_creator_example_inputs()
    second_binding, second_command, second_action = make_creator_example_inputs()
    assert type(first_action) is FakeSimulationChildAction
    assert type(second_action) is FakeSimulationChildAction
    assert isinstance(first_action, SimulationChildAction)
    assert isinstance(second_action, SimulationChildAction)
    assert first_action is not second_action
    assert first_action.client is not second_action.client
    assert (
        first_action.client.create_commands is not second_action.client.create_commands
    )
    compose_simulation_creator(
        binding=first_binding,
        action=first_action,
    ).create(command=first_command)
    assert first_action.client.create_commands == [first_command]
    assert second_action.client.create_commands == []
    first_query, first_observer_action = make_observer_example_inputs()
    second_query, second_observer_action = make_observer_example_inputs()
    assert type(first_observer_action) is FakeSimulationObservationAction
    assert type(second_observer_action) is FakeSimulationObservationAction
    assert isinstance(first_observer_action, SimulationObservationAction)
    assert isinstance(second_observer_action, SimulationObservationAction)
    assert first_observer_action.client is not second_observer_action.client
    compose_simulation_observer(action=first_observer_action).observe(query=first_query)
    assert first_observer_action.client.observe_queries == [first_query]
    assert second_observer_action.client.observe_queries == []
    assert first_query == second_query


def test_new_test_import_graphs_and_production_direction_are_exact() -> None:
    builder_tree = ast.parse(_BUILDER_SOURCE.read_text())
    test_tree = ast.parse(_TEST_SOURCE.read_text())

    def imported_modules(tree: ast.Module) -> set[str]:
        modules: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module not in (
                None,
                "__future__",
            ):
                modules.add(node.module)
        return modules

    assert not any(isinstance(node, ast.ClassDef) for node in ast.walk(builder_tree))
    assert not any(
        isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        for node in builder_tree.body
    )
    expected_example_classes = {
        ("ConfiguredSimulationChildCreator", "ChildRunCreator"),
        ("ConfiguredSimulationChildObserver", "ChildRunRegistryObserver"),
        ("FixedResultCreator", "ChildRunCreator"),
        ("FixedResultObserver", "ChildRunRegistryObserver"),
    }
    example_classes = [
        node for node in ast.walk(test_tree) if isinstance(node, ast.ClassDef)
    ]
    assert len(example_classes) == len(expected_example_classes)
    assert {
        (node.name, ast.unparse(node.bases[0]))
        for node in example_classes
        if len(node.bases) == 1
    } == expected_example_classes
    assert all(len(node.bases) == 1 for node in example_classes)
    fixture_definition_names = {
        "CreatedChildEvidence",
        "FakeSimulationChildAction",
        "FakeSimulationObservationAction",
        "FakeSimulationProviderClient",
        "ObservedExactEvidence",
        "SimulationChildAction",
        "SimulationObservationAction",
    }
    assert fixture_definition_names.isdisjoint(
        node.name
        for node in ast.walk(test_tree)
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    )
    assert all(
        ast.unparse(node.bases[0])
        not in {"SimulationChildAction", "SimulationObservationAction"}
        for node in example_classes
    )
    assert imported_modules(builder_tree) == {
        "child_run_owner_fixture",
        "projectkoios.workflow_sdk.child_run.creation",
        "projectkoios.workflow_sdk.child_run.observation",
        "projectkoios.workflow_sdk.child_run.structure",
        "projectkoios.workflow_sdk.definitions",
        "projectkoios.workflow_sdk.identities",
        "projectkoios.workflow_sdk.payloads",
    }
    assert imported_modules(test_tree) == {
        "ast",
        "child_run_candidate_example_fixture",
        "child_run_owner_fixture",
        "importlib",
        "pathlib",
        "projectkoios.workflow_sdk",
        "projectkoios.workflow_sdk.child_run",
        "projectkoios.workflow_sdk.child_run.creation",
        "projectkoios.workflow_sdk.child_run.observation",
        "typing",
    }
    forbidden_dynamic_names = {
        "__builtins__",
        "__import__",
        "compile",
        "delattr",
        "dir",
        "eval",
        "exec",
        "getattr",
        "globals",
        "hasattr",
        "locals",
        "setattr",
        "vars",
    }
    forbidden_dynamic_attributes = {
        "exec_module",
        "find_spec",
        "getattr_static",
        "getmembers",
        "getsource",
        "import_module",
        "module_from_spec",
        "modules",
        "open",
        "setprofile",
        "settrace",
        "signature",
        "spec_from_file_location",
        "write_bytes",
        "write_text",
    }
    for tree in (builder_tree, test_tree):
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert not any(
                    isinstance(item, (ast.Import, ast.ImportFrom))
                    for item in ast.walk(node)
                )
            if isinstance(node, ast.Name):
                assert node.id != "TYPE_CHECKING"
                assert node.id not in forbidden_dynamic_names
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    assert node.func.id not in forbidden_dynamic_names
                elif isinstance(node.func, ast.Attribute):
                    assert node.func.attr not in forbidden_dynamic_attributes
            if isinstance(node, ast.Attribute):
                assert node.attr not in forbidden_dynamic_attributes | {
                    "meta_path",
                    "path_hooks",
                }
        imported = imported_modules(tree)
        assert not any(
            part.startswith("_") for name in imported for part in name.split(".")
        )
    forbidden = {
        "child_run_candidate_example_fixture",
        "test_child_run_candidate_examples",
    }
    for path in _PRODUCTION_SOURCE.rglob("*.py"):
        tree = ast.parse(path.read_text())
        assert imported_modules(tree).isdisjoint(forbidden)


def test_candidate_privacy_discovery_and_wheel_membership_are_exact() -> None:
    assert sdk_root.__all__ == ["WORKFLOW_SDK_CONTRACT_ID", "WORKFLOW_SDK_VERSION"]
    assert child_run_package.__all__ == ()
    assert creation_module.__all__ == ()
    assert observation_module.__all__ == ()
    assert owner_fixture.__file__ is not None
    assert example_fixture.__file__ is not None
    assert Path(owner_fixture.__file__).parent == _TEST_SOURCE.parent
    assert Path(example_fixture.__file__).parent == _TEST_SOURCE.parent
    for module in (sdk_root, child_run_package):
        assert "ChildRunCreator" not in module.__dict__
        assert "ChildRunCreateResults" not in module.__dict__
        assert "ChildRunRegistryObserver" not in module.__dict__
        assert "ChildRunObserveResults" not in module.__dict__
    assert ChildRunCreator.__module__ == (
        "projectkoios.workflow_sdk.child_run.creation"
    )
    assert ChildRunRegistryObserver.__module__ == (
        "projectkoios.workflow_sdk.child_run.observation"
    )
    distribution_files = metadata.files("projectkoios-workflow-sdk")
    assert distribution_files is not None
    packaged = {path.as_posix() for path in distribution_files}
    for forbidden in (
        "child_run_candidate.md",
        "child_run_candidate_example_fixture.py",
        "child_run_owner_fixture.py",
        "test_child_run_candidate_examples.py",
    ):
        assert not any(path.endswith(forbidden) for path in packaged)
