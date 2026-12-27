class ConfigurationError(ValueError):
    """The application settings are invalid."""


class HealthCheckError(RuntimeError):
    """A query probe failed before work could be dispatched."""


class KeyExhaustedError(ValueError):
    """No new key could be selected within the retry budget."""
