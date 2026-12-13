"""Thread-confined synchronous read operations on a borrowed Oracle connection."""

from collections.abc import Iterable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from decimal import Decimal
from threading import current_thread
from types import TracebackType

import oracledb

from . import dml, routines
from .errors import (
    ExecutionError,
    NoDataError,
    SessionClosedError,
    ThreadOwnershipError,
    TransactionError,
)
from .sql import named_binds, operation_cursor, oracle_identifier, require_statement
from .types import BindType, CallResult, Column, DmlResult, QueryResult, Row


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

        self._streams: set[RowStream] = set()

    @contextmanager
    def _scope(self) -> Iterator[None]:
        try:
            with ExitStack() as cleanup:
                try:
                    yield
                finally:
                    for stream in tuple(self._streams):
                        cleanup.push(stream)
        finally:
            self._conn = None

    def _connection(self) -> oracledb.Connection:
        if self._conn is None:
            raise SessionClosedError("Session has ended")
        if current_thread() is not self._owner:
            raise ThreadOwnershipError("Session belongs to another thread")
        return self._conn

    @contextmanager
    def _operation(self) -> Iterator[oracledb.Connection]:
        yield self._connection()

    @contextmanager
    def _query_cursor(
        self, sql: str, binds: Mapping[str, object] | None, fetch_size: int | None = None
    ) -> Iterator[oracledb.Cursor]:
        self._connection()
        require_statement(sql, ("SELECT", "WITH"))
        parameters = named_binds(binds) if binds is not None else {}
        with self._operation() as conn, operation_cursor(conn) as cursor:
            if fetch_size is not None:
                cursor.arraysize = fetch_size
                cursor.prefetchrows = fetch_size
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

    def stream(
        self, sql: str, binds: Mapping[str, object] | None = None, fetch_size: int = 100
    ) -> "RowStream":
        """Open a bounded iterator; use a with block when stopping early."""
        if type(fetch_size) is not int or fetch_size < 1:
            raise ValueError("fetch_size must be a positive integer")
        with ExitStack() as stack:
            cursor = stack.enter_context(self._query_cursor(sql, binds, fetch_size))
            columns = tuple(Column(c.name, c.type_code) for c in cursor.description or ())
            stream = RowStream(self, cursor, fetch_size, columns, stack.pop_all())
            self._streams.add(stream)
            return stream

    query_iterator = stream


class RowStream(Iterator[Row]):
    """An owned cursor with one fetch buffer and ordered column metadata."""

    def __init__(
        self,
        session: Session,
        cursor: oracledb.Cursor,
        size: int,
        columns: tuple[Column, ...],
        cleanup: ExitStack,
    ) -> None:
        self.columns = columns
        self._session = session
        self._cursor: oracledb.Cursor | None = cursor
        self._size = size
        self._cleanup = cleanup
        self._buffer: Iterator[Row] = iter(())

    def __enter__(self) -> "RowStream":
        self._session._connection()
        if self._cursor is None:
            raise SessionClosedError("Stream is closed")
        return self

    def __exit__(
        self,
        typ: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            self.close()
        except Exception as cleanup:
            if error is None:
                raise
            error.add_note(f"Stream cleanup also failed ({type(cleanup).__name__})")

    def close(self) -> None:
        """Close the cursor and discard buffered rows; repeated closes are safe."""
        if self._cursor is not None:
            self._session._connection()
            self._session._streams.discard(self)
            self._cursor = None
            self._buffer = iter(())
            self._cleanup.close()

    def __next__(self) -> Row:
        self._session._connection()
        if self._cursor is None:
            raise StopIteration
        try:
            with self._session._operation():
                row = next(self._buffer, None)
                if row is None:
                    try:
                        batch = self._cursor.fetchmany(self._size)
                    except oracledb.Error as exc:
                        raise ExecutionError("Oracle stream fetch failed") from exc
                    self._buffer = iter(batch)
                    row = next(self._buffer, None)
                if row is not None:
                    return _detached(row)
        except BaseException as exc:
            self.__exit__(type(exc), exc, exc.__traceback__)
            raise
        self.close()
        raise StopIteration


class Transaction(Session):
    """Read and write on the single connection owned by a transaction scope."""

    def __init__(self, conn: oracledb.Connection) -> None:
        super().__init__(conn)
        self._failure: BaseException | None = None

    def _check_committable(self) -> None:
        if self._failure is not None:
            raise TransactionError("Transaction requires rollback") from self._failure

    @contextmanager
    def _operation(self) -> Iterator[oracledb.Connection]:
        conn = self._connection()
        self._check_committable()
        try:
            yield conn
        except BaseException as exc:
            if self._failure is None:
                self._failure = exc
            raise

    def execute(self, sql: str, binds: Mapping[str, object] | None = None) -> DmlResult:
        """Execute DML without ending the enclosing transaction."""
        with self._operation() as conn:
            require_statement(sql, dml.DML_VERBS)
            return dml.execute(conn, sql, named_binds(binds) if binds is not None else {})

    def execute_many(
        self, sql: str, rows: Iterable[Mapping[str, object]], batch_size: int = 1000
    ) -> DmlResult:
        """Execute all chunks atomically on this transaction's connection."""
        with self._operation() as conn:
            require_statement(sql, dml.DML_VERBS)
            dml.validate_batch_size(batch_size)
            return dml.execute_many(conn, sql, rows, batch_size, allow_partial=False)

    def savepoint(self, name: str) -> None:
        """Mark the current position in this transaction without committing."""
        with self._operation() as conn:
            mark = oracle_identifier(name)
            with operation_cursor(conn) as cursor:
                cursor.execute(f"SAVEPOINT {mark}")

    def rollback_to(self, name: str) -> None:
        """Undo work after an Oracle savepoint while keeping the transaction open."""
        with self._operation() as conn:
            mark = oracle_identifier(name)
            with operation_cursor(conn) as cursor:
                cursor.execute(f"ROLLBACK TO SAVEPOINT {mark}")

    def call_procedure(self, name: str, binds: Mapping[str, object] | None = None) -> CallResult:
        """Call a standalone or packaged procedure on the transaction connection."""
        with self._operation() as conn, operation_cursor(conn) as cursor:
            return routines.call(cursor, name, binds)

    def call_function(
        self, name: str, return_type: BindType, binds: Mapping[str, object] | None = None
    ) -> CallResult:
        """Call a function with an explicit scalar return type in this transaction."""
        with self._operation() as conn:
            result_type = routines.scalar_type(return_type)
            with operation_cursor(conn) as cursor:
                return routines.call(cursor, name, binds, return_type=result_type)
