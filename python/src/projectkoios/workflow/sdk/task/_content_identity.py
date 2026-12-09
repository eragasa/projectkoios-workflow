"""Content identities derived through Project Koios canonical serialization."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue

_SERIALIZER = TypedJsonMappingSerializer()


def content_identity(
    *,
    prefix: str,
    values: Mapping[str, SerializableValue],
) -> str:
    """Return one prefixed SHA-256 identity for a typed semantic mapping."""
    canonical = _SERIALIZER.serialize(values)
    return prefix + hashlib.sha256(canonical).hexdigest()


__all__: tuple[str, ...] = ()
