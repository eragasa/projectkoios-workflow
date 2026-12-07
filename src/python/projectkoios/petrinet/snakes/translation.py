"""Ephemeral construction of restricted real-SNAKES nets."""

from __future__ import annotations

from typing import Any, final

from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnInputInscription,
    CpnInputMode,
    CpnTokenPattern,
)
from projectkoios.petrinet.cpn.markings import CpnMarking

from ._records import (
    OUTPUT_CONSTRUCTOR_NAME,
    ConstructedSnakesNet,
    InhibitorDemand,
    InputDemand,
    OutputCoordinate,
    SnakesOccurrenceOrigin,
    SnakesTokenOccurrence,
    TransitionDemands,
    make_output_occurrence,
)
from .errors import SnakesUnsupportedProfileError
from .runtime import SnakesRuntime
from .validation import SnakesExpressionCompiler


@final
class SnakesNetTranslator:
    """Reconstruct canonical CPN state as one fresh restricted SNAKES net."""

    def __init__(
        self, compiler: SnakesExpressionCompiler | None = None
    ) -> None:
        self._compiler = compiler or SnakesExpressionCompiler()
        if type(self._compiler) is not SnakesExpressionCompiler:
            raise TypeError("compiler must be SnakesExpressionCompiler")

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("SnakesNetTranslator does not support subclasses")

    def construct(
        self,
        runtime: SnakesRuntime,
        definition: CpnDefinition,
        marking: CpnMarking,
    ) -> ConstructedSnakesNet:
        """Construct one ephemeral net from closed canonical values."""
        net = runtime.petri_net_type(definition.identifier.value)
        net.globals["__builtins__"] = {}
        net.globals[OUTPUT_CONSTRUCTOR_NAME] = make_output_occurrence
        by_place = {
            item.place_identifier: item.tokens for item in marking.places
        }
        for place in definition.places:
            wrappers = [
                SnakesTokenOccurrence.from_canonical(
                    place.identifier.value,
                    f"{place.identifier.value}:{ordinal:020d}",
                    token,
                )
                for ordinal, token in enumerate(by_place[place.identifier])
            ]
            net.add_place(
                runtime.place_type(
                    place.identifier.value,
                    wrappers,
                    runtime.instance_type(SnakesTokenOccurrence),
                )
            )
        transition_demands = tuple(
            self._add_transition(runtime, net, definition, transition)
            for transition in definition.transitions
        )
        return ConstructedSnakesNet(net, transition_demands)

    def _add_transition(
        self,
        runtime: SnakesRuntime,
        net: Any,
        definition: CpnDefinition,
        transition: CpnTransitionDefinition,
    ) -> TransitionDemands:
        transition_identifier = transition.identifier
        grouped: dict[
            str, list[tuple[CpnArcDefinition, CpnInputInscription]]
        ] = {}
        demands: list[InputDemand] = []
        inhibitors: list[InhibitorDemand] = []
        variable_sources: dict[CpnBindingVariableName, str] = {}
        demand_index = 0
        for arc in definition.arcs:
            if (
                arc.transition_identifier != transition_identifier
                or arc.input_inscription is None
            ):
                continue
            grouped.setdefault(arc.place_identifier.value, []).append(
                (arc, arc.input_inscription)
            )
            inscription = arc.input_inscription
            if inscription.mode is CpnInputMode.INHIBIT:
                inhibitors.extend(
                    InhibitorDemand(
                        arc.identifier,
                        arc.place_identifier,
                        pattern_index,
                        tuple(
                            item.value
                            for item in pattern.allowed_color_identifiers
                        ),
                    )
                    for pattern_index, pattern in enumerate(
                        inscription.patterns
                    )
                )
                continue
            for pattern_index, pattern in enumerate(inscription.patterns):
                if type(pattern) is not CpnTokenPattern:
                    raise SnakesUnsupportedProfileError(
                        "consume/read inputs require token patterns"
                    )
                snake_variable = f"koiosd{demand_index:06d}"
                demand_index += 1
                demand = InputDemand(
                    pattern.variable_name,
                    snake_variable,
                    arc.identifier,
                    arc.place_identifier,
                    pattern_index,
                    inscription.mode,
                    tuple(
                        item.value for item in pattern.allowed_color_identifiers
                    ),
                )
                demands.append(demand)
                variable_sources.setdefault(
                    pattern.variable_name, snake_variable
                )
        guard = runtime.expression_type(
            self._compiler.guard_source(transition.guard, variable_sources)
        )
        net.add_transition(
            runtime.transition_type(transition_identifier.value, guard)
        )
        self._add_inputs(
            runtime,
            net,
            transition_identifier.value,
            grouped,
            tuple(demands),
        )
        outputs = self._add_outputs(
            runtime,
            net,
            definition,
            transition_identifier.value,
            variable_sources,
        )
        return TransitionDemands(
            transition_identifier.value,
            tuple(demands),
            tuple(inhibitors),
            outputs,
        )

    @staticmethod
    def _add_inputs(
        runtime: SnakesRuntime,
        net: Any,
        transition_identifier: str,
        grouped: dict[str, list[tuple[CpnArcDefinition, CpnInputInscription]]],
        demands: tuple[InputDemand, ...],
    ) -> None:
        for group_index, (place_identifier, items) in enumerate(
            grouped.items()
        ):
            modes = {item[1].mode for item in items}
            components: list[object] = []
            if modes == {CpnInputMode.INHIBIT}:
                colors = tuple(
                    sorted(
                        {
                            color.value
                            for _, inscription in items
                            for pattern in inscription.patterns
                            for color in pattern.allowed_color_identifiers
                        }
                    )
                )
                matching = tuple(
                    wrapper
                    for wrapper in net.place(place_identifier).tokens
                    if type(wrapper) is SnakesTokenOccurrence
                    and wrapper.color_identifier in colors
                )
                witness = (
                    matching[0]
                    if matching
                    else SnakesTokenOccurrence(
                        place_identifier,
                        f"inhibitor-sentinel:{transition_identifier}:"
                        f"{group_index:06d}",
                        SnakesOccurrenceOrigin.INHIBITOR_SENTINEL,
                        "",
                        "none",
                        None,
                        None,
                    )
                )
                components.append(
                    runtime.inhibitor_type(runtime.value_type(witness))
                )
            else:
                for demand in (
                    item
                    for item in demands
                    if item.place_identifier.value == place_identifier
                ):
                    component = runtime.variable_type(demand.snake_variable)
                    if demand.mode is CpnInputMode.READ:
                        component = runtime.test_type(component)
                    components.append(component)
            annotation = (
                components[0]
                if len(components) == 1
                else runtime.multi_arc_type(tuple(components))
            )
            net.add_input(place_identifier, transition_identifier, annotation)

    def _add_outputs(
        self,
        runtime: SnakesRuntime,
        net: Any,
        definition: CpnDefinition,
        transition_identifier: str,
        variable_sources: dict[CpnBindingVariableName, str],
    ) -> tuple[OutputCoordinate, ...]:
        outputs = tuple(
            OutputCoordinate(
                arc.identifier,
                arc.place_identifier,
                template_index,
                self._output_key(
                    transition_identifier,
                    arc.identifier.value,
                    template_index,
                ),
            )
            for arc in definition.arcs
            if arc.transition_identifier.value == transition_identifier
            and arc.output_inscription is not None
            for template_index, _ in enumerate(arc.output_inscription.templates)
        )
        for place in definition.places:
            components: list[object] = []
            for arc in definition.arcs:
                if (
                    arc.transition_identifier.value != transition_identifier
                    or arc.place_identifier != place.identifier
                    or arc.output_inscription is None
                ):
                    continue
                for template_index, template in enumerate(
                    arc.output_inscription.templates
                ):
                    key = self._output_key(
                        transition_identifier,
                        arc.identifier.value,
                        template_index,
                    )
                    kind_source, value_source, value_literal = (
                        self._compiler.output_value_source(
                            template.value_expression, variable_sources
                        )
                    )
                    identity_source, identity_literal = (
                        self._compiler.output_identity_source(
                            template.token_identifier_expression,
                            variable_sources,
                        )
                    )
                    if value_literal and identity_literal:
                        assert template.value_expression.literal is not None
                        value = template.value_expression.literal
                        identity_expression = (
                            template.token_identifier_expression
                        )
                        if identity_expression is None:
                            token_identifier = None
                        else:
                            assert identity_expression.literal is not None
                            assert (
                                type(identity_expression.literal.value) is str
                            )
                            token_identifier = identity_expression.literal.value
                        wrapper = SnakesTokenOccurrence(
                            place.identifier.value,
                            key,
                            SnakesOccurrenceOrigin.PRODUCED,
                            template.color_identifier.value,
                            value.kind.value,
                            value.value,
                            token_identifier,
                        )
                        components.append(runtime.value_type(wrapper))
                    else:
                        source = (
                            f"{OUTPUT_CONSTRUCTOR_NAME}("
                            f"{place.identifier.value!r}, {key!r}, "
                            f"{template.color_identifier.value!r}, "
                            f"{kind_source}, {value_source}, {identity_source})"
                        )
                        components.append(runtime.expression_type(source))
            if components:
                annotation = (
                    components[0]
                    if len(components) == 1
                    else runtime.multi_arc_type(tuple(components))
                )
                net.add_output(
                    place.identifier.value,
                    transition_identifier,
                    annotation,
                )
        return outputs

    @staticmethod
    def _output_key(
        transition_identifier: str,
        arc_identifier: str,
        template_index: int,
    ) -> str:
        """Return one deterministic adapter-owned output occurrence key."""
        return (
            f"output:{transition_identifier}:{arc_identifier}:"
            f"{template_index:020d}"
        )
