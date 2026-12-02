class OrionError(Exception):
    """Base class for all ORION errors."""

class ConfigError(OrionError):
    """Raised when configuration connot be loaded or validated."""

class InferenceError(OrionError):
    """Raised when a model request fails or returns an unusable response."""


class DatabaseError(OrionError):
    """Raised when the database cannot be reached or used."""
