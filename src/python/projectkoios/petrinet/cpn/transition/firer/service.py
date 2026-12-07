"""Identity-closed pure firing for generic colored Petri nets."""

from __future__ import annotations

from itertools import product
from projectkoios.serialization.typed_values import SerializableValue

from ...content.digest import content_digest
from ...content.state import represented_state as _represented_state
from ...binding.state import binding_state as _binding_state
from ...token.state import token_state as _token_state
from ...firing.audit import (
    CpnFiringAudit as _CpnFiringAudit,
    CpnInhibitorEvaluation as _CpnInhibitorEvaluation,
    CpnProducedToken as _CpnProducedToken,
    CpnTokenOccurrence as _CpnTokenOccurrence,
)
from ...firing.failure import (
    CpnFiringFailure as _CpnFiringFailure,
    CpnFiringFailureCode as _CpnFiringFailureCode,
)
from ...firing.input import CpnFiringInput as _CpnFiringInput
from ...firing.result.identity import (
    CpnFiringResultContentIdentity as _CpnFiringResultContentIdentity,
)
from ...firing.result.record import (
    CpnFiringOutcomeKind as _CpnFiringOutcomeKind,
    CpnFiringResult as _CpnFiringResult,
)
from .version import CpnTransitionFirerVersion as _CpnTransitionFirerVersion

