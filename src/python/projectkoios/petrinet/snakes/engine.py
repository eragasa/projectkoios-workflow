"""Small façade for restricted real-SNAKES execution."""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.firing.input import CpnFiringInput
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringResult
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnMarking
from projectkoios.petrinet.cpn.transition.enabler.service import (
    CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.transition.firer.service import (
    CpnTransitionFirer,
)

from .conformance import SnakesConformanceOracle
from .cpn.conversion import (
    SnakesFiringToCpnConverter,
    SnakesModeToCpnBindingConverter,
)
from .errors import SnakesUnsupportedProfileError
from .runtime import ExactSnakesRuntimeLoader, SnakesRuntimeLoader
from .translation import SnakesNetTranslator
from .validation import SnakesProfileValidator


@final
class SnakesExecutionEngine:
    """Experimental real-SNAKES engine with a canonical parity oracle."""

    def __init__(
        self,
        *,
        runtime_loader: SnakesRuntimeLoader | None = None,
        profile_validator: SnakesProfileValidator | None = None,
        net_translator: SnakesNetTranslator | None = None,
        mode_converter: SnakesModeToCpnBindingConverter | None = None,
        firing_converter: SnakesFiringToCpnConverter | None = None,
        conformance_oracle: SnakesConformanceOracle | None = None,
    ) -> None:
        """Bind the exact closed collaborators used by the spike."""
        self._runtime_loader = runtime_loader or ExactSnakesRuntimeLoader()
        self._profile_validator = profile_validator or SnakesProfileValidator()
        self._net_translator = net_translator or SnakesNetTranslator()
        self._mode_converter = (
            mode_converter or SnakesModeToCpnBindingConverter()
        )
        self._firing_converter = (
            firing_converter or SnakesFiringToCpnConverter()
        )
        self._conformance_oracle = (
            conformance_oracle or SnakesConformanceOracle()
        )
        if not isinstance(self._runtime_loader, SnakesRuntimeLoader):
            raise TypeError("runtime_loader must implement SnakesRuntimeLoader")
        expected = (
            (self._profile_validator, SnakesProfileValidator),
            (self._net_translator, SnakesNetTranslator),
            (self._mode_converter, SnakesModeToCpnBindingConverter),
            (self._firing_converter, SnakesFiringToCpnConverter),
            (self._conformance_oracle, SnakesConformanceOracle),
        )
        if any(type(value) is not kind for value, kind in expected):
            raise TypeError("engine collaborators must use exact spike classes")

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("SnakesExecutionEngine does not support subclasses")

    def enabled_bindings(
        self,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> tuple[CpnBinding, ...]:
        """Enumerate real SNAKES modes and require canonical parity."""
        self._profile_validator.validate(definition, marking)
        runtime = self._runtime_loader.load()
        constructed = self._net_translator.construct(
            runtime, definition, marking
        )
        observed = self._mode_converter.enumerate(definition, constructed)
        canonical = CpnTransitionEnabler().execute(definition, marking)
        return self._conformance_oracle.enabled_bindings(
            canonical.is_success,
            canonical.enabled_bindings,
            tuple(item.binding for item in observed),
        )

    def fire(self, firing_input: CpnFiringInput) -> CpnFiringResult:
        """Fire a selected real SNAKES mode and require successor parity."""
        if type(firing_input) is not CpnFiringInput:
            raise TypeError("firing_input must be CpnFiringInput")
        definition = firing_input.definition
        marking = firing_input.predecessor_marking
        self._profile_validator.validate(definition, marking)
        runtime = self._runtime_loader.load()
        constructed = self._net_translator.construct(
            runtime, definition, marking
        )
        enumerated = self._mode_converter.enumerate(definition, constructed)
        enabled = self._conformance_oracle.enabled_bindings(
            *self._canonical_enablement(definition, marking),
            tuple(item.binding for item in enumerated),
        )
        if firing_input.selected_binding not in enabled:
            raise SnakesUnsupportedProfileError(
                "selected binding is not enabled in the current canonical state"
            )
        canonical = CpnTransitionFirer().execute(firing_input)
        self._conformance_oracle.require_canonical_firing_success(canonical)
        selected = self._firing_converter.select_mode(
            firing_input.transition_identifier.value,
            firing_input.selected_binding,
            constructed,
            enumerated,
        )
        self._firing_converter.prepare_fire(
            firing_input.transition_identifier.value,
            selected,
            constructed,
        )
        constructed.net.transition(
            firing_input.transition_identifier.value
        ).fire(selected.substitution)
        observed_audit = self._firing_converter.convert_audit(
            firing_input.transition_identifier.value,
            canonical,
            selected,
            constructed,
        )
        self._conformance_oracle.audit(canonical, observed_audit)
        observed_places = self._firing_converter.convert_successor_places(
            definition, constructed
        )
        self._conformance_oracle.successor(canonical, observed_places)
        return canonical

    @staticmethod
    def _canonical_enablement(
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> tuple[bool, tuple[CpnBinding, ...] | None]:
        result = CpnTransitionEnabler().execute(definition, marking)
        return result.is_success, result.enabled_bindings
