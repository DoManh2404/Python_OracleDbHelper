"""Thread-confined synchronous read operations on a borrowed Oracle connection."""

import asyncio
from collections.abc import Iterable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from decimal import Decimal
from threading import current_thread
from types import TracebackType

import oracledb

from . import dml, routines
from .errors import (
    BindError,
    ExecutionError,
    NoDataError,
    SessionClosedError,
    ThreadOwnershipError,
    TransactionError,
    execution_error,
)
from .sql import named_binds, operation_cursor, oracle_identifier, require_statement
from .telemetry import timed
from .types import BindType, CallResult, Column, DmlResult, QueryResult, Row
from .values import materialize


def current_task() -> asyncio.Task[object] | None:
    """Identify the active task without creating an event loop."""
    try:
        return asyncio.current_task()
    except RuntimeError:
        return None


def _number_type(cursor: oracledb.Cursor, metadata: oracledb.FetchInfo) -> oracledb.Var | None:
    if metadata.type_code in (oracledb.DB_TYPE_CLOB, oracledb.DB_TYPE_NCLOB, oracledb.DB_TYPE_BLOB):
        return cursor.var(metadata.type_code, arraysize=cursor.arraysize)
    if metadata.type_code is oracledb.DB_TYPE_NUMBER:
        target = int if metadata.scale == 0 and (metadata.precision or 0) > 0 else Decimal
        return cursor.var(target, arraysize=cursor.arraysize)
    return None


class Session:
    """Run SELECT statements while the enclosing helper session is active."""

    def __init__(
        self,
        conn: oracledb.Connection,
        *,
        alias: str = "",
        max_lob_size: int = 8388608,
        slow_ms: int = 1000,
    ) -> None:
        self._conn: oracledb.Connection | None = conn
        self._owner = current_thread()
        self._task = current_task()
        self._alias = alias
        self._limit = max_lob_size
        self._slow_ms = slow_ms

        self._streams: set[RowStream] = set()

    @contextmanager
    def _scope(self) -> Iterator[None]:
        try:
            with ExitStack() as cleanup:
                try:
                    yield
                    self._connection()
                finally:
                    for stream in tuple(self._streams):
                        cleanup.push(stream._finish)
        finally:
            self._conn = None

    def _detach_row(self, row: Row) -> Row:
        return tuple(materialize(value, self._limit) for value in row)

    def _connection(self) -> oracledb.Connection:
        if self._conn is None:
            raise SessionClosedError("Session has ended")
        if current_thread() is not self._owner or current_task() is not self._task:
            raise ThreadOwnershipError("Session belongs to another thread or task")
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
        with timed(self._alias, "query", self._slow_ms), self._query_cursor(sql, binds) as cursor:
            columns = tuple(Column(c.name, c.type_code) for c in cursor.description or ())
            return QueryResult(columns, tuple(self._detach_row(row) for row in cursor.fetchall()))

    def query_one(self, sql: str, binds: Mapping[str, object] | None = None) -> Row | None:
        """Fetch the first row, or None when the result set is empty."""
        with timed(self._alias, "query", self._slow_ms), self._query_cursor(sql, binds) as cursor:
            row: Row | None = cursor.fetchone()
            return None if row is None else self._detach_row(row)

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
        if self._cursor is not None:
            self._session._connection()
        self._finish(typ, error, traceback)

    def _finish(
        self,
        typ: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            self._close_cursor()
        except Exception as cleanup:
            if error is None:
                raise
            error.add_note(f"Stream cleanup also failed ({type(cleanup).__name__})")

    def close(self) -> None:
        """Close the cursor and discard buffered rows; repeated closes are safe."""
        if self._cursor is not None:
            self._session._connection()
            self._close_cursor()

    def _close_cursor(self) -> None:
        if self._cursor is not None:
            self._session._streams.discard(self)
            self._cursor = None
            self._buffer = iter(())
            try:
                self._cleanup.close()
            except Exception as exc:
                if isinstance(self._session, Transaction) and self._session._failure is None:
                    self._session._failure = exc
                raise

    def __next__(self) -> Row:
        self._session._connection()
        if self._cursor is None:
            raise StopIteration
        try:
            with self._session._operation():
                row = next(self._buffer, None)
                if row is None:
                    try:
                        with timed(self._session._alias, "fetch", self._session._slow_ms):
                            batch = self._cursor.fetchmany(self._size)
                    except oracledb.Error as exc:
                        raise execution_error(exc) from exc
                    self._buffer = iter(batch)
                    row = next(self._buffer, None)
                if row is not None:
                    return self._session._detach_row(row)
        except BaseException as exc:
            self.__exit__(type(exc), exc, exc.__traceback__)
            raise
        self.close()
        raise StopIteration


class Transaction(Session):
    """Read and write on the single connection owned by a transaction scope."""

    def __init__(
        self,
        conn: oracledb.Connection,
        *,
        alias: str = "",
        max_lob_size: int = 8388608,
        allowed_routines: frozenset[str] | None = None,
        slow_ms: int = 1000,
    ) -> None:
        super().__init__(conn, alias=alias, max_lob_size=max_lob_size, slow_ms=slow_ms)
        self._allowed_routines = allowed_routines
        self._failure: BaseException | None = None

    def _check_committable(self) -> None:
        if self._task is not None and self._task.cancelling():
            raise asyncio.CancelledError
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
            with timed(self._alias, "execute", self._slow_ms):
                return dml.execute(
                    conn, sql, named_binds(binds) if binds is not None else {}, self._limit
                )

    def execute_many(
        self,
        sql: str,
        rows: Iterable[Mapping[str, object]],
        batch_size: int = 1000,
        *,
        allow_partial: bool = False,
    ) -> DmlResult:
        """Collect row errors only on explicit opt-in. The scope owns the commit."""
        with self._operation() as conn:
            require_statement(sql, dml.DML_VERBS)
            dml.validate_batch_size(batch_size)
            if type(allow_partial) is not bool:
                raise ValueError("allow_partial must be boolean")
            with timed(self._alias, "execute_many", self._slow_ms):
                return dml.execute_many(conn, sql, rows, batch_size, allow_partial=allow_partial)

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
            return self._call(cursor, name, binds, None)

    def call_function(
        self, name: str, return_type: BindType, binds: Mapping[str, object] | None = None
    ) -> CallResult:
        """Call a function with an explicit scalar return type in this transaction."""
        with self._operation() as conn:
            result_type = (
                return_type
                if return_type is oracledb.DB_TYPE_CURSOR
                else routines.scalar_type(return_type)
            )
            with operation_cursor(conn) as cursor:
                return self._call(cursor, name, binds, result_type)

    def _call(
        self,
        cursor: oracledb.Cursor,
        name: str,
        binds: Mapping[str, object] | None,
        return_type: BindType | None,
    ) -> CallResult:
        cursor.outputtypehandler = _number_type

        if (
            self._allowed_routines is not None
            and oracle_identifier(name, max_parts=3).upper() not in self._allowed_routines
        ):
            raise BindError("Routine is outside this database allowlist")

        def adopt(child: oracledb.Cursor, owner: ExitStack) -> RowStream:
            child.outputtypehandler = _number_type
            columns = tuple(Column(c.name, c.type_code) for c in child.description or ())
            stream = RowStream(self, child, 100, columns, owner.pop_all())
            self._streams.add(stream)
            return stream

        with timed(self._alias, "routine", self._slow_ms):
            return routines.call(
                cursor,
                name,
                binds,
                return_type=return_type,
                detach=lambda v: materialize(v, self._limit),
                adopt=adopt,
            )
