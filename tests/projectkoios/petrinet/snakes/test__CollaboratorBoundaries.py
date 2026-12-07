"""Structural and trust-boundary checks for SNAKES adapter collaborators."""

from __future__ import annotations

from pathlib import Path

import projectkoios.petrinet.snakes as snakes_package
import projectkoios.petrinet.snakes.cpn as snakes_cpn_package
import pytest
from projectkoios.petrinet.snakes._records import (
    OUTPUT_CONSTRUCTOR_NAME,
    make_output_occurrence,
)
from projectkoios.petrinet.snakes.conformance import SnakesConformanceOracle
from projectkoios.petrinet.snakes.cpn.conversion import (
    SnakesFiringToCpnConverter,
    SnakesModeToCpnBindingConverter,
)
from projectkoios.petrinet.snakes.engine import SnakesExecutionEngine
from projectkoios.petrinet.snakes.runtime import (
    ExactSnakesRuntimeLoader,
    SnakesRuntime,
    SnakesRuntimeLoader,
)
from projectkoios.petrinet.snakes.translation import SnakesNetTranslator
from projectkoios.petrinet.snakes.validation import SnakesProfileValidator
from test__SnakesExecutionEngine import _cycle_definition, _initial_marking


class _FakeRuntimeLoader(SnakesRuntimeLoader):
    def load(self) -> SnakesRuntime:
        raise AssertionError("not used by this structural test")


def test__package_initializers__do_not_aggregate_adapter_classes() -> None:
    for package in (snakes_package, snakes_cpn_package):
        assert not hasattr(package, "SnakesExecutionEngine")
        assert not hasattr(package, "SnakesModeToCpnBindingConverter")
        assert not hasattr(package, "SnakesFiringToCpnConverter")
        assert not hasattr(package, "__all__")
        source = Path(package.__file__).read_text(encoding="utf-8")
        assert "import" not in source


def test__engine__uses_explicit_oop_collaborators() -> None:
    assert SnakesExecutionEngine.__module__.endswith(".engine")
    assert SnakesProfileValidator.__module__.endswith(".validation")
    assert SnakesNetTranslator.__module__.endswith(".translation")
    assert SnakesModeToCpnBindingConverter.__module__.endswith(
        ".cpn.conversion"
    )
    assert SnakesFiringToCpnConverter.__module__.endswith(".cpn.conversion")
    assert SnakesConformanceOracle.__module__.endswith(".conformance")


def test__runtime_loader__is_a_nominal_runtime_enforced_boundary() -> None:
    with pytest.raises(TypeError):
        SnakesRuntimeLoader()
    SnakesExecutionEngine(runtime_loader=_FakeRuntimeLoader())
    with pytest.raises(TypeError, match="runtime_loader"):
        SnakesExecutionEngine(runtime_loader=object())  # type: ignore[arg-type]


def test__translator__installs_only_fixed_expression_globals() -> None:
    definition = _cycle_definition()
    marking = _initial_marking(definition)
    runtime = ExactSnakesRuntimeLoader().load()

    constructed = SnakesNetTranslator().construct(runtime, definition, marking)
    environment = vars(constructed.net.globals)["_env"]

    assert environment == {
        "__builtins__": {},
        OUTPUT_CONSTRUCTOR_NAME: make_output_occurrence,
    }
