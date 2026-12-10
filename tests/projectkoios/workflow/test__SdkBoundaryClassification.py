"""Enforce the classified child Workflow run SDK boundary."""

from __future__ import annotations

import ast
from pathlib import Path

import projectkoios.workflow.sdk as sdk_root
import projectkoios.workflow.sdk.workflow.child as sdk_child_run_root
from projectkoios.workflow import execution, persistence
from projectkoios.workflow.runtime import (
    child_workflow_run_coordination,
    child_workflow_run_creation,
    child_workflow_run_intent,
)

_OWNER_FACING_SDK_CANDIDATES = frozenset(
    {
        "ExperimentalWorkflowBackedTaskBinding",
        "ExperimentalWorkflowBackedTaskBindingIdentity",
        "ExperimentalWorkflowChildDefinitionIdentity",
        "ExperimentalWorkflowChildExportDeclaration",
        "ExperimentalWorkflowChildExportDeclarationIdentity",
        "ExperimentalWorkflowChildExportKind",
        "ExperimentalWorkflowChildRunCoordinationEvidence",
        "ExperimentalWorkflowChildRunCoordinationEvidenceIdentity",
        "ExperimentalWorkflowChildRunCoordinationEvidenceStatus",
        "ExperimentalWorkflowChildRunCoordinationSourceKind",
        "ExperimentalWorkflowChildRunCreationAttempt",
        "ExperimentalWorkflowChildRunCreationAttemptIdentity",
        "ExperimentalWorkflowChildRunCreationAttemptKind",
        "ExperimentalWorkflowChildRunCreationDispatch",
        "ExperimentalWorkflowChildRunCreationDispatchIdentity",
        "ExperimentalWorkflowChildRunCreationOperationIdentity",
        "ExperimentalWorkflowChildRunCreationPermit",
        "ExperimentalWorkflowChildRunCreationPermitIdentity",
        "ExperimentalWorkflowChildRunCreationRequestIdentity",
        "ExperimentalWorkflowChildRunCreator",
        "ExperimentalWorkflowChildRunIdempotencyIdentity",
        "ExperimentalWorkflowChildRunIdentity",
        "ExperimentalWorkflowChildRunIntent",
        "ExperimentalWorkflowChildRunIntentIdentity",
        "ExperimentalWorkflowChildRunRegistryObserver",
        "ExperimentalWorkflowChildRunRuntimeRelation",
        "ExperimentalWorkflowChildRunRuntimeRelationIdentity",
        "ExperimentalWorkflowExecutionPlanIdentity",
        "ExperimentalWorkflowTaskAttemptIdentity",
        "ExperimentalWorkflowTaskDefinitionIdentity",
        "ExperimentalWorkflowTaskInstanceIdentity",
        "ExperimentalWorkflowTaskInvocationIdentity",
        "ExperimentalWorkflowTaskOccurrenceIdentity",
    }
)

