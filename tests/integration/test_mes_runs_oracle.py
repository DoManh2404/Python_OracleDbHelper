"""Concurrent MES writers and independent Oracle observations on the disposable schema."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from unittest.mock import patch

import oracledb
import pytest

from examples.mes_runs import Conflict, MesRuns, Result, Start
from oracle_db_helper import IntegrityError, OracleConfig, OracleDbHelper, Transaction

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
    client = MesRuns(db, "A", "R", "S")
    rid = client.start(Start("start-6", "SN-6"))
    request = Result("result-6", rid, "PASS", 3200000)
    # Make the second statement violate Oracle's NOT NULL constraint.
    execute = Transaction.execute

    def fail_detail(tx: Transaction, sql: str, binds: dict[str, object]) -> object:
        if "insert into mes_details" in sql:
            binds = {**binds, "uv": None}
        return execute(tx, sql, binds)

    with patch.object(Transaction, "execute", fail_detail), pytest.raises(IntegrityError) as error:
        client.finalize(request)
    assert error.value.code == "ORA-01400"
    assert observe(local_config, rid) == ("OPEN", 0, 0)
    assert client.lookup_result(request) is None
    assert db.pool_stats().busy == 0
