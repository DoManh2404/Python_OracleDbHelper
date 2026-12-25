from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import TIMEOUT_MAX, Barrier
from unittest.mock import Mock, patch

import oracledb
import pytest

from oracle_db_helper import (
    ConfigurationError,
    ConnectionError,
    LifecycleError,
    OracleConfig,
    OracleDbHelper,
    ShutdownTimeoutError,
)


def config(alias: str) -> OracleConfig:
    return OracleConfig(user="test", password="fixture", dsn=f"localhost:1521/{alias}")


@pytest.fixture
def factory() -> Iterator[Mock]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        yield create


def test_invalid_registry() -> None:
    for aliases in ([], ["x", "x"], [""], [" x"]):
        with pytest.raises(ConfigurationError):
            OracleDbHelper([(key, config("test")) for key in aliases])


def test_lazy_isolation_and_alias_close(factory: Mock) -> None:
    first, second = Mock(), Mock()
    factory.side_effect = [second, first]
    helper = OracleDbHelper({key: config(key) for key in ("one", "two")})
    for alias in ("missing", None):
        with pytest.raises(ConfigurationError), helper.session(alias):
            pytest.fail("unknown or ambiguous alias")
    factory.assert_not_called()
    with helper.session("two"):
        assert factory.call_args.kwargs["params"].service_name == "two"
        with helper.session("one"):
            assert factory.call_args.kwargs["params"].service_name == "one"
        helper.close_alias("one")
        first.close.assert_called_once()
        second.close.assert_not_called()
    with pytest.raises(LifecycleError), helper.session("one"):
        pytest.fail("closed alias")
    with helper.session("two"):
        pass
    assert factory.call_count == 2
    helper.close()
    second.close.assert_called_once()


def test_concurrent_first_session(factory: Mock) -> None:
    helper = OracleDbHelper({"mes": config("MES")})
    start = Barrier(4)

    def borrow(_: int) -> None:
        start.wait(timeout=5)
        with helper.session():
            pass

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(borrow, range(4)))
    factory.assert_called_once()
    assert factory.return_value.release.call_count == 4
    helper.close()


def test_eager_startup_failure_cleans_opened_pools(factory: Mock) -> None:
    first = Mock()
    factory.side_effect = [first, oracledb.Error()]
    helper = OracleDbHelper({key: config(key) for key in ("one", "two")})
    with pytest.raises(ConnectionError):
        helper.open()
    first.close.assert_called_once()
    with pytest.raises(LifecycleError), helper.session("one"):
        pytest.fail("failed startup")


def test_close_all_retries_outstanding_lease(factory: Mock) -> None:
    first, second = Mock(), Mock()
    factory.side_effect = [first, second]
    helper = OracleDbHelper({key: config(key) for key in ("one", "two")})
    helper.open()
    with helper.session("one"):
        with pytest.raises(ShutdownTimeoutError):
            helper.close(0)
        second.close.assert_called_once()
        with pytest.raises(LifecycleError), helper.session("two"):
            pytest.fail("shutdown pending")
    helper.close()
    first.close.assert_called_once()


def test_slow_alias_does_not_block_other_alias(factory: Mock) -> None:
    from threading import Event

    started, proceed = Event(), Event()

    def create(*, params: oracledb.PoolParams) -> Mock:
        if params.service_name == "slow":
            started.set()
            assert proceed.wait(5)
        return Mock()

    helper = OracleDbHelper({key: config(key) for key in ("slow", "fast")})
    factory.side_effect = create

    def borrow_slow() -> None:
        with helper.session("slow"):
            pass

    with ThreadPoolExecutor(1) as ex:
        pending = ex.submit(borrow_slow)
        assert started.wait(5)
        try:
            with helper.session("fast"):
                pass
        finally:
            proceed.set()
        pending.result(timeout=5)
    helper.close()


def test_invalid_shutdown_budget() -> None:
    helper = OracleDbHelper({"mes": config("MES")})
    with pytest.raises(ValueError):
        helper.close_alias("mes", float("inf"))
    with pytest.raises(ValueError):
        helper.close(-1)
    helper.close()
    with pytest.raises(LifecycleError):
        helper.open()


@pytest.mark.parametrize("alias_only", [False, True])
@pytest.mark.parametrize(
    "timeout", [-1, TIMEOUT_MAX * 4, float("inf"), float("-inf"), float("nan")]
)
def test_invalid_shutdown_preserves_admission(
    factory: Mock, alias_only: bool, timeout: float
) -> None:
    mes, other = Mock(), Mock()
    factory.side_effect = [mes, other]
    helper = OracleDbHelper({key: config(key) for key in ("mes", "other")})
    with helper.session("mes"), helper.session("other"):
        with pytest.raises(ValueError):
            if alias_only:
                helper.close_alias("mes", timeout)
            else:
                helper.close(timeout)
    with helper.session("mes"), helper.session("other"):
        mes.close.assert_not_called()
        other.close.assert_not_called()
    helper.close()


def test_busy_alias_zero_timeout_then_retry(factory: Mock) -> None:
    mes, other = Mock(), Mock()
    factory.side_effect = [mes, other]
    helper = OracleDbHelper({key: config(key) for key in ("mes", "other")})
    with helper.session("mes"):
        with pytest.raises(ShutdownTimeoutError):
            helper.close_alias("mes", timeout=0)
        mes.close.assert_not_called()
        with pytest.raises(LifecycleError), helper.session("mes"):
            pytest.fail("a draining alias must reject new sessions")
        with helper.session("other"):
            other.close.assert_not_called()
    helper.close_alias("mes", timeout=0)
    mes.close.assert_called_once()
    helper.close()
    other.close.assert_called_once()


@pytest.mark.parametrize("alias_only", [False, True])
@pytest.mark.parametrize("timeout", [0, 30, TIMEOUT_MAX])
def test_valid_shutdown_budget(factory: Mock, alias_only: bool, timeout: float) -> None:
    helper = OracleDbHelper({"mes": config("mes")})
    helper.open()
    if alias_only:
        helper.close_alias("mes", timeout)
    else:
        helper.close(timeout)
    factory.return_value.close.assert_called_once()
