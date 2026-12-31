"""Bound the private version-1 transport for a single durable run event.

Mothership owns typed JSON. Workflow limits the resources a document can
request before parsing, then delegates schema and digest checks to RunEvent.
This boundary does not authenticate a stream or verify a predecessor chain.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping

from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import _field_reader, events

__all__ = ()

_MAX_EVENT_BYTES: int = 64 * 1024 * 1024
_MAX_DEPTH: int = 16
_MAX_ENTRIES: int = 65_536
_MAX_STRUCTURAL_UNITS: int = 1_048_576
# Consume an escape and its next byte together, including escaped backslashes.
# Delimiters inside a JSON string never contribute to the container budget.
_DELIMITERS: re.Pattern[bytes] = re.compile(
    pattern=rb'\\.|["{}\[\],]', flags=re.DOTALL
)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunEventCodec:
    """Encode and admit exact canonical events under a shared byte ceiling.

    Parameters
    ----------
    maximum_event_bytes
        Inclusive store capacity in bytes. A smaller capacity may tighten, but
        never expand, the version-1 ceiling of 64 MiB.
    """

    maximum_event_bytes: int = _MAX_EVENT_BYTES

    def __post_init__(self) -> None:
        """Reject non-integer, nonpositive or excessive transport capacities.

        Raises
        ------
        TypeError, ValueError
            The supplied capacity is not an exact integer in the allowed range.
        """
        if type(self.maximum_event_bytes) is not int:
            raise TypeError("maximum_event_bytes must be a built-in integer")
        if not 1 <= self.maximum_event_bytes <= _MAX_EVENT_BYTES:
            raise ValueError("event capacity must be between 1 byte and 64 MiB")

    def checked_copy(self, *, event: events.RunEvent) -> events.RunEvent:
        """Detach a proposal or receipt and verify its nested commitments.

        Parameters
        ----------
        event
            A typed event crossing the repository boundary.

        Returns
        -------
        RunEvent
            Reconstructed event with no mutable ties to the adapter.

        Raises
        ------
        TypeError, ValueError
            The event is unsupported or reconstruction changes its content.
        """
        if type(event) is not events.RunEvent:
            raise TypeError("expected an exact RunEvent")
        rebuilt: events.RunEvent = self._read_event(wire=event.to_json())
        if rebuilt != event:
            raise ValueError("rebuilt event differs from supplied event")
        return rebuilt

    def encode(self, *, event: events.RunEvent) -> bytes:
        """Return canonical event bytes that can be admitted by this codec.

        Parameters
        ----------
        event
            One exact in-memory event, not a mapping or payload alone.

        Returns
        -------
        bytes
            The existing typed JSON representation with no extra framing.

        Raises
        ------
        TypeError, ValueError
            The event is not nominal, exceeds a limit or cannot be rebuilt.
        """
        if type(event) is not events.RunEvent:
            raise TypeError("expected an exact RunEvent")
        wire: bytes = event.to_json()
        # Check the actual emitted document, including the independently
        # encoded marking. Never append a record the bounded reader rejects.
        self._read_event(wire=wire)
        return wire

    def decode(self, *, wire: bytes) -> events.RunEvent:
        """Admit a single event only if its exact bytes are canonical.

        Parameters
        ----------
        wire
            Complete UTF-8 document including the terminal newline.

        Returns
        -------
        RunEvent
            Locally verified event with its exact nominal payload.

        Raises
        ------
        TypeError
            The input is not built-in bytes.
        IncompatibleProfile
            The durable contract, marking or execution profile is unsupported.
        ValueError
            The document is malformed, noncanonical or exceeds a limit.
        """
        if type(wire) is not bytes:
            raise TypeError("event wire must be built-in bytes")
        event: events.RunEvent = self._read_event(wire=wire)
        if event.to_json() != wire:
            raise ValueError("event document is not canonical")
        return event

    def _read_event(self, *, wire: bytes) -> events.RunEvent:
        """Bound JSON before each parse and delegate to the record owners.

        Parameters
        ----------
        wire
            Encoded event from either side of the transport.

        Returns
        -------
        RunEvent
            Reconstructed envelope, before byte comparison on ingress.

        Raises
        ------
        ValueError
            Invalid representation, including a wrong type inside the wire.
            Unsupported profiles retain their distinct ValueError subclass.
        """
        if not 1 <= len(wire) <= self.maximum_event_bytes:
            raise ValueError("event document outside byte bound")
        self._check_structure(wire=wire)
        try:
            values: _field_reader.RecordMapping = (
                mapping_json.TypedJsonMappingDeserializer().deserialize(
                    wire=wire
                )
            )
            # This field is a JSON *string* in the envelope. Its containers
            # are invisible to the outer scan and are parsed by RunHeader.
            payload: typed_values.SerializableValue = values.get("payload")
            if isinstance(payload, Mapping):
                marking: typed_values.SerializableValue = payload.get(
                    "initial_marking_json"
                )
                if type(marking) is str:
                    self._check_structure(wire=marking.encode(encoding="utf-8"))
            return events.RunEvent.from_mapping(values=values)
        except TypeError as error:
            raise ValueError("invalid field type in event document") from error

    def _check_structure(self, *, wire: bytes) -> None:
        """Limit nesting, width and aggregate work without building a tree.

        Parameters
        ----------
        wire
            One outer event or embedded marking document.

        Raises
        ------
        ValueError
            A structural limit is exceeded or delimiters are unbalanced.

        Notes
        -----
        One opening delimiter plus each comma charges one unit per entry
        in a nonempty array or object, and one per empty container. The
        aggregate limit also bounds many individually small sibling arrays.
        JSON syntax, duplicate keys and typed tags belong to Mothership.
        """
        widths: list[int] = []
        units: int = 0
        quoted: bool = False
        match: re.Match[bytes]
        for match in _DELIMITERS.finditer(string=wire):
            token: bytes = match.group()
            if token == b'"':
                quoted = not quoted
            elif quoted:
                continue
            elif token in (b"[", b"{"):
                if len(widths) >= _MAX_DEPTH:
                    raise ValueError("JSON nesting exceeds depth bound")
                widths.append(1)
                units += 1
            elif token in (b"]", b"}"):
                if not widths:
                    raise ValueError("unbalanced JSON containers")
                widths.pop()
            elif token == b"," and widths:
                if widths[-1] >= _MAX_ENTRIES:
                    raise ValueError("JSON container exceeds entry bound")
                widths[-1] += 1
                units += 1
            if units > _MAX_STRUCTURAL_UNITS:
                raise ValueError("JSON exceeds aggregate structure bound")
        if widths or quoted:
            raise ValueError("unterminated JSON container or string")
