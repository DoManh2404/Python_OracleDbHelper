"""Explicit TASK-00 exploration only. See extras/mes/docs/MES_LOAD.md."""

import json
import os
import resource
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from math import ceil
from pathlib import Path
from threading import Event
from time import monotonic, process_time, sleep

import oracledb
import pytest

from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_outbox import Outbox
from extras.mes.examples.mes_runs import Start
from extras.mes.examples.mes_station import (
    STATION_SCHEMA,
    UNIT,
    VERSION,
    Reading,
    StationRuns,
    verdict,
)
from oracle_db_helper import OracleConfig, OracleDbHelper

pytestmark = pytest.mark.integration

PHASES = (
    ("baseline", 1, 10, 0.5),
    ("normal", 2, 10, 0.5),
    ("peak", 4, 10, 0.5),
    ("burst", 8, 5, 0.2),
    ("steady", 4, 120, 0.5),
    ("recovery", 1, 10, 0.5),
)
type Row = tuple[str, str, str, str, str, int, str]
type Sample = tuple[float, float, float]


def report(**fields: object) -> None:
    print("LOAD", json.dumps(fields), flush=True)


def latency(samples: list[Sample]) -> dict[str, list[float]]:
    result = {}
    for label, column in zip(
        ("start", "finalize", "lookup"), zip(*samples, strict=True), strict=True
    ):
        values = sorted(column)
        result[label] = [round(1000 * values[ceil(len(values) * p) - 1], 3) for p in (0.95, 0.99)]
    return result


def check(cursor: oracledb.Cursor, expected: list[Row]) -> None:
    cursor.execute(
        """select s.sn,s.station,s.start_request_id,s.run_id,r.result_request_id,
                      d.voltage_uv,r.verdict
                      from mes_runs s join mes_products p on p.run_id=s.run_id and p.sn=s.sn
                      join mes_results r on r.run_id=s.run_id and p.status=r.verdict
                      join mes_details d on d.run_id=s.run_id
                      join mes_station_rules m on m.run_id=s.run_id
                      where s.previous_run_id is null and s.route_id=p.route_id
                      and s.step_id=p.step_id and s.route_id='R1' and s.step_id='VOLTAGE'
                      and m.rule_version=:version and m.unit=:unit
                      and r.recorded_at between s.started_at and m.expires_at""",
        {"version": VERSION, "unit": UNIT},
    )
    matches = sorted(cursor.fetchall()) == sorted(expected)
    cursor.execute("select count(*) from mes_runs")
    assert matches and cursor.fetchone() == (len(expected),), "Independent reconciliation failed"


