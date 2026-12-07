"""Nominal runtime loader for the exact optional SNAKES dependency."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import Distribution, PackageNotFoundError, distribution
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType
from typing import Any, final

from .errors import SnakesExperimentalDependencyUnavailable

_EXPERIMENTAL_SNAKES_VERSION = "0.9.33"
_EXPERIMENTAL_SNAKES_REVISION = "c959528c3b35c12563b7ba291ca036e1ebb58f7e"
_EXPERIMENTAL_SNAKES_URL = "https://github.com/eragasa/projectkoios-snakes.git"


@dataclass(frozen=True, slots=True)
class SnakesRuntime:
    """Exact SNAKES classes admitted by the restricted adapter profile."""

    petri_net_type: Any
    place_type: Any
    transition_type: Any
    value_type: Any
    variable_type: Any
    expression_type: Any
    test_type: Any
    inhibitor_type: Any
    multi_arc_type: Any
    instance_type: Any


class SnakesRuntimeLoader(ABC):
    """Runtime-enforced loader boundary for one admitted SNAKES runtime."""

    @abstractmethod
    def load(self) -> SnakesRuntime:
        """Return one verified runtime or fail closed."""


@final
class ExactSnakesRuntimeLoader(SnakesRuntimeLoader):
    """Load SNAKES only at the reviewed version and exact VCS revision."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected dependency policy."""
        raise TypeError("ExactSnakesRuntimeLoader does not support subclasses")

    def load(self) -> SnakesRuntime:
        """Load and verify the optional experimental dependency."""
        installed = self._installed_distribution()
        package_root = Path(str(installed.locate_file("snakes"))).resolve()
        self._validate_direct_url(installed)
        self._require_spec_origin("snakes", package_root)
        snakes = self._import_verified("snakes", package_root)
        nets = self._import_verified("snakes.nets", package_root)
        typing_module = self._import_verified("snakes.typing", package_root)
        if getattr(snakes, "version", None) != _EXPERIMENTAL_SNAKES_VERSION:
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES version does not match the reviewed "
                "version"
            )
        return SnakesRuntime(
            nets.PetriNet,
            nets.Place,
            nets.Transition,
            nets.Value,
            nets.Variable,
            nets.Expression,
            nets.Test,
            nets.Inhibitor,
            nets.MultiArc,
            typing_module.Instance,
        )

    @staticmethod
    def _installed_distribution() -> Distribution:
        """Return installed metadata for the exact named fork distribution."""
        try:
            return distribution("projectkoios-snakes")
        except PackageNotFoundError as exc:
            raise SnakesExperimentalDependencyUnavailable(
                "projectkoios-snakes distribution metadata is unavailable"
            ) from exc

    @staticmethod
    def _validate_direct_url(installed: Distribution) -> None:
        """Require exact repository, VCS, requested revision, and commit."""
        direct_url_text = installed.read_text("direct_url.json")
        if direct_url_text is None:
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES installation has no exact VCS provenance"
            )
        try:
            direct_url = json.loads(direct_url_text)
        except (json.JSONDecodeError, TypeError) as exc:
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES VCS provenance is malformed"
            ) from exc
        if type(direct_url) is not dict:
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES VCS provenance is malformed"
            )
        vcs_info = direct_url.get("vcs_info")
        if type(vcs_info) is not dict:
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES VCS provenance is incomplete"
            )
        if (
            direct_url.get("url") != _EXPERIMENTAL_SNAKES_URL
            or vcs_info.get("vcs") != "git"
            or vcs_info.get("requested_revision")
            != _EXPERIMENTAL_SNAKES_REVISION
            or vcs_info.get("commit_id") != _EXPERIMENTAL_SNAKES_REVISION
        ):
            raise SnakesExperimentalDependencyUnavailable(
                "experimental SNAKES provenance does not match the reviewed "
                "repository and revision"
            )

    @classmethod
    def _import_verified(
        cls,
        module_name: str,
        package_root: Path,
    ) -> ModuleType:
        """Import one module only when resolution and loaded origin agree."""
        cls._require_spec_origin(module_name, package_root)
        try:
            module = import_module(module_name)
        except ModuleNotFoundError as exc:
            if exc.name == "snakes" or (exc.name or "").startswith("snakes."):
                raise SnakesExperimentalDependencyUnavailable(
                    "install the snakes-spike optional dependency"
                ) from exc
            raise
        origin = getattr(module, "__file__", None)
        if type(origin) is not str or not cls._is_within(
            Path(origin).resolve(), package_root
        ):
            raise SnakesExperimentalDependencyUnavailable(
                f"{module_name} was not loaded from projectkoios-snakes"
            )
        return module

    @classmethod
    def _require_spec_origin(
        cls,
        module_name: str,
        package_root: Path,
    ) -> None:
        """Require ambient import resolution to select the reviewed package."""
        try:
            spec = find_spec(module_name)
        except (
            AttributeError,
            ImportError,
            ModuleNotFoundError,
            ValueError,
        ) as exc:
            raise SnakesExperimentalDependencyUnavailable(
                f"{module_name} cannot be resolved from projectkoios-snakes"
            ) from exc
        origin = None if spec is None else spec.origin
        if type(origin) is not str or not cls._is_within(
            Path(origin).resolve(), package_root
        ):
            raise SnakesExperimentalDependencyUnavailable(
                f"{module_name} does not resolve from projectkoios-snakes"
            )

    @staticmethod
    def _is_within(candidate: Path, package_root: Path) -> bool:
        """Return whether one resolved path is inside the package root."""
        try:
            candidate.relative_to(package_root)
        except ValueError:
            return False
        return True
