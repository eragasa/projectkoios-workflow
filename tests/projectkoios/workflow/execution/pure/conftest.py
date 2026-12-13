"""Lifecycle fixtures for pure Workflow software-verification tests.

The fixture resolves maintained compiler source inputs against the active pytest
repository root. It performs no production discovery, external-owner operation,
durable persistence, deployment, or release verification.
"""

from __future__ import annotations

import importlib.util
import sys
from importlib.machinery import ModuleSpec
from pathlib import Path
from types import ModuleType

import pytest
from _support import PureExecutionFixture  # type: ignore[import-not-found]


@pytest.fixture(scope="session")
def pure_execution_fixture(repository_root: Path) -> PureExecutionFixture:
    """Return shared immutable construction support for this test package.

    Parameters
    ----------
    repository_root
        Active checkout root supplied by the repository-level pytest fixture.

    Returns
    -------
    PureExecutionFixture
        Session-scoped support bound to the maintained compiler source fixture.

    Notes
    -----
    Dynamic loading avoids inventing a second source-model fixture while keeping
    the path relative to the active checkout. The loaded source is test setup,
    not an independent oracle for pure execution outcomes.
    """
    path: Path = (
        repository_root
        / "tests"
        / "projectkoios"
        / "workflow"
        / "compilation"
        / "_source_fixture.py"
    )
    spec: ModuleSpec | None = importlib.util.spec_from_file_location(
        name="workflow_compilation_source_fixture_for_pure_execution",
        location=path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load the compiler source fixture")
    source_fixture: ModuleType = importlib.util.module_from_spec(spec=spec)
    sys.modules[spec.name] = source_fixture
    spec.loader.exec_module(module=source_fixture)
    return PureExecutionFixture(source_fixture=source_fixture)
