"""Closed failure surface for the experimental SNAKES adapter."""


class SnakesExperimentalDependencyUnavailable(RuntimeError):
    """The exact optional experimental SNAKES dependency is unavailable."""


class SnakesUnsupportedProfileError(ValueError):
    """Canonical input is outside the reviewed first-spike profile."""


class SnakesConformanceError(RuntimeError):
    """Real SNAKES behavior differs from the canonical conformance oracle."""
