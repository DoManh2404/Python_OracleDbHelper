from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import TIMEOUT_MAX, Event
from types import SimpleNamespace
from unittest.mock import Mock, PropertyMock, patch

import oracledb
import pytest

from oracle_db_helper import OracleConfig
from oracle_db_helper.errors import (
    ConnectionConfigurationError,
    ConnectionError,
    LifecycleError,
    PoolTimeoutError,
    ShutdownTimeoutError,
    UnusableConnectionError,
)
from oracle_db_helper.pool import NativePool


@pytest.fixture
def factory() -> Iterator[Mock]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        yield create


@pytest.fixture
def owner() -> NativePool:
    return NativePool(OracleConfig(user="test", password="test", dsn="localhost:1521/TEST"))


def test_pool_options_and_release(factory: Mock, owner: NativePool) -> None:
    owner.open()
    params = factory.call_args.kwargs["params"]
    assert not factory.call_args.args and params.service_name == "TEST"
    assert (params.min, params.max, params.increment) == (1, 4, 1)
    assert (params.getmode, params.wait_timeout) == (oracledb.PoolGetMode.TIMEDWAIT, 2500)
    native = factory.return_value
    native.acquire.return_value.transaction_in_progress = True
    with owner.acquire() as conn:
        assert conn.call_timeout == 30000
        assert conn.autocommit is False
    native.acquire.return_value.rollback.assert_called_once()
    native.release.assert_called_once_with(conn)
    owner.close()
    owner.close()
    native.close.assert_called_once_with()


def test_concurrent_open(factory: Mock, owner: NativePool) -> None:
    with ThreadPoolExecutor(4) as executor:
        list(executor.map(lambda _: owner.open(), range(12)))
    factory.assert_called_once()


def test_retry_failed_open_and_close(factory: Mock, owner: NativePool) -> None:
    factory.side_effect = oracledb.Error()
    with pytest.raises(ConnectionError):
        owner.open()
    factory.side_effect = None
    owner.open()
    factory.return_value.close.side_effect = oracledb.Error()
    with pytest.raises(ConnectionError):
        owner.close()
    factory.return_value.close.side_effect = None
    owner.close()
    factory.return_value.close.assert_called_with()


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("DPY-4005", PoolTimeoutError),
        ("ORA-24457", PoolTimeoutError),
        ("ORA-01017", ConnectionConfigurationError),
    ],
)
def test_acquire_failure(
    factory: Mock, owner: NativePool, code: str, error: type[Exception]
) -> None:
    owner.open()
    failure = oracledb.Error(SimpleNamespace(full_code=code))
    factory.return_value.acquire.side_effect = failure
    with pytest.raises(error) as caught, owner.acquire():
        pytest.fail("unexpected lease")
    assert type(caught.value) is error
    assert caught.value.__cause__ is failure
    owner.close(timeout=0)


def test_shutdown_with_lease(factory: Mock, owner: NativePool) -> None:
    owner.open()
    with owner.acquire():
        with pytest.raises(ShutdownTimeoutError):
            owner.close(timeout=0)
        with pytest.raises(LifecycleError), owner.acquire():
            pytest.fail("unexpected lease")
        factory.return_value.close.assert_not_called()
    owner.close(timeout=0)
    factory.return_value.close.assert_called_once_with()


def test_pending_acquire_during_shutdown(factory: Mock, owner: NativePool) -> None:
    started, proceed = Event(), Event()

    def delayed_acquire() -> Mock:
        started.set()
        assert proceed.wait(3)
        return Mock()

    def borrow() -> None:
        with owner.acquire():
            pytest.fail("lease admitted during shutdown")

    native = factory.return_value
    native.acquire.side_effect = delayed_acquire
    owner.open()
    with ThreadPoolExecutor(1) as executor:
        future = executor.submit(borrow)
        assert started.wait(3)
        try:
            with pytest.raises(ShutdownTimeoutError):
                owner.close(timeout=0)
        finally:
            proceed.set()
        with pytest.raises(LifecycleError):
            future.result(timeout=3)
    owner.close()
    native.release.assert_called_once()


