"""Shared pytest configuration for Workflow repository tests."""

from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def repository_root(pytestconfig: pytest.Config) -> Path:
    """Return the configured active Workflow checkout root."""
    return pytestconfig.rootpath


@pytest.fixture(scope="session")
def workflow_service_source_root(repository_root: Path) -> Path:
    """Return the Workflow service Python package root."""
    return repository_root / "src" / "python" / "projectkoios" / "workflow"


@pytest.fixture(scope="session")
def workflow_sdk_source_root(repository_root: Path) -> Path:
    """Return the Workflow SDK Python package root."""
    return (
        repository_root / "python" / "src" / "projectkoios" / "workflow" / "sdk"
    )