from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition as _CpnArcDefinition,
    CpnDefinition as _CpnDefinition,
)
from ...transition.enabler.service import (
    CpnTransitionEnabler as _CpnTransitionEnabler,
)
from projectkoios.petrinet.cpn.expression.evaluator.service import (
    CpnExpressionEvaluator as _CpnExpressionEvaluator,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnInputMode as _CpnInputMode,
    CpnTokenPattern as _CpnTokenPattern,
)
from projectkoios.petrinet.cpn.markings import (
    CpnBinding as _CpnBinding,
    CpnMarking as _CpnMarking,
    CpnPlaceMarking as _CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.marking.identifier import (
    CpnMarkingIdentifier as _CpnMarkingIdentifier,
)
from projectkoios.petrinet.cpn.place.identifier import (
    CpnPlaceIdentifier as _CpnPlaceIdentifier,
)
from ...binding.selector.service import (
    CpnBindingSelector as _CpnBindingSelector,
)
from ...selection.result.record import (
    CpnSelectionOutcomeKind as _CpnSelectionOutcomeKind,
)
from ...validation import (
    CpnDefinitionValidator as _CpnDefinitionValidator,
    CpnMarkingValidator as _CpnMarkingValidator,
    CpnValidationIssue as _CpnValidationIssue,
)
from projectkoios.petrinet.cpn.values import (
    CpnToken as _CpnToken,
    CpnValueKind as _CpnValueKind,
)
from projectkoios.petrinet.cpn.token.identifier import (
    CpnTokenIdentifier as _CpnTokenIdentifier,
)


_FIRER_VERSION = _CpnTransitionFirerVersion(
    "colored-petri-net-transition-firer-v1"
)


class CpnTransitionFirer:
    """ActionObject producing one pure identity-closed successor marking."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Reject subclass-injected firing policy."""
        raise TypeError("CpnTransitionFirer does not support subclasses")

    def execute(self, firing_input: _CpnFiringInput) -> _CpnFiringResult:
        """Validate the complete derivation and return success or structured failure."""
        if type(firing_input) is not _CpnFiringInput:
            raise TypeError("firing_input must be CpnFiringInput")
        definition = firing_input.definition
        marking = firing_input.predecessor_marking
        definition_validation = _CpnDefinitionValidator().execute(definition)
        if not definition_validation.is_valid:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.INVALID_DEFINITION,
                "definition_validation",
                "a structurally valid definition",
                "definition validation returned findings",
                definition_validation.issues,
            )
        marking_validation = _CpnMarkingValidator().execute(definition, marking)
        if not marking_validation.is_valid:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.INVALID_PREDECESSOR_MARKING,
                "marking_validation",
                "a compatible complete predecessor marking",
                "marking validation returned findings",
                marking_validation.issues,
            )
        recomputed_enablement = _CpnTransitionEnabler().execute(
            definition, marking
        )
        if recomputed_enablement != firing_input.enablement_result:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.ENABLEMENT_MISMATCH,
                "enablement_replay",
                "replay-equal complete enablement",
                "supplied enablement differs from recomputation",
            )
        directive = firing_input.selection_result.directive
        recomputed_selection = _CpnBindingSelector().execute(
            definition, recomputed_enablement, directive
        )
        if recomputed_selection != firing_input.selection_result:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.SELECTION_MISMATCH,
                "selection_replay",
                "replay-equal exact selection",
                "supplied selection differs from recomputation",
            )
        if (
            firing_input.selection_result.outcome
            is not (_CpnSelectionOutcomeKind.SELECTED)
            or firing_input.selection_result.selected_binding
            != firing_input.selected_binding
        ):
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.TRANSITION_OR_BINDING_MISMATCH,
                "selected_binding_validation",
                "one exact selected binding",
                "firing binding is not the selected binding",
            )
        if (
            firing_input.directive_identity
            != firing_input.selection_result.directive_identity
        ):
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.DIRECTIVE_MISMATCH,
                "directive_validation",
                "the exact selection directive identity or absence",
                "firing directive identity differs from selection",
            )
        binding = firing_input.selected_binding
        transition = next(
            (
                item
                for item in definition.transitions
                if item.identifier == binding.transition_identifier
            ),
            None,
        )
        if (
            transition is None
            or firing_input.transition_identifier
            != binding.transition_identifier
        ):
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.TRANSITION_OR_BINDING_MISMATCH,
                "transition_validation",
                "the selected defined transition",
                "transition identity differs from selected binding",
            )
        external = firing_input.external_output_binding
        if (
            external.transition_identifier != transition.identifier
            or tuple(item.name for item in external.variables)
            != transition.external_output_variable_names
        ):
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.EXTERNAL_OUTPUT_BINDING_MISMATCH,
                "external_output_validation",
                "exact declared external-output assignments in order",
                "external-output binding is incomplete, extra, reordered, "
                "or mismatched",
            )
        occurrences = self._reconstruct(definition, marking, binding)
        if occurrences is None:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.INPUT_OCCURRENCE_RECONSTRUCTION_FAILED,
                "input_reconstruction",
                "one canonical feasible occurrence assignment",
                "selected value binding cannot be reconstructed",
            )
        consumed, read, inhibitors = occurrences
        combined = _CpnBinding(
            transition.identifier, binding.variables + external.variables
        )
        produced: list[_CpnProducedToken] = []
        evaluator = _CpnExpressionEvaluator()
        try:
            for arc in definition.arcs:
                if (
                    arc.transition_identifier != transition.identifier
                    or arc.output_inscription is None
                ):
                    continue
                for index, template in enumerate(
                    arc.output_inscription.templates
                ):
                    value = evaluator.evaluate_value(
                        template.value_expression, combined
                    )
                    identity = None
                    if template.token_identifier_expression is not None:
                        identity_value = evaluator.evaluate_value(
                            template.token_identifier_expression, combined
                        )
                        if identity_value.kind is not _CpnValueKind.STRING:
                            raise TypeError(
                                "token identity expression must produce string"
                            )
                        assert type(identity_value.value) is str
                        identity = _CpnTokenIdentifier(identity_value.value)
                    token = _CpnToken(
                        template.color_identifier, value, identity
                    )
                    produced.append(
                        _CpnProducedToken(
                            arc.identifier, arc.place_identifier, index, token
                        )
                    )
        except (KeyError, TypeError, ValueError) as exc:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.OUTPUT_EVALUATION_FAILED,
                "output_evaluation",
                "well-typed total output templates",
                f"{type(exc).__name__}: {exc}",
            )
        consumed_coordinates = {
            (item.place_identifier, item.occurrence_ordinal)
            for item in consumed
        }
        retained_identities = {
            token.token_identifier
            for place in marking.places
            for index, token in enumerate(place.tokens)
            if (place.place_identifier, index) not in consumed_coordinates
            and token.token_identifier is not None
        }
        produced_identities = tuple(
            item.token.token_identifier
            for item in produced
            if item.token.token_identifier is not None
        )
        if len(set(produced_identities)) != len(produced_identities) or (
            retained_identities & set(produced_identities)
        ):
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.TOKEN_IDENTIFIER_COLLISION,
                "produced_identity_validation",
                "new unique identities or identities released by consumption",
                "produced identity is duplicate or collides with a retained token",
            )
        produced_by_place: dict[_CpnPlaceIdentifier, list[_CpnToken]] = {}
        for item in produced:
            produced_by_place.setdefault(item.place_identifier, []).append(
                item.token
            )
        successor_places = tuple(
            _CpnPlaceMarking(
                place.place_identifier,
                tuple(
                    token
                    for index, token in enumerate(place.tokens)
                    if (place.place_identifier, index)
                    not in consumed_coordinates
                )
                + tuple(produced_by_place.get(place.place_identifier, ())),
            )
            for place in marking.places
        )
        successor_identifier = _CpnMarkingIdentifier(
            content_digest(
                {
                    "domain": "projectkoios.petrinet.cpn.successor-marking-v1",
                    "definition": definition.identifier.value,
                    "predecessor": marking.identifier.value,
                    "places": [
                        {
                            "place": place.place_identifier.value,
                            "tokens": [
                                _token_state(token) for token in place.tokens
                            ],
                        }
                        for place in successor_places
                    ],
                }
            )
        )
        successor = _CpnMarking(
            successor_identifier, definition.identifier, successor_places
        )
        if not _CpnMarkingValidator().execute(definition, successor).is_valid:
            return self._failure(
                firing_input,
                _CpnFiringFailureCode.PRODUCED_TOKEN_INVALID,
                "successor_validation",
                "a definition-compatible successor marking",
                "produced tokens make the successor invalid",
            )
        audit = _CpnFiringAudit(
            consumed, read, inhibitors, tuple(produced), _FIRER_VERSION
        )
        result_identity = _CpnFiringResultContentIdentity(
            content_digest(
                {
                    "domain": "projectkoios.petrinet.cpn.firing-result-v1",
                    "enablement": firing_input.enablement_result.identity.value,
                    "selection": firing_input.selection_result.identity.value,
                    "transition": firing_input.transition_identifier.value,
                    "selected_binding": _binding_state(
                        firing_input.selected_binding
                    ),
                    "external_output_binding": _binding_state(
                        firing_input.external_output_binding
                    ),
                    "directive": (
                        None
                        if firing_input.directive_identity is None
                        else firing_input.directive_identity.value
                    ),
                    "successor": successor.identifier.value,
                    "consumed": [
                        self._occurrence_state(item) for item in consumed
                    ],
                    "read": [self._occurrence_state(item) for item in read],
                    "inhibitors": tuple(
                        self._inhibitor_state(item) for item in inhibitors
                    ),
                    "produced": tuple(
                        self._produced_state(item) for item in produced
                    ),
                    "firer": _FIRER_VERSION.value,
                }
            )
        )
        return _CpnFiringResult(
            result_identity,
            firing_input,
            _CpnFiringOutcomeKind.SUCCESS,
            successor,
            audit,
        )

    @staticmethod
    def _reconstruct(
        definition: _CpnDefinition,
        marking: _CpnMarking,
        binding: _CpnBinding,
    ) -> (
        tuple[
            tuple[_CpnTokenOccurrence, ...],
            tuple[_CpnTokenOccurrence, ...],
            tuple[_CpnInhibitorEvaluation, ...],
        ]
        | None
    ):
        """Return the least feasible occurrence assignment for one value binding."""
        values = {item.name: item.value for item in binding.variables}
        by_place = {
            item.place_identifier: item.tokens for item in marking.places
        }
        demands: list[
            tuple[
                _CpnArcDefinition,
                _CpnInputMode,
                int,
                _CpnTokenPattern,
            ]
        ] = []
        candidates: list[tuple[tuple[int, _CpnToken], ...]] = []
        inhibitors: list[_CpnInhibitorEvaluation] = []
        for arc in definition.arcs:
            if (
                arc.transition_identifier != binding.transition_identifier
                or arc.input_inscription is None
            ):
                continue
            inscription = arc.input_inscription
            tokens = by_place[arc.place_identifier]
            if inscription.mode is _CpnInputMode.INHIBIT:
                for index, pattern in enumerate(inscription.patterns):
                    count = sum(
                        token.color_identifier
                        in pattern.allowed_color_identifiers
                        for token in tokens
                    )
                    inhibitors.append(
                        _CpnInhibitorEvaluation(
                            arc.identifier, arc.place_identifier, index, count
                        )
                    )
                    if count:
                        return None
                continue
            for index, pattern in enumerate(inscription.patterns):
                assert type(pattern) is _CpnTokenPattern
                expected = values[pattern.variable_name]
                demands.append((arc, inscription.mode, index, pattern))
                candidates.append(
                    tuple(
                        (ordinal, token)
                        for ordinal, token in enumerate(tokens)
                        if token.color_identifier
                        in pattern.allowed_color_identifiers
                        and token.value == expected
                    )
                )
        if any(not items for items in candidates):
            return None
        for selected in product(*candidates) if candidates else [()]:
            reserved: set[tuple[object, object, int]] = set()
            consumed: list[_CpnTokenOccurrence] = []
            read: list[_CpnTokenOccurrence] = []
            feasible = True
            for (arc, mode, index, _), (ordinal, token) in zip(
                demands, selected, strict=True
            ):
                key = (arc.place_identifier, mode, ordinal)
                if key in reserved:
                    feasible = False
                    break
                reserved.add(key)
                occurrence = _CpnTokenOccurrence(
                    arc.identifier, arc.place_identifier, index, ordinal, token
                )
                (consumed if mode is _CpnInputMode.CONSUME else read).append(
                    occurrence
                )
            if feasible:
                return tuple(consumed), tuple(read), tuple(inhibitors)
        return None

    @staticmethod
    def _occurrence_state(
        item: _CpnTokenOccurrence,
    ) -> dict[str, SerializableValue]:
        """Return canonical identity state for one occurrence audit."""
        return {
            "arc": item.arc_identifier.value,
            "place": item.place_identifier.value,
            "pattern": item.pattern_index,
            "ordinal": item.occurrence_ordinal,
            "token": _token_state(item.token),
        }

    @staticmethod
    def _inhibitor_state(
        item: _CpnInhibitorEvaluation,
    ) -> dict[str, SerializableValue]:
        """Return typed identity state for one inhibitor audit."""
        return {
            "arc": item.arc_identifier.value,
            "place": item.place_identifier.value,
            "pattern": item.pattern_index,
            "matching_count": item.matching_count,
        }

    @staticmethod
    def _produced_state(
        item: _CpnProducedToken,
    ) -> dict[str, SerializableValue]:
        """Return typed identity state for one produced-token audit."""
        return {
            "arc": item.arc_identifier.value,
            "place": item.place_identifier.value,
            "index": item.template_index,
            "token": _token_state(item.token),
        }

    @staticmethod
    def _failure(
        firing_input: _CpnFiringInput,
        code: _CpnFiringFailureCode,
        phase: str,
        expected: str,
        observed: str,
        issues: tuple[_CpnValidationIssue, ...] = (),
    ) -> _CpnFiringResult:
        """Return one content-identified closed failure with no successor."""
        result_identity = _CpnFiringResultContentIdentity(
            content_digest(
                {
                    "domain": "projectkoios.petrinet.cpn.firing-result-v1",
                    "firing_input": _represented_state(firing_input),
                    "definition": firing_input.definition.identifier.value,
                    "predecessor": firing_input.predecessor_marking.identifier.value,
                    "enablement": firing_input.enablement_result.identity.value,
                    "selection": firing_input.selection_result.identity.value,
                    "transition": firing_input.transition_identifier.value,
                    "selected_binding": _binding_state(
                        firing_input.selected_binding
                    ),
                    "external_output_binding": _binding_state(
                        firing_input.external_output_binding
                    ),
                    "directive": (
                        None
                        if firing_input.directive_identity is None
                        else firing_input.directive_identity.value
                    ),
                    "code": code.value,
                    "phase": phase,
                    "expected": expected,
                    "observed": observed,
                    "issues": [
                        (
                            item.path,
                            item.code.value,
                            item.related_identifiers,
                            item.message,
                        )
                        for item in issues
                    ],
                    "firer": _FIRER_VERSION.value,
                }
            )
        )
        failure = _CpnFiringFailure(
            result_identity,
            code,
            phase,
            expected,
            observed,
            "firing produced no successor",
            issues,
        )
        return _CpnFiringResult(
            result_identity,
            firing_input,
            _CpnFiringOutcomeKind.FAILURE,
            failure=failure,
        )
