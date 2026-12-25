from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

import oracledb
import pytest

from oracle_db_helper import (
    BindError,
    Column,
    ExecutionError,
    NoDataError,
    OracleConfig,
    OracleDbHelper,
    SessionClosedError,
    ThreadOwnershipError,
)


@pytest.fixture
def database() -> Iterator[tuple[OracleDbHelper, Mock, Mock]]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        helper = OracleDbHelper(
            {"test": OracleConfig(user="app", password="fixture", dsn="localhost:1521/local")}
        )
        pool = create.return_value
        cursor = pool.acquire.return_value.cursor.return_value
        cursor.description = [SimpleNamespace(name="V", type_code=oracledb.DB_TYPE_NUMBER)] * 2
        yield helper, pool, cursor
        helper.close(0)


def test_rows_and_binds(database: tuple[OracleDbHelper, Mock, Mock]) -> None:
    helper, pool, cursor = database
    sql = "/* report */ WITH q AS (SELECT :value v FROM dual) SELECT v, v FROM q"
    binds = {"value": 7}
    cursor.fetchall.return_value = [(7, 7)]
    with helper.session() as session:
        result = session.query(sql, binds)
        cursor.execute.assert_called_once_with(sql, binds)
        assert result.columns == (Column("V", oracledb.DB_TYPE_NUMBER),) * 2
        assert result.rows == ((7, 7),)
        cursor.close.assert_called_once()
        pool.release.assert_not_called()
    pool.release.assert_called_once()


def test_empty_and_null(database: tuple[OracleDbHelper, Mock, Mock]) -> None:
    helper, _, cursor = database
    sql = "select value from t"
    cursor.fetchall.return_value = []
    cursor.fetchone.side_effect = [None, (None,), (None,), None, (3,)]
    with helper.session() as session:
        result = session.query(sql)
        assert result.rows == ()
        assert result.columns == (Column("V", oracledb.DB_TYPE_NUMBER),) * 2
        assert session.query_one(sql) is None
        assert session.query_one(sql) == (None,)
        assert session.query_scalar(sql) is None
        with pytest.raises(NoDataError):
            session.scalar(sql)
        assert session.scalar(sql) == 3
    assert cursor.close.call_count == 6


@pytest.mark.parametrize("stage", ["create", "execute", "fetch", "close"])
def test_query_failure_cleanup(database: tuple[OracleDbHelper, Mock, Mock], stage: str) -> None:
    helper, pool, cursor = database
    failure = oracledb.Error("driver failure")
    targets = {
        "create": pool.acquire.return_value.cursor,
        "execute": cursor.execute,
        "fetch": cursor.fetchall,
        "close": cursor.close,
    }
    targets[stage].side_effect = failure
    if stage == "fetch":
        cursor.close.side_effect = oracledb.Error("cleanup")
    with pytest.raises(ExecutionError) as caught, helper.session() as session:
        session.query("select 1 from dual")
    assert caught.value.__cause__ is failure
    assert cursor.close.call_count == int(stage != "create")
    pool.release.assert_called_once()


def test_thread_scope_and_invalid_input(database: tuple[OracleDbHelper, Mock, Mock]) -> None:
    helper, pool, _ = database
    with helper.session() as session:
        with ThreadPoolExecutor(1) as ex, pytest.raises(ThreadOwnershipError):
            ex.submit(session.query, "select 1 from dual").result(timeout=3)
        with pytest.raises(BindError):
            session.query("select :x from dual", {":x": 1})
        with pytest.raises(ExecutionError):
            session.query("-- SELECT dummy\nDELETE FROM t")
    with pytest.raises(SessionClosedError):
        session.query("select 1 from dual")
    pool.acquire.return_value.cursor.assert_not_called()


def test_query_rejects_live_oracle_handle(database: tuple[OracleDbHelper, Mock, Mock]) -> None:
    helper, pool, cursor = database
    cursor.fetchone.return_value = (Mock(spec=oracledb.LOB),)
    with pytest.raises(ExecutionError, match="connection-bound"), helper.session() as session:
        session.query_scalar("select payload from t")
    cursor.close.assert_called_once()
    pool.release.assert_called_once()


def test_mapped_numbers_and_dates(database: tuple[OracleDbHelper, Mock, Mock]) -> None:
    from datetime import datetime, timezone
    from decimal import Decimal

    helper, _, cursor = database
    number = Decimal("123456789012345678901234567890.00000001")
    timestamp = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    names = ("MEASURE", "RecordedAt", "OPTIONAL")
    cursor.description = [
        SimpleNamespace(name=name, type_code=code)
        for name, code in zip(
            names,
            (oracledb.DB_TYPE_NUMBER, oracledb.DB_TYPE_TIMESTAMP_TZ, oracledb.DB_TYPE_VARCHAR),
            strict=True,
        )
    ]
    cursor.fetchall.return_value = [(number, timestamp, None)]
    with helper.session() as session:
        result = session.query("select a, b, c from measurements")
    assert result.as_dicts() == (dict(zip(names, (number, timestamp, None), strict=True)),)
    cursor.arraysize = 50
    handler = cursor.outputtypehandler
    for scale, precision, expected in [(8, 38, Decimal), (0, 38, int), (-127, 0, Decimal)]:
        handler(
            cursor,
            SimpleNamespace(type_code=oracledb.DB_TYPE_NUMBER, scale=scale, precision=precision),
        )
        cursor.var.assert_called_with(expected, arraysize=50)
    assert handler(cursor, cursor.description[1]) is None
    cursor.fetchall.return_value = []
    with helper.session() as session:
        assert session.query("select a, b, c from measurements").as_dicts() == ()


def test_duplicate_dict_keys_rejected_even_when_empty(
    database: tuple[OracleDbHelper, Mock, Mock],
) -> None:
    helper, _, cursor = database
    with helper.session() as session:
        for rows in ([], [(1, 2)]):
            cursor.fetchall.return_value = rows
            result = session.query("select a.id, b.id from a, b")
            assert result.rows == tuple(rows)
            with pytest.raises(ValueError, match="unique"):
                result.as_dicts()
