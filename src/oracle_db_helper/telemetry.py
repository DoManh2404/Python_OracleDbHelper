"""Structured logging with fixed event names and caller-supplied correlation IDs."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from time import monotonic

from .errors import OracleDbHelperError, driver_code

_logger = logging.getLogger("oracle_db_helper")
_correlation: ContextVar[str | None] = ContextVar("oracle_correlation", default=None)


@contextmanager
def correlation_id(identifier: str) -> Iterator[None]:
    """Attach an application's nonsecret request identifier to operation logs."""
    token = _correlation.set(identifier)
    try:
        yield
    finally:
        _correlation.reset(token)


@contextmanager
def timed(alias: str, operation: str, slow_ms: int) -> Iterator[None]:
    start = monotonic()
    failure: BaseException | None = None
    try:
        yield
    except BaseException as exc:
        failure = exc
        raise
    finally:
        duration = (monotonic() - start) * 1000
        level = logging.WARNING if duration >= slow_ms else logging.DEBUG
        if failure is not None:
            level = logging.ERROR
        code = failure.code if isinstance(failure, OracleDbHelperError) else driver_code(failure)
        try:
            _logger.log(
                level,
                "Oracle operation",
                extra={
                    "alias": alias,
                    "operation": operation,
                    "duration_ms": duration,
                    "error_code": code,
                    "outcome": "ok" if failure is None else "error",
                    "correlation_id": _correlation.get(),
                },
            )
        except Exception:
            # An application-provided handler must not change a database/commit outcome.
            pass
