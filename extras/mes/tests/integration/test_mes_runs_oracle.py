"""Concurrent MES writers and independent Oracle observations on the disposable schema."""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from threading import Barrier
from time import monotonic, sleep
from unittest.mock import patch

import oracledb
import pytest

from extras.mes.examples.mes_monitor import Monitor
from extras.mes.examples.mes_runs import Conflict, MesRuns, Result, Start
from oracle_db_helper import (
    CommitOutcomeUnknownError,
    IntegrityError,
    OracleConfig,
    OracleDbHelper,
    PostCommitCleanupError,
    Transaction,
)

pytestmark = pytest.mark.integration


def race(first: Callable[[], str], second: Callable[[], str]) -> list[str]:
    gate = Barrier(2)

    def submit(action: Callable[[], str]) -> str:
        gate.wait(timeout=5)
        try:
            return action()
        except Conflict:
            return "conflict"

    with ThreadPoolExecutor(2) as executor:
        return list(executor.map(submit, (first, second)))


def observe(config: OracleConfig, rid: str) -> tuple[object, ...]:
    with (
        oracledb.connect(user=config.user, password=config.password, dsn=config.dsn) as db,
        db.cursor() as cursor,
    ):
        cursor.execute(
            """select status, (select count(*) from mes_results where run_id=:rid),
                      (select count(*) from mes_details where run_id=:rid)
               from mes_products where run_id=:rid""",
            {"rid": rid},
        )
        row = cursor.fetchone()
        assert row is not None
        return tuple(row)


def test_duplicate_and_lost_responses(db: OracleDbHelper, local_config: OracleConfig) -> None:
    a = MesRuns(db, "A", "R", "S")
    b = replace(a)
    start = Start("start-1", "SN-1")
    # Both clients must see an empty lookup before either attempts the insert.
    start_gate = Barrier(2)
    result_gate = Barrier(2)
    read_start, read_result = MesRuns.lookup_start, MesRuns.lookup_result

    def concurrent_start(client: MesRuns, request: Start) -> str | None:
        stored = read_start(client, request)
        if stored is None:
            start_gate.wait(timeout=5)
        return stored

    def concurrent_result(client: MesRuns, request: Result) -> str | None:
        stored = read_result(client, request)
        if stored is None:
            result_gate.wait(timeout=5)
        return stored

    with patch.object(MesRuns, "lookup_start", concurrent_start):
        ids = race(lambda: a.start(start), lambda: b.start(start))
    rid = ids[0]
    assert rid != "conflict" and ids[1] == rid == a.start(start)
    result = Result("result-1", rid, "PASS", 3320000)
    with patch.object(MesRuns, "lookup_result", concurrent_result):
        assert race(lambda: a.finalize(result), lambda: b.finalize(result)) == ["result-1"] * 2
    # Ignore both responses and recover with a new client without any further DML.
    with patch.object(db, "transaction", side_effect=AssertionError("replayed DML")):
        assert b.lookup_start(start) == rid
        assert b.lookup_result(result) == b.finalize(result) == "result-1"
    assert observe(local_config, rid) == ("PASS", 1, 1)
    assert db.pool_stats().busy == 0


def test_competing_stations_and_keys(db: OracleDbHelper, local_config: OracleConfig) -> None:
    a = MesRuns(db, "A", "R", "S")
    b = replace(a, station="B")
    one, two = Start("start-2", "SN-2"), Start("start-3", "SN-2")
    runs = race(lambda: a.start(one), lambda: b.start(two))
    assert runs.count("conflict") == 1
    if runs[0] == "conflict":
        a, b, one, two = b, a, two, one
    rid = a.start(one)
    assert b.lookup_start(one) is None and b.lookup_start(two) is None
    first = Result("result-2", rid, "PASS", 3100000)
    second = Result("result-3", rid, "FAIL", 0)
    with pytest.raises(Conflict):
        b.finalize(first)
    outcomes = race(lambda: a.finalize(first), lambda: a.finalize(second))
    assert outcomes.count("conflict") == 1
    winner = second if outcomes[0] == "conflict" else first
    assert a.lookup_result(winner) == winner.result_request_id
    assert b.lookup_result(winner) is None
    assert observe(local_config, rid) == (winner.verdict, 1, 1)


