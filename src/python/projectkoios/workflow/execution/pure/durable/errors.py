"""Public errors that callers must distinguish from malformed run data."""

from __future__ import annotations

__all__ = ("IncompatibleProfile",)


class IncompatibleProfile(ValueError):
    """Signal unsupported durable contracts or profiles, not corruption."""
