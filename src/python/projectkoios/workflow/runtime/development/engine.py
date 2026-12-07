"""Nominal CPN engine boundary for deterministic development runs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import final

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringResult
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.snakes.engine import SnakesExecutionEngine


class DevelopmentCpnEngine(ABC):
    """Runtime-enforced CPN execution boundary for one development run."""

    @abstractmethod
    def enabled_bindings(
        self,
        *,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> tuple[CpnBinding, ...]:
        """Return exact enabled canonical bindings."""

    @abstractmethod
    def fire(self, *, firing_input: CpnFiringInput) -> CpnFiringResult:
        """Fire one exact selected canonical binding."""


@final
class SnakesDevelopmentCpnEngine(DevelopmentCpnEngine):
    """Delegate development-net semantics to the restricted SNAKES engine."""

    __slots__ = ("_engine",)

    def __init__(self, *, engine: SnakesExecutionEngine | None = None) -> None:
        """Bind one exact restricted SNAKES engine."""
        selected: SnakesExecutionEngine = (
            SnakesExecutionEngine() if engine is None else engine
        )
        if type(selected) is not SnakesExecutionEngine:
            raise TypeError("engine must be SnakesExecutionEngine")
        self._engine = selected

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent runtime engine-policy substitution."""
        del kwargs
        raise TypeError(
            "SnakesDevelopmentCpnEngine does not support subclasses"
        )

    def enabled_bindings(
        self,
        *,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> tuple[CpnBinding, ...]:
        """Return restricted real-SNAKES enabled bindings."""
        return self._engine.enabled_bindings(definition, marking)

    def fire(self, *, firing_input: CpnFiringInput) -> CpnFiringResult:
        """Fire one restricted real-SNAKES selected binding."""
        return self._engine.fire(firing_input)