def test_retest_and_stale_requests(db: OracleDbHelper, local_config: OracleConfig) -> None:
    client = MesRuns(db, "A", "R", "S", allow_retest=True)
    original = Start("start-4", "SN-4")
    rid = client.start(original)
    retest = Start("start-5", original.sn, rid)
    with pytest.raises(Conflict):
        client.start(retest)
    result = Result("result-4", rid, "FAIL", 1200000)
    client.finalize(result)
    with pytest.raises(Conflict):
        client.start(replace(original, sn="SN-X"))
    with pytest.raises(Conflict):
        client.finalize(replace(result, voltage_uv=42))
    with pytest.raises(PermissionError):
        replace(client, allow_retest=False).start(retest)
    new_id = client.start(retest)
    assert new_id != rid
    assert client.finalize(result) == "result-4"
    with pytest.raises(Conflict):
        client.finalize(replace(result, run_id=new_id))
    with pytest.raises(Conflict):
        client.finalize(replace(result, result_request_id="late"))
    assert observe(local_config, new_id) == ("OPEN", 0, 0)
    client.finalize(Result("result-5", new_id, "PASS", 3300000))
    assert observe(local_config, new_id) == ("PASS", 1, 1)
    assert client.lookup_result(result) == "result-4"
    with db.session() as session:
        assert (
            session.scalar(
                "select previous_run_id from mes_runs where run_id=:rid", {"rid": new_id}
            )
            == rid
        )


def test_detail_failure_rolls_back_receipt(db: OracleDbHelper, local_config: OracleConfig) -> None:
    client = MesRuns(db, "A", "R", "S", "local")
    api = Monitor(client)
    rid = api.start(Start("start-6", "SN-6"))
    request = Result("result-6", rid, "PASS", 3200000)
    # Make the second statement violate Oracle's NOT NULL constraint.
    execute = Transaction.execute

    def fail_detail(tx: Transaction, sql: str, binds: dict[str, object]) -> object:
        if "insert into mes_details" in sql:
            binds = {**binds, "uv": None}
        return execute(tx, sql, binds)

    with patch.object(Transaction, "execute", fail_detail), pytest.raises(IntegrityError) as error:
        api.finalize(request)
    assert api.counts()["ORA-01400"] == 1 and api.counts()["finalize_new"] == 0
    assert error.value.code == "ORA-01400"
    assert observe(local_config, rid) == ("OPEN", 0, 0)
    assert client.lookup_result(request) is None
    assert db.pool_stats().busy == 0
    assert api.readiness()[0].healthy
    fresh = api.start(Start("after-detail", "after-detail-scan"))
    api.finalize(Result("after-detail-result", fresh, "PASS", 100))
    assert observe(local_config, fresh) == ("PASS", 1, 1)
    assert db.pool_stats().busy == 0


def test_measured_flow(
    db: OracleDbHelper, local_config: OracleConfig, caplog: pytest.LogCaptureFixture
) -> None:
    api = Monitor(MesRuns(db, "A", "R", "S", "local"))
    scan = Start("trace-start", "private-serial")
    caplog.set_level(logging.DEBUG, logger="oracle_db_helper")
    caplog.set_level(logging.DEBUG, logger="mes.api")
    rid = api.start(scan)
    assert api.start(scan) == rid
    assert db.pool_stats().busy == 0
    result = Result("trace-submission", rid, "PASS", 3278912)
    since = monotonic()
    api.finalize(result)  # Ignore the successful response, then recover by original key.
    assert api.reconcile(result, since=since) == result.result_request_id
    assert api.reconcile(scan, since=since) == rid
    assert api.finalize(result) == result.result_request_id
    with pytest.raises(Conflict):
        api.finalize(replace(result, voltage_uv=1))
    counts = api.counts()
    assert counts["start_requests"] == 2 and counts["finalize_requests"] == 3
    assert counts["start_new"] == counts["finalize_new"] == 1
    assert counts["start_duplicate"] == counts["finalize_duplicate"] == 1
    assert counts["conflicts"] == 1 and counts["reconciled"] == 2
    assert counts["reconciliation_ms_total"] >= 0
    assert observe(local_config, rid) == ("PASS", 1, 1)
    events = [
        vars(record) for record in caplog.records if record.name in ("oracle_db_helper", "mes.api")
    ]
    trace = next(e["correlation_id"] for e in events if e["operation"] == "finalize")
    request = [e for e in events if e["correlation_id"] == trace]
    assert [e["operation"] for e in request] == [
        "acquire",
        "query",
        "acquire",
        "execute",
        "execute",
        "execute",
        "commit",
        "finalize",
    ]
    assert all(e["duration_ms"] >= 0 and e["alias"] == "local" for e in request)
    assert all(e["exc_info"] is None and not e["args"] for e in events)
    for token in (
        scan.sn,
        rid,
        result.result_request_id,
        "3278912",
        "mes_results",
        local_config.dsn,
        local_config.password,
        local_config.user,
    ):
        if token and any(token in v for e in events for v in e.values() if isinstance(v, str)):
            pytest.fail("Sensitive field in operation logs", pytrace=False)
    with (
        patch("oracle_db_helper.telemetry._logger.log", side_effect=OSError()),
        patch.object(logging.getLogger("mes.api"), "info", side_effect=OSError()),
    ):
        new = api.start(Start("sink-start", "sink-scan"))
        api.finalize(Result("sink-receipt", new, "PASS", 10))
    assert observe(local_config, new) == ("PASS", 1, 1)
    assert db.pool_stats().busy == 0


