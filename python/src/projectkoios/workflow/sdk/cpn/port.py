"""Immutable entry and exit port records for Task-local CPN fragments."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.place.name import CpnPlaceName

from .names import CpnFragmentPortName


@dataclass(frozen=True, slots=True, kw_only=True)
class CpnFragmentPort(BaseTypedRecord):
    """Bind one fragment boundary name to one CPN place and color."""

    name: CpnFragmentPortName
    place_name: CpnPlaceName
    color_name: CpnColorName

    def __post_init__(self) -> None:
        """Validate exact nominal port fields."""
        super().__post_init__()
        if type(self.name) is not CpnFragmentPortName:
            raise TypeError("name must be CpnFragmentPortName")
        if type(self.place_name) is not CpnPlaceName:
            raise TypeError("place_name must be CpnPlaceName")
        if type(self.color_name) is not CpnColorName:
            raise TypeError("color_name must be CpnColorName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact fragment-port state."""
        return {
            "name": self.name,
            "place_name": self.place_name,
            "color_name": self.color_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one fragment port from exact typed state."""
        expected = {"name", "place_name", "color_name"}
        if set(values) != expected:
            raise ValueError("fragment port fields do not match the closed schema")
        return cls(
            name=CpnFragmentPortName.from_dict(
                _require_mapping(value=values["name"], label="name")
            ),
            place_name=CpnPlaceName.from_dict(
                _require_mapping(
                    value=values["place_name"],
                    label="place_name",
                )
            ),
            color_name=CpnColorName.from_dict(
                _require_mapping(
                    value=values["color_name"],
                    label="color_name",
                )
            ),
        )


def _require_mapping(
    *,
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value


__all__: tuple[str, ...] = ()
