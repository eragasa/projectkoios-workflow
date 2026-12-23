"""Verify structural boundaries through effectful execution checkpoint EEA-2.

The owner is the current effectful execution package and shared scheduling
architecture. These ordinary structural tests inspect maintained source and
public nominal types. They do not prove engine execution, owner effects,
persistence, deployment, or adoption.
"""

from __future__ import annotations

import ast
from dataclasses import fields
from pathlib import Path

from projectkoios.workflow.execution.effectful import (
    HistoryAppendResult,
    HistoryEvent,
    HistoryLoadResult,
    InputMaterializer,
    IntentLinked,
    OccurrenceSelected,
    OutcomeLinked,
    OwnerRecordLoader,
    RoutingCommitted,
    RunAdmitted,
    RunHistory,
    RunHistoryRepository,
    RunSettled,
    SuccessCommitted,
    TaskMethodHost,
    WorkflowEffectfulPlan,
    WorkflowEffectfulRoutingDecision,
    WorkflowEffectfulSchedulingFailed,
    WorkflowEffectfulSettledDecision,
    WorkflowEffectfulTaskDecision,
)


class TestEffectfulExecutionEea2:
    """Own structural tests for the bounded EEA-1 and EEA-2 implementation.

    The active checkout is supplied by the repository fixture. Literal module
    names, forbidden dependency tokens, and parsed syntax nodes form the
    independent structural oracles for this checkpoint.
    """

    def _package(self, *, repository_root: Path) -> Path:
        """Return the effectful implementation package in the active checkout.

        Parameters
        ----------
        repository_root
            Session-scoped active repository root supplied by pytest.

        Returns
        -------
        Path
            Repository-relative current effectful package path.

        Notes
        -----
        The method performs no discovery outside the active checkout.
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

    def test__modules__concise_semantic_package(
        self, *, repository_root: Path
    ) -> None:
        """Retain the six EEA-2 semantic modules in later checkpoints.

        Parameters
        ----------
        repository_root
            Active checkout root used to read maintained source.

        The literal baseline filename subset and forbidden naming tokens define
        acceptance while allowing separately reviewed later modules. Passing
        establishes only source organization, not API quality or behavior.
        """
        package: Path = self._package(repository_root=repository_root)
        paths: tuple[Path, ...] = tuple(package.glob("*.py"))
        source: str = "\n".join(
            path.read_text(encoding="utf-8") for path in paths
        )

        assert {
            "__init__.py",
            "history.py",
            "keys.py",
            "plan.py",
            "ports.py",
            "scheduler.py",
        } <= {path.name for path in paths}
        assert "Experimental" not in source
        assert "_effectful_workflow" not in source

    def test__dependencies__exclude_persistence_effects_and_pure_executor(
        self, *, repository_root: Path
    ) -> None:
        """Exclude implementation concerns deferred beyond EEA-2.

        Parameters
        ----------
        repository_root
            Active checkout root used to read maintained source.

        Forbidden import and persistence tokens are checked literally across the
        package. Acceptance does not prove the future engine or persistence
        design; it only bounds this checkpoint.
        """
        package: Path = self._package(repository_root=repository_root)
        source: str = "\n".join(
            path.read_text(encoding="utf-8") for path in package.glob("*.py")
        )

        assert "transition.enabler" not in source
        assert "binding.selector" not in source
        assert "sqlite" not in source.lower()
        assert "WorkflowPure" not in source

    def test__ports__nominal_abcs_not_protocols(
        self, *, repository_root: Path
    ) -> None:
        """Require nominal runtime-enforced port classes.

        Parameters
        ----------
        repository_root
            Active checkout root used to inspect the port implementation.

        The source must not use ``Protocol`` and every supported port must have
        ``ABC`` in its runtime inheritance chain. Passing does not demonstrate a
        correct concrete adapter.
        """
        package: Path = self._package(repository_root=repository_root)
        ports: str = (package / "ports.py").read_text(encoding="utf-8")

        assert "Protocol" not in ports
        assert any(
            base.__name__ == "ABC" for base in RunHistoryRepository.__mro__
        )
        assert any(base.__name__ == "ABC" for base in InputMaterializer.__mro__)
        assert any(base.__name__ == "ABC" for base in OwnerRecordLoader.__mro__)
        assert any(base.__name__ == "ABC" for base in TaskMethodHost.__mro__)

    def test__records__use_core_serialization_and_semantic_fields(
        self, *, repository_root: Path
    ) -> None:
        """Keep record names and JSON at the standard Mothership boundary.

        Parameters
        ----------
        repository_root
            Active checkout root used to inspect maintained source.

        Acceptance excludes a Workflow-specific codec module and direct JSON
        ownership. Retained records inherit final core JSON methods, and their
        durable fields use explicit identity, reference, and result roles.
        Behavioral round trips remain separate tests.
        """
        package: Path = self._package(repository_root=repository_root)
        source: str = "\n".join(
            path.read_text(encoding="utf-8") for path in package.glob("*.py")
        )

        assert not (package / "codec.py").exists()
        assert "import json" not in source
        assert "to_json" not in HistoryEvent.__dict__
        assert "from_json" not in HistoryEvent.__dict__
        assert "to_json" not in RunHistory.__dict__
        assert "from_json" not in RunHistory.__dict__

        assert tuple(item.name for item in fields(RunAdmitted)) == (
            "run_identity",
            "execution_plan_closure_identity",
            "execution_plan_identity",
            "canonical_cpn_definition_identity",
            "initial_marking",
            "initial_marking_revision",
            "repository_reference",
            "terminal_place_names",
            "maximum_transition_count",
            "contract_version",
        )
        assert tuple(item.name for item in fields(RoutingCommitted)) == (
            "selection_result_identity",
            "firing_result_identity",
            "transition_name",
            "binding_key",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "successor_marking",
            "successor_marking_revision",
        )
        assert tuple(item.name for item in fields(OccurrenceSelected)) == (
            "occurrence_identity",
            "implementation_binding_content_identity",
            "transition_name",
            "binding_key",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "occurrence_ordinal",
        )
        assert tuple(item.name for item in fields(IntentLinked)) == (
            "occurrence_identity",
            "attempt_identity",
            "implementation_binding_content_identity",
            "attempt_ordinal",
            "authorization_reference",
            "request_commitment",
            "intent_content_identity",
            "owner_intent_reference",
        )
        assert tuple(item.name for item in fields(OutcomeLinked)) == (
            "occurrence_identity",
            "attempt_identity",
            "intent_content_identity",
            "outcome_content_identity",
            "owner_outcome_reference",
            "outcome_kind",
        )
        assert tuple(item.name for item in fields(SuccessCommitted)) == (
            "occurrence_identity",
            "attempt_identity",
            "outcome_content_identity",
            "success_admission_identity",
            "firing_result_identity",
            "predecessor_marking_identifier",
            "predecessor_marking_revision",
            "successor_marking",
            "successor_marking_revision",
        )
        assert tuple(item.name for item in fields(RunSettled)) == (
            "settlement_kind",
            "marking_identifier",
            "marking_revision",
            "transition_count",
            "maximum_transition_count",
            "failure_reference",
        )
        assert tuple(item.name for item in fields(RunHistory)) == (
            "history_key",
            "repository_reference",
            "events",
            "contract_version",
        )
        assert tuple(item.name for item in fields(HistoryLoadResult)) == (
            "load_status",
            "run_history",
            "failure_reference",
        )
        assert tuple(item.name for item in fields(HistoryAppendResult)) == (
            "append_status",
            "history_event",
            "failure_reference",
        )
        assert tuple(item.name for item in fields(WorkflowEffectfulPlan)) == (
            "execution_plan_closure",
            "terminal_place_names",
            "contract_version",
            "effectful_binding_index",
        )
        assert tuple(
            item.name for item in fields(WorkflowEffectfulSettledDecision)
        ) == ("enablement_result", "selection_result")
        assert tuple(
            item.name for item in fields(WorkflowEffectfulRoutingDecision)
        ) == (
            "enablement_result",
            "selection_result",
            "selected_binding",
        )
        assert tuple(
            item.name for item in fields(WorkflowEffectfulTaskDecision)
        ) == (
            "enablement_result",
            "selection_result",
            "selected_binding",
            "implementation_binding",
        )
        assert tuple(
            item.name for item in fields(WorkflowEffectfulSchedulingFailed)
        ) == ("code", "enablement_result", "selection_result")

    def test__scheduler__one_kernel_owns_enablement_and_selection(
        self, *, repository_root: Path
    ) -> None:
        """Require one canonical importer and common route classification.

        Parameters
        ----------
        repository_root
            Active checkout root used to inspect maintained execution source.

        The exact importer paths are independent structural oracles. Pure and
        effectful wrappers plus development coordination must delegate to the
        same kernel without importing the CPN enabler or selector themselves.
        """
        workflow: Path = (
            repository_root / "src" / "python" / "projectkoios" / "workflow"
        )
        execution: Path = workflow / "execution"
        importers: set[str] = set()
        for path in workflow.rglob("*.py"):
            source: str = path.read_text(encoding="utf-8")
            if (
                "transition.enabler.service" in source
                or "binding.selector.service" in source
            ):
                importers.add(path.relative_to(workflow).as_posix())

        assert importers == {"execution/_scheduling.py"}
        for wrapper in (
            execution / "pure" / "scheduler.py",
            execution / "effectful" / "scheduler.py",
            workflow / "runtime" / "development" / "coordinator.py",
        ):
            wrapper_source: str = wrapper.read_text(encoding="utf-8")
            assert "WorkflowSequentialSchedulingKernel" in wrapper_source
            assert "CpnTransitionEnabler" not in wrapper_source
            assert "CpnBindingSelector" not in wrapper_source

        effectful_scheduler: str = (
            execution / "effectful" / "scheduler.py"
        ).read_text(encoding="utf-8")
        assert "CpnTransitionFirer" not in effectful_scheduler
        assert "TaskMethodHost" not in effectful_scheduler
        assert "RunHistoryRepository" not in effectful_scheduler

    def test__policy__future_docs_keyword_only_and_core_serialization(
        self, *, repository_root: Path
    ) -> None:
        """Enforce bounded-family syntax rules omitted by type checking.

        Parameters
        ----------
        repository_root
            Active checkout root used to parse maintained production modules.

        Every module must import future annotations, every defined class and
        method must be documented, EEA dataclasses must be keyword-only, and
        methods must be keyword-only except the inherited ``from_mapping``
        protocol. Serialization remains on inherited core record methods.
        """
        package: Path = self._package(repository_root=repository_root)
        state: Path = (
            repository_root
            / "python"
            / "src"
            / "projectkoios"
            / "petrinet"
            / "cpn"
            / "binding"
            / "state.py"
        )
        kernel: Path = (
            repository_root
            / "src"
            / "python"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "_scheduling.py"
        )
        paths: tuple[Path, ...] = (*package.glob("*.py"), kernel, state)
        for path in paths:
            tree: ast.Module = ast.parse(path.read_text(encoding="utf-8"))
            future_annotations: bool = any(
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
                and any(alias.name == "annotations" for alias in node.names)
                for node in tree.body
            )
            assert future_annotations, path
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef | ast.FunctionDef):
                    assert ast.get_docstring(node) is not None, (
                        path,
                        node.lineno,
                    )
                if isinstance(node, ast.FunctionDef):
                    docstring: str = ast.get_docstring(node) or ""
                    positional_count: int = len(node.args.args)
                    if node.args.args and node.args.args[0].arg in {
                        "self",
                        "cls",
                    }:
                        positional_count -= 1
                    parameter_count: int = (
                        positional_count
                        + len(node.args.kwonlyargs)
                        + int(node.args.vararg is not None)
                        + int(node.args.kwarg is not None)
                    )
                    if parameter_count:
                        assert "Parameters\n----------" in docstring, (
                            path,
                            node.lineno,
                        )
                    returns_value: bool = not (
                        isinstance(node.returns, ast.Constant)
                        and node.returns.value is None
                    )
                    if returns_value:
                        assert "Returns\n-------" in docstring, (
                            path,
                            node.lineno,
                        )
                    if any(
                        isinstance(descendant, ast.Raise)
                        for descendant in ast.walk(node)
                    ):
                        assert "Raises\n------" in docstring, (
                            path,
                            node.lineno,
                        )
                if isinstance(node, ast.ClassDef):
                    for decorator in node.decorator_list:
                        if not (
                            isinstance(decorator, ast.Call)
                            and isinstance(decorator.func, ast.Name)
                            and decorator.func.id == "dataclass"
                        ):
                            continue
                        keywords: dict[str, ast.expr] = {
                            keyword.arg: keyword.value
                            for keyword in decorator.keywords
                            if keyword.arg is not None
                        }
                        keyword_value: ast.expr | None = keywords.get("kw_only")
                        assert isinstance(keyword_value, ast.Constant)
                        assert keyword_value.value is True
                        class_docstring: str = ast.get_docstring(node) or ""
                        assert (
                            "Parameters\n----------" in class_docstring
                            or "Attributes\n----------" in class_docstring
                        ), (path, node.lineno)
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"serialize", "deserialize"}
                ):
                    expected_keyword: str = (
                        "record" if node.func.attr == "serialize" else "wire"
                    )
                    assert node.args == [], (path, node.lineno)
                    assert [keyword.arg for keyword in node.keywords] == [
                        expected_keyword
                    ], (path, node.lineno)
                if isinstance(node, ast.FunctionDef):
                    positional: list[ast.arg] = list(node.args.args)
                    if positional and positional[0].arg in {"self", "cls"}:
                        positional = positional[1:]
                    if node.name == "from_mapping":
                        assert [argument.arg for argument in positional] == [
                            "values"
                        ]
                    elif node.name == "binding_state":
                        assert [argument.arg for argument in positional] == [
                            "binding"
                        ]
                    else:
                        assert positional == [], (path, node.lineno)

        test_package: Path = (
            repository_root
            / "tests"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "effectful"
        )
        for test_path in test_package.glob("*.py"):
            test_tree: ast.Module = ast.parse(
                test_path.read_text(encoding="utf-8")
            )
            for call in ast.walk(test_tree):
                if not (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Attribute)
                    and call.func.attr in {"serialize", "deserialize"}
                ):
                    continue
                test_expected_keyword: str = (
                    "record" if call.func.attr == "serialize" else "wire"
                )
                assert call.args == [], (test_path, call.lineno)
                assert [keyword.arg for keyword in call.keywords] == [
                    test_expected_keyword
                ], (test_path, call.lineno)

    def test__ownership__no_dangling_helpers_static_methods_or_empty_services(
        self, *, repository_root: Path
    ) -> None:
        """Enforce the Python policy's function and constructor ownership rules.

        Parameters
        ----------
        repository_root
            Active checkout root used to parse maintained production modules.

        Each EEA module and the shared kernel must contain no module-level
        functions, static methods, or explicit empty constructors. The AST
        oracle is structural and does not judge whether every remaining method
        has ideal cohesion.
        """
        package: Path = self._package(repository_root=repository_root)
        kernel: Path = (
            repository_root
            / "src"
            / "python"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "_scheduling.py"
        )
        for path in (*package.glob("*.py"), kernel):
            tree: ast.Module = ast.parse(path.read_text(encoding="utf-8"))
            module_functions: list[str] = [
                node.name
                for node in tree.body
                if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
            ]
            static_methods: list[str] = []
            empty_constructors: list[int] = []
            for node in ast.walk(tree):
                if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                    continue
                if any(
                    isinstance(decorator, ast.Name)
                    and decorator.id == "staticmethod"
                    for decorator in node.decorator_list
                ):
                    static_methods.append(node.name)
                if node.name == "__init__" and all(
                    isinstance(statement, ast.Pass) for statement in node.body
                ):
                    empty_constructors.append(node.lineno)

            assert module_functions == [], path
            assert static_methods == [], path
            assert empty_constructors == [], path
