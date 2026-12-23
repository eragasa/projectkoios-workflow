"""Verify structural boundaries for effectful execution checkpoint EEA-3.

The artifact owner is the bounded engine and pure effectful replay architecture.
These ordinary software-verification source checks complement behavioral tests;
they do not prove owner correctness, production readiness, protected-effect
safety, deployment, reconciliation, or adoption.
"""

from __future__ import annotations

import ast
from dataclasses import fields
from pathlib import Path

from projectkoios.workflow.execution.effectful import (
    WorkflowEffectfulEngine,
    WorkflowEffectfulReplay,
    WorkflowEffectfulReplayState,
    WorkflowEffectfulRunResult,
)


class TestEffectfulExecutionEea3:
    """Own structural verification for the EEA-3 architecture artifact.

    Literal inventories and parsed public source provide bounded structural
    oracles. Passing does not replace semantic, compatibility, or effect-safety
    review of the implementation.
    """

    def _package(self, *, repository_root: Path) -> Path:
        """Return the maintained effectful source package.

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

    def test__modules__add_only_bounded_engine_and_replay(
        self, *, repository_root: Path
    ) -> None:
        """Require the exact EEA-3 package module inventory.

        Parameters
        ----------
        repository_root
            Active checkout used for literal filename evidence.

        The public package directory is enumerated without generated metadata.
        The exact literal filename set is the oracle and equality is required.
        This establishes only EEA-3 module shape, not module behavior.
        """
        package: Path = self._package(repository_root=repository_root)
        names: set[str] = {path.name for path in package.glob("*.py")}

        assert names == {
            "__init__.py",
            "engine.py",
            "history.py",
            "keys.py",
            "plan.py",
            "ports.py",
            "replay.py",
            "scheduler.py",
        }

    def test__public_types__come_from_exact_owner_modules(self) -> None:
        """Expose public records from their exact implementation owners.

        Public ``__module__`` values and a literal replay-state field tuple are
        the independent structural oracles. Exact equality is required. This
        test does not establish behavioral correctness or compatibility.
        """
        assert WorkflowEffectfulEngine.__module__.endswith(".effectful.engine")
        assert WorkflowEffectfulRunResult.__module__.endswith(
            ".effectful.engine"
        )
        assert WorkflowEffectfulReplay.__module__.endswith(".effectful.replay")
        assert WorkflowEffectfulReplayState.__module__.endswith(
            ".effectful.replay"
        )
        assert tuple(
            item.name for item in fields(WorkflowEffectfulReplayState)
        ) == (
            "marking_state",
            "marking_revision",
            "transition_count",
            "occurrence_count",
            "pending_occurrence",
            "pending_intent",
            "pending_outcome",
            "retained_intent",
            "retained_outcome",
            "settlement",
        )

    def test__replay__contains_no_possible_entry_calls(
        self, *, repository_root: Path
    ) -> None:
        """Keep owner preparation and start calls out of retained replay.

        Parameters
        ----------
        repository_root
            Active checkout used to parse replay syntax.

        The maintained replay module is parsed through the standard AST. The
        prohibited public-call names are the independent oracle and must be
        absent. Dynamic behavior or owner-loader correctness is not proved.
        """
        package: Path = self._package(repository_root=repository_root)
        replay_source: str = (package / "replay.py").read_text(encoding="utf-8")
        replay_tree: ast.Module = ast.parse(replay_source)
        called_attributes: set[str] = {
            node.func.attr
            for node in ast.walk(replay_tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
        }

        assert "prepare" not in called_attributes
        assert "start" not in called_attributes
        assert "compare_and_append" not in called_attributes

    def test__engine__documents_non_obvious_ordering_fences(
        self, *, repository_root: Path
    ) -> None:
        """Require rationale for entry and lost acknowledgements.

        Parameters
        ----------
        repository_root
            Active checkout used for maintained rationale-comment evidence.

        Literal rationale phrases required by the accepted architecture are
        searched in maintained source. Presence is the acceptance condition.
        This structural check does not prove the implementation follows them.
        """
        package: Path = self._package(repository_root=repository_root)
        source: str = (package / "engine.py").read_text(encoding="utf-8")

        assert "Inputs and their request commitment must exist" in source
        assert "This is the sole possible-entry call" in source
        assert "A retained intent link is an invocation fence" in source
        assert (
            "Idempotence and lost acknowledgement prove no invocation right"
            in source
        )

    def test__policy__parameters_and_assignable_locals_are_explicit(
        self, *, repository_root: Path
    ) -> None:
        """Require individual parameter docs and assignable local annotations.

        Parameters
        ----------
        repository_root
            Active checkout used to parse the materially changed EEA-3 files.

        The standard AST and literal NumPy parameter headers are independent
        structural oracles. Every non-instance parameter must be typed and own
        one ungrouped entry, while names assigned where annotation syntax is
        available must have an annotation. Comprehension targets are excluded
        because Python provides no annotation syntax at that target position.
        This audit does not establish semantic docstring quality.
        """
        package: Path = self._package(repository_root=repository_root)
        paths: tuple[Path, ...] = (
            package / "history.py",
            package / "engine.py",
            package / "replay.py",
            repository_root
            / "tests"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "effectful"
            / "test__RunHistory.py",
            repository_root
            / "tests"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "effectful"
            / "test__effectful_execution_eea3.py",
        )
        path: Path
        for path in paths:
            tree: ast.Module = ast.parse(path.read_text(encoding="utf-8"))
            node: ast.AST
            for node in ast.walk(tree):
                if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                    continue
                parameters: list[ast.arg] = [
                    argument
                    for argument in (
                        *node.args.posonlyargs,
                        *node.args.args,
                        *node.args.kwonlyargs,
                    )
                    if argument.arg not in {"self", "cls"}
                ]
                argument: ast.arg
                for argument in parameters:
                    assert argument.annotation is not None, (path, node.name)
                if parameters:
                    docstring: str = ast.get_docstring(node) or ""
                    assert "Parameters\n----------" in docstring
                    section: str = docstring.split("Parameters\n----------", 1)[
                        1
                    ].split("\n\n", 1)[0]
                    entries: list[str] = [
                        line.split(" : ", 1)[0]
                        for line in section.splitlines()
                        if line and not line.startswith(" ")
                    ]
                    entry: str
                    for entry in entries:
                        assert "," not in entry, (path, node.name, entry)
                    for argument in parameters:
                        assert argument.arg in entries, (
                            path,
                            node.name,
                            argument.arg,
                        )
                annotated_names: set[str] = {
                    descendant.target.id
                    for descendant in ast.walk(node)
                    if isinstance(descendant, ast.AnnAssign)
                    and isinstance(descendant.target, ast.Name)
                }
                parameter_names: set[str] = {
                    argument.arg
                    for argument in (
                        *node.args.posonlyargs,
                        *node.args.args,
                        *node.args.kwonlyargs,
                    )
                }
                descendant: ast.AST
                for descendant in ast.walk(node):
                    targets: list[ast.expr] = []
                    if isinstance(descendant, ast.Assign):
                        targets = list(descendant.targets)
                    elif isinstance(descendant, ast.For | ast.NamedExpr):
                        targets = [descendant.target]
                    target: ast.expr
                    for target in targets:
                        assigned: ast.AST
                        for assigned in ast.walk(target):
                            if isinstance(assigned, ast.Name):
                                assert assigned.id in (
                                    annotated_names | parameter_names
                                ), (path, node.name, assigned.id)

    def test__architecture__covers_modules_and_public_classes(
        self, *, repository_root: Path
    ) -> None:
        """Require substantive three-file architecture boundaries.

        Parameters
        ----------
        repository_root
            Active checkout used to inspect maintained architecture documents.

        Each declared module and public-class boundary must contain the exact
        three document names and substantive responsibility text. Literal
        presence and minimum size are the oracles; prose correctness still
        requires human review.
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
            base / "engine",
            base / "engine" / "WorkflowEffectfulEngine",
            base / "engine" / "WorkflowEffectfulRunResult",
            base / "engine" / "WorkflowEffectfulRunResultKind",
            base / "replay",
            base / "replay" / "WorkflowEffectfulReplay",
            base / "replay" / "WorkflowEffectfulReplayState",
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