def phase(
    db: OracleDbHelper,
    usage: Callable[[], tuple[int, int, int]],
    expected: list[Row],
    path: Path,
    maximum: int,
    name: str,
    stations: int,
    waves: int,
    period: float,
) -> None:
    def api_for(station: str, serials: list[str]) -> Monitor:
        return Monitor(
            StationRuns(
                db,
                station,
                "R1",
                "VOLTAGE",
                "local",
                authorized=lambda: True,
                serials=frozenset(serials),
            )
        )

    stop = Event()
    if name == "steady":
        queue = [f"q{i}" for i in range(6)]
        box = Outbox.provision(path, api_for("offline", queue))
        for sn in queue:
            cycle = box.scan(Start("s" + sn, sn), online=True)
            assert cycle.run_id
            box.record(cycle, "r" + sn, 3300000)
            expected.append((sn, "offline", "s" + sn, cycle.run_id, "r" + sn, 3300000, "PASS"))
        assert box.sync_one(online=False) is None and box.counts().pending == 6

    def drain() -> None:
        for i in range(7):
            if stop.wait(max(0, begin + i * 1.02 - monotonic())):
                return
            counts = box.counts()
            report(
                queue=counts.pending,
                oldest_s=round(counts.oldest_pending_s, 3),
                t=round(monotonic() - begin, 3),
            )
            if i < 6:
                assert box.sync_one(online=True) == "CONFIRMED"
                if i == 5:
                    report(drained_s=round(monotonic() - begin, 3))
        assert counts.confirmed == 6

    def run(index: int) -> tuple[list[Row], list[Sample]]:
        station = f"A{index}"
        serials = [f"{name}-{index}-{i}" for i in range(waves)]
        api = api_for(station, serials)
        rows: list[Row] = []
        times: list[Sample] = []
        try:
            for i, sn in enumerate(serials):
                if stop.wait(max(0, begin + i * period - monotonic())):
                    break
                uv = 3100000 if i % 10 == 0 else 3300000
                scan = Start("s" + sn, sn)
                a = monotonic()
                rid = api.start(scan)
                b = monotonic()
                reading = Reading(
                    "r" + sn, rid, verdict(uv), uv, scan.start_request_id, sn, VERSION, UNIT
                )
                c = monotonic()
                receipt = api.finalize(reading)
                d = monotonic()
                found = api.reconcile(reading, since=d)
                e = monotonic()
                assert receipt == found == "r" + sn
                assert e <= begin + waves * period
                times.append((b - a, d - c, e - d))
                rows.append(
                    (sn, station, "s" + sn, rid, "r" + sn, uv, "FAIL" if i % 10 == 0 else "PASS")
                )
        except Exception as exc:
            stop.set()
            report(phase=name, error=type(exc).__name__, completed=len(rows))
            raise
        counts = api.counts()
        assert counts["start_new"] == counts["finalize_new"] == counts["reconciled"] == waves
        return rows, times

    def resources() -> None:
        sessions, cursors, pga = usage()
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_mb = rss / (1048576 if sys.platform == "darwin" else 1024)
        stats = db.pool_stats("local")
        report(
            phase=name,
            t=round(monotonic() - begin, 3),
            sessions=sessions,
            cursors=cursors,
            pga_mib=round(pga / 1048576, 2),
            rss_mib=round(rss_mb, 2),
            opened=stats.opened,
            cpu_s=round(process_time() - cpu, 3),
        )
        assert 1 <= sessions <= maximum + 1 and cursors <= 400
        assert pga <= 256 * 1048576 and rss_mb <= 512
        assert stats.maximum == maximum and stats.opened <= maximum

    duration = waves * period
    begin = monotonic() + 0.1
    cpu = process_time()
    peak = 0
    with ThreadPoolExecutor(max_workers=stations + 1) as executor:
        workers = [executor.submit(run, i) for i in range(stations)]
        sync = executor.submit(drain) if name == "steady" else None
        next_sample = begin + 5
        try:
            while monotonic() < begin + duration and not stop.is_set():
                if sync and sync.done():
                    sync.result()
                peak = max(peak, db.pool_stats("local").busy)
                if monotonic() >= next_sample and next_sample < begin + duration:
                    resources()
                    next_sample += 5
                sleep(0.005)
            results = [worker.result() for worker in workers]
            if sync:
                sync.result()
        finally:
            stop.set()
    assert db.pool_stats("local").busy == 0
    health = db.health_check("local")
    assert health.healthy and db.pool_stats("local").busy == 0
    report(
        phase=name,
        ready_after_ms=round((monotonic() - begin - duration) * 1000, 3),
        busy_peak=peak,
        busy_end=0,
        cpu_pct=round(100 * (process_time() - cpu) / duration, 2),
    )
    resources()
    for rows, _ in results:
        expected.extend(rows)
    window = 10 if name == "steady" else waves
    for offset in range(0, waves, window):
        data = [v for _, times in results for v in times[offset : offset + window]]
        report(phase=name, from_s=offset * period, n=len(data), ms=latency(data))
    if name == "steady":
        report(
            phase=name,
            total=stations * waves,
            ms=latency([v for _, times in results for v in times]),
        )


def test_load(
    local_config: OracleConfig, oracle_usage: Callable[[], tuple[int, int, int]], tmp_path: Path
) -> None:
    maximum = int(os.environ["MES_POOL_MAX"])
    assert maximum in (2, 3)
    expected: list[Row] = []
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as observer,
        observer.cursor() as cursor,
    ):
        cursor.execute(STATION_SCHEMA)
        db = OracleDbHelper({"local": replace(local_config, pool_max=maximum)})
        try:
            for stage in PHASES:
                report(pool=maximum, begin=stage[0])
                phase(db, oracle_usage, expected, tmp_path / "load.sqlite", maximum, *stage)
                check(cursor, expected)
                report(verified=len(expected), business_fail=sum(r[-1] == "FAIL" for r in expected))
        finally:
            db.close()