@pytest.mark.parametrize("failure", ["setup", "rollback", "release", "unhealthy"])
def test_drop_unusable(factory: Mock, owner: NativePool, failure: str) -> None:
    owner.open()
    native = factory.return_value
    conn = native.acquire.return_value
    if failure == "setup":
        type(conn).call_timeout = PropertyMock(side_effect=oracledb.Error())
    elif failure == "unhealthy":
        conn.is_healthy.return_value = False
    elif failure == "rollback":
        conn.rollback.side_effect = oracledb.Error()
    else:
        native.release.side_effect = oracledb.Error()
    if failure == "unhealthy":
        with owner.acquire():
            pass
    else:
        with pytest.raises(ConnectionError), owner.acquire():
            pass
    native.drop.assert_called_once_with(conn)
    owner.close(timeout=0)


def test_shutdown_during_creation(factory: Mock, owner: NativePool) -> None:
    started, proceed = Event(), Event()
    native = Mock()

    def delayed_create(*args: object, **kwargs: object) -> Mock:
        started.set()
        assert proceed.wait(3)
        return native

    factory.side_effect = delayed_create
    with ThreadPoolExecutor(1) as executor:
        future = executor.submit(owner.open)
        assert started.wait(3)
        try:
            with pytest.raises(ShutdownTimeoutError):
                owner.close(timeout=0)
        finally:
            proceed.set()
        with pytest.raises(LifecycleError):
            future.result(timeout=3)
    owner.close(timeout=0)
    native.close.assert_called_once_with()


def test_concurrent_close_honors_wait(factory: Mock, owner: NativePool) -> None:
    started, proceed = Event(), Event()

    def delayed_close() -> None:
        started.set()
        assert proceed.wait(3)

    owner.open()
    factory.return_value.close.side_effect = delayed_close
    with ThreadPoolExecutor(1) as executor:
        future = executor.submit(owner.close)
        assert started.wait(3)
        try:
            with pytest.raises(ShutdownTimeoutError):
                owner.close(timeout=0)
        finally:
            proceed.set()
        future.result(timeout=3)
    factory.return_value.close.assert_called_once_with()


@pytest.mark.parametrize(
    "option",
    [
        "pyo.max=7",
        "pyo.min=0",
        "pyo.increment=2",
        "pyo.wait_timeout=333",
        "transport_connect_timeout=60",
        "pyo.ping_timeout=100",
        "pyo.max=invalid",
    ],
)
def test_dsn_override(factory: Mock, option: str) -> None:
    cfg = OracleConfig(user="test", password="fixture", dsn=f"localhost:1521/test?{option}")
    with pytest.raises(ConnectionConfigurationError):
        NativePool(cfg).open()
    factory.assert_not_called()


def test_tns_resolution_and_actual_statistics(factory: Mock) -> None:
    native = factory.return_value
    native.opened, native.busy, native.max = 3, 1, 8
    owner = NativePool(OracleConfig(user="test", password="fixture", tns_alias="TEST"))
    with patch.object(oracledb.PoolParams, "parse_connect_string") as parse:
        owner.open()
        parse.assert_called_once_with("TEST")
    assert owner.statistics().maximum == 8
    native.max = 6
    assert owner.statistics().maximum == 6
    owner.close()


def test_statistics_unavailable(factory: Mock, owner: NativePool) -> None:
    owner.open()
    type(factory.return_value).opened = PropertyMock(side_effect=oracledb.Error())
    assert owner.statistics().opened == 0
    owner.close()
    with pytest.raises(ValueError):
        owner.close(-1)
    with pytest.raises(LifecycleError):
        owner.open()


@pytest.mark.parametrize(
    "timeout", [-1, TIMEOUT_MAX * 4, float("inf"), float("-inf"), float("nan")]
)
def test_invalid_close_preserves_pool(factory: Mock, owner: NativePool, timeout: float) -> None:
    owner.open()
    with owner.acquire(), pytest.raises(ValueError):
        owner.close(timeout)
    with owner.acquire():
        factory.return_value.close.assert_not_called()
    owner.close()


