"""Database alias registry and ownership of application sessions."""

from collections.abc import Iterable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from itertools import chain
from math import isfinite
from threading import Lock
from time import monotonic

import oracledb

from . import dml
from .config import DriverConfig, OracleConfig
from .connection import DEFAULT_DRIVER
from .errors import (
    CommitOutcomeUnknownError,
    ConfigurationError,
    ConnectionError,
    LifecycleError,
    OracleDbHelperError,
    PoolTimeoutError,
    TransactionError,
    UnusableConnectionError,
    driver_code,
)
from .pool import NativePool
from .session import RowStream, Session, Transaction
from .sql import named_binds, require_statement
from .telemetry import timed
from .types import DmlResult, HealthStatus, PoolStats


class OracleDbHelper:
    """Own independent, lazily initialized native pools keyed by database alias."""

    def __init__(
        self,
        databases: Mapping[str, OracleConfig] | Iterable[tuple[str, OracleConfig]],
        driver: DriverConfig = DEFAULT_DRIVER,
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
            with transaction._scope():
                yield transaction
            transaction._check_committable()

    @contextmanager
    def _write(self, alias: str | None) -> Iterator[oracledb.Connection]:
        with self._borrow(alias) as conn:
            # On operation failure the pool rolls back pending work or drops the handle.
            yield conn
            try:
                key = self._resolve(alias)
                with timed(key, "commit", self._configs[key].slow_operation_ms):
                    conn.commit()
            except oracledb.Error as exc:
                if driver_code(exc) == "ORA-02091":
                    raise TransactionError(
                        "Oracle reported that the transaction rolled back"
                    ) from exc
                raise CommitOutcomeUnknownError("Oracle commit was not confirmed") from exc

    def execute(
        self, sql: str, binds: Mapping[str, object] | None = None, *, alias: str | None = None
    ) -> DmlResult:
        """Execute one independent DML statement and commit before returning its result."""
        require_statement(sql, dml.DML_VERBS)
        parameters = named_binds(binds) if binds is not None else {}
        key = self._resolve(alias)
        cfg = self._configs[key]
        with self._write(key) as conn, timed(key, "execute", cfg.slow_operation_ms):
            return dml.execute(conn, sql, parameters, cfg.max_lob_size)

    def execute_many(
        self,
        sql: str,
        rows: Iterable[Mapping[str, object]],
        batch_size: int = 1000,
        *,
        alias: str | None = None,
        allow_partial: bool = False,
    ) -> DmlResult:
        """Write a batch with one commit. Partial row success requires explicit opt-in."""
        require_statement(sql, dml.DML_VERBS)
        dml.validate_batch_size(batch_size)
        if type(allow_partial) is not bool:
            raise ValueError("allow_partial must be boolean")
        key = self._resolve(alias)
        with self._lock:
            if self._closed or key in self._disabled:
                raise LifecycleError("Database alias is closing or closed")
        iterator = iter(rows)
        try:
            first = next(iterator)
        except StopIteration:
            return DmlResult(0)
        with (
            self._write(key) as conn,
            timed(key, "execute_many", self._configs[key].slow_operation_ms),
        ):
            return dml.execute_many(conn, sql, chain((first,), iterator), batch_size, allow_partial)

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
        if not isfinite(timeout) or timeout < 0:
            raise ValueError("timeout must be finite and nonnegative")
        key = self._resolve(alias)
        with self._lock:
            self._disabled.add(key)
        self._pools[key].close(timeout)

    def close(self, timeout: float = 30.0) -> None:
        """Block admission everywhere, then drain each pool with a shared deadline."""
        if not isfinite(timeout) or timeout < 0:
            raise ValueError("timeout must be finite and nonnegative")
        deadline = monotonic() + timeout
        with self._lock:
            self._closed = True
        failure: OracleDbHelperError | None = None
        for pool in self._pools.values():
            try:
                pool.close(max(0.0, deadline - monotonic()))
            except OracleDbHelperError as exc:
                if failure is None:
                    failure = exc
                else:
                    failure.add_note(f"Another pool failed to close ({type(exc).__name__})")
        if failure is not None:
            raise failure
