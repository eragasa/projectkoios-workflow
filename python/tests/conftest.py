"""Shared pytest configuration for the Workflow SDK distribution."""

from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def sdk_distribution_root(pytestconfig: pytest.Config) -> Path:
    """Return the Workflow SDK root in standalone and combined test runs."""
    configured_root = pytestconfig.rootpath
    nested_distribution = configured_root / "python"
    if (nested_distribution / "pyproject.toml").is_file():
        return nested_distribution
    return configured_root


@pytest.fixture(scope="session")
def sdk_source_root(sdk_distribution_root: Path) -> Path:
    """Return the configured Workflow SDK Python package root."""
    return sdk_distribution_root / "src" / "projectkoios" / "workflow" / "sdk"


@pytest.fixture(scope="session")
def sdk_test_root(sdk_distribution_root: Path) -> Path:
    """Return the configured Workflow SDK test root."""
    return sdk_distribution_root / "tests" / "projectkoios" / "workflow" / "sdk"


@pytest.fixture(scope="session")
def task_source_root(sdk_source_root: Path) -> Path:
    """Return the SDK Task package root."""
    return sdk_source_root / "task"


@pytest.fixture(scope="session")
def task_test_root(sdk_test_root: Path) -> Path:
    """Return the source-mirrored SDK Task test root."""
    return sdk_test_root / "task"


@pytest.fixture(scope="session")
def workflow_source_root(sdk_source_root: Path) -> Path:
    """Return the SDK Workflow package root."""
    return sdk_source_root / "workflow"


@pytest.fixture(scope="session")
def workflow_test_root(sdk_test_root: Path) -> Path:
    """Return the source-mirrored SDK Workflow test root."""
    return sdk_test_root / "workflow"


@pytest.fixture(scope="session")
def workflow_child_source_root(workflow_source_root: Path) -> Path:
    """Return the child Workflow contract package root."""
    return workflow_source_root / "child"


@pytest.fixture(scope="session")
def workflow_child_test_root(workflow_test_root: Path) -> Path:
    """Return the source-mirrored child Workflow test root."""
    return workflow_test_root / "child"
