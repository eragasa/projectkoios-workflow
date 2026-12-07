"""External-effect boundary for deterministic development work."""

from abc import ABC, abstractmethod

from .records import DevelopmentEffectRequest, DevelopmentEffectResult


class DevelopmentEffectPort(ABC):
    """Runtime-enforced observation and idempotent dispatch boundary."""

    @abstractmethod
    def observe(
        self,
        *,
        request: DevelopmentEffectRequest,
    ) -> DevelopmentEffectResult | None:
        """Return an externally retained result when already settled."""

    @abstractmethod
    def dispatch(
        self,
        *,
        request: DevelopmentEffectRequest,
    ) -> DevelopmentEffectResult:
        """Execute or idempotently recover one exact effect request."""
