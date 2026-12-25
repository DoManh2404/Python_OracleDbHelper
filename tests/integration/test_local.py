import math
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from runpy import run_path
from time import perf_counter

import oracledb
import pytest

from oracle_db_helper import IntegrityError, OracleConfig, OracleDbHelper, Out, RowStream

pytestmark = pytest.mark.integration


def test_crud_returning_lob(db: OracleDbHelper) -> None:
    amount = Decimal("12345678901234567890.12345678")
    with db.transaction() as tx:
        result = tx.execute(
            "insert into samples values (:id,:v,:txt,:b) returning id into :res",
            {"id": 10, "v": amount, "txt": "測試😀", "b": b"\xff\x00", "res": Out(int)},
        )
    assert result.outputs == {"res": 10}
    with db.session() as session:
        assert session.query_one("select val,txt,rawval from samples where id=10") == (
            amount,
            "測試😀",
            b"\xff\x00",
        )
    with db.transaction() as tx:
        assert tx.execute("update samples set val=0 where id=10").rowcount == 1
        assert tx.execute("delete from samples where id=10").rowcount == 1


def test_batch_savepoint_and_rollback(db: OracleDbHelper) -> None:
    sql = "insert into samples (id) values (:i)"
    with pytest.raises(ValueError, match="rollback"), db.transaction() as tx:
        tx.execute_many(sql, [{"i": i} for i in (21, 22)], batch_size=1)
        tx.savepoint("mark1")
        tx.execute(sql, {"i": 23})
        tx.rollback_to("mark1")
        assert tx.scalar("select count(*) from samples where id between 21 and 23") == 2
        raise ValueError("rollback")
    with db.session() as session:
        assert session.scalar("select count(*) from samples where id between 21 and 23") == 0


def test_routines_and_ref_cursors(db: OracleDbHelper) -> None:
    with db.transaction() as tx:
        tx.execute("insert into samples(id,val) values (30, 42)")
        report = tx.call_procedure("list_samples", {"p_rows": Out(oracledb.DB_TYPE_CURSOR)})
        rows = report.outputs["p_rows"]
        assert isinstance(rows, RowStream)
        assert (30, 42) in list(rows)
        total = tx.call_function("get_samples", oracledb.DB_TYPE_CURSOR).value
        assert isinstance(total, RowStream) and next(total) == (
            tx.scalar("select count(*) from samples"),
        )


def test_local_concurrency(db: OracleDbHelper) -> None:
    def read(_: int) -> float:
        start = perf_counter()
        with db.session() as session:
            assert session.scalar("select 1 from dual") == 1
        return (perf_counter() - start) * 1000

    assert db.health_check().healthy
    for workers in (1, 2, 4):
        before = db.pool_stats()
        start = perf_counter()
        with ThreadPoolExecutor(workers) as executor:
            durations = sorted(executor.map(read, range(48)))
        elapsed = perf_counter() - start
        after = db.pool_stats()
        assert after.busy == 0 and after.opened <= after.maximum
        print(
            f"workers={workers} requests=48 p50={durations[23]:.2f}ms "
            f"p95={durations[math.ceil(0.95 * 48) - 1]:.2f}ms rate={48 / elapsed:.1f}/s "
            f"opened={before.opened}->{after.opened} busy={before.busy}->{after.busy}"
        )
    with db.session(), db.session():
        assert db.health_check().reason == "pool_timeout"
    assert db.health_check().healthy and db.pool_stats().busy == 0


def test_station_example(db: OracleDbHelper) -> None:
    example = run_path(str(Path(__file__).resolve().parents[2] / "examples" / "mes.py"))
    assert example["check_connection"](db)
    example["record_measurement"](db, 1001, Decimal("3.32"))
    with db.session() as session:
        assert session.scalar("select voltage from station_events where event_id=1001") == Decimal(
            "3.32"
        )
        assert session.scalar("select count(*) from station_log where event_id=1001") == 1


def test_second_write_failure_rolls_back_first(db: OracleDbHelper) -> None:
    sql = "insert into samples (id) values (:id)"
    sid = "select sys_context('USERENV', 'SID') from dual"
    binds = {"id": 3101}
    # Hold the observer lease throughout so the pool cannot reuse the writer.
    with db.session() as observer:
        observer_sid = observer.scalar(sid)
        with pytest.raises(IntegrityError) as failure, db.transaction() as tx:
            assert tx.scalar(sid) != observer_sid
            assert tx.execute(sql, binds).rowcount == 1
            db.execute(sql, binds)
        assert failure.value.code == "ORA-00001"
        assert observer.scalar("select count(*) from samples where id=:id", binds) == 0
    assert db.pool_stats().busy == 0


def test_application_can_reject_partial_batch(db: OracleDbHelper) -> None:
    sql = "insert into samples (id) values (:id)"
    with pytest.raises(ValueError, match="reject batch"), db.transaction() as tx:
        result = tx.execute_many(sql, [{"id": 3102}, {"id": 3102}], allow_partial=True)
        assert result.rowcount == 1 and result.errors[0].index == 1
        raise ValueError("reject batch")
    with db.session() as session:
        assert session.scalar("select count(*) from samples where id=:id", {"id": 3102}) == 0


def test_interleaved_generators_commit_only_b(
    db: OracleDbHelper, local_config: OracleConfig
) -> None:
    sql = "insert into samples (id) values (:id)"
    ids = {"a1": 3201, "a2": 3202, "b1": 3203}

    def write(product: str) -> Generator[None, None, None]:
        with db.transaction() as tx:
            tx.execute(sql, {"id": ids[product + "1"]})
            yield
            if product == "a":
                tx.execute_many(sql, [{"id": ids["a2"]}])
                yield
                raise ValueError("reject A")

    with closing(write("a")) as a, closing(write("b")) as b:
        next(a)
        next(b)
        assert db.pool_stats().busy == 2
        next(a)
        with pytest.raises(StopIteration):
            next(b)
        assert db.pool_stats().busy == 1
        with pytest.raises(ValueError, match="reject A"):
            next(a)
    assert db.pool_stats().busy == 0

    # A standalone observer cannot reuse either writer's pooled session.
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as observer,
        observer.cursor() as cursor,
    ):
        cursor.execute("select id from samples where id in (:a1, :a2, :b1)", ids)
        assert cursor.fetchall() == [(ids["b1"],)]
