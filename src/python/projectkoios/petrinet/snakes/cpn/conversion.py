"""Conversion of ephemeral SNAKES modes and firings to canonical CPN records."""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.expressions import CpnInputMode
from projectkoios.petrinet.cpn.firing.audit import (
    CpnFiringAudit,
    CpnInhibitorEvaluation,
    CpnProducedToken,
    CpnTokenOccurrence,
)
from projectkoios.petrinet.cpn.firing.result.record import CpnFiringResult
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnBindingVariable,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.values import CpnValue, CpnValueKind

from .._records import (
    ConstructedSnakesNet,
    EnumeratedSnakesMode,
    InhibitorDemand,
    InputDemand,
    SelectedSnakesFiring,
    SnakesOccurrenceOrigin,
    SnakesTokenOccurrence,
)
from ..errors import SnakesConformanceError


@final
class SnakesModeToCpnBindingConverter:
    """Convert real SNAKES substitutions to closed canonical bindings."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError(
            "SnakesModeToCpnBindingConverter does not support subclasses"
        )

    def enumerate(
        self,
        definition: CpnDefinition,
        constructed: ConstructedSnakesNet,
    ) -> tuple[EnumeratedSnakesMode, ...]:
        """Convert and post-filter every SNAKES mode deterministically."""
        converted: list[EnumeratedSnakesMode] = []
        transition_by_name = {
            item.identifier.value: item for item in definition.transitions
        }
        for transition_identifier in definition.transition_priority:
            name = transition_identifier.value
            transition = transition_by_name[name]
            demands = constructed.translation_for(name).inputs
            for mode in constructed.net.transition(name).modes():
                wrappers: list[SnakesTokenOccurrence] = []
                by_variable: dict[CpnBindingVariableName, CpnValue] = {}
                read_keys: set[tuple[str, str]] = set()
                valid = True
                for demand in demands:
                    wrapper = mode[demand.snake_variable]
                    if type(wrapper) is not SnakesTokenOccurrence:
                        valid = False
                        break
                    if wrapper.color_identifier not in demand.allowed_colors:
                        valid = False
                        break
                    value = CpnValue(
                        CpnValueKind(wrapper.value_kind), wrapper.value
                    )
                    previous = by_variable.setdefault(
                        demand.variable_name, value
                    )
                    if previous != value:
                        valid = False
                        break
                    if demand.mode is CpnInputMode.READ:
                        key = (wrapper.place_identifier, wrapper.occurrence_key)
                        if key in read_keys:
                            valid = False
                            break
                        read_keys.add(key)
                    wrappers.append(wrapper)
                if not valid:
                    continue
                try:
                    assignments = tuple(
                        CpnBindingVariable(variable, by_variable[variable])
                        for variable in transition.input_variable_names
                    )
                except KeyError:
                    continue
                converted.append(
                    EnumeratedSnakesMode(
                        CpnBinding(transition.identifier, assignments),
                        mode,
                        tuple(item.occurrence_key for item in wrappers),
                    )
                )
        return tuple(converted)


@final
class SnakesFiringToCpnConverter:
    """Select, fire, and convert one real SNAKES occurrence to CPN records."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError(
            "SnakesFiringToCpnConverter does not support subclasses"
        )

    def select_mode(
        self,
        transition_identifier: str,
        selected_binding: CpnBinding,
        constructed: ConstructedSnakesNet,
        enumerated: tuple[EnumeratedSnakesMode, ...],
    ) -> SelectedSnakesFiring:
        """Select one mode and convert its complete input-side audit."""
        candidates = tuple(
            item for item in enumerated if item.binding == selected_binding
        )
        if not candidates:
            raise SnakesConformanceError(
                "selected canonical binding has no reconstructable SNAKES mode"
            )
        selected = min(candidates, key=lambda item: item.occurrence_keys)
        translation = constructed.translation_for(transition_identifier)
        consumed: list[CpnTokenOccurrence] = []
        read: list[CpnTokenOccurrence] = []
        for demand in translation.inputs:
            wrapper = selected.substitution[demand.snake_variable]
            if type(wrapper) is not SnakesTokenOccurrence:
                raise SnakesConformanceError(
                    "selected SNAKES mode contains a foreign token wrapper"
                )
            occurrence = self._input_occurrence(demand, wrapper)
            (consumed if demand.mode is CpnInputMode.CONSUME else read).append(
                occurrence
            )
        inhibitors = tuple(
            self._inhibitor_evaluation(demand, constructed)
            for demand in translation.inhibitors
        )
        return SelectedSnakesFiring(
            selected.substitution,
            tuple(consumed),
            tuple(read),
            inhibitors,
        )

    @staticmethod
    def prepare_fire(
        transition_identifier: str,
        selected: SelectedSnakesFiring,
        constructed: ConstructedSnakesNet,
    ) -> None:
        """Remove verified inhibitor-only arcs before SNAKES 0.9.33 fire.

        SNAKES enumerates these modes correctly, but its firing-time inhibitor
        check compares an empty inhibitor substitution with the transition's
        complete substitution. The exact reviewed version therefore rejects a
        valid inhibitor combined with unrelated bound inputs. The adapter first
        retains the independently converted zero-count inhibitor audit, then
        removes only inhibitor-only pairs before invoking ``Transition.fire``.
        """
        if any(
            item.matching_count != 0 for item in selected.inhibitor_evaluations
        ):
            raise SnakesConformanceError(
                "selected SNAKES inhibitor audit contains a matching token"
            )
        places = {
            item.place_identifier.value
            for item in constructed.translation_for(
                transition_identifier
            ).inhibitors
        }
        for place_identifier in sorted(places):
            constructed.net.remove_input(
                place_identifier,
                transition_identifier,
            )

    @staticmethod
    def convert_audit(
        transition_identifier: str,
        canonical: CpnFiringResult,
        selected: SelectedSnakesFiring,
        constructed: ConstructedSnakesNet,
    ) -> CpnFiringAudit:
        """Convert output coordinates into one complete observed audit."""
        assert canonical.audit is not None
        produced: list[CpnProducedToken] = []
        translation = constructed.translation_for(transition_identifier)
        for coordinate in translation.outputs:
            matches = tuple(
                wrapper
                for wrapper in constructed.net.place(
                    coordinate.place_identifier.value
                ).tokens
                if type(wrapper) is SnakesTokenOccurrence
                and wrapper.origin is SnakesOccurrenceOrigin.PRODUCED
                and wrapper.occurrence_key == coordinate.occurrence_key
            )
            if len(matches) != 1:
                raise SnakesConformanceError(
                    "SNAKES output occurrence coordinates are incomplete or "
                    "ambiguous"
                )
            produced.append(
                CpnProducedToken(
                    coordinate.arc_identifier,
                    coordinate.place_identifier,
                    coordinate.template_index,
                    matches[0].to_canonical(),
                )
            )
        return CpnFiringAudit(
            selected.consumed_occurrences,
            selected.read_occurrences,
            selected.inhibitor_evaluations,
            tuple(produced),
            canonical.audit.firer_version,
        )

    @staticmethod
    def _inhibitor_evaluation(
        demand: InhibitorDemand,
        constructed: ConstructedSnakesNet,
    ) -> CpnInhibitorEvaluation:
        """Convert one inhibitor count from the ephemeral SNAKES place."""
        wrappers = tuple(
            constructed.net.place(demand.place_identifier.value).tokens
        )
        if any(
            type(wrapper) is not SnakesTokenOccurrence
            or wrapper.origin is not SnakesOccurrenceOrigin.PREDECESSOR
            for wrapper in wrappers
        ):
            raise SnakesConformanceError(
                "SNAKES inhibitor place contains a foreign token wrapper"
            )
        return CpnInhibitorEvaluation(
            demand.arc_identifier,
            demand.place_identifier,
            demand.pattern_index,
            sum(
                wrapper.color_identifier in demand.allowed_colors
                for wrapper in wrappers
            ),
        )

    @classmethod
    def _input_occurrence(
        cls,
        demand: InputDemand,
        wrapper: SnakesTokenOccurrence,
    ) -> CpnTokenOccurrence:
        """Convert one selected wrapper with full canonical coordinates."""
        if wrapper.origin is not SnakesOccurrenceOrigin.PREDECESSOR:
            raise SnakesConformanceError(
                "SNAKES input mode contains a non-predecessor token wrapper"
            )
        ordinal = cls._occurrence_ordinal(demand.place_identifier, wrapper)
        return CpnTokenOccurrence(
            demand.arc_identifier,
            demand.place_identifier,
            demand.pattern_index,
            ordinal,
            wrapper.to_canonical(),
        )

    @staticmethod
    def _occurrence_ordinal(
        place_identifier: CpnPlaceIdentifier,
        wrapper: SnakesTokenOccurrence,
    ) -> int:
        """Decode only the adapter-owned canonical input occurrence key."""
        prefix = f"{place_identifier.value}:"
        if (
            wrapper.place_identifier != place_identifier.value
            or not wrapper.occurrence_key.startswith(prefix)
        ):
            raise SnakesConformanceError(
                "SNAKES input occurrence key does not match its place"
            )
        suffix = wrapper.occurrence_key.removeprefix(prefix)
        try:
            ordinal = int(suffix)
        except ValueError as exc:
            raise SnakesConformanceError(
                "SNAKES input occurrence key has no canonical ordinal"
            ) from exc
        if ordinal < 0:
            raise SnakesConformanceError(
                "SNAKES input occurrence ordinal must be nonnegative"
            )
        return ordinal

    @staticmethod
    def convert_successor_places(
        definition: CpnDefinition,
        constructed: ConstructedSnakesNet,
    ) -> tuple[CpnPlaceMarking, ...]:
        """Convert the fired ephemeral marking to canonical place markings."""
        return tuple(
            CpnPlaceMarking(
                place.identifier,
                tuple(
                    wrapper.to_canonical()
                    for wrapper in constructed.net.place(
                        place.identifier.value
                    ).tokens
                ),
            )
            for place in definition.places
        )
