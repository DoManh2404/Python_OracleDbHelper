"""Shared cursor lifecycle and SQL input validation."""

import re
from collections.abc import Iterator, Mapping
from contextlib import contextmanager

import oracledb

from .errors import BindError, ExecutionError

_FIRST_WORD = re.compile(r"(?>\s+|--[^\r\n]*|/\*.*?\*/)*([a-z]+)\b", re.I | re.S)


def require_statement(sql: str, allowed: tuple[str, ...]) -> None:
    """Check the leading verb of application-controlled SQL."""
    match = _FIRST_WORD.match(sql) if isinstance(sql, str) else None
    if match is None or match[1].upper() not in allowed:
        raise ExecutionError(f"Expected one of the following SQL verbs: {', '.join(allowed)}")


def named_binds(values: Mapping[str, object]) -> dict[str, object]:
    """Copy named binds without exposing names or values in errors."""
    if not isinstance(values, Mapping) or any(
        not isinstance(k, str) or not k.strip() or k.startswith(":") for k in values
    ):
        raise BindError("Use a mapping with nonblank bind names without leading colons")
    return dict(values)


@contextmanager
def operation_cursor(conn: oracledb.Connection) -> Iterator[oracledb.Cursor]:
    """Close the operation cursor and preserve any primary failure."""
    cursor = None
    failure: BaseException | None = None
    try:
        try:
            cursor = conn.cursor()
            yield cursor
        except oracledb.Error as exc:
            raise ExecutionError("Oracle statement operation failed") from exc
    except BaseException as exc:
        failure = exc
        raise
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except oracledb.Error as exc:
                if failure is None:
                    raise ExecutionError("Oracle cursor cleanup failed") from exc
                failure.add_note("Oracle cursor cleanup also failed")
