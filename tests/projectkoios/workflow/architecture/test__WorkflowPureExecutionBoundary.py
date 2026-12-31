"""Software verification owned by the pure execution architecture boundary.

The structural tests inspect the active checkout through the repository fixture
and verify package naming, CPN scheduling import ownership, visible repetition,
owner-free replay dependencies, durable import privacy, and retired paths.
They do not
establish runtime semantics, external-owner adoption, production readiness,
release, or deployment acceptance.
"""

from __future__ import annotations

import ast
import importlib.util
import pathlib


class TestWorkflowPureExecutionBoundary:
    """Own structural constraints for `workflow.execution.pure`.

    The tests parse maintained source directly rather than importing private
    implementation state. Behavioral correctness remains owned by the class
    contract tests in the mirrored execution package.
    """

    def test__package__uses_the_direct_execution_pure_name(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Exclude the historical composite package name.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        Acceptance requires the direct `execution/pure` directory, no nested
        `composite` directory, and no composite terminology in its Python
        source. This structural check does not verify behavior.
        """
        root: pathlib.Path = self._pure_root(repository_root=repository_root)

        assert root.is_dir()
        assert not (root / "composite").exists()
        assert all(
            "composite" not in path.read_text(encoding="utf-8").lower()
            for path in root.rglob(pattern="*.py")
        )

    def test__scheduler__delegates_to_the_single_cpn_observation_owner(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Restrict CPN enabler and selector imports to the shared kernel.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        The exact independent oracle maps both current CPN service modules to
        the EEA-2 private kernel. The public pure scheduler must delegate there
        while preserving its existing route-specific decision boundary.
        """
        scheduling_modules: frozenset[str] = frozenset(
            {
                "projectkoios.petrinet.cpn.binding.selector.service",
                "projectkoios.petrinet.cpn.transition.enabler.service",
            }
        )
        owners: dict[str, set[str]] = {
            module: set() for module in scheduling_modules
        }
        execution_root: pathlib.Path = (
            repository_root
            / "src"
            / "python"
            / "projectkoios"
            / "workflow"
            / "execution"
        )
        path: pathlib.Path
        for path in (
            execution_root / "_scheduling.py",
            *self._pure_root(repository_root=repository_root).rglob(
                pattern="*.py"
            ),
        ):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            targets: set[str] = self._import_targets(
                tree=tree,
                owner=".".join(
                    path.parent.relative_to(
                        other=repository_root / "src/python"
                    ).parts
                ),
            )
            for module in scheduling_modules:
                if any(
                    t == module or t.startswith(module + ".") for t in targets
                ):
                    owners[module].add(
                        str(object=path.relative_to(other=execution_root))
                    )

        assert owners == {
            module: {"_scheduling.py"} for module in scheduling_modules
        }
        scheduler_source: str = (
            self._pure_root(repository_root=repository_root) / "scheduler.py"
        ).read_text(encoding="utf-8")
        assert "WorkflowSequentialSchedulingKernel" in scheduler_source

    def test__compiler_contract__does_not_construct_plans_or_bindings(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Exclude direct compiler-plan and implementation-binding construction.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        The exact prohibited constructor names belong to `WorkflowCompiler`.
        This structural oracle proves only that the pure execution package
        consumes those records; Python object provenance is not process-sealed.
        """
        prohibited: frozenset[str] = frozenset(
            {
                "WorkflowExecutionPlan",
                "WorkflowTaskImplementationBinding",
            }
        )
        called: set[str] = set()
        root: pathlib.Path = self._pure_root(repository_root=repository_root)
        path: pathlib.Path
        node: ast.AST
        for path in root.rglob(pattern="*.py"):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            aliases: dict[str, str] = {
                alias.asname: alias.name
                for statement in ast.walk(node=tree)
                if isinstance(statement, ast.ImportFrom)
                for alias in statement.names
                if alias.asname
            }
            for node in ast.walk(node=tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        called.add(aliases.get(node.func.id, node.func.id))
                    elif isinstance(node.func, ast.Attribute):
                        called.add(node.func.attr)

        assert prohibited.isdisjoint(called)

    def test__coordination__keeps_live_and_replay_repetition_visible(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Exclude whole-run compatibility helper names.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        The prohibited names are exact architecture decisions. Their absence
        does not by itself prove that every transition loop is semantically
        correct.
        """
        prohibited: frozenset[str] = frozenset(
            {"_run", "_fire_run", "fire_run"}
        )
        declared: set[str] = set()
        root: pathlib.Path = self._pure_root(repository_root=repository_root)
        path: pathlib.Path
        for path in root.rglob(pattern="*.py"):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            if path == root / "durable/replay.py":
                (operation,) = (
                    node
                    for node in ast.walk(node=tree)
                    if isinstance(node, ast.FunctionDef)
                    and node.name == "replay"
                )
                assert any(
                    isinstance(node, ast.For)
                    for node in ast.walk(node=operation)
                )
            if path == root / "durable/executor.py":
                live: dict[str, ast.FunctionDef] = {
                    node.name: node
                    for node in ast.walk(node=tree)
                    if isinstance(node, ast.FunctionDef)
                }
                entry: str
                for entry in ("start", "resume"):
                    assert any(
                        isinstance(n, ast.While)
                        for n in ast.walk(node=live[entry])
                    )
                # Preflight may capture the bound operation. Only resume
                # may call it, never through a second adapter lookup.
                uses: list[tuple[str, str]] = []
                name: str
                method: ast.FunctionDef
                parent: ast.AST
                node: ast.AST
                for name, method in live.items():
                    for parent, node in (
                        (candidate, child)
                        for candidate in ast.walk(node=method)
                        for child in ast.iter_child_nodes(node=candidate)
                        if isinstance(child, ast.Attribute)
                        and child.attr == "lookup_admission"
                    ):
                        if isinstance(parent, ast.Call):
                            assert parent.func is node
                            assert (
                                ast.unparse(ast_obj=node.value)
                                == "prepared.deployment"
                            )
                            uses.append((name, "invoke"))
                        else:
                            assert isinstance(parent, ast.keyword)
                            assert parent.arg == "lookup_admission"
                            uses.append((name, "preflight"))
                assert sorted(uses) == [
                    ("_deployments", "preflight"),
                    ("resume", "invoke"),
                ]
            declared.update(
                node.name
                for node in ast.walk(node=tree)
                if isinstance(node, ast.FunctionDef)
            )

        assert prohibited.isdisjoint(declared)

    def test__replay__has_no_owner_or_payload_authority_dependency(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Exclude owner invocation and payload-authority imports from replay.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        Exact prohibited symbols provide a structural oracle. Behavioral tests
        separately prove equality from retained steps.
        """
        root: pathlib.Path = self._pure_root(repository_root=repository_root)
        prohibited: set[str] = {
            "Firer",
            "WorkflowPureTaskRuntime",
            "WorkflowInlinePayload",
            "DurableTaskRuntime",
            "RunExecutor",
            "RunJournal",
            "PreparedTaskInvocation",
            "_journal",
            "_task",
            "runtime",
            "AdmissionLookup",
            "AdmissionReceipt",
            "executor",
            "fire",
            "materialize_inputs",
            "materialize_inputs_replay_safely",
            "admit_outputs",
            "lookup_admission",
            "admit_success_idempotently",
        }
        for path in (
            root / "replay.py",
            root / "durable/replay.py",
            root / "durable/descriptor.py",
            root / "durable/observations.py",
        ):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            imports: set[str] = self._import_targets(
                tree=tree,
                owner=".".join(
                    path.parent.relative_to(
                        other=repository_root / "src/python"
                    ).parts
                ),
            )
            assert all(
                "pure_action_input_authority" not in target
                for target in imports
            )
            names: set[str] = {
                part for target in imports for part in target.split(sep=".")
            }
            names.update(
                n.id for n in ast.walk(node=tree) if isinstance(n, ast.Name)
            )
            names.update(
                n.attr
                for n in ast.walk(node=tree)
                if isinstance(n, ast.Attribute)
            )
            assert prohibited.isdisjoint(names), (path, prohibited & names)

    def test__durable__requires_nominal_ports_and_owned_operations(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Reject structural runtime ports and unowned service functions.

        Parameters
        ----------
        repository_root
            Active service checkout. The repository's runtime ABC checks are
            exercised separately, including a load-shaped non-repository.
        """
        durable: pathlib.Path = (
            self._pure_root(repository_root=repository_root) / "durable"
        )
        for path in durable.rglob(pattern="*.py"):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            assert not any(
                isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                for n in tree.body
            ), path
            targets: set[str] = self._import_targets(
                tree=tree,
                owner=".".join(
                    path.parent.relative_to(
                        other=repository_root / "src/python"
                    ).parts
                ),
            )
            assert {"typing.Protocol", "typing_extensions.Protocol"}.isdisjoint(
                targets
            ), path

    def test__package__does_not_restore_retired_compatibility_paths(
        self,
        *,
        repository_root: pathlib.Path,
    ) -> None:
        """Exclude retired packages and second-scheduler state.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Notes
        -----
        The exact prohibited strings reflect current architecture decisions. The
        test does not claim that all possible aliases or future packages are
        invalid.
        """
        root: pathlib.Path = self._pure_root(repository_root=repository_root)
        source: str = "\n".join(
            path.read_text(encoding="utf-8")
            for path in root.rglob(pattern="*.py")
        )

        assert "projectkoios.workflow.petrinet.colored" not in source
        assert "projectkoios.workflow_sdk" not in source
        assert "fired_transition" not in source
        assert "transition_queue" not in source

    def test__durable__respects_private_import_and_member_ownership(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Keep private modules in their package and members with their owner.

        Parameters
        ----------
        repository_root
            Checkout containing service and SDK sources.

        Notes
        -----
        Check direct imports in both directions at the durable boundary.
        Resolve aliases and relative paths without importing implementation
        modules. Inside durable, only self/cls may access private members;
        protocol hooks such as super().__post_init__ are not private names.
        This is a source rule, not detection of dynamic imports or reflection.
        """
        durable: pathlib.Path = (
            self._pure_root(repository_root=repository_root) / "durable"
        )
        package: str = "projectkoios.workflow.execution.pure.durable"
        assert (durable / "events.py").is_file()
        violations: list[str] = []
        root: pathlib.Path
        path: pathlib.Path
        for root in (
            repository_root / "src/python",
            repository_root / "python/src",
        ):
            for path in (root / "projectkoios").rglob(pattern="*.py"):
                inside: bool = path.is_relative_to(other=durable)
                source: str = path.read_text(encoding="utf-8")
                if not inside and "durable" not in source:
                    continue
                owner: str = ".".join(path.parent.relative_to(other=root).parts)
                tree: ast.Module = ast.parse(
                    source=source, filename=str(object=path)
                )
                targets: set[str] = self._import_targets(tree=tree, owner=owner)
                target: str
                for target in targets:
                    if not inside and not target.startswith(package + "."):
                        continue
                    if inside and target.startswith(owner + "."):
                        # Sibling private modules are allowed, but importing a
                        # private class or helper from one is not.
                        relative: str = target.removeprefix(owner + ".")
                        leaf: str = relative.partition(".")[0]
                        if (path.parent / f"{leaf}.py").is_file():
                            target = target.removeprefix(owner + "." + leaf)
                    if any(
                        part.startswith("_") or part == "*"
                        for part in target.split(sep=".")
                    ):
                        violations.append(f"{path.name}: {target}")
                if inside:
                    node: ast.AST
                    for node in ast.walk(node=tree):
                        if (
                            isinstance(node, ast.Attribute)
                            and node.attr.startswith("_")
                            and not node.attr.endswith("__")
                            and not (
                                isinstance(node.value, ast.Name)
                                and node.value.id in {"self", "cls"}
                            )
                        ):
                            violations.append(
                                f"{path.name}:{node.lineno}: {node.attr}"
                            )
        assert not violations, sorted(violations)

    def test__durable__uses_only_exported_sdk_firing_names(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Exclude non-underscored SDK internals such as context_state.

        Parameters
        ----------
        repository_root
            Checkout containing the SDK's explicit pure firing exports.

        Notes
        -----
        Check both from-imports and qualified uses against the owning module's
        literal inventory. This does not promote candidate task or workflow
        types into the frozen pure firing API.
        """
        durable: pathlib.Path = (
            self._pure_root(repository_root=repository_root) / "durable"
        )
        sdk: pathlib.Path = (
            repository_root / "python/src/projectkoios/workflow/sdk"
        )
        targets: set[str] = set()
        path: pathlib.Path
        for path in durable.rglob(pattern="*.py"):
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8")
            )
            targets.update(
                self._import_targets(
                    tree=tree,
                    owner=".".join(
                        path.parent.relative_to(
                            other=repository_root / "src/python"
                        ).parts
                    ),
                )
            )
        module: str
        for module in (
            "bound_methods",
            "firing",
            "firing_metadata",
            "payloads",
            "identities",
        ):
            source: pathlib.Path = sdk / f"{module}.py"
            tree = ast.parse(source=source.read_text(encoding="utf-8"))
            exports: set[str] = set()
            statement: ast.stmt
            for statement in tree.body:
                if isinstance(statement, ast.Assign) and any(
                    isinstance(name, ast.Name) and name.id == "__all__"
                    for name in statement.targets
                ):
                    exports.update(
                        ast.literal_eval(node_or_string=statement.value)
                    )
            assert exports, source
            prefix: str = f"projectkoios.workflow.sdk.{module}."
            used: set[str] = {
                name.removeprefix(prefix).split(sep=".")[0]
                for name in targets
                if name.startswith(prefix)
            }
            assert used <= exports, (module, sorted(used - exports))

    def _import_targets(self, *, tree: ast.Module, owner: str) -> set[str]:
        """Resolve direct imports and dotted uses through local import aliases.

        Parameters
        ----------
        tree, owner
            Parsed source and its absolute package name.

        Returns
        -------
        set of str
            Qualified imports and statically spelled attribute paths.
        """
        aliases: dict[str, str] = {}
        targets: set[str] = set()
        node: ast.AST
        for node in ast.walk(node=tree):
            if not isinstance(node, (ast.ImportFrom, ast.Import)):
                continue
            prefix: str = ""
            if isinstance(node, ast.ImportFrom):
                if node.module == "__future__":
                    continue
                prefix = (
                    importlib.util.resolve_name(
                        name="." * node.level + (node.module or ""),
                        package=owner,
                    )
                    + "."
                )
            name: ast.alias
            for name in node.names:
                target: str = prefix + name.name
                targets.add(target)
                if name.asname or prefix:
                    aliases[name.asname or name.name] = target
                else:
                    root: str = name.name.split(sep=".")[0]
                    aliases[root] = root
        for node in ast.walk(node=tree):
            if isinstance(node, ast.Attribute):
                parts: list[str] = []
                value: ast.expr = node
                while isinstance(value, ast.Attribute):
                    parts.append(value.attr)
                    value = value.value
                if isinstance(value, ast.Name) and value.id in aliases:
                    targets.add(".".join((aliases[value.id], *reversed(parts))))
        return targets

    def _pure_root(self, *, repository_root: pathlib.Path) -> pathlib.Path:
        """Return the pure execution package in the active checkout.

        Parameters
        ----------
        repository_root
            Active checkout root supplied by pytest configuration.

        Returns
        -------
        Path
            Repository-relative source package path used only by this owner.
        """
        return (
            repository_root
            / "src"
            / "python"
            / "projectkoios"
            / "workflow"
            / "execution"
            / "pure"
        )
