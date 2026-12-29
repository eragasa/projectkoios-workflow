"""Closed field admission after Mothership typed JSON decoding."""

from __future__ import annotations

from collections.abc import Mapping
from hashlib import sha256

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

type State = Mapping[str, SerializableValue]
MAX_TRANSITIONS: int = 100_000
MAX_EVENTS: int = 2 * MAX_TRANSITIONS + 2
MAX_EVENT_BYTES: int = 64 * 1024 * 1024


class IncompatibleProfile(ValueError):
    """Signal unsupported durable contracts or profiles, not corruption."""


class Fields:
    """Read a single closed durable mapping without coercion or defaults.

    Parameters
    ----------
    values
        Decoded typed state of one record.
    expected
        Exact field inventory, including explicit nulls and derived fields.
    """

    __slots__ = ("_values",)
    _values: State

    def __init__(self, *, values: State, expected: set[str]) -> None:
        """Reject missing and extra fields before nested reconstruction.

        Parameters
        ----------
        values
            Candidate mapping, never retained in a durable record.
        expected
            Domain-owned set of required field names.
        """
        if not isinstance(values, Mapping) or any(
            type(k) is not str for k in values
        ):
            raise TypeError("durable state requires a string-keyed mapping")
        if set(values) != expected:
            raise ValueError("durable fields differ from the contract")
        self._values = values

    def text(self, *, name: str) -> str:
        """Read an exact string, never an enum or a coerced number.

        Parameters
        ----------
        name
            Required text field.

        Returns
        -------
        str
            Unmodified field value.
        """
        value: SerializableValue = self._values[name]
        if type(value) is not str:
            raise TypeError(f"{name} must be a string")
        return value

    def integer(self, *, name: str) -> int:
        """Read a counter without accepting Boolean lookalikes.

        Parameters
        ----------
        name
            Required counter field.

        Returns
        -------
        int
            Integer for subsequent domain validation.
        """
        value: SerializableValue = self._values[name]
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        return value

    def items(
        self, *, name: str, maximum: int = 64
    ) -> tuple[SerializableValue, ...]:
        """Check collection size before constructing its children.

        Parameters
        ----------
        name
            Tuple field, not an interchangeable JSON list.
        maximum
            Inclusive item bound for this contract.

        Returns
        -------
        tuple
            Exact ordered typed items.
        """
        value: SerializableValue = self._values[name]
        if type(value) is not tuple:
            raise TypeError(f"{name} must be a tuple")
        if len(value) > maximum:
            raise ValueError(f"{name} exceeds its count bound")
        return value

    def strings(self, *, name: str, maximum: int = 64) -> tuple[str, ...]:
        """Read an ordered tuple of exact names or codes.

        Parameters
        ----------
        name
            Tuple field name.
        maximum
            Inclusive count bound.

        Returns
        -------
        tuple of str
            Values in represented order.
        """
        result: list[str] = []
        item: SerializableValue
        for item in self.items(name=name, maximum=maximum):
            if type(item) is not str:
                raise TypeError(f"{name} requires strings")
            result.append(item)
        return tuple(result)

    def mapping(self, *, name: str) -> State:
        """Require nested typed state rather than a scalar.

        Parameters
        ----------
        name
            Required mapping field.

        Returns
        -------
        State
            Nested record representation.
        """
        value: SerializableValue = self._values[name]
        if not isinstance(value, Mapping):
            raise TypeError(f"{name} must be a mapping")
        return value

    def record[T: BaseTypedRecord](
        self, *, value: SerializableValue, owner: type[T]
    ) -> T:
        """Delegate nested reconstruction to the exact owning record.

        Parameters
        ----------
        value
            Nested typed dictionary or record returned by ``to_dict``.
        owner
            Exact class specified by the containing domain.

        Returns
        -------
        T
            Validated nominal record.
        """
        if isinstance(value, owner) and type(value) is owner:
            return value
        if not isinstance(value, Mapping):
            raise TypeError(f"expected {owner.__name__} state")
        return owner.from_mapping(values=value)


class DurableIdentity:
    """Hash a purpose label and the canonical typed fields together."""

    __slots__ = ()

    def derive(self, *, domain: str, state: State) -> str:
        """Hash the complete typed preimage, not its storage envelope.

        Parameters
        ----------
        domain
            Purpose of the derived digest.
        state
            Exact semantic fields excluding the digest itself.

        Returns
        -------
        str
            Lowercase SHA-256 of the domain-separated Mothership bytes.
        """
        wire: bytes = TypedJsonMappingSerializer().serialize(
            record={
                "domain": f"projectkoios.workflow.durable-pure.{domain}",
                "state": state,
            }
        )
        return sha256(wire).hexdigest()
