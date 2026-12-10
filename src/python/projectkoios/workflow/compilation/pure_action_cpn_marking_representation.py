"""Standard typed-state profile for experimental CPN markings."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self, final

from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from ._cpn_representation import bounded_text as _bounded

_MARKING_PROFILE = "projectkoios.workflow.experimental-cpn-marking-json:1"
_MAX_MARKING_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity:
    """Identity of the standard typed-state marking representation."""

    value: str

    def __post_init__(self) -> None:
        """Validate the bounded profile identity."""
        _bounded(self.value, "marking representation profile identity")


@dataclass(frozen=True, slots=True)
class _CpnMarkingProfileRecord(BaseTypedRecord):
    """Bind one generic marking state to the Workflow profile identity."""

    marking: CpnMarkingState

    def __post_init__(self) -> None:
        """Require the exact generic marking-state adapter."""
        super().__post_init__()
        if type(self.marking) is not CpnMarkingState:
            raise TypeError("marking must be CpnMarkingState")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the closed profile envelope."""
        return {
            "schema": _MARKING_PROFILE,
            "marking": self.marking,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct the profile envelope from standard typed state."""
        if set(values) != {"schema", "marking"}:
            raise ValueError("marking profile fields do not match the schema")
        if values["schema"] != _MARKING_PROFILE:
            raise ValueError("marking profile identity is unsupported")
        represented_marking: SerializableValue = values["marking"]
        if not isinstance(represented_marking, Mapping):
            raise TypeError("marking profile state must be a mapping")
        return cls(marking=CpnMarkingState.from_dict(represented_marking))


@final
class ExperimentalWorkflowCpnMarkingEncoder:
    """Encode one CPN marking through standard Project Koios serialization."""

    __slots__ = ()

    @property
    def profile_identity(
        self,
    ) -> ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity:
        """Return the exact representation profile identity."""
        return ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity(
            _MARKING_PROFILE
        )

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent representation-policy substitution through inheritance."""
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowCpnMarkingEncoder is not subclassable"
        )

    def encode(self, marking: CpnMarking) -> bytes:
        """Return one bounded canonical Project Koios JSON document."""
        if type(marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")
        payload: bytes = _CpnMarkingProfileRecord(
            marking=CpnMarkingState(marking=marking)
        ).to_json()
        if len(payload) > _MAX_MARKING_BYTES:
            raise ValueError("encoded marking exceeds its byte bound")
        return payload


@final
class ExperimentalWorkflowCpnMarkingDecoder:
    """Decode only canonical Project Koios marking-profile documents."""

    __slots__ = ()

    @property
    def profile_identity(
        self,
    ) -> ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity:
        """Return the exact representation profile identity."""
        return ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity(
            _MARKING_PROFILE
        )

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Prevent representation-policy substitution through inheritance."""
        del kwargs
        raise TypeError(
            "ExperimentalWorkflowCpnMarkingDecoder is not subclassable"
        )

    def decode(self, value: bytes) -> CpnMarking:
        """Return the exact marking in one canonical bounded document."""
        if type(value) is not bytes:
            raise TypeError("marking representation must be bytes")
        if not value:
            raise ValueError("marking representation must not be empty")
        if len(value) > _MAX_MARKING_BYTES:
            raise ValueError("marking representation exceeds its byte bound")
        try:
            record: _CpnMarkingProfileRecord = (
                _CpnMarkingProfileRecord.from_json(value)
            )
        except (TypeError, ValueError, UnicodeDecodeError) as exc:
            raise ValueError("marking representation is invalid") from exc
        if record.to_json() != value:
            raise ValueError("marking representation is not canonical")
        return record.marking.marking


__all__ = [
    "ExperimentalWorkflowCpnMarkingDecoder",
    "ExperimentalWorkflowCpnMarkingEncoder",
    "ExperimentalWorkflowCpnMarkingRepresentationProfileIdentity",
]
