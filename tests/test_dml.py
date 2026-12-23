from collections.abc import Iterator
from types import SimpleNamespace
from unittest.mock import Mock, patch

import oracledb
import pytest

from oracle_db_helper import (
    BatchError,
    BatchRowError,
    BindError,
    CommitOutcomeUnknownError,
    DmlResult,
    ExecutionError,
    OracleConfig,
    OracleDbHelper,
    TransactionError,
)


@pytest.fixture
def db() -> Iterator[tuple[OracleDbHelper, Mock, Mock, Mock]]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        helper = OracleDbHelper(
            {"mes": OracleConfig(user="app", password="fixture", dsn="localhost:1521/local")}
        )
        pool = create.return_value
        conn = pool.acquire.return_value
        cursor = conn.cursor.return_value
        conn.transaction_in_progress = False
        cursor.getbatcherrors.return_value = []
        yield helper, pool, conn, cursor
        helper.close(0)


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO t VALUES (:x)",
        "/* test */ UPDATE t SET a=:x",
        "delete from t where a=:x",
        "merge into t using s on (s.id=t.id) when matched then update set t.a=:x",
    ],
)
def test_scoped_write(db: tuple[OracleDbHelper, Mock, Mock, Mock], sql: str) -> None:
    helper, pool, conn, cursor = db
    cursor.rowcount = 0
    conn.commit.side_effect = lambda: cursor.close.assert_called_once()
    with helper.transaction("mes"):
        assert helper.execute(sql, {"x": 42}, alias="mes") == DmlResult(0)
        conn.commit.assert_not_called()
    cursor.execute.assert_called_once_with(sql, {"x": 42})
    conn.commit.assert_called_once()
    pool.release.assert_called_once_with(conn)


@pytest.mark.parametrize("stage", ["execute", "close", "rollback"])
def test_failed_write(db: tuple[OracleDbHelper, Mock, Mock, Mock], stage: str) -> None:
    helper, pool, conn, cursor = db
    conn.transaction_in_progress = True
    failure = oracledb.Error()
    if stage == "close":
        cursor.close.side_effect = failure
    else:
        cursor.execute.side_effect = failure
    if stage == "rollback":
        conn.rollback.side_effect = oracledb.Error()
    with pytest.raises(ExecutionError) as caught, helper.transaction():
        helper.execute("delete from t")
    assert caught.value.__cause__ is failure
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    if stage == "rollback":
        pool.drop.assert_called_once_with(conn)
    else:
        pool.release.assert_called_once_with(conn)


@pytest.mark.parametrize("unknown", [True, False])
def test_commit_failure(db: tuple[OracleDbHelper, Mock, Mock, Mock], unknown: bool) -> None:
    helper, pool, conn, cursor = db
    failure = oracledb.Error(SimpleNamespace(code=3113 if unknown else 2091))
    conn.commit.side_effect = failure
    with (
        pytest.raises(CommitOutcomeUnknownError if unknown else TransactionError) as caught,
        helper.transaction(),
    ):
        helper.execute("update t set a=1")
    assert caught.value.__cause__ is failure
    assert isinstance(caught.value, CommitOutcomeUnknownError) is unknown
    cursor.execute.assert_called_once()
    conn.commit.assert_called_once()
    if unknown:
        pool.drop.assert_called_once_with(conn)
        pool.release.assert_not_called()


def test_empty_and_invalid(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, _, _ = db
    with helper.transaction():
        assert helper.execute_many("delete from t", []) == DmlResult(0)
    with pytest.raises(ExecutionError), helper.transaction():
        helper.execute("truncate table t")
    with pytest.raises(BindError), helper.transaction():
        helper.execute("delete from t where x=:x", {":x": 1})
    with pytest.raises(ValueError), helper.transaction():
        helper.execute_many("delete from t", [], 0)
    pool.acquire.return_value.cursor.return_value.executemany.assert_not_called()


def test_chunked_batch_and_reused_mapping(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, conn, cursor = db

    def rows() -> Iterator[dict[str, int]]:
        values = {"id": 0}
        for i in range(5):
            values["id"] = i
            yield values

    def execute(sql: str, binds: list[dict[str, int]], *, batcherrors: bool) -> None:
        conn.commit.assert_not_called()
        assert batcherrors
        cursor.rowcount = len(binds) * 2

    cursor.executemany.side_effect = execute
    with helper.transaction():
        result = helper.execute_many("delete from t where group_id=:id", rows(), 2)
    assert result == DmlResult(10)
    assert [c.args[1] for c in cursor.executemany.call_args_list] == [
        [{"id": 0}, {"id": 1}],
        [{"id": 2}, {"id": 3}],
        [{"id": 4}],
    ]
    conn.commit.assert_called_once()
    cursor.close.assert_called_once()


@pytest.mark.parametrize("partial", [False, True])
def test_batch_row_failure(db: tuple[OracleDbHelper, Mock, Mock, Mock], partial: bool) -> None:
    helper, _, conn, cursor = db
    cursor.getbatcherrors.side_effect = [[], [SimpleNamespace(offset=1, code=1)], []]

    def chunk(sql: str, binds: list[dict[str, int]], *, batcherrors: bool) -> None:
        cursor.rowcount = sum(row["id"] != 3 for row in binds)

    cursor.executemany.side_effect = chunk
    inputs = [{"id": i} for i in range(5)]
    sql = "insert into t values (:id)"
    if partial:
        with helper.transaction():
            result = helper.execute_many(sql, inputs, 2, allow_partial=True)
        assert result == DmlResult(4, (BatchRowError(3, 1),))
        conn.commit.assert_called_once()
    else:
        conn.transaction_in_progress = True
        with pytest.raises(BatchError) as caught, helper.transaction():
            helper.execute_many(sql, inputs, 2)
        assert caught.value.errors == (BatchRowError(3, 1),)
        assert cursor.executemany.call_count == 2
        conn.commit.assert_not_called()
        conn.rollback.assert_called_once()


@pytest.mark.parametrize("failure", ["driver", "keys", "iterator"])
def test_fatal_error_after_chunk(db: tuple[OracleDbHelper, Mock, Mock, Mock], failure: str) -> None:
    helper, _, conn, cursor = db
    conn.transaction_in_progress = True
    cursor.rowcount = 1

    def rows() -> Iterator[dict[str, int]]:
        yield {"x": 1}
        if failure == "iterator":
            raise RuntimeError("input stopped")
        yield {"y" if failure == "keys" else "x": 2}

    cursor.executemany.side_effect = [None, oracledb.Error()]
    expected = {"driver": BatchError, "keys": BindError, "iterator": RuntimeError}[failure]
    with pytest.raises(expected), helper.transaction():
        helper.execute_many("insert into t values (:x)", rows(), 1, allow_partial=True)
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()


def test_partial_batch_requires_boolean_opt_in(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, _, _ = db
    with pytest.raises(ValueError, match="allow_partial"), helper.transaction():
        helper.execute_many("delete from t", [{}], allow_partial="false")  # type: ignore[arg-type]
    pool.acquire.return_value.cursor.return_value.executemany.assert_not_called()


def test_batch_commit_loss_never_replays(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, cursor = db
    cursor.rowcount = 1
    conn.commit.side_effect = oracledb.Error()
    with pytest.raises(CommitOutcomeUnknownError), helper.transaction():
        helper.execute_many("insert into t values (:x)", [{"x": 1}, {"x": 2}], 1)
    assert cursor.executemany.call_count == 2
    conn.commit.assert_called_once()
    pool.drop.assert_called_once_with(conn)
