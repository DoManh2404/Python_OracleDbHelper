"""Offline station decisions and read-only recovery."""

from unittest.mock import MagicMock, patch

import pytest

from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_runs import Conflict, Start
from extras.mes.examples.mes_station import Cycle, StationRuns, verdict
from oracle_db_helper import CommitOutcomeUnknownError, OracleDbHelper, PostCommitCleanupError


@pytest.fixture
def api() -> Monitor:
    return Monitor(
        StationRuns(
            MagicMock(spec=OracleDbHelper),
            "A",
            "R1",
            "VOLTAGE",
            authorized=lambda: True,
            serials=frozenset({"SN"}),
        )
    )


@pytest.mark.parametrize(
    ("uv", "expected"),
    [(3199999, "FAIL"), (3200000, "PASS"), (3400000, "PASS"), (3400001, "FAIL")],
)
def test_limits(uv: int, expected: str) -> None:
    assert verdict(uv) == expected


@pytest.mark.parametrize("missing", [None, True, 10**12])
def test_invalid_reading(api: Monitor, missing: int | None) -> None:
    with patch.object(api, "start", return_value="rid"), patch.object(api, "finalize") as write:
        cycle = Cycle(api, Start("s", "SN"))
        cycle.submit("k", missing)
        assert cycle.state == "REJECTED" and not cycle.can_advance()
        write.assert_not_called()


@pytest.mark.parametrize(
    "error", [CommitOutcomeUnknownError, PostCommitCleanupError, TimeoutError, ConnectionResetError]
)
def test_receipt_pending(api: Monitor, error: type[Exception]) -> None:
    with (
        patch.object(api, "start", return_value="rid"),
        patch.object(api, "finalize", side_effect=error()) as write,
        patch.object(
            api,
            "reconcile",
            side_effect=[None, TimeoutError(), ConnectionResetError(), "other", "k"],
        ) as read,
    ):
        cycle = Cycle(api, Start("s", "SN"))
        cycle.submit("k", 3300000)
        for _ in range(4):
            cycle.reconcile()
            assert "MES  PENDING" in cycle.display() and not cycle.can_advance()
        with pytest.raises(Conflict):
            cycle.submit("other", 3300000)
        cycle.reconcile()
        assert "MES  SAVED" in cycle.display()
        assert all(call.args[0] is cycle.reading for call in read.call_args_list)
        write.assert_called_once()
        with pytest.raises(Conflict):
            cycle.reconcile()


@pytest.mark.parametrize("failure", [TimeoutError, ConnectionRefusedError])
def test_start_pending(api: Monitor, failure: type[Exception]) -> None:
    scan = Start("s", "SN")
    with (
        patch.object(api, "start", side_effect=failure()) as write,
        patch.object(api, "reconcile", side_effect=[None, "rid"]) as read,
    ):
        cycle = Cycle(api, scan)
        cycle.reconcile()
        assert cycle.run_id is None
        with pytest.raises(Conflict):
            cycle.submit("k", 3300000)
        cycle.reconcile()
        assert cycle.run_id == "rid"
        write.assert_called_once()
        assert read.call_args.args[0] is scan
