"""Installed semantic identities for canonical CPN scheduling services.

The constants in this module are the single CPN-owner source for semantic
components consumed by definition validation, marking validation, enablement,
ordering, expression evaluation, and binding selection. They describe pure
software semantics only and grant no execution or effect authority.
"""

from __future__ import annotations

CPN_DEFINITION_VALIDATOR_IDENTITY: str = (
    "projectkoios.petrinet.cpn.definition-validator:1"
)
CPN_MARKING_VALIDATOR_IDENTITY: str = "projectkoios.petrinet.cpn.marking-validator:1"
CPN_EXPRESSION_EVALUATOR_IDENTITY: str = "colored-petri-net-expression-evaluator-v1"
CPN_TRANSITION_ENABLER_IDENTITY: str = "colored-petri-net-transition-enabler-v1"
CPN_ENABLEMENT_ORDERING_IDENTITY: str = "colored-petri-net-enablement-order-v1"
CPN_BINDING_SELECTOR_IDENTITY: str = "colored-petri-net-binding-selector-v1"
CPN_TRANSITION_FIRER_IDENTITY: str = "colored-petri-net-transition-firer-v1"

__all__: tuple[str, ...] = (
    "CPN_BINDING_SELECTOR_IDENTITY",
    "CPN_DEFINITION_VALIDATOR_IDENTITY",
    "CPN_ENABLEMENT_ORDERING_IDENTITY",
    "CPN_EXPRESSION_EVALUATOR_IDENTITY",
    "CPN_MARKING_VALIDATOR_IDENTITY",
    "CPN_TRANSITION_ENABLER_IDENTITY",
    "CPN_TRANSITION_FIRER_IDENTITY",
)
