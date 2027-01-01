"""Static Python import resolution for Workflow architecture tests.

Notes
-----
Share one interpretation of relative imports and aliases between execution
and SDK boundary checks. No checkout code is executed or imported.
"""

from __future__ import annotations

import ast
import importlib.util
from collections.abc import Iterable, Iterator
from typing import Final

type _Aliases = dict[str, set[str]]

_DEFINITIONS: Final = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_COMPREHENSIONS: Final = (
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)
_NESTED_SCOPES: Final = (*_DEFINITIONS, ast.Lambda, *_COMPREHENSIONS)


class SourceImports:
    """Resolve source-level dependencies without loading their targets."""

    def module_bindings(
        self, *, tree: ast.Module, owner: str
    ) -> Iterator[tuple[str | None, str]]:
        """Find imports in the module namespace, including conditional suites.

        Parameters
        ----------
        tree, owner
            Parsed module and its absolute package name.

        Yields
        ------
        tuple of str or None and str
            Local alias and qualified import. A plain unaliased import binds
            only its root package, not a local alias for the entire path.
        """
        yield from self._bindings(nodes=self._nodes(scope=tree), owner=owner)

    def targets(self, *, tree: ast.Module, owner: str) -> set[str]:
        """Resolve direct imports and dotted uses in their lexical scopes.

        Parameters
        ----------
        tree, owner
            Parsed source and its absolute package name.

        Returns
        -------
        set of str
            Qualified imports and statically spelled attribute paths. Class
            statements bind in order. Branch selection, assignment values and
            dynamic changes to a namespace are not inferred.
        """
        targets: set[str] = set()
        pending: list[tuple[ast.AST, _Aliases]] = [(tree, {})]
        module: _Aliases = {}
        scope: ast.AST
        inherited: _Aliases
        while pending:
            scope, inherited = pending.pop()
            visible: _Aliases = inherited
            # Unlike a function's lexical locals, a class name is not bound
            # until its statement has evaluated its RHS or definition header.
            statement: ast.stmt | None
            for statement in (
                scope.body if isinstance(scope, ast.ClassDef) else (None,)
            ):
                nodes: list[ast.AST] = list(
                    self._nodes(scope=scope, statement=statement)
                )
                local: _Aliases = {}
                name: str | None
                target: str
                for name, target in self._bindings(nodes=nodes, owner=owner):
                    targets.add(target)
                    if name is None:
                        target = target.partition(".")[0]
                        name = target
                    local.setdefault(name, set()).add(target)

                if statement is None:
                    visible = self._inherited_aliases(
                        scope=scope,
                        nodes=nodes,
                        inherited=inherited,
                        module=module,
                    )
                    visible.update(local)
                    if scope is tree:
                        module = visible
                elif isinstance(statement, (ast.Import, ast.ImportFrom)):
                    visible = visible | local
                    continue
                elif local:
                    # Imports inside a conditional suite may or may not bind.
                    visible = visible.copy()
                    alias: str
                    paths: set[str]
                    for alias, paths in local.items():
                        visible[alias] = visible.get(alias, set()) | paths

                # Methods do not close over their class dictionary.
                enclosing: _Aliases = (
                    inherited if isinstance(scope, ast.ClassDef) else visible
                )
                node: ast.AST
                for node in nodes:
                    if isinstance(node, _NESTED_SCOPES):
                        pending.append((node, enclosing))
                    elif isinstance(node, ast.Attribute):
                        parts: list[str] = []
                        value: ast.expr = node
                        while isinstance(value, ast.Attribute):
                            parts.append(value.attr)
                            value = value.value
                        if isinstance(value, ast.Name) and value.id in visible:
                            prefix: str
                            for prefix in visible[value.id]:
                                targets.add(
                                    ".".join((prefix, *reversed(parts)))
                                )
                # Only definite class assignments shadow later uses. An
                # annotation without a value does not populate the namespace.
                if (
                    isinstance(statement, _DEFINITIONS)
                    or isinstance(statement, (ast.Assign, ast.AugAssign))
                    or (
                        isinstance(statement, ast.AnnAssign)
                        and statement.value is not None
                    )
                ):
                    visible = self._inherited_aliases(
                        scope=scope,
                        nodes=nodes,
                        inherited=visible,
                        module=module,
                    )
                elif isinstance(statement, ast.Delete):
                    visible = visible.copy()
                    for node in nodes:
                        if isinstance(node, ast.Name) and isinstance(
                            node.ctx, ast.Del
                        ):
                            visible[node.id] = inherited.get(node.id, set())
        return targets

    def _nodes(
        self, *, scope: ast.AST, statement: ast.stmt | None = None
    ) -> Iterator[ast.AST]:
        """Walk one namespace without descending into nested bodies.

        Parameters
        ----------
        scope
            Module, definition, lambda or comprehension under inspection.
        statement
            Restrict a class walk to one statement in its suite.

        Yields
        ------
        ast.AST
            Nodes in this scope, including nested scope boundaries. Headers
            and the leftmost comprehension iterable belong to the parent.
        """
        pending: list[ast.AST]
        outer_iterable: ast.expr | None = None
        if statement is not None:
            pending = [statement]
        elif isinstance(scope, ast.Lambda):
            pending = [scope.body]
        elif isinstance(scope, _COMPREHENSIONS):
            pending = list(ast.iter_child_nodes(node=scope))
            outer_iterable = scope.generators[0].iter
        else:
            assert isinstance(scope, ast.Module) or isinstance(
                scope, _DEFINITIONS
            )
            pending = list(scope.body)
        while pending:
            node: ast.AST = pending.pop()
            if node is outer_iterable:
                continue
            yield node
            if isinstance(node, _DEFINITIONS):
                pending.extend(
                    child
                    for child in ast.iter_child_nodes(node=node)
                    if not isinstance(child, ast.stmt)
                )
            elif isinstance(node, ast.Lambda):
                pending.append(node.args)
            elif isinstance(node, _COMPREHENSIONS):
                pending.append(node.generators[0].iter)
            else:
                pending.extend(ast.iter_child_nodes(node=node))

    def _inherited_aliases(
        self,
        *,
        scope: ast.AST,
        nodes: list[ast.AST],
        inherited: _Aliases,
        module: _Aliases,
    ) -> _Aliases:
        """Exclude locally bound names before adding this scope's imports.

        Parameters
        ----------
        scope, nodes
            Current namespace and the nodes belonging to it.
        inherited, module
            Visible enclosing imports and the module's global imports.

        Returns
        -------
        dict of str to sets of str
            Fresh mapping for this scope. Local shadowing cannot affect a
            sibling or erase another possible import in the same scope.
        """
        visible: _Aliases = inherited.copy()
        if isinstance(
            scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
        ):
            arg: ast.AST
            for arg in ast.iter_child_nodes(node=scope.args):
                if isinstance(arg, ast.arg):
                    visible.pop(arg.arg, None)
        node: ast.AST
        for node in nodes:
            if isinstance(node, ast.Name) and isinstance(
                node.ctx, (ast.Store, ast.Del)
            ):
                visible.pop(node.id, None)
            elif isinstance(node, _DEFINITIONS):
                visible.pop(node.name, None)
            elif (
                isinstance(
                    node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)
                )
                and node.name
            ):
                visible.pop(node.name, None)
            elif isinstance(node, ast.MatchMapping) and node.rest:
                visible.pop(node.rest, None)
        for node in nodes:
            if isinstance(node, (ast.Global, ast.Nonlocal)):
                source: _Aliases = (
                    module if isinstance(node, ast.Global) else inherited
                )
                name: str
                for name in node.names:
                    visible[name] = source.get(name, set())
        return visible

    def _bindings(
        self, *, nodes: Iterable[ast.AST], owner: str
    ) -> Iterator[tuple[str | None, str]]:
        """Resolve the import statements in one scope.

        Parameters
        ----------
        nodes, owner
            Nodes selected by the scope walk and the containing package name.

        Yields
        ------
        tuple of str or None and str
            Alias and absolute target, excluding future directives.
        """
        node: ast.AST
        for node in nodes:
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
                local: str | None = name.asname or (
                    name.name if prefix else None
                )
                yield local, prefix + name.name
