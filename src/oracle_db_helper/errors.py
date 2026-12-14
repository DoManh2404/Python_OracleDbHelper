"""Public exceptions for the Oracle database helper."""

import re

import oracledb

from .types import BatchRowError


class OracleDbHelperError(Exception):
    """Base class for helper errors."""

    @property
    def code(self) -> str | None:
        """Return only a validated driver code, never the driver message."""
        cause = self.__cause__
        if isinstance(cause, OracleDbHelperError):
            return cause.code
        return driver_code(cause)


class ConfigurationError(OracleDbHelperError, ValueError):
    """A setting is missing, invalid or incompatible with another setting."""


class ConnectionError(OracleDbHelperError):
    """A driver operation on a connection or pool failed."""


class ConnectionConfigurationError(ConfigurationError, ConnectionError):
    """Connection credentials or target configuration were rejected."""


def connection_error(exc: oracledb.Error, message: str) -> ConnectionError:
    if driver_code(exc) in {"ORA-01017", "ORA-28000", "ORA-12154", "DPY-4027", "DPI-1047"}:
        return ConnectionConfigurationError("Oracle connection configuration was rejected")
    return ConnectionError(message)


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


class PostCommitCleanupError(OracleDbHelperError):
    """Commit succeeded but connection cleanup failed. Do not replay the write."""


class CommitOutcomeUnknownError(TransactionError):
    """Commit confirmation was lost; reconcile before issuing further writes."""


class BatchError(ExecutionError):
    """An atomic batch failed, with row indexes when reported by Oracle."""

    def __init__(self, errors: tuple[BatchRowError, ...] = ()) -> None:
        super().__init__("Oracle batch execution failed")
        self.errors = errors


def driver_code(exc: BaseException | None) -> str | None:
    if not isinstance(exc, oracledb.Error) or not exc.args:
        return None
    detail = exc.args[0]
    code = getattr(detail, "full_code", None)
    if isinstance(code, str) and re.fullmatch(r"(?:ORA|DPI|DPY)-[0-9]{4,5}", code):
        return code
    number = getattr(detail, "code", None)
    return f"ORA-{number:05d}" if type(number) is int and 0 < number <= 99999 else None


class IntegrityError(ExecutionError):
    """Oracle rejected a constraint violation."""


class CallTimeoutError(ExecutionError):
    """A database round trip exceeded its timeout."""


class UnusableConnectionError(ConnectionError):
    """Discard the handle after a failed liveness probe."""


def execution_error(exc: oracledb.Error) -> ExecutionError:
    code = driver_code(exc)
    if isinstance(exc, oracledb.IntegrityError) or code in {
        "ORA-00001",
        "ORA-01400",
        "ORA-02290",
        "ORA-02291",
        "ORA-02292",
    }:
        return IntegrityError("Oracle constraint violation")
    if code in {"DPY-4024", "DPI-1067"}:
        return CallTimeoutError("Oracle call timed out")
    return ExecutionError("Oracle statement operation failed")
