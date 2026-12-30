"""Station, API and independent database views of synthetic measurements."""

from dataclasses import replace
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch

import oracledb
import pytest

from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_outbox import Outbox
from extras.mes.examples.mes_runs import Conflict, Start
from extras.mes.examples.mes_station import (
    STATION_SCHEMA,
    UNIT,
    VERSION,
    Cycle,
    Reading,
    StationRuns,
)
from oracle_db_helper import OracleConfig, OracleDbHelper

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", autouse=True)
def station_schema(local_config: OracleConfig) -> None:
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute(STATION_SCHEMA)


@pytest.fixture
def runs(db: OracleDbHelper) -> StationRuns:
    return StationRuns(
        db,
        "TEST-A",
        "R1",
        "VOLTAGE",
        "local",
        allow_retest=True,
        authorized=lambda: True,
        serials=frozenset({"D16-A", "D16-B", "D16-C", "D16-D", "D16-E"}),
    )


def observe(config: OracleConfig, cycle: Cycle, current: str, state: str) -> None:
    """Verify one historical run and the current product through a standalone reader."""
    with (
        oracledb.connect(user=config.user, password=config.password, dsn=config.dsn) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute(
            """select s.sn,s.station,s.route_id,s.step_id,s.start_request_id,s.previous_run_id,
                      p.run_id,p.status,m.rule_version,m.unit,r.result_request_id,r.verdict,
                      d.voltage_uv,case when s.started_at<=m.expires_at and
                      (r.run_id is null or r.recorded_at between s.started_at and m.expires_at)
                      then 1 else 0 end
               from mes_runs s join mes_station_rules m on s.run_id=m.run_id
               join mes_products p on p.route_id=s.route_id and p.step_id=s.step_id and p.sn=s.sn
               left join mes_results r on r.run_id=s.run_id
               left join mes_details d on d.run_id=s.run_id where s.run_id=:rid""",
            {"rid": cycle.run_id},
        )
        reading = cycle.reading
        receipt = (
            (reading.result_request_id, reading.verdict, reading.voltage_uv)
            if reading
            else (None, None, None)
        )
        assert cursor.fetchall() == [
            (
                cycle.scan.sn,
                "TEST-A",
                "R1",
                "VOLTAGE",
                cycle.scan.start_request_id,
                cycle.scan.previous_run_id,
                current,
                state,
                VERSION,
                UNIT,
                *receipt,
                1,
            )
        ]


def test_history(runs: StationRuns, local_config: OracleConfig) -> None:
    api = Monitor(runs)
    previous = None
    history: list[Cycle] = []
    for index, (uv, outcome) in enumerate(
        [(3100000, "FAIL"), (3300000, "PASS"), (3400001, "FAIL")]
    ):
        cycle = Cycle(api, Start(f"a-{index}", "D16-A", previous))
        assert cycle.run_id and "MES  READY" in cycle.display()
        assert runs.db.pool_stats().busy == 0
        observe(local_config, cycle, cycle.run_id, "OPEN")
        for old in history:
            assert not old.can_advance()
        cycle.submit(f"receipt-a-{index}", uv)
        print(f"D16-A-{index}", cycle.display())
        assert cycle.reading and cycle.reading.verdict == outcome and cycle.state == "SAVED"
        assert cycle.can_advance() == (outcome == "PASS")
        assert runs.lookup_result(cycle.reading) == cycle.reading.result_request_id
        history.append(cycle)
        previous = cycle.run_id
        for old in history:
            observe(local_config, old, previous, outcome)
        assert Cycle(api, cycle.scan).state == "REJECTED"
        assert runs.db.pool_stats().busy == 0
    denied = Monitor(replace(runs, allow_retest=False))
    assert Cycle(denied, Start("a-denied", "D16-A", previous)).state == "REJECTED"
    assert api.counts()["finalize_new"] == 3
    assert previous
    for old in history:
        observe(local_config, old, previous, "FAIL")


def test_authorization_and_payload(runs: StationRuns, local_config: OracleConfig) -> None:
    scan = Start("start-b", "D16-B")
    for scope in (
        replace(runs, route_id="R2"),
        replace(runs, step_id="PACK"),
        replace(runs, authorized=lambda: False),
    ):
        assert Cycle(Monitor(scope), scan).state == "REJECTED"
    assert Cycle(Monitor(runs), Start("bad-sn", "unknown")).state == "REJECTED"
    b = Cycle(Monitor(runs), scan)
    c = Cycle(Monitor(runs), Start("start-c", "D16-C"))
    assert b.run_id and c.run_id
    good = Reading("result-b", b.run_id, "PASS", 3300000, "start-b", "D16-B", VERSION, UNIT)
    for invalid in (
        replace(good, unit="V"),
        replace(good, rule_version="v0"),
        replace(good, verdict="FAIL"),
        replace(good, run_id=c.run_id),
        replace(good, sn="D16-C"),
        replace(good, start_request_id="start-c"),
    ):
        with pytest.raises(Conflict):
            runs.finalize(invalid)
    calls = iter([True, False])
    with pytest.raises(PermissionError):
        replace(runs, authorized=lambda: next(calls)).finalize(good)
    with pytest.raises(Conflict):
        replace(runs, station="OTHER").finalize(good)
    b.submit("missing", None)
    print("D16-B", b.display())
    assert b.state == "REJECTED" and not b.can_advance()
    observe(local_config, b, b.run_id, "OPEN")
    observe(local_config, c, c.run_id, "OPEN")
    with runs.db.transaction() as tx:
        tx.execute(
            "update mes_station_rules set expires_at=systimestamp-interval '1' second "
            "where run_id=:rid",
            {"rid": c.run_id},
        )
    c.submit("expired", 3300000)
    print("D16-C", c.display())
    assert c.state == "REJECTED" and not c.can_advance()
    assert c.reading and runs.lookup_result(c.reading) is None
    assert Cycle(Monitor(runs), c.scan).state == "REJECTED"
    with runs.db.session() as session:
        assert (
            session.scalar("select status from mes_products where run_id=:rid", {"rid": c.run_id})
            == "OPEN"
        )
    assert runs.db.pool_stats().busy == 0


def test_lost_responses(runs: StationRuns, local_config: OracleConfig) -> None:
    enabled = True
    api = Monitor(replace(runs, authorized=lambda: enabled))
    scan = Start("start-d", "D16-D")
    start, submit = api.start, api.finalize

    def lose_start(request: Start) -> str:
        start(request)
        raise TimeoutError

    def lose_result(request: Reading) -> str:
        submit(request)
        raise ConnectionResetError

    with patch.object(api, "start", side_effect=lose_start) as opened:
        cycle = Cycle(api, scan)
        assert "MES  PENDING" in cycle.display() and cycle.run_id is None
        cycle.reconcile()
        opened.assert_called_once()
    assert cycle.run_id and runs.db.pool_stats().busy == 0
    with patch.object(api, "finalize", side_effect=lose_result) as writes:
        cycle.submit("result-d", 3300000)
        print("D16-D-lost", cycle.display())
        assert "MES  PENDING" in cycle.display() and not cycle.can_advance()
        observe(local_config, cycle, cycle.run_id, "PASS")
        with patch.object(runs.db, "transaction", side_effect=AssertionError("Write replay")):
            with patch.object(api, "reconcile", side_effect=ConnectionRefusedError()):
                for _ in range(2):
                    cycle.reconcile()
                    assert "MES  PENDING" in cycle.display() and not cycle.can_advance()
            cycle.reconcile()
        writes.assert_called_once()
    print("D16-D-found", cycle.display())
    assert cycle.state == "SAVED" and cycle.can_advance()
    with patch.object(StationRuns, "lookup_result", side_effect=ConnectionResetError()):
        assert "Station  HOLD" in cycle.display()
    enabled = False
    assert not cycle.can_advance()
    assert cycle.reading
    assert runs.lookup_result(cycle.reading) == "result-d"
    with pytest.raises(Conflict):
        runs.lookup_result(replace(cycle.reading, sn="D16-A"))
    observe(local_config, cycle, cycle.run_id, "PASS")
    assert api.counts()["reconciled"] == 2 and api.counts()["finalize_new"] == 1
    assert runs.db.pool_stats().busy == 0


def test_offline_recovery(runs: StationRuns, local_config: OracleConfig, tmp_path: Path) -> None:
    """Replay only reads after an interrupted submission or missing confirmation."""
    server = replace(runs, serials=frozenset({"D17-A", "D17-B", "D17-C"}))
    api = Monitor(server)
    path = tmp_path / "outbox.sqlite"
    box = Outbox.provision(path, api)
    cycles = []
    for index, sn in enumerate(sorted(server.serials)):
        cycle = box.scan(Start(f"offline-start-{index}", sn), online=True)
        assert cycle.run_id and runs.db.pool_stats().busy == 0
        box.record(cycle, f"offline-result-{index}", 3300000)
        assert box.sync_one(online=False) is None
        assert not box.can_advance(f"offline-result-{index}", cycle.run_id, online=False)
        cycles.append(cycle)
    assert box.counts().unsent == 3
    restored = Outbox(path, Monitor(server))
    began = monotonic()
    # One ordinary application lease stays available while the other pool slot syncs.
    with server.db.session() as active:
        for n in range(3):
            if n:
                sleep(1.02)
            assert restored.sync_one(online=True) == "CONFIRMED"
            assert active.scalar("select 1 from dual") == 1
            stats = server.db.pool_stats()
            assert stats.busy == 1 and stats.opened <= stats.maximum == 2
    print(f"DEV-017 cleared=3 elapsed_s={monotonic() - began:.3f}")
    assert restored.counts().confirmed == 3 and restored.counts().pending == 0
    for cycle in cycles:
        assert cycle.run_id
        observe(local_config, cycle, cycle.run_id, "PASS")
    assert server.db.pool_stats().busy == 0


@pytest.mark.parametrize("committed", [True, False])
def test_interrupted_dispatch(
    runs: StationRuns, local_config: OracleConfig, tmp_path: Path, committed: bool
) -> None:
    server = replace(runs, serials=frozenset({"D17-LOST", "D17-UNSURE"}))
    path = tmp_path / "outbox.sqlite"
    api = Monitor(server)
    box = Outbox.provision(path, api)
    sn = "D17-LOST" if committed else "D17-UNSURE"
    cycle = box.scan(Start("start-" + sn, sn), online=True)
    key = "result-" + sn
    assert cycle.run_id
    box.record(cycle, key, 3300000)
    send = api.finalize

    def interrupt(reading: Reading) -> str:
        if committed:
            send(reading)
        raise SystemExit

    with (
        patch.object(api, "finalize", side_effect=interrupt) as dispatch,
        pytest.raises(SystemExit),
    ):
        box.sync_one(online=True)
    dispatch.assert_called_once()
    recovered = Outbox(path, Monitor(server))
    assert recovered.status(key) == "UNRESOLVED"
    assert not recovered.can_advance(key, cycle.run_id, online=True)
    sleep(1.02)
    with patch.object(server.db, "transaction", side_effect=AssertionError("Unexpected write")):
        assert recovered.sync_one(online=True) == ("CONFIRMED" if committed else "UNRESOLVED")
        assert recovered.can_advance(key, cycle.run_id, online=True) is committed
    if committed:
        observe(local_config, cycle, cycle.run_id, "PASS")
    else:
        with (
            oracledb.connect(
                user=local_config.user, password=local_config.password, dsn=local_config.dsn
            ) as conn,
            conn.cursor() as cursor,
        ):
            cursor.execute(
                """select p.status, count(r.run_id) from mes_products p
                            left join mes_results r on r.run_id=p.run_id
                            where p.run_id=:rid group by p.status""",
                {"rid": cycle.run_id},
            )
            assert cursor.fetchall() == [("OPEN", 0)]
    assert server.db.pool_stats().busy == 0


def test_station_handoff(runs: StationRuns, local_config: OracleConfig, tmp_path: Path) -> None:
    """Recover a durable PASS, then invalidate its gate when a retest opens."""
    enabled = True
    station = replace(runs, authorized=lambda: enabled)
    api = Monitor(station)
    path = tmp_path / "station queue.sqlite"
    box = Outbox.provision(path, api)
    scan = Start("start-e", "D16-E")
    with pytest.raises(Conflict):
        box.scan(scan, online=False)
    assert api.counts()["start_requests"] == 0
    first = box.scan(scan, online=True)
    assert first.run_id and runs.db.pool_stats().busy == 0
    observe(local_config, first, first.run_id, "OPEN")
    key = "result-e"
    box.record(first, key, 3200000)
    assert first.reading and first.reading.verdict == "PASS"
    assert box.sync_one(online=False) is None and box.status(key) == "UNSENT"
    assert not box.can_advance(key, first.run_id, online=True)
    print("D16-E", first.display())

    send = api.finalize

    def lose_reply(reading: Reading) -> str:
        send(reading)
        raise TimeoutError

    with patch.object(api, "finalize", side_effect=lose_reply) as dispatch:
        assert box.sync_one(online=True) == "UNRESOLVED"
        dispatch.assert_called_once_with(first.reading)
    assert api.counts()["finalize_new"] == 1
    observe(local_config, first, first.run_id, "PASS")
    restored = Outbox(path, Monitor(station))
    assert not restored.can_advance(key, first.run_id, online=True)
    print("D16-E PASS UNRESOLVED HOLD")
    sleep(1.02)
    with patch.object(runs.db, "transaction", side_effect=AssertionError("Write replay")):
        assert restored.sync_one(online=True) == "CONFIRMED"
        assert not restored.can_advance(key, first.run_id, online=False)
        assert restored.can_advance(key, first.run_id, online=True)
        enabled = False
        assert not restored.can_advance(key, first.run_id, online=True)
        enabled = True
    print("D16-E PASS CONFIRMED ADVANCE online, HOLD offline or denied")

    retest = restored.scan(Start("retest-e", "D16-E", first.run_id), online=True)
    assert retest.run_id and retest.run_id != first.run_id
    assert runs.db.pool_stats().busy == 0
    observe(local_config, first, retest.run_id, "OPEN")
    observe(local_config, retest, retest.run_id, "OPEN")
    assert not restored.can_advance(key, first.run_id, online=True)
    second_key = "retest-result-e"
    restored.record(retest, second_key, 3199999)
    assert retest.reading and retest.reading.verdict == "FAIL"
    sleep(1.02)
    assert restored.sync_one(online=True) == "CONFIRMED"
    assert restored.counts().confirmed == 2 and restored.counts().pending == 0
    assert not restored.can_advance(second_key, retest.run_id, online=True)
    assert not restored.can_advance(key, first.run_id, online=True)
    for cycle in (first, retest):
        observe(local_config, cycle, retest.run_id, "FAIL")
    assert runs.db.pool_stats().busy == 0
    print("D16-E retest FAIL CONFIRMED HOLD, previous PASS HOLD")
