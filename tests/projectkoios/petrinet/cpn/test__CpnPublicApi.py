"""Software verification of focused canonical CPN module ownership."""

from __future__ import annotations

import ast
from importlib import import_module
from itertools import chain
from pathlib import Path

import pytest

import projectkoios.petrinet.cpn as cpn

pytestmark = pytest.mark.software_verification

_EXPECTED_BY_MODULE = {
    "definitions": (
        "CpnArcDefinition",
        "CpnArcIdentity",
        "CpnColorDefinition",
        "CpnDefinition",
        "CpnPlaceDefinition",
        "CpnSelectionPolicy",
        "CpnTransitionDefinition",
    ),
    "enablement": (
        "CpnEnablementFailure",
        "CpnEnablementFailureCode",
        "CpnEnablementFailureIdentity",
        "CpnEnablementResult",
        "CpnEnablementResultIdentity",
        "CpnExpressionEvaluatorIdentity",
        "CpnOrderingPolicyIdentity",
        "CpnTransitionEnabler",
        "CpnTransitionEnablerIdentity",
    ),
    "expressions": (
        "CpnExpressionEvaluator",
        "CpnGuardEvaluationResult",
        "CpnGuardExpression",
        "CpnGuardOperator",
        "CpnInhibitorPattern",
        "CpnInputInscription",
        "CpnInputMode",
        "CpnOutputInscription",
        "CpnTokenPattern",
        "CpnTokenTemplate",
        "CpnValueExpression",
        "CpnValueExpressionKind",
    ),
    "firing": (
        "CpnFiringAudit",
        "CpnFiringFailure",
        "CpnFiringFailureCode",
        "CpnFiringFailureIdentity",
        "CpnFiringInput",
        "CpnFiringOutcomeKind",
        "CpnFiringResult",
        "CpnFiringResultIdentity",
        "CpnInhibitorEvaluation",
        "CpnProducedToken",
        "CpnTokenOccurrence",
        "CpnTransitionFirer",
        "CpnTransitionFirerIdentity",
    ),
    "markings": (
        "CpnBinding",
        "CpnBindingAssignment",
        "CpnBindingVariableIdentity",
        "CpnDefinitionIdentity",
        "CpnMarking",
        "CpnMarkingIdentity",
        "CpnPlaceIdentity",
        "CpnPlaceMarking",
        "CpnTransitionIdentity",
    ),
    "selection": (
        "CpnBindingSelector",
        "CpnBindingSelectorIdentity",
        "CpnSelectionDirective",
        "CpnSelectionDirectiveIdentity",
        "CpnSelectionFailureCode",
        "CpnSelectionOutcomeKind",
        "CpnSelectionResult",
        "CpnSelectionResultIdentity",
    ),
    "validation": (
        "CpnDefinitionValidator",
        "CpnMarkingValidator",
        "CpnValidationIssue",
        "CpnValidationIssueCode",
        "CpnValidationResult",
    ),
    "values": (
        "CpnColorIdentity",
        "CpnToken",
        "CpnTokenIdentity",
        "CpnValue",
        "CpnValueKind",
    ),
}


def _collect_import_names(package_root: Path) -> set[str]:
    trees = map(
        lambda path: ast.walk(ast.parse(path.read_text(encoding="utf-8"))),
        package_root.glob("*.py"),
    )
    nodes = tuple(chain.from_iterable(trees))
    direct = {
        alias.name
        for node in nodes
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    from_modules = {
        node.module
        for node in nodes
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }
    return direct | from_modules


def test__package_initializer__does_not_aggregate_symbols() -> None:
    assert not hasattr(cpn, "__all__")
    assert not any(name.startswith("Cpn") for name in vars(cpn))
    tree = ast.parse(Path(cpn.__file__).read_text())
    assert not any(
        isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body
    )


def test__focused_modules__own_the_exact_canonical_inventory() -> None:
    for module_name, expected in _EXPECTED_BY_MODULE.items():
        module = import_module(f"projectkoios.petrinet.cpn.{module_name}")
        owned = tuple(
            sorted(
                name
                for name, value in vars(module).items()
                if name.startswith("Cpn")
                and getattr(value, "__module__", None) == module.__name__
            )
        )
        assert owned == tuple(sorted(expected))


def test__canonical_package__excludes_domain_imports() -> None:
    package_root = Path(cpn.__file__).parent
    prohibited = (
        "projectkoios.workflow",
        "projectkoios.core",
        "projectkoios.runtime",
        "projectkoios.adapters",
        "projectkoios.ingestion",
        "projectkoios.research",
    )
    imported = _collect_import_names(package_root)
    assert not any(name.startswith(prohibited) for name in imported)
