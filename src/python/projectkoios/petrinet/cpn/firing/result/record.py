"""Closed canonical CPN firing result."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from ...markings import CpnMarking as _CpnMarking
from ..audit import CpnFiringAudit as _CpnFiringAudit
from ..failure import CpnFiringFailure as _CpnFiringFailure
from ..input import CpnFiringInput as _CpnFiringInput
from .identity import (
    CpnFiringResultContentIdentity as _CpnFiringResultContentIdentity,
)


class CpnFiringOutcomeKind(StrEnum):
    """Closed success or failure firing outcome."""

    SUCCESS = "success"
    FAILURE = "failure"


@dataclass(frozen=True, slots=True)
class CpnFiringResult:
    """One identity-bound pure-firing success or failure."""

    identity: _CpnFiringResultContentIdentity
    firing_input: _CpnFiringInput
    outcome: CpnFiringOutcomeKind
    successor_marking: _CpnMarking | None = None
    audit: _CpnFiringAudit | None = None
    failure: _CpnFiringFailure | None = None

    def __post_init__(self) -> None:
        """Enforce exact nominal types and one closed outcome."""
        if type(self.identity) is not _CpnFiringResultContentIdentity:
            raise TypeError("identity must be CpnFiringResultContentIdentity")
        if type(self.firing_input) is not _CpnFiringInput:
            raise TypeError("firing_input must be CpnFiringInput")
        if not isinstance(self.outcome, CpnFiringOutcomeKind):
            raise TypeError("outcome must be CpnFiringOutcomeKind")
        valid = (
            self.outcome is CpnFiringOutcomeKind.SUCCESS
            and type(self.successor_marking) is _CpnMarking
            and type(self.audit) is _CpnFiringAudit
            and self.failure is None
        ) or (
            self.outcome is CpnFiringOutcomeKind.FAILURE
            and self.successor_marking is None
            and self.audit is None
            and type(self.failure) is _CpnFiringFailure
        )
        if not valid:
            raise ValueError("firing fields do not match the outcome variant")
        if (
            self.failure is not None
            and self.failure.result_identity != self.identity
        ):
            raise ValueError(
                "failure result_identity must bind this result identity"
            )
