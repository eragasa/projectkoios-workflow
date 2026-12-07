"""Restricted dependency and source-boundary evidence for the SNAKES spike."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PACKAGE = ROOT / "src/python/projectkoios/petrinet/snakes"
REVISION = "c959528c3b35c12563b7ba291ca036e1ebb58f7e"


def test__optional_dependency__is_exact_and_named() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert project["project"]["optional-dependencies"]["snakes-spike"] == [
        "projectkoios-snakes @ git+https://github.com/eragasa/"
        f"projectkoios-snakes.git@{REVISION}"
    ]
    lock_text = (ROOT / "uv.lock").read_text()
    assert f"?rev={REVISION}#{REVISION}" in lock_text
    assert "extra == 'snakes-spike'" in lock_text


def test__base_import_surface__has_no_eager_snakes_import() -> None:
    tree = ast.parse((PACKAGE / "engine.py").read_text())
    imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }
    assert not any(
        name == "snakes" or name.startswith("snakes.") for name in imports
    )


def test__runtime_loader__rejects_same_version_path_shadow(
    tmp_path: Path,
) -> None:
    package = tmp_path / "snakes"
    package.mkdir()
    (package / "__init__.py").write_text('version = "0.9.33"\n')
    environment = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join(
        (str(tmp_path), environment.get("PYTHONPATH", ""))
    )
    script = """
from projectkoios.petrinet.snakes.errors import (
    SnakesExperimentalDependencyUnavailable,
)
from projectkoios.petrinet.snakes.runtime import ExactSnakesRuntimeLoader
try:
    ExactSnakesRuntimeLoader().load()
except SnakesExperimentalDependencyUnavailable:
    print("rejected")
else:
    raise SystemExit("shadow runtime was admitted")
"""

    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        env=environment,
        text=True,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "rejected"


def test__adapter_source__does_not_admit_dynamic_snakes_facilities() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in PACKAGE.glob("*.py")
    )
    prohibited = (
        "snakes.plugins",
        "snakes.pnml",
        "PetriNet.declare",
        "plugins.load",
        "caller_globals",
        "pickle",
        "pnml",
    )
    assert not any(value in source for value in prohibited)
