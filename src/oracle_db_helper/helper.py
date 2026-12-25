"""Database alias registry and ownership of application sessions."""

from asyncio import Task
from collections.abc import Iterable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from threading import Lock, local
from time import monotonic

import oracledb

from ._timeouts import validate_close_timeout
from .config import DriverConfig, OracleConfig
from .connection import DEFAULT_DRIVER
from .errors import (
    CommitOutcomeUnknownError,
    ConfigurationError,
    ConnectionError,
    LifecycleError,
    OracleDbHelperError,
    PoolTimeoutError,
    PostCommitCleanupError,
    TransactionError,
    UnusableConnectionError,
    driver_code,
)
from .pool import NativePool
from .session import RowStream, Session, Transaction, current_task
from .telemetry import timed
from .types import DmlResult, HealthStatus, PoolStats


class _ThreadTransactions(local):
    def __init__(self) -> None:
        self.stacks: dict[Task[object] | None, list[tuple[str, Transaction]]] = {}


class OracleDbHelper:
    """Own independent, lazily initialized native pools keyed by database alias.

    Set strict_transaction=True to reject implicit writes when the current
    thread and task have multiple transactions open on this helper.
    """

    def __init__(
        self,
        databases: Mapping[str, OracleConfig] | Iterable[tuple[str, OracleConfig]],
        driver: DriverConfig = DEFAULT_DRIVER,
        *,
        strict_transaction: bool = False,
    ) -> None:
        self._pools: dict[str, NativePool] = {}
        self._configs: dict[str, OracleConfig] = {}
        entries = databases.items() if isinstance(databases, Mapping) else databases
        for alias, config in entries:
            if not isinstance(alias, str) or not alias.strip() or alias != alias.strip():
                raise ConfigurationError("Provide a nonblank database alias without outer spaces")
            if alias in self._pools:
                raise ConfigurationError("Duplicate database alias")
            if not isinstance(config, OracleConfig):
                raise ConfigurationError("Each database alias requires an OracleConfig")
            self._configs[alias] = config
            self._pools[alias] = NativePool(config, driver)
        if not self._pools:
            raise ConfigurationError("Configure at least one database")
        self._strict_transaction = strict_transaction
        self._transactions = _ThreadTransactions()
        self._lock = Lock()
        self._closed = False
        self._disabled: set[str] = set()

    def _resolve(self, alias: str | None) -> str:
        if alias is None:
            if len(self._pools) != 1:
                raise ConfigurationError("Specify an alias for a multi-database helper")
            return next(iter(self._pools))
        if alias not in self._pools:
            raise ConfigurationError("Unknown database alias")
        return alias

    def open(self) -> None:
        """Eagerly open all enabled aliases; drain the helper if startup fails."""
        with self._lock:
            if self._closed:
                raise LifecycleError("Helper is closing or closed")
            pools = [(key, pool) for key, pool in self._pools.items() if key not in self._disabled]
        try:
            for key, pool in pools:
                try:
                    pool.open()
                except LifecycleError:
                    with self._lock:
                        if not self._closed and key in self._disabled:
                            continue
                    raise
        except BaseException as exc:
            try:
                self.close()
            except Exception as cleanup:
                exc.add_note(f"Helper shutdown also failed ({type(cleanup).__name__})")
            raise

    @contextmanager
    def _borrow(self, alias: str | None) -> Iterator[oracledb.Connection]:
        key = self._resolve(alias)
        with self._lock:
            if self._closed or key in self._disabled:
                raise LifecycleError("Database alias is closing or closed")
            pool = self._pools[key]
        with ExitStack() as stack:
            with timed(key, "acquire", self._configs[key].slow_operation_ms):
                pool.open()
                conn = stack.enter_context(pool.acquire())
            with self._lock:
                if self._closed or key in self._disabled:
                    raise LifecycleError("Database alias closed during acquire")
            yield conn

    @contextmanager
    def session(self, alias: str | None = None) -> Iterator[Session]:
        """Borrow one connection for read operations on its owning thread."""
        key = self._resolve(alias)
        cfg = self._configs[key]
        with self._borrow(key) as conn:
            session = Session(
                conn, alias=key, max_lob_size=cfg.max_lob_size, slow_ms=cfg.slow_operation_ms
            )
            with session._scope():
                yield session

    @contextmanager
    def query_iterator(
        self,
        sql: str,
        binds: Mapping[str, object] | None = None,
        fetch_size: int = 100,
        *,
        alias: str | None = None,
    ) -> Iterator[RowStream]:
        """Own a read session and stream together for a single streaming operation."""
        with self.session(alias) as session, session.stream(sql, binds, fetch_size) as stream:
            yield stream

    @contextmanager
    def transaction(self, alias: str | None = None) -> Iterator[Transaction]:
        """Commit one shared lease on success and roll back pending work on failure."""
        key = self._resolve(alias)
        cfg = self._configs[key]
        with self._write(key) as conn:
            transaction = Transaction(
                conn,
                alias=key,
                max_lob_size=cfg.max_lob_size,
                slow_ms=cfg.slow_operation_ms,
                allowed_routines=cfg.allowed_routines,
            )
            stacks = self._transactions.stacks
            owner = current_task()
            stack = stacks.setdefault(owner, [])
            entry = (key, transaction)
            stack.append(entry)
            try:
                with transaction._scope():
                    yield transaction
            finally:
                if stack[-1] is not entry:
                    failure = TransactionError("Transaction scopes must close in reverse order")
                    for _, pending in stack[stack.index(entry):]:
                        if pending._failure is None:
                            pending._failure = failure
                stack.remove(entry)
                if not stack:
                    del stacks[owner]
            transaction._check_committable()

    @contextmanager
    def _write(self, alias: str | None) -> Iterator[oracledb.Connection]:
        committed = False
        try:
            with self._borrow(alias) as conn:
                yield conn
                key = self._resolve(alias)
                try:
                    with timed(key, "commit", self._configs[key].slow_operation_ms):
                        conn.commit()
                        committed = True
                except oracledb.Error as exc:
                    if driver_code(exc) == "ORA-02091":
                        raise TransactionError(
                            "Oracle reported that the transaction rolled back"
                        ) from exc
                    raise CommitOutcomeUnknownError("Oracle commit was not confirmed") from exc
        except ConnectionError as exc:
            if committed:
                raise PostCommitCleanupError(
                    "Commit succeeded but connection cleanup failed. Do not replay the write."
                ) from exc
            raise

    def _active_transaction(self, alias: str | None) -> Transaction:
        key = self._resolve(alias)
        stack = self._transactions.stacks.get(current_task())
        if not stack or stack[-1][0] != key:
            raise TransactionError("Write requires an active transaction() for this alias")
        if self._strict_transaction and len(stack) > 1:
            raise TransactionError(
                "Multiple active transactions. Use tx.execute() or tx.execute_many() explicitly."
            )
        return stack[-1][1]

    def execute(
        self, sql: str, binds: Mapping[str, object] | None = None, *, alias: str | None = None
    ) -> DmlResult:
        """Delegate DML to the active transaction on this thread and alias."""
        return self._active_transaction(alias).execute(sql, binds)

    def execute_many(
        self,
        sql: str,
        rows: Iterable[Mapping[str, object]],
        batch_size: int = 1000,
        *,
        alias: str | None = None,
        allow_partial: bool = False,
    ) -> DmlResult:
        """Delegate batch DML to the active transaction without committing."""
        return self._active_transaction(alias).execute_many(
            sql, rows, batch_size, allow_partial=allow_partial
        )

    def pool_stats(self, alias: str | None = None) -> PoolStats:
        """Return native pool counters without performing database I/O."""
        return self._pools[self._resolve(alias)].statistics()

    def health_check(self, alias: str | None = None) -> HealthStatus:
        """Probe this alias using the normal pool and its configured timeouts."""
        key = self._resolve(alias)
        start = monotonic()
        reason = "ok"
        try:
            with self._borrow(key) as conn:
                try:
                    with timed(key, "ping", self._configs[key].slow_operation_ms):
                        conn.ping()
                except oracledb.Error as exc:
                    raise UnusableConnectionError("Oracle ping failed") from exc
        except PoolTimeoutError:
            reason = "pool_timeout"
        except LifecycleError:
            reason = "closed"
        except ConfigurationError:
            reason = "configuration_error"
        except ConnectionError:
            reason = "database_unreachable"
        return HealthStatus(
            key, reason == "ok", (monotonic() - start) * 1000, reason, self.pool_stats(key)
        )

    def close_alias(self, alias: str, timeout: float = 30.0) -> None:
        """Disable one alias and drain its pool within the supplied wait budget."""
        validate_close_timeout(timeout)
        key = self._resolve(alias)
        with self._lock:
            self._disabled.add(key)
        self._pools[key].close(timeout)

    def close(self, timeout: float = 30.0) -> None:
        """Block admission everywhere, then drain each pool with a shared deadline."""
        validate_close_timeout(timeout)
        deadline = monotonic() + timeout
        with self._lock:
            self._closed = True
        failure: OracleDbHelperError | None = None
        for pool in self._pools.values():
            try:
                pool.close(min(timeout, max(0.0, deadline - monotonic())))
            except OracleDbHelperError as exc:
                if failure is None:
                    failure = exc
                else:
                    failure.add_note(f"Another pool failed to close ({type(exc).__name__})")
        if failure is not None:
            raise failure
