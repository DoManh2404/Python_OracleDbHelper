"""Lifecycle of one native pool, shared only within its creating process."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from random import uniform
from threading import Condition
from time import monotonic
from typing import cast

import oracledb

from ._timeouts import validate_close_timeout
from .config import DriverConfig, OracleConfig
from .connection import DEFAULT_DRIVER, configure_params, initialize_driver, managed_connection
from .errors import (
    ConnectionConfigurationError,
    ConnectionError,
    LifecycleError,
    PoolTimeoutError,
    ShutdownTimeoutError,
    connection_error,
    driver_code,
)
from .types import PoolStats


def _thin_disconnect(conn: oracledb.Connection) -> Callable[[], None] | None:
    """Check the Thin emergency disconnect capability before allowing application SQL."""
    if conn.thin is not True:
        return None
    # python-oracledb 26.2 has no public synchronous abort. Its Thin implementation
    # can sever the transport without the logoff that pool.drop() would schedule.
    terminate = getattr(getattr(conn, "_impl", None), "terminate", None)
    if not callable(terminate):
        raise ConnectionConfigurationError("Thin driver lacks safe connection disposal")
    return cast(Callable[[], None], terminate)


class NativePool:
    """Own a single database pool for the helper's internal session scopes."""

    def __init__(self, config: OracleConfig, driver: DriverConfig = DEFAULT_DRIVER) -> None:
        self._config = config
        self._driver = driver
        self._wait_ms = max(1, config.acquire_timeout_ms // config.acquire_attempts)
        self._condition = Condition()
        self._pool: oracledb.ConnectionPool | None = None
        self._opening = False
        self._closing = False
        self._leases = 0
        self._quarantined: list[oracledb.Connection] = []
        self._disposing = False

    def open(self) -> None:
        """Create the native pool once; concurrent callers share the result."""
        with self._condition:
            if not self._condition.wait_for(
                lambda: not self._opening or self._closing, self._config.connect_timeout_s
            ):
                raise PoolTimeoutError("Timed out waiting for pool initialization")
            if self._closing:
                raise LifecycleError("Pool is closing or closed")
            if self._pool is not None:
                return
            self._opening = True

        try:
            initialize_driver(self._driver)
            cfg = self._config
            params = oracledb.PoolParams(
                min=cfg.pool_min,
                max=cfg.pool_max,
                increment=cfg.pool_increment,
                getmode=oracledb.PoolGetMode.TIMEDWAIT,
                wait_timeout=self._wait_ms,
                ping_timeout=cfg.call_timeout_ms,
            )
            configure_params(params, cfg)
            target = cfg.dsn or cfg.tns_alias
            if target:
                self._parse_target(params, target)
            pool = oracledb.create_pool(params=params)
            with self._condition:
                self._pool = pool
                if self._closing:
                    raise LifecycleError("Pool shutdown began during initialization")
        except oracledb.Error as exc:
            raise connection_error(exc, "Cannot create Oracle pool") from exc
        finally:
            with self._condition:
                self._opening = False
                self._condition.notify_all()

    @staticmethod
    def _parse_target(params: oracledb.PoolParams, target: str) -> None:
        """Resolve the DSN once and reject changes to pool and timeout policy."""
        protected = (
            "min",
            "max",
            "increment",
            "getmode",
            "wait_timeout",
            "ping_timeout",
            "tcp_connect_timeout",
            "timeout",
            "max_lifetime_session",
            "ping_interval",
            "retry_count",
            "retry_delay",
            "max_sessions_per_shard",
            "ssl_server_dn_match",
        )
        expected = {name: getattr(params, name) for name in protected}
        try:
            params.parse_connect_string(target)
        except (oracledb.Error, ValueError, OverflowError, TypeError) as exc:
            raise ConnectionConfigurationError("Cannot parse Oracle pool target") from exc
        for name, value in expected.items():
            parsed = getattr(params, name)
            values = parsed if isinstance(parsed, list) else [parsed]
            if any(item != value for item in values):
                raise ConnectionConfigurationError(f"Oracle target overrides {name}")

    def statistics(self) -> PoolStats:
        """Read a best-effort snapshot without opening a pool or borrowing a session."""
        with self._condition:
            if self._pool is not None and not self._disposing:
                try:
                    return PoolStats(self._pool.opened, self._pool.busy, self._pool.max)
                except oracledb.Error:
                    pass
            return PoolStats(0, 0, self._config.pool_max)

    def _acquire_native(self, pool: oracledb.ConnectionPool) -> oracledb.Connection:
        attempts = self._config.acquire_attempts
        deadline = monotonic() + self._config.acquire_timeout_ms / 1000
        for attempt in range(attempts):
            try:
                return pool.acquire()
            except oracledb.Error as exc:
                code = driver_code(exc)
                if code in {"DPY-4005", "ORA-24459", "ORA-24457"}:
                    raise PoolTimeoutError("Oracle pool wait timed out") from exc
                transient = code in {"DPY-4011", "ORA-03113", "ORA-03114", "ORA-12541"}
                if not transient or attempt + 1 == attempts:
                    raise connection_error(exc, "Cannot acquire pooled Oracle connection") from exc
                delay = uniform(0, 0.025 * 2**attempt)
                if monotonic() + delay + self._wait_ms / 1000 >= deadline:
                    raise connection_error(exc, "Oracle acquire retry budget exhausted") from exc
                with self._condition:
                    if self._condition.wait_for(lambda: self._closing, delay):
                        raise LifecycleError("Pool closed during acquire retry") from exc
                if monotonic() + self._wait_ms / 1000 > deadline:
                    raise connection_error(exc, "Oracle acquire retry budget exhausted") from exc
        raise AssertionError("Unreachable acquire state")

    def _disconnect_or_quarantine(
        self, conn: oracledb.Connection, disconnect: Callable[[], None], failure: Exception
    ) -> bool:
        """Allow drop only after the failed transaction's transport is unusable."""
        try:
            disconnect()
            if conn.is_healthy():
                raise ConnectionError("Thin connection remained live")
        except Exception as abort_error:
            with self._condition:
                self._closing = True
                self._quarantined.append(conn)
                self._condition.notify_all()
            failure.add_note(f"Pool quarantined ({type(abort_error).__name__})")
            return False
        return True

    @contextmanager
    def acquire(self) -> Iterator[oracledb.Connection]:
        """Borrow for one internal scope; register before the blocking driver call."""
        with self._condition:
            if self._closing or self._pool is None:
                raise LifecycleError("Pool is not accepting connections")
            pool = self._pool
            self._leases += 1

        try:
            conn = self._acquire_native(pool)

            disconnect: Callable[[], None] | None = None

            def finish(ready: bool) -> None:
                # Never schedule a graceful Thin logoff with unresolved DML.
                pending_possible = True
                try:
                    if conn.is_healthy():
                        if conn.transaction_in_progress:
                            conn.rollback()
                        pending_possible = False
                        if ready:
                            pool.release(conn)
                            return
                except Exception as exc:
                    if pending_possible and disconnect is not None:
                        if not self._disconnect_or_quarantine(conn, disconnect, exc):
                            raise
                    try:
                        pool.drop(conn)
                    except Exception as drop_error:
                        exc.add_note(f"Pool drop also failed ({type(drop_error).__name__})")
                    raise
                pool.drop(conn)

            with managed_connection(conn, self._config, finish) as borrowed:
                disconnect = _thin_disconnect(conn)
                with self._condition:
                    if self._closing:
                        raise LifecycleError("Pool shutdown began during acquire")
                yield borrowed
        finally:
            with self._condition:
                self._leases -= 1
                self._condition.notify_all()

    def close(self, timeout: float = 30.0) -> None:
        """Stop admission and wait up to timeout seconds for initialization and leases."""
        validate_close_timeout(timeout)
        with self._condition:
            self._closing = True
            self._condition.notify_all()
            if not self._condition.wait_for(
                lambda: not self._opening and not self._disposing and self._leases == 0, timeout
            ):
                raise ShutdownTimeoutError("Timed out draining Oracle pool")
            pool = self._pool
            if pool is None:
                return
            self._disposing = True
        try:
            # Only the disposing thread can reach this point after all leases exit.
            while self._quarantined:
                conn = self._quarantined[-1]
                if conn.is_healthy():
                    raise ConnectionError("Quarantined Oracle session requires DBA intervention")
                pool.drop(conn)
                self._quarantined.pop()
            pool.close()
            with self._condition:
                self._pool = None
        except oracledb.Error as exc:
            raise ConnectionError("Cannot close Oracle pool") from exc
        finally:
            with self._condition:
                self._disposing = False
                self._condition.notify_all()