@pytest.mark.parametrize("fault", ["before", "after", "cleanup", "rollback", "cancel"])
def test_recovery(db: OracleDbHelper, local_config: OracleConfig, fault: str) -> None:
    """Control Python driver boundaries, leaving persistence and observation to Oracle."""
    api = Monitor(MesRuns(db, "A", "R", "S", "local"))
    rid = api.start(Start("fault-" + fault, "scan-" + fault))
    request = Result("receipt-" + fault, rid, "PASS", 3300000)
    assert observe(local_config, rid) == ("OPEN", 0, 0)
    commit = oracledb.Connection.commit
    release = oracledb.ConnectionPool.release
    execute = Transaction.execute
    interrupted = RuntimeError("Station cancelled")

    def send(conn: oracledb.Connection) -> None:
        if fault != "before":
            commit(conn)
        if fault in ("before", "after"):
            raise oracledb.DatabaseError()

    def finish(pool: oracledb.ConnectionPool, conn: oracledb.Connection) -> None:
        if fault == "cleanup" and commits.called:
            raise oracledb.Error()
        release(pool, conn)

    def write(tx: Transaction, sql: str, binds: dict[str, object]) -> object:
        changed = execute(tx, sql, binds)
        if fault in ("rollback", "cancel") and "update mes_products" in sql:
            raise interrupted
        return changed

    expected: type[Exception] = CommitOutcomeUnknownError
    if fault == "cleanup":
        expected = PostCommitCleanupError
    if fault in ("rollback", "cancel"):
        expected = RuntimeError
    since = monotonic()
    with ExitStack() as stack:
        commits = stack.enter_context(
            patch.object(oracledb.Connection, "commit", autospec=True, side_effect=send)
        )
        releases = stack.enter_context(
            patch.object(oracledb.ConnectionPool, "release", autospec=True, side_effect=finish)
        )
        drops = stack.enter_context(
            patch.object(
                oracledb.ConnectionPool,
                "drop",
                autospec=True,
                side_effect=oracledb.ConnectionPool.drop,
            )
        )
        rollbacks = stack.enter_context(
            patch.object(
                oracledb.Connection,
                "rollback",
                autospec=True,
                side_effect=oracledb.Error()
                if fault == "rollback"
                else oracledb.Connection.rollback,
            )
        )
        writes = stack.enter_context(
            patch.object(Transaction, "execute", autospec=True, side_effect=write)
        )
        with pytest.raises(expected) as error:
            api.finalize(request)
    assert writes.call_count == 3
    assert commits.call_count == int(fault not in ("rollback", "cancel"))
    assert rollbacks.call_count == int(fault in ("before", "rollback", "cancel"))
    assert releases.call_count == 1 + int(fault in ("cleanup", "cancel"))
    assert drops.call_count == int(fault != "cancel")
    if fault in ("rollback", "cancel"):
        assert error.value is interrupted
        if fault == "rollback":
            assert any("cleanup" in note for note in interrupted.__notes__)
    counts = api.counts()
    assert counts["unknown_commit"] == int(fault in ("before", "after"))
    assert counts["cleanup_failure"] == counts["finalize_new"] == int(fault == "cleanup")
    persisted = fault in ("after", "cleanup")
    # Pool disposal can finish on a background thread after the exception.
    if fault in ("before", "rollback"):
        sleep(1)
    observed = observe(local_config, rid)
    confirmation = api.reconcile(request, since=since)
    assert db.pool_stats().busy == 0 and api.readiness()[0].healthy
    fresh = api.start(Start("new-" + fault, "fresh-" + fault))
    api.finalize(Result("next-" + fault, fresh, "PASS", 123))
    assert observe(local_config, fresh) == ("PASS", 1, 1)
    assert db.pool_stats().busy == 0
    print(f"fault={fault} recovery_ms={(monotonic() - since) * 1000:.1f}")
    assert observed == (("PASS", 1, 1) if persisted else ("OPEN", 0, 0))
    assert confirmation == (request.result_request_id if persisted else None)
