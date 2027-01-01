"""Software verification of the Workflow service's private SDK dependency rule.

Notes
-----
Inspect source, not installed modules. This rule does not verify runtime
compatibility, establish an SDK release surface or authorize deployment.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

from tests.projectkoios.workflow.architecture import source_imports


class TestPrivateSdkDependencies:
    """Check service imports against the SDK guide's three exceptions."""

    def test__service__limits_private_sdk_access_to_plan_validation(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Keep private SDK validation with its sole existing caller.

        Parameters
        ----------
        repository_root
            Active checkout containing both distributions' source trees.

        Notes
        -----
        Match the exact file and qualified name, not a module prefix or a
        count. Remove a retired exception in the same change as its import.
        Dotted uses through import aliases count; dynamic lookup and arbitrary
        data flow are outside this source check.
        """
        service: pathlib.Path = repository_root / "src/python"
        sdk: pathlib.Path = (
            repository_root / "python/src/projectkoios/workflow/sdk"
        )
        assert (service / "projectkoios/workflow").is_dir()
        assert (sdk / "__init__.py").is_file()
        aliases: set[str] = self._private_sdk_aliases(sdk=sdk)
        resolver: source_imports.SourceImports = source_imports.SourceImports()
        observed: set[tuple[str, str]] = set()
        path: pathlib.Path
        for path in service.rglob(pattern="*.py"):
            relative: pathlib.Path = path.relative_to(other=service)
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            target: str
            for target in resolver.targets(
                tree=tree, owner=".".join(relative.parent.parts)
            ):
                if target in aliases or self._is_private_sdk_target(
                    target=target
                ):
                    observed.add((relative.as_posix(), target))

        owner: str = (
            "projectkoios/workflow/compilation/_execution_plan_validation.py"
        )
        assert observed == {
            (owner, "projectkoios.workflow.sdk._validation.validate_token"),
            (owner, "projectkoios.workflow.sdk._validation.validate_sha256"),
            (
                owner,
                "projectkoios.workflow.sdk.task._task_contract_validation."
                "validate_candidate_contract_version",
            ),
        }

    def test__sdk__counts_conditional_imports_but_not_nested_namespaces(
        self, *, tmp_path: pathlib.Path
    ) -> None:
        """Identify one-hop private aliases even inside module-level suites.

        Parameters
        ----------
        tmp_path
            Isolated directory standing in for the SDK package.

        Notes
        -----
        Only the four module bindings are reachable as attributes of the
        leaf. No branch runs; the check must consider both handler paths
        without mistaking function or class imports for module attributes.
        """
        leaf: pathlib.Path = tmp_path / "public_probe.py"
        leaf.write_text(
            data=(
                "try:\n"
                "    from ._validation import validate_token as check\n"
                "except ImportError:\n"
                "    from ._validation import validate_token as fallback\n"
                "if enabled:\n"
                "    with context:\n"
                "        from ._validation import validate_sha256 as digest\n"
                "else:\n"
                "    from . import _validation as fields\n"
                "def local():\n"
                "    from ._validation import validate_token as inside\n"
                "async def worker():\n"
                "    from ._validation import validate_token as secret\n"
                "class Record:\n"
                "    from ._validation import validate_token as member\n"
            ),
            encoding="utf-8",
        )
        assert self._private_sdk_aliases(sdk=tmp_path) == {
            "projectkoios.workflow.sdk.public_probe.check",
            "projectkoios.workflow.sdk.public_probe.fallback",
            "projectkoios.workflow.sdk.public_probe.digest",
            "projectkoios.workflow.sdk.public_probe.fields",
        }

    @pytest.mark.parametrize(
        ("sdk_first", "member"),
        [
            pytest.param(True, "Firer", id="public-sdk-method-first"),
            pytest.param(False, "Firer", id="public-sdk-method-last"),
            pytest.param(True, "unique", id="real-incidental-sdk-access"),
        ],
    )
    def test__service__keeps_method_imports_in_their_own_scopes(
        self, *, sdk_first: bool, member: str
    ) -> None:
        """Separate a public enum use from an incidental SDK dependency.

        Parameters
        ----------
        sdk_first, member
            Method order and SDK member selected by the synthetic caller.

        Notes
        -----
        Both methods spell their local import ``api``. Only the SDK method
        can name ``firing.unique``. Compare all source targets so losing a
        real dependency and inventing one are both failures.
        """
        sdk_method: str = (
            "    def first(self):\n"
            "        import projectkoios.workflow.sdk.firing as api\n"
            f"        return api.{member}\n"
        )
        enum_method: str = (
            "    def second(self):\n"
            "        import enum as api\n"
            "        return api.unique\n"
        )
        body: str = (
            sdk_method + enum_method if sdk_first else enum_method + sdk_method
        )
        tree: ast.Module = ast.parse(source="class Probe:\n" + body)
        assert source_imports.SourceImports().targets(
            tree=tree, owner="projectkoios.workflow.compilation"
        ) == {
            "enum",
            "enum.unique",
            "projectkoios.workflow.sdk.firing",
            f"projectkoios.workflow.sdk.firing.{member}",
        }

    def test__service__inherits_visible_imports_unless_shadowed(self) -> None:
        """Distinguish inherited aliases from class, parameter and local names.

        Notes
        -----
        An inner function can see an enclosing import, and a method can see
        a module import but not the class namespace. The independent expected
        targets include both possible imports in a conditional function. No
        call or control-flow selection is required to observe these edges.
        """
        tree: ast.Module = ast.parse(
            source=(
                "from ..sdk import firing as api\n"
                "class Probe:\n"
                "    import enum as api\n"
                "    helper = api.unique\n"
                "    def inherited(self): return api.validate_token\n"
                "    def parameter(self, api): return api.local\n"
                "def outer():\n"
                "    if condition:\n"
                "        from ..sdk import integration as api\n"
                "    else:\n"
                "        from ..sdk import firing as api\n"
                "    async def nested(): return api.validate_sha256\n"
                "def local():\n"
                "    api = factory()\n"
                "    return api.other\n"
            )
        )
        assert source_imports.SourceImports().targets(
            tree=tree, owner="projectkoios.workflow.compilation"
        ) == {
            "enum",
            "enum.unique",
            "projectkoios.workflow.sdk.firing",
            "projectkoios.workflow.sdk.firing.validate_token",
            "projectkoios.workflow.sdk.firing.validate_sha256",
            "projectkoios.workflow.sdk.integration",
            "projectkoios.workflow.sdk.integration.validate_sha256",
        }

    def test__service__distinguishes_outer_expressions_from_local_uses(
        self,
    ) -> None:
        """Keep outer alias uses visible when a nested expression rebinds it.

        Notes
        -----
        Defaults and the first iterable see the surrounding SDK import.
        Neither the lambda parameter nor iteration variable denotes that
        module. Compare the exact source targets without evaluating Python.
        """
        tree: ast.Module = ast.parse(
            source=(
                "from ..sdk import firing as api\n"
                "select = lambda api=api.Firer: api.fire\n"
                "items = [api.lower() for api in api.__all__]\n"
            )
        )
        assert source_imports.SourceImports().targets(
            tree=tree, owner="projectkoios.workflow.compilation"
        ) == {
            "projectkoios.workflow.sdk.firing",
            "projectkoios.workflow.sdk.firing.Firer",
            "projectkoios.workflow.sdk.firing.__all__",
        }

    @pytest.mark.parametrize(
        ("body", "expected"),
        [
            pytest.param(
                "api = api.unique",
                {"projectkoios.workflow.sdk.firing.unique"},
                id="rhs-before-class-binding",
            ),
            pytest.param(
                "def api(self, validator=api.validate_token): pass",
                {"projectkoios.workflow.sdk.firing.validate_token"},
                id="default-before-method-binding",
            ),
            pytest.param(
                "api: object\n    selected = api.unique",
                {"projectkoios.workflow.sdk.firing.unique"},
                id="annotation-does-not-bind",
            ),
            pytest.param(
                "api = api.Firer",
                {"projectkoios.workflow.sdk.firing.Firer"},
                id="public-rhs",
            ),
            pytest.param(
                "import enum as api\n    selected = api.unique",
                {"enum", "enum.unique"},
                id="earlier-class-import-shadows-sdk",
            ),
            pytest.param(
                "api = factory()\n    selected = api.unique",
                set(),
                id="earlier-class-assignment-shadows-sdk",
            ),
            pytest.param(
                "selected = api.unique\n    import enum as api",
                {"projectkoios.workflow.sdk.firing.unique", "enum"},
                id="later-class-import-cannot-hide-sdk",
            ),
            pytest.param(
                "import enum as api\n    del api\n    selected = api.unique",
                {"enum", "projectkoios.workflow.sdk.firing.unique"},
                id="deleted-class-name-restores-outer-import",
            ),
            pytest.param(
                "items = [api for api in values]\n    selected = api.unique",
                {"projectkoios.workflow.sdk.firing.unique"},
                id="comprehension-target-stays-in-comprehension",
            ),
        ],
    )
    def test__service__resolves_class_expressions_before_binding(
        self, *, body: str, expected: set[str]
    ) -> None:
        """Preserve the SDK dependency visible when a class expression runs.

        Parameters
        ----------
        body, expected
            Class suite and exact targets beyond the enclosing SDK import.

        Notes
        -----
        Both the service privacy and durable export guards consume this
        inventory. A class attribute cannot shadow the expression that creates
        it. Check source references only, without executing the class body.
        """
        tree: ast.Module = ast.parse(
            source=(
                "import projectkoios.workflow.sdk.firing as api\n"
                f"class Probe:\n    {body}\n"
            )
        )
        assert source_imports.SourceImports().targets(
            tree=tree, owner="projectkoios.workflow.execution.pure.durable"
        ) == {"projectkoios.workflow.sdk.firing", *expected}

    def _is_private_sdk_target(self, *, target: str) -> bool:
        """Identify SDK internals at any depth, including opaque star imports.

        Parameters
        ----------
        target
            Absolute module or member path resolved from source.

        Returns
        -------
        bool
            Whether the service must account for this SDK dependency.
        """
        return target.startswith("projectkoios.workflow.sdk.") and any(
            part.startswith("_") or part == "*"
            for part in target.split(sep=".")
        )

    def _private_sdk_aliases(self, *, sdk: pathlib.Path) -> set[str]:
        """Find direct private bindings reachable through other SDK modules.

        Parameters
        ----------
        sdk
            Checkout's SDK package directory, read without importing it.

        Returns
        -------
        set of str
            Module-level aliases such as ``sdk.firing.validate_token``. The
            check follows one import, not assignments or indirect re-exports.
        """
        aliases: set[str] = set()
        resolver: source_imports.SourceImports = source_imports.SourceImports()
        path: pathlib.Path
        for path in sdk.rglob(pattern="*.py"):
            relative: pathlib.Path = path.relative_to(other=sdk)
            package: str = ".".join(
                ("projectkoios.workflow.sdk", *relative.parent.parts)
            )
            module: str = (
                package if path.stem == "__init__" else f"{package}.{path.stem}"
            )
            if self._is_private_sdk_target(target=module):
                continue
            tree: ast.Module = ast.parse(
                source=path.read_text(encoding="utf-8"),
                filename=str(object=path),
            )
            local: str | None
            target: str
            for local, target in resolver.module_bindings(
                tree=tree, owner=package
            ):
                if local is not None and self._is_private_sdk_target(
                    target=target
                ):
                    aliases.add(f"{module}.{local}")
        return aliases
