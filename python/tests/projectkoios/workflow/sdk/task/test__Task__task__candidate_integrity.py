from __future__ import annotations

import re
import tomllib
from pathlib import Path

_TEST_MODULE_NAME = re.compile(
    r"test__[A-Z][A-Za-z0-9]*__[a-z0-9_]+__[a-z0-9_]+[.]py\Z"
)


def test_sdk_tests_use_class_module_slug_file_names(sdk_test_root: Path) -> None:
    test_files = tuple(sdk_test_root.rglob("test*.py"))
    assert test_files
    assert all(_TEST_MODULE_NAME.fullmatch(path.name) for path in test_files)


def test_sdk_declares_exact_mothership_dependency_and_pinned_uv_source(
    sdk_distribution_root: Path,
) -> None:
    sdk_pyproject_path = sdk_distribution_root / "pyproject.toml"
    metadata = tomllib.loads(sdk_pyproject_path.read_text())
    assert metadata["project"]["dependencies"] == ["projectkoios==0.2.1"]
    assert "task-workflow-candidate" not in metadata["project"].get(
        "optional-dependencies", {}
    )

    source_pin = (
        'projectkoios = { git = "https://github.com/eragasa/projectkoios.git", '
        'rev = "e04fd9a715f3cd8546186fec7fb07bbda41238b1" }'
    )
    sdk_pyproject = sdk_pyproject_path.read_text()
    assert source_pin in sdk_pyproject

    repository_pyproject = sdk_distribution_root.parent / "pyproject.toml"
    if repository_pyproject.exists():
        root_text = repository_pyproject.read_text()
        assert '"projectkoios-workflow-sdk==0.2.0a1"' in root_text
        assert '"projectkoios==0.2.1"' in root_text
        assert source_pin in root_text