_WORKFLOW_ORCHESTRATION_IMPLEMENTATION = frozenset(
    {
        "ExperimentalWorkflowChildRunCoordinationEvidenceJsonCodec",
        "ExperimentalWorkflowChildRunCoordinationLoadStatus",
        "ExperimentalWorkflowChildRunCoordinationRepository",
        "ExperimentalWorkflowChildRunCoordinationRetentionStatus",
        "ExperimentalWorkflowChildRunCoordinator",
        "ExperimentalWorkflowChildRunCoordinatorResult",
        "ExperimentalWorkflowChildRunCoordinatorStatus",
        "ExperimentalWorkflowChildRunCreationAttemptJsonCodec",
        "ExperimentalWorkflowChildRunCreationAttemptLoadResult",
        "ExperimentalWorkflowChildRunCreationAttemptRetentionResult",
        "ExperimentalWorkflowChildRunCreationDispatchJsonCodec",
        "ExperimentalWorkflowChildRunCreationLoadStatus",
        "ExperimentalWorkflowChildRunCreationObservation",
        "ExperimentalWorkflowChildRunCreationObservationIdentity",
        "ExperimentalWorkflowChildRunCreationObservationJsonCodec",
        "ExperimentalWorkflowChildRunCreationObservationLoadResult",
        "ExperimentalWorkflowChildRunCreationObservationRetentionResult",
        "ExperimentalWorkflowChildRunCreationObservationStatus",
        "ExperimentalWorkflowChildRunCreationPermitValidationResult",
        "ExperimentalWorkflowChildRunCreationPermitValidationStatus",
        "ExperimentalWorkflowChildRunCreationRepository",
        "ExperimentalWorkflowChildRunCreationRetentionStatus",
        "ExperimentalWorkflowChildRunCreationService",
        "ExperimentalWorkflowChildRunDispatchLoadResult",
        "ExperimentalWorkflowChildRunDispatchRetentionResult",
        "ExperimentalWorkflowChildRunEvidenceLoadResult",
        "ExperimentalWorkflowChildRunEvidenceRetentionResult",
        "ExperimentalWorkflowChildRunIntentJsonCodec",
        "ExperimentalWorkflowChildRunIntentLoadResult",
        "ExperimentalWorkflowChildRunIntentLoadStatus",
        "ExperimentalWorkflowChildRunIntentRepository",
        "ExperimentalWorkflowChildRunIntentRetentionResult",
        "ExperimentalWorkflowChildRunIntentRetentionStatus",
        "ExperimentalWorkflowChildRunIntentService",
    }
)

_PERSISTENCE_ADAPTERS = frozenset(
    {
        "ExperimentalAtomicRevisionChildRunCoordinationRepository",
        "ExperimentalAtomicRevisionChildRunCreationRepository",
        "ExperimentalAtomicRevisionChildRunIntentRepository",
    }
)
_TRANSITIVE_CORE_IDENTITIES = frozenset(
    {
        "WorkflowDefinitionIdentity",
        "WorkflowExternalReferenceIdentity",
        "WorkflowRunIdentity",
        "WorkflowStateIdentity",
        "WorkflowSubjectIdentity",
    }
)


def test__every_child_workflow_run_export_has_one_classification() -> None:
    exported = _child_workflow_run_exports()
    categories = (
        _OWNER_FACING_SDK_CANDIDATES,
        _WORKFLOW_ORCHESTRATION_IMPLEMENTATION,
        _PERSISTENCE_ADAPTERS,
    )

    assert not (categories[0] & categories[1])
    assert not (categories[0] & categories[2])
    assert not (categories[1] & categories[2])
    assert set().union(*categories) == exported


def test__classification_document_names_every_classified_export(
    repository_root: Path,
) -> None:
    content = _classification_document(repository_root).read_text(
        encoding="utf-8"
    )

    for name in sorted(_child_workflow_run_exports()):
        assert f"`{name}`" in content, name


def test__transitive_core_identity_dependencies_are_explicit(
    repository_root: Path,
    workflow_service_source_root: Path,
) -> None:
    paths = tuple(
        (workflow_service_source_root / "runtime").glob(
            "*child_workflow_run*.py"
        )
    )
    imported = {
        name
        for name in _imported_names_from_module(
            paths, "projectkoios.workflow.core.identities"
        )
        if name.endswith("Identity")
    }
    content = _classification_document(repository_root).read_text(
        encoding="utf-8"
    )

    assert imported == _TRANSITIVE_CORE_IDENTITIES
    for name in sorted(imported):
        assert f"`{name}`" in content


def test__runtime_contract_modules_do_not_import_orchestration_or_effects(
    workflow_service_source_root: Path,
) -> None:
    modules = _imports_from(
        tuple(
            (workflow_service_source_root / "runtime").glob(
                "*child_workflow_run*.py"
            )
        )
    )
    forbidden = (
        "ksdft2effmass",
        "projectkoios.simulations",
        "projectkoios.workflow.execution",
        "projectkoios.workflow.persistence",
        "projectkoios.workflow.petrinet",
        "socket",
        "subprocess",
    )

    assert not _matching_imports(modules, forbidden)


