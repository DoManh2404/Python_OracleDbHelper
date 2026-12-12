"""Database alias registry and ownership of application sessions."""

from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from math import isfinite
from threading import Lock
from time import monotonic

from .config import DriverConfig, OracleConfig
from .connection import DEFAULT_DRIVER
from .errors import ConfigurationError, LifecycleError, OracleDbHelperError
from .pool import NativePool
from .session import Session


class OracleDbHelper:
    """Own independent, lazily initialized native pools keyed by database alias."""

    def __init__(
        self,
        databases: Mapping[str, OracleConfig] | Iterable[tuple[str, OracleConfig]],
        driver: DriverConfig = DEFAULT_DRIVER,
    ) -> None:
        self._pools: dict[str, NativePool] = {}
        entries = databases.items() if isinstance(databases, Mapping) else databases
        for alias, config in entries:
            if not isinstance(alias, str) or not alias.strip() or alias != alias.strip():
                raise ConfigurationError("Provide a nonblank database alias without outer spaces")
            if alias in self._pools:
                raise ConfigurationError("Duplicate database alias")
            if not isinstance(config, OracleConfig):
                raise ConfigurationError("Each database alias requires an OracleConfig")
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
    def session(self, alias: str | None = None) -> Iterator[Session]:
        """Borrow one connection for read operations on its owning thread."""
        key = self._resolve(alias)
        with self._lock:
            if self._closed or key in self._disabled:
                raise LifecycleError("Database alias is closing or closed")
            pool = self._pools[key]
        pool.open()
        with pool.acquire() as conn:
            with self._lock:
                if self._closed or key in self._disabled:
                    raise LifecycleError("Database alias closed during acquire")
            session = Session(conn)
            try:
                yield session
            finally:
                session._invalidate()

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
