"""Internal synchronous connection ownership for execution scopes."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import Lock

import oracledb

from .config import DriverConfig, OracleConfig
from .errors import (
    CommitOutcomeUnknownError,
    ConfigurationError,
    ConnectionError,
    UnusableConnectionError,
    connection_error,
)

_mode_lock = Lock()
DEFAULT_DRIVER = DriverConfig()


def initialize_driver(driver: DriverConfig) -> None:
    """Request a mode from the driver's process-wide mode manager."""
    with _mode_lock:
        try:
            if driver.mode == "thin":
                oracledb.enable_thin_mode()  # type: ignore[no-untyped-call]
            elif driver.lib_dir is not None or oracledb.is_thin_mode():
                oracledb.init_oracle_client(lib_dir=driver.lib_dir)
        except oracledb.Error as exc:
            raise ConfigurationError("Cannot initialize the requested Oracle driver mode") from exc


def configure_params(params: oracledb.ConnectParams, config: OracleConfig) -> None:
    """Set credentials, endpoint components and transport timeout without I/O."""
    params.set(
        user=config.user,
        password=config.password,
        host=config.host,
        port=config.port,
        service_name=config.service_name,
        sid=config.sid,
        protocol=config.protocol,
        wallet_location=config.wallet_location,
        wallet_password=config.wallet_password,
        ssl_server_dn_match=True,
        tcp_connect_timeout=config.connect_timeout_s,
        thick_mode_dsn_passthrough=False,
    )


@contextmanager
def managed_connection(
    conn: oracledb.Connection, config: OracleConfig, finish: Callable[[bool], None]
) -> Iterator[oracledb.Connection]:
    """Apply session defaults and retain the primary error if cleanup also fails."""
    ready = False
    primary: BaseException | None = None
    try:
        try:
            conn.call_timeout = config.call_timeout_ms
            conn.autocommit = False
        except oracledb.Error as exc:
            raise ConnectionError("Cannot configure Oracle connection") from exc
        ready = True
        yield conn
    except BaseException as exc:
        primary = exc
        raise
    finally:
        try:
            finish(
                ready
                and not isinstance(primary, (CommitOutcomeUnknownError, UnusableConnectionError))
            )
        except Exception as cleanup:
            if primary is None:
                raise ConnectionError("Oracle connection cleanup failed") from cleanup
            primary.add_note(f"Oracle connection cleanup also failed ({type(cleanup).__name__})")


@contextmanager
def standalone_connection(
    config: OracleConfig, driver: DriverConfig = DEFAULT_DRIVER
) -> Iterator[oracledb.Connection]:
    """Own one standalone connection for the duration of an internal operation."""
    initialize_driver(driver)
    try:
        params = oracledb.ConnectParams()
        configure_params(params, config)
        conn = oracledb.connect(config.dsn or config.tns_alias, params=params)
    except oracledb.Error as exc:
        raise connection_error(exc, "Cannot open standalone Oracle connection") from exc
    with managed_connection(conn, config, lambda ready: conn.close()) as borrowed:
        yield borrowed