def test__coordinator_does_not_import_persistence_or_owner_packages(
    workflow_service_source_root: Path,
) -> None:
    modules = _imports_from(
        (
            workflow_service_source_root
            / "execution"
            / "child_workflow_run_coordination.py",
        )
    )
    forbidden = (
        "ksdft2effmass",
        "projectkoios.simulations",
        "projectkoios.workflow.persistence",
        "projectkoios.workflow.petrinet",
    )

    assert not _matching_imports(modules, forbidden)


def test__persistence_adapters_do_not_import_execution_or_owner_packages(
    workflow_service_source_root: Path,
) -> None:
    modules = _imports_from(
        tuple(
            (workflow_service_source_root / "persistence").glob(
                "*child_workflow_run*.py"
            )
        )
    )
    forbidden = (
        "ksdft2effmass",
        "projectkoios.simulations",
        "projectkoios.workflow.execution",
        "projectkoios.workflow.petrinet",
    )

    assert not _matching_imports(modules, forbidden)


def test__candidate_sdk_preserves_frozen_root_and_separates_child_run(
    workflow_sdk_source_root: Path,
) -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(workflow_sdk_source_root.rglob("*.py"))
    )
    root_names = {name for name in vars(sdk_root) if not name.startswith("_")}
    child_run_root_names = {
        name for name in vars(sdk_child_run_root) if not name.startswith("_")
    }

    assert sdk_root.__all__ == [
        "WORKFLOW_SDK_CONTRACT_ID",
        "WORKFLOW_SDK_VERSION",
    ]
    assert not {name for name in root_names if "ChildRun" in name}
    assert "__all__" not in sdk_child_run_root.__dict__
    assert not {name for name in child_run_root_names if "ChildRun" in name}
    assert "ChildRun" in source
    assert "ExperimentalWorkflowChildRun" not in source
    assert "ExperimentalWorkflowBackedTask" not in source
    assert "child_workflow_run" not in source


def test__legacy_child_api_names_are_absent(repository_root: Path) -> None:
    paths = tuple(
        path
        for root in (
            repository_root / "src" / "python",
            repository_root / "tests",
        )
        for path in root.rglob("*.py")
    )
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(paths)
    )
    legacy_module_fragment = "_".join(("child", "task"))
    legacy_class_fragment = "".join(("ExperimentalWorkflowChild", "Task"))

    assert not any(legacy_module_fragment in path.name for path in paths)
    assert legacy_class_fragment not in source
    assert f"{legacy_module_fragment}_" not in source


def _classification_document(repository_root: Path) -> Path:
    return (
        repository_root
        / "docs"
        / "tasks"
        / "integrations"
        / "workflow_sdk_boundary_classification.md"
    )


def _child_workflow_run_exports() -> set[str]:
    runtime_exports = set(child_workflow_run_intent.__all__)
    runtime_exports.update(child_workflow_run_creation.__all__)
    runtime_exports.update(child_workflow_run_coordination.__all__)
    runtime_exports.update(
        name
        for name in execution.__all__
        if "ChildRun" in name or "WorkflowBackedTask" in name
    )
    runtime_exports.update(
        name
        for name in persistence.__all__
        if "ChildRun" in name or "WorkflowBackedTask" in name
    )
    return runtime_exports


def _imports_from(paths: tuple[Path, ...]) -> set[str]:
    modules: set[str] = set()
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                modules.add(node.module)
    return modules


def _imported_names_from_module(
    paths: tuple[Path, ...], module: str
) -> set[str]:
    names: set[str] = set()
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == module:
                names.update(alias.name for alias in node.names)
    return names


def _matching_imports(
    modules: set[str], forbidden: tuple[str, ...]
) -> set[str]:
    return {
        module
        for module in modules
        if any(
            module == prefix or module.startswith(f"{prefix}.")
            for prefix in forbidden
        )
    }
