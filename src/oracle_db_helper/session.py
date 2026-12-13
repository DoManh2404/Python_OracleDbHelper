"""Thread-confined synchronous read operations on a borrowed Oracle connection."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from decimal import Decimal
from threading import current_thread

import oracledb

from .errors import ExecutionError, NoDataError, SessionClosedError, ThreadOwnershipError
from .sql import named_binds, operation_cursor, require_statement
from .types import Column, QueryResult, Row


def _number_type(cursor: oracledb.Cursor, metadata: oracledb.FetchInfo) -> oracledb.Var | None:
    if metadata.type_code is oracledb.DB_TYPE_NUMBER:
        target = int if metadata.scale == 0 and (metadata.precision or 0) > 0 else Decimal
        return cursor.var(target, arraysize=cursor.arraysize)
    return None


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
        require_statement(sql, ("SELECT", "WITH"))
        parameters = named_binds(binds) if binds is not None else {}
        with operation_cursor(self._conn) as cursor:
            cursor.outputtypehandler = _number_type
            cursor.execute(sql, parameters)
            if cursor.description is None:
                raise ExecutionError("Statement did not produce a result set")
            yield cursor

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
