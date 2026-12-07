"""Canonical complete CPN firing audit records."""

from __future__ import annotations

from dataclasses import dataclass
from ..arc.identifier import CpnArcIdentifier as _CpnArcIdentifier
from ..place.identifier import CpnPlaceIdentifier as _CpnPlaceIdentifier
from ..transition.firer.version import (
    CpnTransitionFirerVersion as _CpnTransitionFirerVersion,
)
from ..values import CpnToken as _CpnToken


@dataclass(frozen=True, slots=True)
class CpnTokenOccurrence:
    """One exact predecessor token occurrence used by an input inscription."""

    arc_identifier: _CpnArcIdentifier
    place_identifier: _CpnPlaceIdentifier
    pattern_index: int
    occurrence_ordinal: int
    token: _CpnToken

    def __post_init__(self) -> None:
        """Validate exact nominal occurrence coordinates."""
        expected = (
            (self.arc_identifier, _CpnArcIdentifier, "arc_identifier"),
            (self.place_identifier, _CpnPlaceIdentifier, "place_identifier"),
            (self.token, _CpnToken, "token"),
        )
        for value, nominal_type, name in expected:
            if type(value) is not nominal_type:
                raise TypeError(f"{name} must be {nominal_type.__name__}")
        for name in ("pattern_index", "occurrence_ordinal"):
            value = getattr(self, name)
            if type(value) is not int:
                raise TypeError(f"{name} must be an integer")
            if value < 0:
                raise ValueError(f"{name} must be nonnegative")


@dataclass(frozen=True, slots=True)
class CpnInhibitorEvaluation:
    """One audited nonbinding inhibitor absence evaluation."""

    arc_identifier: _CpnArcIdentifier
    place_identifier: _CpnPlaceIdentifier
    pattern_index: int
    matching_count: int

    def __post_init__(self) -> None:
        """Validate exact nonnegative inhibitor audit coordinates."""
        if type(self.arc_identifier) is not _CpnArcIdentifier:
            raise TypeError("arc_identifier must be CpnArcIdentifier")
        if type(self.place_identifier) is not _CpnPlaceIdentifier:
            raise TypeError("place_identifier must be CpnPlaceIdentifier")
        for name in ("pattern_index", "matching_count"):
            value = getattr(self, name)
            if type(value) is not int:
                raise TypeError(f"{name} must be an integer")
            if value < 0:
                raise ValueError(f"{name} must be nonnegative")


@dataclass(frozen=True, slots=True)
class CpnProducedToken:
    """One exact produced token and destination output coordinate."""

    arc_identifier: _CpnArcIdentifier
    place_identifier: _CpnPlaceIdentifier
    template_index: int
    token: _CpnToken

    def __post_init__(self) -> None:
        """Validate exact produced-token audit state."""
        if type(self.arc_identifier) is not _CpnArcIdentifier:
            raise TypeError("arc_identifier must be CpnArcIdentifier")
        if type(self.place_identifier) is not _CpnPlaceIdentifier:
            raise TypeError("place_identifier must be CpnPlaceIdentifier")
        if type(self.template_index) is not int:
            raise TypeError("template_index must be an integer")
        if self.template_index < 0:
            raise ValueError("template_index must be nonnegative")
        if type(self.token) is not _CpnToken:
            raise TypeError("token must be CpnToken")


@dataclass(frozen=True, slots=True)
class CpnFiringAudit:
    """Complete immutable occurrence and output audit for successful firing."""

    consumed_occurrences: tuple[CpnTokenOccurrence, ...]
    read_occurrences: tuple[CpnTokenOccurrence, ...]
    inhibitor_evaluations: tuple[CpnInhibitorEvaluation, ...]
    produced_tokens: tuple[CpnProducedToken, ...]
    firer_version: _CpnTransitionFirerVersion

    def __post_init__(self) -> None:
        """Validate exact immutable audit collections."""
        collections = (
            ("consumed_occurrences", CpnTokenOccurrence),
            ("read_occurrences", CpnTokenOccurrence),
            ("inhibitor_evaluations", CpnInhibitorEvaluation),
            ("produced_tokens", CpnProducedToken),
        )
        for name, member_type in collections:
            values = getattr(self, name)
            if type(values) is not tuple or any(
                type(item) is not member_type for item in values
            ):
                raise TypeError(
                    f"{name} must be a tuple of {member_type.__name__}"
                )
        if type(self.firer_version) is not _CpnTransitionFirerVersion:
            raise TypeError("firer_version must be CpnTransitionFirerVersion")