@pytest.mark.parametrize("timeout", [0, 30, TIMEOUT_MAX])
def test_valid_close_budget(factory: Mock, owner: NativePool, timeout: float) -> None:
    owner.open()
    owner.close(timeout)
    factory.return_value.close.assert_called_once()


def test_failed_preflight_discards_only_dirty_lease(factory: Mock, owner: NativePool) -> None:
    owner.open()
    native = factory.return_value
    dirty, clean = Mock(), Mock()
    native.acquire.side_effect = [dirty, clean]
    cause = ValueError("Unexpected session state")
    with pytest.raises(UnusableConnectionError) as failure, owner.acquire():
        raise UnusableConnectionError("Session preflight failed") from cause
    native.drop.assert_called_once_with(dirty)
    native.release.assert_not_called()
    with owner.acquire() as replacement:
        assert replacement is clean
    native.release.assert_called_once_with(clean)
    assert failure.value.__cause__ is cause
    owner.close(timeout=0)


def test_thin_rollback_disconnect_before_drop(factory: Mock, owner: NativePool) -> None:
    owner.open()
    native = factory.return_value
    conn = native.acquire.return_value
    conn.thin = True
    conn.transaction_in_progress = True
    conn.is_healthy.side_effect = [True, False]
    failure = oracledb.Error()
    conn.rollback.side_effect = failure
    order = Mock()
    order.attach_mock(conn.rollback, "rollback")
    order.attach_mock(conn._impl.terminate, "disconnect")
    order.attach_mock(native.drop, "drop")
    with pytest.raises(ConnectionError) as caught, owner.acquire():
        pass
    assert caught.value.__cause__ is failure
    assert [c[0] for c in order.mock_calls] == ["rollback", "disconnect", "drop"]
    conn.cursor.assert_not_called()
    conn.commit.assert_not_called()
    native.release.assert_not_called()
    owner.close(timeout=0)


def test_missing_thin_disconnect_blocks_sql(factory: Mock, owner: NativePool) -> None:
    owner.open()
    native = factory.return_value
    conn = native.acquire.return_value
    conn.thin = True
    conn._impl.terminate = None
    conn.transaction_in_progress = False
    with pytest.raises(ConnectionConfigurationError), owner.acquire():
        pytest.fail("Unsupported Thin driver admitted a lease")
    conn.cursor.assert_not_called()
    native.release.assert_called_once_with(conn)
    owner.close(timeout=0)


@pytest.mark.parametrize("raises", [False, True])
def test_quarantine_live_handle_on_disconnect_failure(
    factory: Mock, owner: NativePool, raises: bool
) -> None:
    owner.open()
    native = factory.return_value
    conn = native.acquire.return_value
    conn.thin = True
    conn.transaction_in_progress = True
    conn.is_healthy.return_value = True
    failure = oracledb.Error()
    conn.rollback.side_effect = failure
    if raises:
        conn._impl.terminate.side_effect = RuntimeError("sensitive marker")
    with pytest.raises(ConnectionError) as caught, owner.acquire():
        pass
    assert caught.value.__cause__ is failure
    assert "quarantined" in failure.__notes__[0]
    assert "sensitive marker" not in failure.__notes__[0]
    with pytest.raises(LifecycleError), owner.acquire():
        pytest.fail("Quarantined pool accepted a new lease")
    with pytest.raises(ConnectionError, match="quarantined|Quarantined"):
        owner.close(timeout=0)
    native.release.assert_not_called()
    native.drop.assert_not_called()
    native.close.assert_not_called()
    conn.is_healthy.return_value = False
    owner.close(timeout=0)
    native.drop.assert_called_once_with(conn)
    conn.rollback.assert_called_once()
    conn._impl.terminate.assert_called_once()
    native.close.assert_called_once()


def test_thick_rollback_failure_uses_native_drop(factory: Mock, owner: NativePool) -> None:
    owner.open()
    native = factory.return_value
    conn = native.acquire.return_value
    conn.thin = False
    conn.transaction_in_progress = True
    conn.rollback.side_effect = oracledb.Error()
    with pytest.raises(ConnectionError), owner.acquire():
        pass
    conn._impl.terminate.assert_not_called()
    native.drop.assert_called_once_with(conn)
    owner.close(timeout=0)
