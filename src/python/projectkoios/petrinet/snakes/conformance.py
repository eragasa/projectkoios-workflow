"""Canonical-oracle checks for the experimental SNAKES adapter."""

from __future__ import annotations

from typing import final

from projectkoios.petrinet.cpn.firing.audit import CpnFiringAudit
from projectkoios.petrinet.cpn.firing.result.record import (
    CpnFiringOutcomeKind,
    CpnFiringResult,
)
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnPlaceMarking

from .errors import SnakesConformanceError


@final
class SnakesConformanceOracle:
    """Require real-SNAKES observations to equal canonical semantics."""

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("SnakesConformanceOracle does not support subclasses")

    @staticmethod
    def enabled_bindings(
        canonical_success: bool,
        canonical_bindings: tuple[CpnBinding, ...] | None,
        observed_bindings: tuple[CpnBinding, ...],
    ) -> tuple[CpnBinding, ...]:
        """Check enablement parity and return canonical ordering."""
        if not canonical_success or canonical_bindings is None:
            raise SnakesConformanceError(
                "canonical enablement failed for validated spike input"
            )
        observed_unique = tuple(dict.fromkeys(observed_bindings))
        if set(observed_unique) != set(canonical_bindings):
            raise SnakesConformanceError(
                "SNAKES enabled bindings differ from the canonical oracle"
            )
        return canonical_bindings

    @staticmethod
    def require_canonical_firing_success(
        canonical: CpnFiringResult,
    ) -> None:
        """Require the canonical firer to accept one selected binding."""
        if canonical.outcome is not CpnFiringOutcomeKind.SUCCESS:
            raise SnakesConformanceError(
                "canonical firing oracle rejected the supplied firing input"
            )

    @staticmethod
    def audit(
        canonical: CpnFiringResult,
        observed: CpnFiringAudit,
    ) -> None:
        """Require complete occurrence and output audit parity."""
        if canonical.audit is None:
            raise SnakesConformanceError(
                "canonical firing has no occurrence audit"
            )
        if observed != canonical.audit:
            raise SnakesConformanceError(
                "SNAKES firing audit differs from the canonical oracle"
            )

    @staticmethod
    def successor(
        canonical: CpnFiringResult,
        observed_places: tuple[CpnPlaceMarking, ...],
    ) -> None:
        """Require canonical and real-SNAKES successor parity."""
        if canonical.successor_marking is None:
            raise SnakesConformanceError(
                "canonical firing has no successor marking"
            )
        if observed_places != canonical.successor_marking.places:
            raise SnakesConformanceError(
                "SNAKES successor differs from the canonical firing oracle"
            )
