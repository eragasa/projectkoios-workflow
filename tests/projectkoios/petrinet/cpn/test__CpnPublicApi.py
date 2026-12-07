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
    "arc.identifier": ("CpnArcIdentifier",),
    "binding.selector.service": ("CpnBindingSelector",),
    "binding.selector.version": ("CpnBindingSelectorVersion",),
    "binding.variable.name": ("CpnBindingVariableName",),
    "color.identifier": ("CpnColorIdentifier",),
    "content.identity": ("CpnContentIdentity",),
    "definition.identifier": ("CpnDefinitionIdentifier",),
    "definitions": (
        "CpnArcDefinition",
        "CpnColorDefinition",
        "CpnDefinition",
        "CpnPlaceDefinition",
        "CpnSelectionPolicy",
        "CpnTransitionDefinition",
    ),
    "enablement.failure": (
        "CpnEnablementFailure",
        "CpnEnablementFailureCode",
    ),
    "enablement.result.identity": ("CpnEnablementResultContentIdentity",),
    "enablement.result.record": ("CpnEnablementResult",),
    "expression.evaluator.service": ("CpnExpressionEvaluator",),
    "expression.evaluator.version": ("CpnExpressionEvaluatorVersion",),
    "expressions": (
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
    "firing.audit": (
        "CpnFiringAudit",
        "CpnInhibitorEvaluation",
        "CpnProducedToken",
        "CpnTokenOccurrence",
    ),
    "firing.failure": (
        "CpnFiringFailure",
        "CpnFiringFailureCode",
    ),
    "firing.input": ("CpnFiringInput",),
    "firing.result.identity": ("CpnFiringResultContentIdentity",),
    "firing.result.record": (
        "CpnFiringOutcomeKind",
        "CpnFiringResult",
    ),
    "identifier.owner_scoped": ("CpnOwnerScopedIdentifier",),
    "marking.identifier": ("CpnMarkingIdentifier",),
    "markings": (
        "CpnBinding",
        "CpnBindingAssignment",
        "CpnMarking",
        "CpnPlaceMarking",
    ),
    "ordering.policy.version": ("CpnOrderingPolicyVersion",),
    "place.identifier": ("CpnPlaceIdentifier",),
    "selection.directive.identity": ("CpnSelectionDirectiveContentIdentity",),
    "selection.directive.record": ("CpnSelectionDirective",),
    "selection.result.identity": ("CpnSelectionResultContentIdentity",),
    "selection.result.record": (
        "CpnSelectionFailureCode",
        "CpnSelectionOutcomeKind",
        "CpnSelectionResult",
    ),
    "semantics.version": ("CpnSemanticsVersion",),
    "token.identifier": ("CpnTokenIdentifier",),
    "transition.enabler.service": ("CpnTransitionEnabler",),
    "transition.enabler.version": ("CpnTransitionEnablerVersion",),
    "transition.firer.service": ("CpnTransitionFirer",),
    "transition.firer.version": ("CpnTransitionFirerVersion",),
    "transition.identifier": ("CpnTransitionIdentifier",),
    "validation": (
        "CpnDefinitionValidator",
        "CpnMarkingValidator",
        "CpnValidationIssue",
        "CpnValidationIssueCode",
        "CpnValidationResult",
    ),
    "values": (
        "CpnToken",
        "CpnValue",
        "CpnValueKind",
    ),
}


def _collect_import_names(package_root: Path) -> set[str]:
    trees = map(
        lambda path: ast.walk(ast.parse(path.read_text(encoding="utf-8"))),
        package_root.rglob("*.py"),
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


def test__subpackage_initializers__remain_documentation_only() -> None:
    package_root = Path(cpn.__file__).parent
    for initializer in package_root.rglob("__init__.py"):
        tree = ast.parse(initializer.read_text())
        assert not any(
            isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body
        ), initializer
        relative_name = ".".join(
            initializer.parent.relative_to(package_root.parent).parts
        )
        module_name = f"projectkoios.petrinet.{relative_name}"
        module = import_module(module_name)
        assert not hasattr(module, "__all__")
        assert not any(name.startswith("Cpn") for name in vars(module))


def test__focused_modules__own_the_exact_canonical_inventory() -> None:
    for module_name, expected in _EXPECTED_BY_MODULE.items():
        module = import_module(f"projectkoios.petrinet.cpn.{module_name}")
        visible = tuple(
            sorted(name for name in vars(module) if name.startswith("Cpn"))
        )
        assert visible == tuple(sorted(expected))
        assert all(
            getattr(vars(module)[name], "__module__", None) == module.__name__
            for name in visible
        )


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
