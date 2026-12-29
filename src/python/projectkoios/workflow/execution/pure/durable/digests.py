"""Distinct digest types prevent substituting an event for a run header."""

from __future__ import annotations

import dataclasses
import re

__all__ = ("EventDigest", "RunHeaderDigest")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class _Sha256Digest:
    """Check the representation shared by the two nominal digest types.

    Parameters
    ----------
    value
        Exactly 64 lowercase hexadecimal characters, without a prefix.
    """

    value: str

    def __post_init__(self) -> None:
        """Reject anything except the canonical spelling of a SHA-256 digest.

        Raises
        ------
        TypeError, ValueError
            The supplied value is not a plain string or is not canonical.
        """
        if type(self.value) is not str:
            raise TypeError("digest must be a string")
        if re.fullmatch(pattern=r"[0-9a-f]{64}", string=self.value) is None:
            raise ValueError("expected a lowercase SHA-256 digest")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class EventDigest(_Sha256Digest):
    """Hold the SHA-256 digest of an event, including its declared position.

    Parameters
    ----------
    value
        Lowercase SHA-256 digest of the event preimage.
    """


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class RunHeaderDigest(_Sha256Digest):
    """Hold the run admission digest, distinct from the start event digest.

    Parameters
    ----------
    value
        Lowercase SHA-256 of the domain-separated admission mapping.
    """
