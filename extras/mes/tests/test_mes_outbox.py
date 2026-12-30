"""Real SQLite dispatch boundaries with simulated MES transport."""

import multiprocessing
import os
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_outbox import MAX_ATTEMPTS, RETENTION_S, Outbox, StorageError
from extras.mes.examples.mes_runs import Conflict, Start
from extras.mes.examples.mes_station import Cycle, StationRuns
from oracle_db_helper import CommitOutcomeUnknownError, OracleDbHelper, PostCommitCleanupError


def _monitor() -> Monitor:
    return Monitor(
        StationRuns(
            MagicMock(spec=OracleDbHelper),
            "A",
            "R1",
            "VOLTAGE",
            "mes",
            authorized=lambda: True,
            serials=frozenset({"SN"}),
        )
    )


@pytest.fixture
def api() -> Monitor:
    return _monitor()


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "station.sqlite"


def opened(box: Outbox, rid: str = "run") -> Cycle:
    with patch.object(box.api, "start", return_value=rid):
        return box.scan(Start("scan-" + rid, "SN"), online=True)


def test_no_offline_start_or_unconfirmed_measurement(path: Path, api: Monitor) -> None:
    box = Outbox.provision(path, api)
    with patch.object(api, "start", side_effect=ConnectionResetError()) as start:
        with pytest.raises(Conflict):
            box.scan(Start("s", "SN"), online=False)
        start.assert_not_called()
        pending = box.scan(Start("s", "SN"), online=True)
        with pytest.raises(Conflict):
            box.record(pending, "k", 3300000)
    with patch.object(api, "finalize") as send:
        cycle = opened(box)
        box.record(cycle, "k", 3300000)
        assert box.status("k") == "UNSENT" and box.counts().pending == 1
        assert box.sync_one(online=False) is None
        assert not box.can_advance("k", "run", online=False)
        send.assert_not_called()
    assert cycle.state == "QUEUED"
    with pytest.raises(Conflict):
        cycle.reconcile()
    with pytest.raises(Conflict):
        cycle.submit("other", 3300000)


@pytest.mark.parametrize(
    "failure", [CommitOutcomeUnknownError, PostCommitCleanupError, ConnectionResetError, SystemExit]
)
def test_no_replay_after_dispatch(path: Path, api: Monitor, failure: type[BaseException]) -> None:
    box = Outbox.provision(path, api)
    box.record(opened(box), "k", 3300000)
    with (
        patch("extras.mes.examples.mes_outbox.time", return_value=2000000000.0) as clock,
        patch.object(StationRuns, "lookup_result", return_value=None),
        patch.object(api, "finalize", side_effect=failure()) as send,
        patch.object(api, "reconcile", side_effect=[None, "k"]) as reconcile,
    ):
        if failure is SystemExit:
            with pytest.raises(SystemExit):
                box.sync_one(online=True)
        else:
            assert box.sync_one(online=True) == "UNRESOLVED"
        restarted = Outbox(path, api)
        assert restarted.status("k") == "UNRESOLVED"
        assert restarted.sync_one(online=True) is None
        clock.return_value += 1
        assert restarted.sync_one(online=True) == "UNRESOLVED"
        clock.return_value += 2
        assert restarted.sync_one(online=True) == "CONFIRMED"
        assert restarted.counts().confirmed == 1
        assert reconcile.call_args.args[0] == send.call_args.args[0]
        send.assert_called_once()
        with patch.object(StationRuns, "current_pass", return_value=True) as gate:
            assert not restarted.can_advance("k", "run", online=False)
            assert not restarted.can_advance("k", "other", online=True)
            gate.assert_not_called()
            assert restarted.can_advance("k", "run", online=True)
        assert restarted.purge_confirmed() == 0
        clock.return_value += RETENTION_S
        assert restarted.purge_confirmed() == 1
        assert restarted.status("k") is None


def test_limits_and_manual_lookup(
    path: Path, api: Monitor, caplog: pytest.LogCaptureFixture
) -> None:
    box = Outbox.provision(path, api)
    with (
        patch("extras.mes.examples.mes_outbox.time", return_value=2000000000.0) as clock,
        patch.object(StationRuns, "lookup_result", side_effect=ConnectionRefusedError()) as read,
        patch.object(api, "finalize") as send,
    ):
        box.record(opened(box), "private-key", 3300000)
        for n in range(MAX_ATTEMPTS):
            assert Outbox(path, api).sync_one(online=True) == "UNSENT"
            assert box.sync_one(online=True) is None
            clock.return_value += 2**n
        assert box.sync_one(online=True) is None
        assert read.call_count == MAX_ATTEMPTS and box.counts().exhausted == 1
        assert box.counts().oldest_pending_s == 31
        assert "Manual review" in caplog.text and "private-key" not in caplog.text
        with patch.object(api, "reconcile", return_value="private-key"):
            assert box.sync_one(online=True, review_key="private-key") == "CONFIRMED"
        send.assert_not_called()


