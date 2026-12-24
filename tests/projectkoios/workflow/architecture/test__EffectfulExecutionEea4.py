"""Verify structural boundaries for Workflow-owned EEA-4 admission.

The artifact owner is the nominal preparation and final authorization fence plus
public retained-outcome history admission. These source checks complement
behavioral tests; they authorize no owner call, effect, integration, commit,
release, deployment, or adoption.
"""

from __future__ import annotations

import ast
from dataclasses import fields
from pathlib import Path

from projectkoios.workflow.execution.effectful import (
    StartAuthorizationAdmissionResult,
    StartAuthorizationAdmitter,
    TaskMethodPreparationResult,
    WorkflowEffectfulOutcomeAdmission,
    WorkflowEffectfulOutcomeAdmissionResult,
)


class TestEffectfulExecutionEea4:
    """Own structural verification for the Workflow EEA-4 artifact.

    Literal public ownership, source ordering, prohibited-call inventories, and
    architecture paths are independent bounded oracles. Passing does not prove
    concrete owner or application adapter correctness.
    """

    def _package(self, *, repository_root: Path) -> Path:
        """Return the maintained effectful execution package.

        Parameters
        ----------
        repository_root
            Active checkout supplied by the repository fixture.

        Returns
        -------
        Path
            Effectful execution package in the active checkout.
        """
        return (
            repository_root
            / "src"
            / "python"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "effectful"
        )

    def test__public_contracts__come_from_exact_owner_modules(self) -> None:
        """Expose EEA-4 contracts from their exact implementation owners.

        Public ``__module__`` values and literal typed-record field tuples are
        the independent structural oracles. This test does not establish
        adapter behavior or source compatibility beyond these exact contracts.
        """
        assert TaskMethodPreparationResult.__module__.endswith(
            ".effectful.ports"
        )
        assert StartAuthorizationAdmitter.__module__.endswith(
            ".effectful.ports"
        )
        assert StartAuthorizationAdmissionResult.__module__.endswith(
            ".effectful.ports"
        )
        assert WorkflowEffectfulOutcomeAdmission.__module__.endswith(
            ".effectful.engine"
        )
        assert WorkflowEffectfulOutcomeAdmissionResult.__module__.endswith(
            ".effectful.engine"
        )
        assert tuple(
            item.name for item in fields(TaskMethodPreparationResult)
        ) == ("retained_intent", "disposition")
        assert tuple(
            item.name for item in fields(StartAuthorizationAdmissionResult)
        ) == (
            "admission_kind",
            "run_identity",
            "implementation_binding_content_identity",
            "occurrence_identity",
            "attempt_identity",
            "intent_content_identity",
            "owner_intent_reference",
            "authorization_reference",
        )
        assert tuple(
            item.name
            for item in fields(WorkflowEffectfulOutcomeAdmissionResult)
        ) == (
            "append_status",
            "history_event",
            "run_history",
            "failure_reference",
            "code",
        )

    def test__engine__orders_all_three_pre_start_fences(
        self, *, repository_root: Path
    ) -> None:
        """Require pristine preparation and current admission before start.

        Parameters
        ----------
        repository_root
            Active checkout used for maintained source-order evidence.

        Literal source positions within the engine are the independent oracle.
        This check complements behavioral zero-start counters but does not prove
        a concrete adapter's owner-state or grant evaluation.
        """
        package: Path = self._package(repository_root=repository_root)
        source: str = (package / "engine.py").read_text(encoding="utf-8")
        pristine_position: int = source.index(
            "if preparation.disposition is not ("
        )
        admission_position: int = source.index(
            "self._start_authorization_admitter.admit"
        )
        start_position: int = source.index(
            "retained_outcome: RetainedOutcome = host.start"
        )

        assert pristine_position < admission_position < start_position
        assert "Only this fresh affirmative result" in source

    def test__outcome_validation__contains_no_owner_or_repository_calls(
        self, *, repository_root: Path
    ) -> None:
        """Keep the public outcome validator pure and owner-free.

        Parameters
        ----------
        repository_root
            Active checkout used to parse the maintained engine syntax.

        The standard AST locates the exact class and ``validate`` method. A
        literal prohibited attribute-call set is the oracle. This does not
        establish semantic completeness of the pure validator.
        """
        package: Path = self._package(repository_root=repository_root)
        tree: ast.Module = ast.parse(
            (package / "engine.py").read_text(encoding="utf-8")
        )
        admission_class: ast.ClassDef = next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and node.name == "WorkflowEffectfulOutcomeAdmission"
        )
        validate_method: ast.FunctionDef = next(
            node
            for node in admission_class.body
            if isinstance(node, ast.FunctionDef) and node.name == "validate"
        )
        called_attributes: set[str] = {
            node.func.attr
            for node in ast.walk(validate_method)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
        }

        assert called_attributes.isdisjoint(
            {
                "prepare",
                "start",
                "load",
                "load_intent",
                "load_outcome",
                "compare_and_append",
                "reconcile",
                "cancel",
            }
        )

    def test__architecture__covers_new_public_boundaries(
        self, *, repository_root: Path
    ) -> None:
        """Require substantive three-file EEA-4 architecture boundaries.

        Parameters
        ----------
        repository_root
            Active checkout used to inspect maintained architecture documents.

        Literal paths, exact document names, minimum size, and responsibility
        headings are the independent oracles. Human review remains responsible
        for architectural quality and cross-owner agreement.
        """
        base: Path = (
            repository_root
            / "docs"
            / "architecture"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "effectful"
        )
        boundaries: tuple[Path, ...] = (
            base / "ports" / "TaskMethodPreparationResult",
            base / "ports" / "StartAuthorizationAdmitter",
            base / "engine" / "WorkflowEffectfulOutcomeAdmission",
        )
        boundary: Path
        document_name: str
        for boundary in boundaries:
            for document_name in (
                "index.md",
                "schematics.md",
                "implementation.md",
            ):
                document: Path = boundary / document_name
                content: str = document.read_text(encoding="utf-8")
                assert len(content) >= 200
                assert "Responsibility" in content
