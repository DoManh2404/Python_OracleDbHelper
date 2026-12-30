from dataclasses import replace
from unittest.mock import Mock, patch

import pytest

from extras.mes.examples.mes_budget import Allocation, Budget, PoolPlan, worksheet
from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_runs import MesRuns
from oracle_db_helper import HealthStatus, OracleDbHelper, PoolStats

API = PoolPlan("api", "line", "primary", 1, 4, 2, 3, 6)


def test_budget_by_destination() -> None:
    limits = {"primary": Allocation(50, 10, 5), "archive": Allocation(5, 1, 2)}
    totals = worksheet(
        limits,
        [
            API,
            replace(API, alias="report", maximum=2),
            PoolPlan("worker", "line", "archive", 0, 1, 1, 1, 2),
        ],
    )
    assert totals["primary", "normal"] == Budget(4, 12, 23)
    assert totals["primary", "peak"] == Budget(6, 18, 17)
    assert totals["primary", "overlap"] == Budget(12, 36, -1)
    assert totals["archive", "overlap"] == Budget(0, 2, 0)


def test_invalid_inventory() -> None:
    with pytest.raises(ValueError):
        worksheet({}, [API])
    with pytest.raises(ValueError):
        worksheet({"primary": Allocation(40, 1, 2)}, [API, API])
    with pytest.raises(ValueError):
        replace(API, peak=-1)
    with pytest.raises(ValueError):
        replace(API, minimum=5)
    with pytest.raises(ValueError):
        Allocation(1, 0, -1)


@pytest.mark.parametrize("reason", ["pool_timeout", "database_unreachable"])
def test_probe_window(reason: str) -> None:
    db = Mock(spec=OracleDbHelper)
    monitor = Monitor(MesRuns(db, "A", "R", "S", "line"))
    ok = HealthStatus("line", True, 1, "ok", PoolStats(1, 0, 1))
    bad = replace(ok, healthy=False, reason=reason)
    db.health_check.side_effect = [bad, bad, ok, ok]
    with patch("extras.mes.examples.mes_monitor.monotonic") as clock:
        for t, alerts in [(0, set()), (4, set()), (5, {reason}), (10, {reason}), (15, set())]:
            clock.return_value = t
            assert monitor.readiness()[1] == alerts
    assert db.health_check.call_count == 4
    assert monitor.counts()["probe_" + reason] == 2
