"""Canonical CPN for the first deterministic development-task route."""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn.arc.identifier import CpnArcIdentifier
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInputInscription,
    CpnInputMode,
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import CpnMarking, CpnPlaceMarking
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.transition.identifier import (
    CpnTransitionIdentifier,
)
from projectkoios.petrinet.cpn.validation import CpnDefinitionValidator
from projectkoios.petrinet.cpn.values import CpnToken, CpnValue, CpnValueKind
from projectkoios.workflow.core.identities import WorkflowRunIdentity

_DEFINITION_IDENTIFIER = CpnDefinitionIdentifier(
    "projectkoios.workflow.development-task-cycle:1"
)
_ATTEMPT_COLOR = CpnColorIdentifier("development-attempt")
_ATTEMPT_VARIABLE = CpnBindingVariableName("attempt")


@final
class DeterministicDevelopmentTaskNet:
    """Own the fixed five-transition task-management CPN definition."""

    __slots__ = ("_definition",)

    def __init__(self) -> None:
        """Construct and validate the exact deterministic development net."""
        self._definition = self._build_definition()
        validation = CpnDefinitionValidator().execute(self._definition)
        if not validation.is_valid:
            raise ValueError("deterministic development definition is invalid")

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent substitution of the fixed development-net contract."""
        del kwargs
        raise TypeError(
            "DeterministicDevelopmentTaskNet does not support subclasses"
        )

    @property
    def definition(self) -> CpnDefinition:
        """Return the immutable canonical development definition."""
        return self._definition

    def initial_marking(
        self, *, run_identity: WorkflowRunIdentity
    ) -> CpnMarking:
        """Return the one-token initial marking for a development run."""
        if type(run_identity) is not WorkflowRunIdentity:
            raise TypeError("run_identity must be WorkflowRunIdentity")
        return CpnMarking(
            identifier=CpnMarkingIdentifier(
                f"development-run-initial:{run_identity.value}"
            ),
            definition_identifier=self._definition.identifier,
            places=tuple(
                CpnPlaceMarking(
                    place_identifier=place.identifier,
                    tokens=(
                        (
                            CpnToken(
                                color_identifier=_ATTEMPT_COLOR,
                                value=CpnValue(CpnValueKind.INTEGER, 1),
                            ),
                        )
                        if place.identifier.value == "implementation_ready"
                        else ()
                    ),
                )
                for place in self._definition.places
            ),
        )

    def phase(self, *, marking: CpnMarking) -> tuple[str, int]:
        """Return the exact occupied phase and attempt from one marking."""
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        occupied: tuple[CpnPlaceMarking, ...] = tuple(
            place for place in marking.places if place.tokens
        )
        if len(occupied) != 1 or len(occupied[0].tokens) != 1:
            raise ValueError("development marking must contain one phase token")
        token: CpnToken = occupied[0].tokens[0]
        if (
            token.color_identifier != _ATTEMPT_COLOR
            or token.value.kind is not CpnValueKind.INTEGER
            or type(token.value.value) is not int
            or token.value.value not in {1, 2}
        ):
            raise ValueError("development phase token is invalid")
        return occupied[0].place_identifier.value, token.value.value

    @classmethod
    def _build_definition(cls) -> CpnDefinition:
        """Build the fixed graph from explicit places and transitions."""
        color = CpnColorDefinition(
            identifier=_ATTEMPT_COLOR,
            allowed_value_kinds=(CpnValueKind.INTEGER,),
        )
        places: tuple[CpnPlaceDefinition, ...] = tuple(
            CpnPlaceDefinition(
                identifier=CpnPlaceIdentifier(name),
                allowed_color_identifiers=(_ATTEMPT_COLOR,),
            )
            for name in (
                "implementation_ready",
                "implementation_waiting",
                "review_ready",
                "review_waiting",
                "human_decision_required",
            )
        )
        place_by_name: dict[str, CpnPlaceDefinition] = {
            place.identifier.value: place for place in places
        }
        transitions: tuple[CpnTransitionDefinition, ...] = (
            cls._transition(name="dispatch_implementation"),
            cls._transition(name="admit_implementation"),
            cls._transition(name="dispatch_review"),
            cls._transition(
                name="admit_review_changes_required",
                attempt=1,
            ),
            cls._transition(
                name="admit_review_no_blocking_findings",
                attempt=2,
            ),
        )
        transition_by_name: dict[str, CpnTransitionDefinition] = {
            transition.identifier.value: transition
            for transition in transitions
        }
        arcs: tuple[CpnArcDefinition, ...] = (
            *cls._route(
                name="dispatch_implementation",
                source=place_by_name["implementation_ready"],
                transition=transition_by_name["dispatch_implementation"],
                target=place_by_name["implementation_waiting"],
            ),
            *cls._route(
                name="admit_implementation",
                source=place_by_name["implementation_waiting"],
                transition=transition_by_name["admit_implementation"],
                target=place_by_name["review_ready"],
            ),
            *cls._route(
                name="dispatch_review",
                source=place_by_name["review_ready"],
                transition=transition_by_name["dispatch_review"],
                target=place_by_name["review_waiting"],
            ),
            *cls._route(
                name="admit_review_changes_required",
                source=place_by_name["review_waiting"],
                transition=transition_by_name["admit_review_changes_required"],
                target=place_by_name["implementation_ready"],
                output_attempt=2,
            ),
            *cls._route(
                name="admit_review_no_blocking_findings",
                source=place_by_name["review_waiting"],
                transition=transition_by_name[
                    "admit_review_no_blocking_findings"
                ],
                target=place_by_name["human_decision_required"],
            ),
        )
        return CpnDefinition(
            identifier=_DEFINITION_IDENTIFIER,
            colors=(color,),
            places=places,
            transitions=transitions,
            arcs=arcs,
            transition_priority=tuple(
                transition.identifier for transition in transitions
            ),
        )

    @staticmethod
    def _transition(
        *,
        name: str,
        attempt: int | None = None,
    ) -> CpnTransitionDefinition:
        """Return one transition with an optional exact-attempt guard."""
        guard: CpnGuardExpression
        if attempt is None:
            guard = CpnGuardExpression(operator=CpnGuardOperator.TRUE)
        else:
            guard = CpnGuardExpression(
                operator=CpnGuardOperator.EQUAL,
                left=DeterministicDevelopmentTaskNet._variable_expression(),
                right=DeterministicDevelopmentTaskNet._literal_expression(
                    value=attempt
                ),
            )
        return CpnTransitionDefinition(
            identifier=CpnTransitionIdentifier(name),
            input_variable_names=(_ATTEMPT_VARIABLE,),
            external_output_variable_names=(),
            guard=guard,
        )

    @staticmethod
    def _route(
        *,
        name: str,
        source: CpnPlaceDefinition,
        transition: CpnTransitionDefinition,
        target: CpnPlaceDefinition,
        output_attempt: int | None = None,
    ) -> tuple[CpnArcDefinition, CpnArcDefinition]:
        """Return one consume/output route through a transition."""
        expression: CpnValueExpression = (
            DeterministicDevelopmentTaskNet._variable_expression()
            if output_attempt is None
            else DeterministicDevelopmentTaskNet._literal_expression(
                value=output_attempt
            )
        )
        return (
            CpnArcDefinition(
                identifier=CpnArcIdentifier(f"{name}.input"),
                place_identifier=source.identifier,
                transition_identifier=transition.identifier,
                input_inscription=CpnInputInscription(
                    mode=CpnInputMode.CONSUME,
                    patterns=(
                        CpnTokenPattern(
                            variable_name=_ATTEMPT_VARIABLE,
                            allowed_color_identifiers=(_ATTEMPT_COLOR,),
                        ),
                    ),
                ),
            ),
            CpnArcDefinition(
                identifier=CpnArcIdentifier(f"{name}.output"),
                place_identifier=target.identifier,
                transition_identifier=transition.identifier,
                output_inscription=CpnOutputInscription(
                    templates=(
                        CpnTokenTemplate(
                            color_identifier=_ATTEMPT_COLOR,
                            value_expression=expression,
                        ),
                    ),
                ),
            ),
        )

    @staticmethod
    def _variable_expression() -> CpnValueExpression:
        """Return the attempt-variable value expression."""
        return CpnValueExpression(
            kind=CpnValueExpressionKind.VARIABLE,
            variable_name=_ATTEMPT_VARIABLE,
        )

    @staticmethod
    def _literal_expression(*, value: int) -> CpnValueExpression:
        """Return one integer attempt literal expression."""
        return CpnValueExpression(
            kind=CpnValueExpressionKind.LITERAL,
            literal=CpnValue(CpnValueKind.INTEGER, value),
        )
