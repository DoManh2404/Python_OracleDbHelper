"""Public exceptions for the Oracle database helper."""

from .types import BatchRowError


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


class SessionClosedError(LifecycleError):
    """The session scope has ended."""


class ThreadOwnershipError(LifecycleError):
    """A different thread owns this session."""


class ExecutionError(OracleDbHelperError):
    """A query could not be executed or fetched."""


class BindError(ExecutionError):
    """Named bind input has an invalid shape."""


class NoDataError(ExecutionError):
    """A scalar query returned no row."""


class TransactionError(OracleDbHelperError):
    """The transaction failed to complete successfully."""


class CommitOutcomeUnknownError(TransactionError):
    """Commit confirmation was lost; reconcile before issuing further writes."""


class BatchError(ExecutionError):
    """An atomic batch failed, with row indexes when reported by Oracle."""

    def __init__(self, errors: tuple[BatchRowError, ...] = ()) -> None:
        super().__init__("Oracle batch execution failed")
        self.errors = errors
