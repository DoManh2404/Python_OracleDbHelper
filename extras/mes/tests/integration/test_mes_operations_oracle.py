"""Local sizing, monitoring and recovery on disposable Oracle sessions."""

import multiprocessing
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import replace
from multiprocessing.connection import Connection
from time import monotonic, sleep
from unittest.mock import patch

import oracledb
import pytest

from extras.mes.examples.mes_budget import Allocation, PoolPlan, worksheet
from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_runs import MesRuns, Result, Start
from oracle_db_helper import (
    OracleConfig,
    OracleDbHelper,
    PoolStats,
    PoolTimeoutError,
    ShutdownTimeoutError,
)

pytestmark = pytest.mark.integration


def _hold_deployment(configs: dict[str, OracleConfig], channel: Connection) -> None:
    """Create independent Thin pools in the spawned process and hold leases until drain."""
    with channel, ExitStack() as leases:
        db = OracleDbHelper(configs)
        leases.callback(db.close)
        for alias in configs:
            leases.enter_context(db.session(alias))
        channel.send({alias: db.pool_stats(alias) for alias in configs})
        assert channel.poll(30)
        if channel.recv() != "peak":
            return
        leases.enter_context(db.session("line"))
        channel.send({alias: db.pool_stats(alias) for alias in configs})
        assert channel.poll(30) and channel.recv() == "drain"


@contextmanager
def _deployment(configs: dict[str, OracleConfig]) -> Iterator[Connection]:
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    worker = ctx.Process(target=_hold_deployment, args=(configs, child))
    with parent, child:
        worker.start()
        child.close()
        try:
            yield parent
        finally:
            with suppress(BrokenPipeError, ConnectionResetError):
                parent.send("drain")
            worker.join(30)
            if worker.is_alive():
                worker.terminate()
                worker.join()
            exitcode = worker.exitcode
            worker.close()
        assert exitcode == 0


def test_capacity_and_drain(local_config: OracleConfig, session_count: Callable[[], int]) -> None:
    primary = replace(local_config, pool_min=1, pool_max=2, acquire_timeout_ms=200)
    configs = {"line": primary, "report": replace(primary, pool_max=1)}
    totals = worksheet(
        {"local": Allocation(10, 2, 2)},
        [
            PoolPlan("api", key, "local", cfg.pool_min, cfg.pool_max, 1, 1, 2)
            for key, cfg in configs.items()
        ],
    )
    assert min(row.headroom for row in totals.values()) >= 0
    db = OracleDbHelper(configs)
    monitor = Monitor(MesRuns(db, "A", "R", "S", "line"), interval_s=0.01)
    try:
        assert db.pool_stats("line").opened == session_count() == 0
        db.open()
        with db.session("line"), db.session("report"):
            assert db.pool_stats("line") == PoolStats(1, 1, 2)
            assert db.pool_stats("report") == PoolStats(1, 1, 1)
            assert session_count() == totals["local", "normal"].initial == 2
            with _deployment(configs) as peer:
                assert peer.poll(30)
                assert peer.recv() == {alias: db.pool_stats(alias) for alias in configs}
                assert session_count() == totals["local", "overlap"].initial == 4
                peer.send("peak")
                with db.session("line"):
                    assert db.pool_stats("line") == PoolStats(2, 2, 2)
                    assert db.pool_stats("report") == PoolStats(1, 1, 1)
                    assert peer.poll(30)
                    assert peer.recv() == {alias: db.pool_stats(alias) for alias in configs}
                    assert session_count() == totals["local", "overlap"].maximum == 6
                    started = monotonic()
                    with pytest.raises(PoolTimeoutError), db.session("line"):
                        pytest.fail("Pool exceeded maximum")
                    elapsed = monotonic() - started
                    print(f"processes=2 capacity=6 wait_ms={elapsed * 1000:.1f}")
                    assert 0.15 <= elapsed < 1
                    assert monitor.readiness()[0].reason == "pool_timeout"
                    sleep(0.02)
                    assert monitor.readiness()[1] == {"pool_timeout"}
                    assert session_count() == 6
                # Recover by returning one lease while the peer still holds all three.
                for expected in ({"pool_timeout"}, set()):
                    sleep(0.02)
                    status, alerts = monitor.readiness()
                    assert status.healthy and alerts == expected
                with db.session("line") as recovered:
                    assert recovered.scalar("select 1 from dual") == 1
                    assert session_count() == 6
            assert session_count() == totals["local", "peak"].maximum == 3
        assert all(db.pool_stats(alias).busy == 0 for alias in configs)
        with db.session("line"):
            with pytest.raises(ShutdownTimeoutError):
                db.close(timeout=0)
    finally:
        db.close()
    assert session_count() == 0
    fresh = OracleDbHelper(configs)
    try:
        assert fresh.health_check("line").healthy
        assert fresh.pool_stats("report").opened == 0
        assert session_count() == 1
        api = Monitor(MesRuns(fresh, "A", "R", "S", "line"))
        rid = api.start(Start("restart", "restart-scan"))
        assert api.finalize(Result("restart-result", rid, "PASS", 20)) == "restart-result"
        assert fresh.pool_stats("line").busy == 0
    finally:
        fresh.close()


def test_ping_alert(db: OracleDbHelper) -> None:
    monitor = Monitor(MesRuns(db, "A", "R", "S", "local"), interval_s=0.01)
    with patch.object(oracledb.Connection, "ping", side_effect=oracledb.Error()):
        assert monitor.readiness()[0].reason == "database_unreachable"
        sleep(0.02)
        assert monitor.readiness()[1] == {"database_unreachable"}
    for expected in ({"database_unreachable"}, set()):
        sleep(0.02)
        status, alerts = monitor.readiness()
        assert status.healthy and alerts == expected
    assert db.pool_stats().busy == 0
