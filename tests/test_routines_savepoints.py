from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import Mock, call, patch

import oracledb
import pytest

from oracle_db_helper import (
    BindError,
    CallResult,
    ExecutionError,
    InOut,
    OracleConfig,
    OracleDbHelper,
    Out,
    SessionClosedError,
    ThreadOwnershipError,
    TransactionError,
    TypedIn,
)


@pytest.fixture
def db() -> Iterator[tuple[OracleDbHelper, Mock, Mock, Mock]]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        helper = OracleDbHelper(
            {"mes": OracleConfig(user="fixture", password="fixture", dsn="localhost:1521/local")}
        )
        pool = create.return_value
        conn = pool.acquire.return_value
        cur = conn.cursor.return_value
        conn.transaction_in_progress = False
        yield helper, pool, conn, cur
        helper.close(0)


def test_partial_rollback_keeps_outer_transaction(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, conn, cur = db
    sql = "insert into t values (:x)"
    with helper.transaction() as tx:
        tx.execute(sql, {"x": 1})
        tx.savepoint("sample1")
        tx.execute(sql, {"x": 2})
        tx.savepoint("sample2")
        tx.rollback_to("sample1")
        tx.execute(sql, {"x": 3})
        tx.rollback_to("sample1")
        conn.commit.assert_not_called()
        conn.rollback.assert_not_called()
    assert cur.execute.call_args_list == [
        call(sql, {"x": 1}),
        call("SAVEPOINT sample1"),
        call(sql, {"x": 2}),
        call("SAVEPOINT sample2"),
        call("ROLLBACK TO SAVEPOINT sample1"),
        call(sql, {"x": 3}),
        call("ROLLBACK TO SAVEPOINT sample1"),
    ]
    pool.acquire.assert_called_once()
    conn.commit.assert_called_once()


def test_inner_helper_scope_has_independent_lease(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, outer, _ = db
    inner = Mock()
    inner.transaction_in_progress = False
    pool.acquire.side_effect = [outer, inner]
    with helper.transaction() as a:
        a.savepoint("mark1")
        with helper.transaction() as b:
            b.savepoint("mark1")
        outer.commit.assert_not_called()
        inner.commit.assert_called_once()
        a.rollback_to("mark1")
    outer.commit.assert_called_once()


@pytest.mark.parametrize("name", ["", "1mark", "t.mark", "name --", '"quoted"', "x;y", "a" * 129])
def test_invalid_mark(db: tuple[OracleDbHelper, Mock, Mock, Mock], name: str) -> None:
    helper, _, conn, _ = db
    with pytest.raises(BindError), helper.transaction() as tx:
        tx.savepoint(name)
    conn.cursor.assert_not_called()
    conn.commit.assert_not_called()


def test_missing_mark_poisons_transaction(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, conn, cur = db
    conn.transaction_in_progress = True
    cur.execute.side_effect = oracledb.DatabaseError("savepoint missing")
    with pytest.raises(TransactionError), helper.transaction() as tx:
        with pytest.raises(ExecutionError):
            tx.rollback_to("later")
        with pytest.raises(TransactionError):
            tx.rollback_to("earlier")
    cur.execute.assert_called_once()
    conn.rollback.assert_called_once()


def test_parameter_directions_and_no_input_mutation(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, conn, cur = db
    typed, out, inout = Mock(), Mock(), Mock()
    cur.var.side_effect = [typed, out, inout]
    out.getvalue.return_value = "PASS"
    inout.getvalue.return_value = Decimal("2.125")
    binds = {
        "p_id": 7,
        "p_limit": TypedIn(None, Decimal),
        "p_status": Out(str, 24),
        "p_value": InOut(Decimal("1.125"), oracledb.DB_TYPE_NUMBER),
    }
    with helper.transaction() as tx:
        result = tx.call_procedure("MES.PKG_TEST.RECORD_RESULT", binds)
        assert result == CallResult(None, {"p_status": "PASS", "p_value": Decimal("2.125")})
        cur.callproc.assert_called_once_with(
            "MES.PKG_TEST.RECORD_RESULT",
            keyword_parameters={"p_id": 7, "p_limit": typed, "p_status": out, "p_value": inout},
        )
        assert cur.var.call_args_list == [
            call(Decimal, size=0),
            call(str, size=24),
            call(Decimal, size=0),
        ]
        typed.setvalue.assert_called_once_with(0, None)
        inout.setvalue.assert_called_once_with(0, Decimal("1.125"))
        out.setvalue.assert_not_called()
        assert binds["p_status"] == Out(str, 24)
        cur.close.assert_called_once()
        conn.commit.assert_not_called()
    pool.acquire.assert_called_once()
    conn.commit.assert_called_once()


@pytest.mark.parametrize(
    ("name", "binds"),
    [
        ("x..f", {}),
        ("x.y.z.f", {}),
        ("f@remote", {}),
        ("p", {"x=>dummy": 1}),
        ("p", {"Arg": 1, "arg": 2}),
        ("p", {"p": Out(str)}),
        ("p", {"p": Out(bytes, 0)}),
        ("p", {"p": InOut(1, int, 2)}),
        ("p", {"p": Out(dict)}),
        ("p", {"p": InOut("too long", str, 3)}),
        ("p", {"p": object()}),
    ],
)
def test_invalid_routine(
    db: tuple[OracleDbHelper, Mock, Mock, Mock], name: str, binds: dict[str, object]
) -> None:
    helper, _, conn, cur = db
    with pytest.raises(BindError), helper.transaction() as tx:
        tx.call_procedure(name, binds)
    cur.callproc.assert_not_called()
    cur.close.assert_called_once()
    conn.commit.assert_not_called()


@pytest.mark.parametrize("value", [None, Decimal("1.00000000000000000000000000007")])
def test_packaged_function_with_out(
    db: tuple[OracleDbHelper, Mock, Mock, Mock], value: object
) -> None:
    helper, _, conn, cur = db
    cur.callfunc.return_value = value
    cur.var.return_value.getvalue.return_value = b"OK"
    with helper.transaction() as tx:
        result = tx.call_function("pkg.measure", oracledb.DB_TYPE_NUMBER, {"p_note": Out(bytes, 4)})
        cur.callfunc.assert_called_once_with(
            "pkg.measure", Decimal, keyword_parameters={"p_note": cur.var.return_value}
        )
        assert result == CallResult(value, {"p_note": b"OK"})
        conn.commit.assert_not_called()
    conn.commit.assert_called_once()


def test_invalid_function_type(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, conn, cur = db
    with pytest.raises(BindError), helper.transaction() as tx:
        tx.call_function("pkg.f", dict)
    cur.callfunc.assert_not_called()
    conn.commit.assert_not_called()


@pytest.mark.parametrize("stage", ["procedure", "function", "out"])
def test_failure_is_preserved_and_never_replayed(
    db: tuple[OracleDbHelper, Mock, Mock, Mock], stage: str
) -> None:
    helper, _, conn, cur = db
    conn.transaction_in_progress = True
    failure = oracledb.DatabaseError()
    target = {
        "procedure": cur.callproc,
        "function": cur.callfunc,
        "out": cur.var.return_value.getvalue,
    }[stage]
    target.side_effect = failure
    with pytest.raises(TransactionError) as outcome, helper.transaction() as tx:
        with pytest.raises(ExecutionError) as caught:
            if stage == "procedure":
                tx.call_procedure("pkg.p")
            else:
                tx.call_function("pkg.f", int, {"p_result": Out(int)})
        assert caught.value.__cause__ is failure
    assert outcome.value.__cause__ is caught.value
    target.assert_called_once()
    cur.close.assert_called_once()
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()


def test_scope_and_thread_ownership(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, _, cur = db
    with helper.session() as session:
        assert not hasattr(session, "call_function")
    with helper.transaction() as tx, ThreadPoolExecutor(1) as ex:
        with pytest.raises(ThreadOwnershipError):
            ex.submit(tx.call_function, "pkg.f", int).result()
    with pytest.raises(SessionClosedError):
        tx.call_procedure("pkg.p")
    cur.callproc.assert_not_called()
    cur.callfunc.assert_not_called()
