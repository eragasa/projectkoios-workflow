"""Immutable bounded CPN fragment retained by one Workflow SDK Task."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.content.digest import content_digest
from projectkoios.petrinet.cpn.definitions import CpnDefinition
from projectkoios.petrinet.cpn.validation import CpnDefinitionValidator

from ..task._task_contract_validation import validate_candidate_contract_version
from .identities import CpnFragmentIdentity
from .port import CpnFragmentPort

_FRAGMENT_IDENTITY_PREFIX = "projectkoios.workflow.cpn-fragment:1:"
_MAX_PORTS = 4096


@dataclass(frozen=True, slots=True, kw_only=True)
class CpnFragment(BaseTypedRecord):
    """Represent one immutable Task-local CPN authoring fragment."""

    identity: CpnFragmentIdentity = field(init=False)
    definition: CpnDefinition
    entry_ports: tuple[CpnFragmentPort, ...]
    exit_ports: tuple[CpnFragmentPort, ...]
    contract_version: str

    def __post_init__(self) -> None:
        """Validate the complete bounded fragment and derive its identity."""
        super().__post_init__()
        if type(self.definition) is not CpnDefinition:
            raise TypeError("definition must be CpnDefinition")
        _validate_ports(value=self.entry_ports, label="entry_ports")
        _validate_ports(value=self.exit_ports, label="exit_ports")
        if len(self.entry_ports) + len(self.exit_ports) > _MAX_PORTS:
            raise ValueError(f"fragment ports exceed {_MAX_PORTS} entries")
        names = tuple(port.name for port in self.entry_ports + self.exit_ports)
        if len(set(names)) != len(names):
            raise ValueError("fragment port names must be unique")
        validation = CpnDefinitionValidator().execute(self.definition)
        if not validation.is_valid:
            codes = ", ".join(issue.code.value for issue in validation.issues)
            raise ValueError(f"definition is structurally invalid: {codes}")
        places = {place.name: place for place in self.definition.places}
        colors = {color.name for color in self.definition.colors}
        for port in self.entry_ports + self.exit_ports:
            place = places.get(port.place_name)
            if place is None:
                raise ValueError("fragment port references an unknown place")
            if port.color_name not in colors:
                raise ValueError("fragment port references an unknown color")
            if port.color_name not in place.allowed_color_names:
                raise ValueError("fragment port color is not admitted by its place")
        validate_candidate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            CpnFragmentIdentity(
                _FRAGMENT_IDENTITY_PREFIX + content_digest(self._identity_mapping())
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        """Return semantic state covered by the content identity."""
        return {
            "definition": self.definition,
            "entry_ports": self.entry_ports,
            "exit_ports": self.exit_ports,
            "contract_version": self.contract_version,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return the exact fragment state."""
        return {"identity": self.identity, **self._identity_mapping()}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct a fragment from exact typed state and verify identity."""
        expected = {
            "identity",
            "definition",
            "entry_ports",
            "exit_ports",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError("CPN fragment fields do not match the closed schema")
        contract_version = values["contract_version"]
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a string")
        represented_identity = CpnFragmentIdentity.from_dict(
            _require_mapping(value=values["identity"], label="identity")
        )
        fragment = cls(
            definition=CpnDefinition.from_dict(
                _require_mapping(value=values["definition"], label="definition")
            ),
            entry_ports=_ports_from_value(
                value=values["entry_ports"], label="entry_ports"
            ),
            exit_ports=_ports_from_value(
                value=values["exit_ports"], label="exit_ports"
            ),
            contract_version=contract_version,
        )
        if fragment.identity != represented_identity:
            raise ValueError("CPN fragment identity differs from its content")
        return fragment


def _validate_ports(*, value: tuple[CpnFragmentPort, ...], label: str) -> None:
    """Validate and require canonical order for one port tuple."""
    if type(value) is not tuple or any(
        type(port) is not CpnFragmentPort for port in value
    ):
        raise TypeError(f"{label} must be a tuple of CpnFragmentPort")
    if len(value) > _MAX_PORTS:
        raise ValueError(f"{label} exceeds {_MAX_PORTS} entries")
    if tuple(sorted(value, key=lambda port: port.name.value)) != value:
        raise ValueError(f"{label} must use canonical name order")


def _ports_from_value(
    *,
    value: SerializableValue,
    label: str,
) -> tuple[CpnFragmentPort, ...]:
    """Reconstruct one exact tuple of fragment ports."""
    if type(value) is not tuple:
        raise TypeError(f"{label} must be a tuple")
    return tuple(
        CpnFragmentPort.from_dict(_require_mapping(value=item, label=f"{label} item"))
        for item in value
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