def test_conflicts_and_capacity(path: Path, api: Monitor) -> None:
    box = Outbox.provision(path, api, capacity=2)
    box.record(opened(box), "a", 3300000)
    box.record(opened(box), "a", 3300000)
    with pytest.raises(Conflict):
        box.record(opened(box), "b", 3300000)
    with pytest.raises(Conflict):
        box.record(opened(box, "other"), "a", 3300000)
    extra = opened(box, "third")
    box.record(opened(box, "other"), "b", 3300000)
    with pytest.raises(StorageError):
        box.record(extra, "c", 3300000)
    with pytest.raises(StorageError):
        opened(box, "fourth")
    with patch.object(StationRuns, "lookup_result", side_effect=Conflict()):
        assert box.sync_one(online=True) == "CONFLICT"
    assert box.counts().conflicting == box.counts().pending == 1
    assert box.status("c") is None and box.purge_confirmed() == 0


@pytest.mark.parametrize("damage", ["bytes", "payload", "state", "missing"])
def test_corruption_stops_dispatch(path: Path, api: Monitor, damage: str) -> None:
    box = Outbox.provision(path, api)
    box.record(opened(box), "k", 3300000)
    if damage == "bytes":
        path.write_bytes(b"invalid database")
    elif damage == "missing":
        path.rename(path.with_suffix(".saved"))
    else:
        with closing(sqlite3.connect(path)) as db, db:
            if damage == "payload":
                db.execute("update items set payload=?", ("{}",))
            else:
                db.execute("update items set state=?", ("CONFIRMED",))
    with pytest.raises(StorageError):
        Outbox(path, api)
    if damage == "missing":
        assert not path.exists()


def test_private_scope_and_no_reinitialization(path: Path, api: Monitor) -> None:
    Outbox.provision(path, api)
    with pytest.raises(StorageError):
        Outbox.provision(path, api)
    with pytest.raises(StorageError):
        Outbox(path, Monitor(replace(api.runs, station="B")))
    if os.name == "posix":
        assert path.stat().st_mode & 0o077 == 0
        path.chmod(0o644)
        with pytest.raises(StorageError):
            Outbox(path, api)


def test_full_disk_at_confirmation(path: Path, api: Monitor) -> None:
    box = Outbox.provision(path, api)
    box.record(opened(box), "k", 3300000)
    connect = sqlite3.connect

    def after_commit(*args: object) -> str:
        unavailable.side_effect = sqlite3.OperationalError("disk is full")
        return "k"

    with (
        patch("sqlite3.connect", side_effect=connect) as unavailable,
        patch.object(StationRuns, "lookup_result", return_value=None),
        patch.object(api, "finalize", side_effect=after_commit),
        pytest.raises(StorageError),
    ):
        box.sync_one(online=True)
    assert Outbox(path, api).status("k") == "UNRESOLVED"


def _stop_worker(path: Path, dispatch: bool) -> None:
    api = _monitor()
    box = Outbox.provision(path, api)
    box.record(opened(box), "restart", 3300000)
    if dispatch:
        with (
            patch.object(StationRuns, "lookup_result", return_value=None),
            patch.object(api, "finalize", side_effect=lambda _: os._exit(42)),
        ):
            box.sync_one(online=True)
    os._exit(41)


@pytest.mark.parametrize("dispatch", [False, True])
def test_process_exit(path: Path, api: Monitor, dispatch: bool) -> None:
    process = multiprocessing.get_context("spawn").Process(
        target=_stop_worker, args=(path, dispatch)
    )
    process.start()
    try:
        process.join(15)
        assert process.exitcode == (42 if dispatch else 41)
    finally:
        if process.is_alive():
            process.terminate()
            process.join()
        process.close()
    box = Outbox(path, api)
    assert box.outstanding_keys() == ("restart",)
    assert box.status("restart") == ("UNRESOLVED" if dispatch else "UNSENT")


def test_mixed_counts_and_no_duplicate_send(path: Path, api: Monitor) -> None:
    box = Outbox.provision(path, api)
    with (
        patch("extras.mes.examples.mes_outbox.time", return_value=2000000000.0) as clock,
        patch.object(StationRuns, "lookup_result", side_effect=[None, Conflict(), None]),
        patch.object(api, "finalize", side_effect=["a", CommitOutcomeUnknownError()]) as send,
    ):
        for key in "abcd":
            box.record(opened(box, "run-" + key), key, 3300000)
        for state in ("CONFIRMED", "CONFLICT", "UNRESOLVED"):
            assert box.sync_one(online=True) == state
            clock.return_value += 1
        assert send.call_count == 2
        counts = box.counts()
        assert counts.unsent == counts.confirmed == counts.conflicting == counts.unresolved == 1
        assert counts.pending + counts.confirmed + counts.conflicting == 4
        clock.return_value += RETENTION_S
        assert box.purge_confirmed() == 1
        assert box.outstanding_keys() == ("b", "c", "d")
