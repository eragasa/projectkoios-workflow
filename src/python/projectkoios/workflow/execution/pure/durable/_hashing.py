"""Internal digest format shared by run headers and event envelopes."""

from __future__ import annotations

import hashlib

from projectkoios.serialization import mapping_json
from projectkoios.workflow.execution.pure.durable import _field_reader

__all__ = ()


class DurableRecordHasher:
    """Hash a purpose label and the canonical typed fields together."""

    __slots__ = ()

    def compute_digest(
        self, *, domain: str, fields: _field_reader.RecordMapping
    ) -> str:
        """Hash the complete typed preimage, not its storage envelope.

        Parameters
        ----------
        domain
            Purpose of the derived digest.
        fields
            Exact semantic fields excluding the digest itself.

        Returns
        -------
        str
            Lowercase SHA-256 of the domain-separated Mothership bytes.
        """
        wire: bytes = mapping_json.TypedJsonMappingSerializer().serialize(
            record={
                "domain": f"projectkoios.workflow.durable-pure.{domain}",
                "state": fields,
            }
        )
        return hashlib.sha256(data=wire).hexdigest()
