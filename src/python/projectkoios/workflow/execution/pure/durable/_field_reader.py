"""Validate the exact keys and primitive types of decoded record mappings."""

from __future__ import annotations

from collections.abc import Mapping

from projectkoios.serialization import records, typed_values

__all__ = ()


type RecordMapping = Mapping[str, typed_values.SerializableValue]


class RecordFieldReader:
    """Read a single closed durable mapping without coercion or defaults.

    Parameters
    ----------
    values
        Decoded typed state of one record.
    expected
        Exact field inventory, including explicit nulls and derived fields.
    """

    __slots__ = ("_values",)
    _values: RecordMapping

    def __init__(self, *, values: RecordMapping, expected: set[str]) -> None:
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

    def read_string(self, *, name: str) -> str:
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
        value: typed_values.SerializableValue = self._values[name]
        if type(value) is not str:
            raise TypeError(f"{name} must be a string")
        return value

    def read_integer(self, *, name: str) -> int:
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
        value: typed_values.SerializableValue = self._values[name]
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer")
        return value

    def read_tuple(
        self, *, name: str, maximum: int
    ) -> tuple[typed_values.SerializableValue, ...]:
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
        value: typed_values.SerializableValue = self._values[name]
        if type(value) is not tuple:
            raise TypeError(f"{name} must be a tuple")
        if len(value) > maximum:
            raise ValueError(f"{name} exceeds its count bound")
        return value

    def read_strings(self, *, name: str, maximum: int) -> tuple[str, ...]:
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
        item: typed_values.SerializableValue
        for item in self.read_tuple(name=name, maximum=maximum):
            if type(item) is not str:
                raise TypeError(f"{name} requires strings")
            result.append(item)
        return tuple(result)

    def read_record[T: records.BaseTypedRecord](
        self, *, value: typed_values.SerializableValue, owner: type[T]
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
