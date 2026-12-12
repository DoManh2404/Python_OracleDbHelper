"""Public exceptions for the Oracle database helper."""


class OracleDbHelperError(Exception):
    """Base class for helper errors."""


class ConfigurationError(OracleDbHelperError, ValueError):
    """A setting is missing, invalid or incompatible with another setting."""


class ConnectionError(OracleDbHelperError):
    """A driver operation on a connection or pool failed."""


class PoolTimeoutError(ConnectionError):
    """The pool could not supply a connection before its wait timeout."""


class LifecycleError(OracleDbHelperError):
    """The resource cannot perform this operation in its current state."""


class ShutdownTimeoutError(LifecycleError):
    """Shutdown is pending while registered operations finish."""
