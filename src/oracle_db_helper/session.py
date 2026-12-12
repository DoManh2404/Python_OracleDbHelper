"""Thread-confined synchronous read operations on a borrowed Oracle connection."""

import re
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from threading import current_thread

import oracledb

from .errors import BindError, ExecutionError, NoDataError, SessionClosedError, ThreadOwnershipError
from .types import Column, QueryResult, Row

# Recognize the first SQL keyword after Oracle comments. Application SQL is trusted.
_QUERY_START = re.compile(r"(?>\s+|--[^\r\n]*|/\*.*?\*/)*(?:select|with)\b", re.I | re.S)


def _detached(row: Row) -> Row:
    if any(isinstance(value, (oracledb.LOB, oracledb.Cursor, oracledb.DbObject)) for value in row):
        raise ExecutionError("Query contains an unsupported connection-bound Oracle value")
    return row


class Session:
    """Run SELECT statements while the enclosing helper session is active."""

    def __init__(self, conn: oracledb.Connection) -> None:
        self._conn: oracledb.Connection | None = conn
        self._owner = current_thread()

    def _invalidate(self) -> None:
        self._conn = None

    @contextmanager
    def _query_cursor(
        self, sql: str, binds: Mapping[str, object] | None
    ) -> Iterator[oracledb.Cursor]:
        if self._conn is None:
            raise SessionClosedError("Session has ended")
        if current_thread() is not self._owner:
            raise ThreadOwnershipError("Session belongs to another thread")
        if not isinstance(sql, str) or not _QUERY_START.match(sql):
            raise ExecutionError("A SELECT statement is required")
        if binds is not None and (
            not isinstance(binds, Mapping)
            or any(not isinstance(k, str) or not k.strip() or k.startswith(":") for k in binds)
        ):
            raise BindError("Use a mapping with nonblank bind names without leading colons")
        cursor = None
        failure: BaseException | None = None
        try:
            try:
                cursor = self._conn.cursor()
                cursor.execute(sql, dict(binds) if binds is not None else {})
                if cursor.description is None:
                    raise ExecutionError("Statement did not produce a result set")
                yield cursor
            except oracledb.Error as exc:
                raise ExecutionError("Oracle query execution or fetch failed") from exc
        except BaseException as exc:
            failure = exc
            raise
        finally:
            if cursor is not None:
                try:
                    cursor.close()
                except oracledb.Error as exc:
                    if failure is None:
                        raise ExecutionError("Oracle query cursor cleanup failed") from exc
                    failure.add_note("Oracle query cursor cleanup also failed")

    def query(self, sql: str, binds: Mapping[str, object] | None = None) -> QueryResult:
        """Fetch every row, retaining column order and duplicate column names."""
        with self._query_cursor(sql, binds) as cursor:
            columns = tuple(Column(c.name, c.type_code) for c in cursor.description or ())
            return QueryResult(columns, tuple(_detached(row) for row in cursor.fetchall()))

    def query_one(self, sql: str, binds: Mapping[str, object] | None = None) -> Row | None:
        """Fetch the first row, or None when the result set is empty."""
        with self._query_cursor(sql, binds) as cursor:
            row: Row | None = cursor.fetchone()
            return None if row is None else _detached(row)

    def query_scalar(self, sql: str, binds: Mapping[str, object] | None = None) -> object:
        """Return the first value, preserving SQL NULL and raising on an empty result."""
        row = self.query_one(sql, binds)
        if row is None:
            raise NoDataError("Scalar query returned no rows")
        return row[0]

    scalar = query_scalar
