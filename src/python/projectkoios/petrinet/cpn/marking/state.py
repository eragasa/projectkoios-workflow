"""Project Koios typed state for one canonical CPN marking."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from ..color.identifier import CpnColorIdentifier
from ..markings import CpnMarking, CpnPlaceMarking
from ..place.identifier import CpnPlaceIdentifier
from ..token.identifier import CpnTokenIdentifier
from ..value.state import value_state
from ..values import CpnToken, CpnValue, CpnValueKind
from .identifier import CpnMarkingIdentifier
from ..definition.identifier import CpnDefinitionIdentifier

_MAX_ITEMS = 65_536


@dataclass(frozen=True, slots=True)
class CpnMarkingState(BaseTypedRecord):
    """Adapt one immutable marking to standard Project Koios typed state."""

    marking: CpnMarking

    def __post_init__(self) -> None:
        """Require the exact canonical marking record."""
        if type(self.marking) is not CpnMarking:
            raise TypeError("marking must be CpnMarking")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the marking through explicit current-vocabulary fields."""
        if len(self.marking.places) > _MAX_ITEMS:
            raise ValueError("marking places exceed their count bound")
        total_tokens: int = 0
        places: list[SerializableValue] = []
        for place in self.marking.places:
            if len(place.tokens) > _MAX_ITEMS:
                raise ValueError("place tokens exceed their count bound")
            total_tokens += len(place.tokens)
            if total_tokens > _MAX_ITEMS:
                raise ValueError("marking tokens exceed their count bound")
            tokens: list[SerializableValue] = [
                {
                    "color_identifier": token.color_identifier.value,
                    "token_identifier": (
                        None
                        if token.token_identifier is None
                        else token.token_identifier.value
                    ),
                    "value": value_state(token.value),
                }
                for token in place.tokens
            ]
            places.append(
                {
                    "place_identifier": place.place_identifier.value,
                    "tokens": tokens,
                }
            )
        return {
            "identifier": self.marking.identifier.value,
            "definition_identifier": self.marking.definition_identifier.value,
            "places": places,
        }

    @classmethod
    def _from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct a canonical marking from exact typed state."""
        cls._require_fields(
            values=values,
            expected={"identifier", "definition_identifier", "places"},
            label="marking state",
        )
        represented_places: list[SerializableValue] = cls._require_list(
            value=values["places"],
            label="marking places",
        )
        if len(represented_places) > _MAX_ITEMS:
            raise ValueError("marking places exceed their count bound")
        total_tokens: int = 0
        places: list[CpnPlaceMarking] = []
        for represented_place in represented_places:
            place_mapping: Mapping[str, SerializableValue] = (
                cls._require_mapping(
                    value=represented_place,
                    label="place marking state",
                )
            )
            cls._require_fields(
                values=place_mapping,
                expected={"place_identifier", "tokens"},
                label="place marking state",
            )
            represented_tokens: list[SerializableValue] = cls._require_list(
                value=place_mapping["tokens"],
                label="place tokens",
            )
            if len(represented_tokens) > _MAX_ITEMS:
                raise ValueError("place tokens exceed their count bound")
            total_tokens += len(represented_tokens)
            if total_tokens > _MAX_ITEMS:
                raise ValueError("marking tokens exceed their count bound")
            tokens: tuple[CpnToken, ...] = tuple(
                cls._token_from_state(value=item) for item in represented_tokens
            )
            places.append(
                CpnPlaceMarking(
                    place_identifier=CpnPlaceIdentifier(
                        cls._require_string(
                            value=place_mapping["place_identifier"],
                            label="place identifier",
                        )
                    ),
                    tokens=tokens,
                )
            )
        return cls(
            marking=CpnMarking(
                identifier=CpnMarkingIdentifier(
                    cls._require_string(
                        value=values["identifier"],
                        label="marking identifier",
                    )
                ),
                definition_identifier=CpnDefinitionIdentifier(
                    cls._require_string(
                        value=values["definition_identifier"],
                        label="definition identifier",
                    )
                ),
                places=tuple(places),
            )
        )

    @classmethod
    def _token_from_state(
        cls,
        *,
        value: SerializableValue,
    ) -> CpnToken:
        """Reconstruct one canonical token from exact typed state."""
        token_mapping: Mapping[str, SerializableValue] = cls._require_mapping(
            value=value,
            label="token state",
        )
        cls._require_fields(
            values=token_mapping,
            expected={"color_identifier", "token_identifier", "value"},
            label="token state",
        )
        represented_identifier: SerializableValue = token_mapping[
            "token_identifier"
        ]
        if represented_identifier is not None and (
            type(represented_identifier) is not str
        ):
            raise TypeError("token identifier must be a string or None")
        return CpnToken(
            color_identifier=CpnColorIdentifier(
                cls._require_string(
                    value=token_mapping["color_identifier"],
                    label="color identifier",
                )
            ),
            value=cls._value_from_state(value=token_mapping["value"]),
            token_identifier=(
                None
                if represented_identifier is None
                else CpnTokenIdentifier(represented_identifier)
            ),
        )

    @classmethod
    def _value_from_state(
        cls,
        *,
        value: SerializableValue,
    ) -> CpnValue:
        """Reconstruct one closed CPN value from standard typed state."""
        value_mapping: Mapping[str, SerializableValue] = cls._require_mapping(
            value=value,
            label="value state",
        )
        cls._require_fields(
            values=value_mapping,
            expected={"kind", "value"},
            label="value state",
        )
        kind: CpnValueKind = CpnValueKind(
            cls._require_string(
                value=value_mapping["kind"],
                label="value kind",
            )
        )
        represented: SerializableValue = value_mapping["value"]
        active: None | bool | int | float | str | tuple[str, ...]
        if represented is None:
            active = None
        elif type(represented) is bool:
            active = represented
        elif type(represented) is int:
            active = represented
        elif type(represented) is float:
            active = represented
        elif type(represented) is str:
            active = represented
        elif type(represented) is tuple:
            active = tuple(
                cls._require_string(
                    value=item,
                    label="string-sequence item",
                )
                for item in represented
            )
        else:
            raise TypeError("value state contains an unsupported active value")
        return CpnValue(kind=kind, value=active)

    @staticmethod
    def _require_mapping(
        *,
        value: SerializableValue,
        label: str,
    ) -> Mapping[str, SerializableValue]:
        """Require one string-keyed typed mapping."""
        if not isinstance(value, Mapping) or any(
            type(key) is not str for key in value
        ):
            raise TypeError(f"{label} must be a string-keyed mapping")
        return value

    @staticmethod
    def _require_list(
        *,
        value: SerializableValue,
        label: str,
    ) -> list[SerializableValue]:
        """Require one typed-value list."""
        if type(value) is not list:
            raise TypeError(f"{label} must be a list")
        return value

    @staticmethod
    def _require_string(
        *,
        value: SerializableValue,
        label: str,
    ) -> str:
        """Require one nonempty built-in string."""
        if type(value) is not str:
            raise TypeError(f"{label} must be a string")
        if not value:
            raise ValueError(f"{label} must not be empty")
        return value

    @staticmethod
    def _require_fields(
        *,
        values: Mapping[str, SerializableValue],
        expected: set[str],
        label: str,
    ) -> None:
        """Require one exact closed field inventory."""
        if set(values) != expected:
            raise ValueError(f"{label} fields do not match the closed schema")
