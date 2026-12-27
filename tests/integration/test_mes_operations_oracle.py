"""Local sizing, monitoring and recovery on disposable Oracle sessions."""

from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import replace
from time import monotonic, sleep
from unittest.mock import patch

import oracledb
import pytest

from examples.mes_budget import Allocation, PoolPlan, worksheet
from examples.mes_monitor import Monitor
from examples.mes_runs import MesRuns, Result, Start
from oracle_db_helper import (
    BatchError,
    OracleConfig,
    OracleDbHelper,
    PoolStats,
    PoolTimeoutError,
    ShutdownTimeoutError,
)

pytestmark = pytest.mark.integration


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
        with ExitStack() as leases:
            for alias in configs:
                leases.enter_context(db.session(alias))
            assert session_count() == totals["local", "normal"].initial == 2
            leases.enter_context(db.session("line"))
            assert db.pool_stats("line") == PoolStats(2, 2, 2)
            assert db.pool_stats("report") == PoolStats(1, 1, 1)
            assert session_count() == totals["local", "normal"].maximum == 3
            # Represent the overlapping deployment with a separate helper and pools.
            with ExitStack() as overlap:
                next_db = OracleDbHelper(configs)
                overlap.callback(next_db.close)
                for alias, cfg in configs.items():
                    for _ in range(cfg.pool_max):
                        overlap.enter_context(next_db.session(alias))
                    assert next_db.pool_stats(alias) == db.pool_stats(alias)
                assert session_count() == totals["local", "overlap"].maximum == 6
            started = monotonic()
            with pytest.raises(PoolTimeoutError), db.session("line"):
                pytest.fail("Pool exceeded maximum")
            elapsed = monotonic() - started
            print(f"capacity=3 wait_ms={elapsed * 1000:.1f}")
            assert 0.15 <= elapsed < 1
            assert monitor.readiness()[0].reason == "pool_timeout"
            sleep(0.02)
            assert monitor.readiness()[1] == {"pool_timeout"}
        for expected in ({"pool_timeout"}, set()):
            sleep(0.02)
            status, alerts = monitor.readiness()
            assert status.healthy and alerts == expected
        assert session_count() == 3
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


def test_batch_rollback_and_recovery(db: OracleDbHelper, local_config: OracleConfig) -> None:

    sql = "insert into samples (id) values (:id)"
    bind = {"id": 15101}
    with pytest.raises(BatchError), db.transaction() as tx:
        tx.execute_many(sql, [bind, bind], batch_size=1)
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as observer,
        observer.cursor() as cursor,
    ):
        cursor.execute("select count(*) from samples where id=:id", bind)
        assert cursor.fetchone() == (0,)
        assert db.health_check().healthy
        with db.transaction() as tx:
            tx.execute(sql, {"id": 15102})
        cursor.execute("select count(*) from samples where id=:id", {"id": 15102})
        assert cursor.fetchone() == (1,)
    assert db.pool_stats().busy == 0
