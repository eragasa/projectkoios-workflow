"""Closed CPN binding-selection result record."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from ...enablement.result.identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)
from ...markings import CpnBinding as _CpnBinding
from ...ordering.policy.version import (
    CpnOrderingPolicyVersion as _CpnOrderingPolicyVersion,
)
from ...binding.selector.version import (
    CpnBindingSelectorVersion as _CpnBindingSelectorVersion,
)
from ...content.digest import content_digest
from ...binding.state import binding_state as _binding_state
from ..directive.identity import (
    CpnSelectionDirectiveContentIdentity as _CpnSelectionDirectiveContentIdentity,
)
from ..directive.record import CpnSelectionDirective as _CpnSelectionDirective
from .identity import (
    CpnSelectionResultContentIdentity as _CpnSelectionResultContentIdentity,
)


class CpnSelectionOutcomeKind(StrEnum):
    """Closed selection-result outcome variants."""

    SELECTED = "selected"
    EMPTY = "empty"
    NO_MATCH = "no_match"
    FAILURE = "failure"


class CpnSelectionFailureCode(StrEnum):
    """Closed selection failure codes."""

    ENABLEMENT_FAILED = "enablement_failed"
    DEFINITION_MISMATCH = "definition_mismatch"
    DIRECTED_SELECTION_PROHIBITED = "directed_selection_prohibited"
    DIRECTIVE_ENABLEMENT_MISMATCH = "directive_enablement_mismatch"


@dataclass(frozen=True, slots=True)
class CpnSelectionResult:
    """One identity-bound selected, empty, no-match, or failure outcome."""

    enablement_result_identity: _CpnEnablementResultContentIdentity
    selector_identity: _CpnBindingSelectorVersion
    ordering_policy_identity: _CpnOrderingPolicyVersion
    outcome: CpnSelectionOutcomeKind
    selected_binding: _CpnBinding | None = None
    directive: _CpnSelectionDirective | None = None
    failure_code: CpnSelectionFailureCode | None = None
    identity: _CpnSelectionResultContentIdentity = field(init=False)

    def __post_init__(self) -> None:
        """Enforce one closed outcome and derive its complete content identity."""
        expected = (
            (
                "enablement_result_identity",
                _CpnEnablementResultContentIdentity,
            ),
            ("selector_identity", _CpnBindingSelectorVersion),
            ("ordering_policy_identity", _CpnOrderingPolicyVersion),
            ("outcome", CpnSelectionOutcomeKind),
        )
        for name, nominal_type in expected:
            if type(getattr(self, name)) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        if self.selected_binding is not None and (
            type(self.selected_binding) is not _CpnBinding
        ):
            raise TypeError("selected_binding must be CpnBinding or None")
        if self.directive is not None and (
            type(self.directive) is not _CpnSelectionDirective
        ):
            raise TypeError("directive must be CpnSelectionDirective or None")
        if self.failure_code is not None and (
            not isinstance(self.failure_code, CpnSelectionFailureCode)
        ):
            raise TypeError(
                "failure_code must be CpnSelectionFailureCode or None"
            )
        valid = {
            CpnSelectionOutcomeKind.SELECTED: (
                self.selected_binding is not None and self.failure_code is None
            ),
            CpnSelectionOutcomeKind.EMPTY: (
                self.selected_binding is None
                and self.directive is None
                and self.failure_code is None
            ),
            CpnSelectionOutcomeKind.NO_MATCH: (
                self.selected_binding is None
                and self.directive is not None
                and self.failure_code is None
            ),
            CpnSelectionOutcomeKind.FAILURE: (
                self.selected_binding is None and self.failure_code is not None
            ),
        }[self.outcome]
        if not valid:
            raise ValueError(
                "selection fields do not match the outcome variant"
            )
        if self.outcome is CpnSelectionOutcomeKind.SELECTED and (
            self.directive is not None
            and (
                self.directive.enablement_result_identity
                != self.enablement_result_identity
                or self.directive.binding != self.selected_binding
            )
        ):
            raise ValueError(
                "selected directed result must match its exact directive"
            )
        if self.outcome is CpnSelectionOutcomeKind.NO_MATCH and (
            self.directive is None
            or self.directive.enablement_result_identity
            != self.enablement_result_identity
        ):
            raise ValueError(
                "no-match result requires a current exact directive"
            )
        identity = _CpnSelectionResultContentIdentity(
            content_digest(
                {
                    "domain": (
                        "projectkoios.petrinet.cpn.selection-result-identity-v1"
                    ),
                    "enablement_result": self.enablement_result_identity.value,
                    "selector": self.selector_identity.value,
                    "ordering": self.ordering_policy_identity.value,
                    "outcome": self.outcome.value,
                    "binding": (
                        None
                        if self.selected_binding is None
                        else _binding_state(self.selected_binding)
                    ),
                    "directive": (
                        None
                        if self.directive is None
                        else self.directive.identity.value
                    ),
                    "failure": (
                        None
                        if self.failure_code is None
                        else self.failure_code.value
                    ),
                }
            )
        )
        object.__setattr__(self, "identity", identity)

    @property
    def directive_identity(
        self,
    ) -> _CpnSelectionDirectiveContentIdentity | None:
        """Return the retained directive identity or explicit absence."""
        return None if self.directive is None else self.directive.identity
