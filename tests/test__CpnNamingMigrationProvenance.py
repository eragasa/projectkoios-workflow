"""Historical provenance and actual Cpn naming-migration evidence."""

from __future__ import annotations

import ast
import json
from importlib import import_module
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PARITY_PATH = (
    ROOT / "provenance" / "ksdft2effmass-colored-petri-net-consumer-parity.json"
)
SHADOW_PATH = ROOT / "provenance" / "colored-petri-net-shadow.json"
CPN_ROOT = ROOT / "src/python/projectkoios/petrinet/cpn"


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    assert type(value) is dict
    return value


def test__historical_evidence__remains_bound_to_the_observed_migration() -> (
    None
):
    parity = _load(PARITY_PATH)
    shadow = _load(SHADOW_PATH)

    assert parity["status"] == "read-only consumer migration parity evidence"
    assert parity["destination"]["import_root"] == (
        "projectkoios.workflow.petrinet.colored"
    )
    assert shadow["source"]["commit"] == (
        "be70e856911456402ea2b2562cd2508d0963e4d9"
    )
    expected = {
        item["destination_path"]: item["destination_sha256"]
        for item in shadow["production_files"]
    }
    observed = {
        item["upstream_path"]: item["sha256"] for item in parity["modules"]
    }
    assert observed == expected


def test__actual_cpn_migration__removes_the_historical_import_route() -> None:
    parity = _load(PARITY_PATH)

    assert all(
        not (ROOT / item["upstream_path"]).exists()
        for item in parity["modules"]
    )
    assert not (
        ROOT / "src/python/projectkoios/workflow/petrinet/colored"
    ).exists()
    assert CPN_ROOT.is_dir()


def test__actual_cpn_modules__declare_real_cpn_classes_without_aliases() -> (
    None
):
    module_names = tuple(
        ".".join(path.relative_to(CPN_ROOT).with_suffix("").parts)
        for path in CPN_ROOT.rglob("*.py")
        if path.name != "__init__.py"
    )
    declarations: list[type[object]] = []
    for module_name in module_names:
        module = import_module(f"projectkoios.petrinet.cpn.{module_name}")
        declarations.extend(
            value
            for name, value in vars(module).items()
            if name.startswith("Cpn")
            and isinstance(value, type)
            and value.__module__ == module.__name__
        )
    assert len(declarations) == 70
    assert all(item.__name__.startswith("Cpn") for item in declarations)
    assert not any(
        name.startswith("ColoredPetriNet")
        for module_name in module_names
        for name in vars(
            import_module(f"projectkoios.petrinet.cpn.{module_name}")
        )
    )


def test__actual_cpn_modules__retain_closed_dependency_direction() -> None:
    prohibited = ("ksdft2effmass", "projectkoios.workflow")

    for path in CPN_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            and node.level == 0
            and node.module is not None
        }
        assert not any(name.startswith(prohibited) for name in imports)


def test__content_identity_serialization__uses_projectkoios_ownership() -> None:
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in CPN_ROOT.rglob("*.py")
    )
    assert "projectkoios.serialization" in source
    assert "projectkoios.petrinet.cpn" in source
    assert "ksdft2effmass.petrinet.colored" not in source
