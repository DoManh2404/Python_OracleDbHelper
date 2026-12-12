"""Public exceptions for the Oracle database helper."""


class OracleDbHelperError(Exception):
    """Base class for helper errors."""


class ConfigurationError(OracleDbHelperError, ValueError):
    """A setting is missing, invalid or incompatible with another setting."""
