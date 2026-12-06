"""Private persistence boundary for unreleased SDK candidate values."""

from __future__ import annotations

from typing import NoReturn, Self, SupportsIndex


class CandidateNoPickle:
    """Reject Python pickle while preserving immutable copy operations."""

    __slots__ = ()

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        memo[id(self)] = self
        return self

    def __reduce__(self) -> NoReturn:
        reject_candidate_pickle(self)

    def __reduce_ex__(self, protocol: SupportsIndex) -> NoReturn:
        reject_candidate_pickle(self)


def reject_candidate_pickle(value: object) -> NoReturn:
    raise TypeError(
        f"{type(value).__name__} does not support pickle; "
        "use its canonical JSON boundary"
    )


__all__: tuple[str, ...] = ()
