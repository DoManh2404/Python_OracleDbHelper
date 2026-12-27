import asyncio
from collections.abc import Generator, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import oracledb
import pytest

from oracle_db_helper import (
    BatchError,
    CommitOutcomeUnknownError,
    ExecutionError,
    OracleConfig,
    OracleDbHelper,
    PostCommitCleanupError,
    SessionClosedError,
    ThreadOwnershipError,
    TransactionError,
)

SQL = "select :id from dual"
DML = "update t set v=:id"


@pytest.fixture
def db(request: pytest.FixtureRequest) -> Iterator[tuple[OracleDbHelper, Mock, Mock, Mock]]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        configs = {"mes": OracleConfig(user="app", password="fixture", dsn="localhost:1521/local")}
        if getattr(request, "param", False):
            helper = OracleDbHelper(configs, strict_transaction=True)
        else:
            helper = OracleDbHelper(configs)
        pool = create.return_value
        conn = pool.acquire.return_value
        cur = conn.cursor.return_value
        cur.description = [SimpleNamespace(name="V", type_code=oracledb.DB_TYPE_NUMBER)]
        cur.rowcount = 1
        cur.getbatcherrors.return_value = []
        conn.transaction_in_progress = False
        yield helper, pool, conn, cur
        helper.close(0)


def test_stream_fetches_on_demand(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, _, cur = db
    cur.fetchmany.side_effect = [[(1,), (2,)], [(3,)], []]
    with helper.query_iterator(SQL, {"id": 1}, fetch_size=2) as rows:
        assert rows.columns[0].name == "V"
        cur.execute.assert_called_once_with(SQL, {"id": 1})
        assert cur.arraysize == cur.prefetchrows == 2
        cur.fetchmany.assert_not_called()
        assert next(rows) == (1,)
        assert next(rows) == (2,)
        cur.fetchmany.assert_called_once_with(2)
        assert list(rows) == [(3,)]
        assert list(rows) == []
        cur.close.assert_called_once()
    assert cur.fetchmany.call_args_list == [call(2)] * 3
    cur.fetchall.assert_not_called()
    pool.release.assert_called_once()


def test_early_close_and_abandoned_stream(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, _, cur = db
    cur.fetchmany.return_value = [(1,), (2,)]
    with helper.session() as session:
        with pytest.raises(ValueError):
            session.stream(SQL, fetch_size=0)
        with session.query_iterator(SQL) as rows:
            assert next(rows) == (1,)
        rows.close()
        assert list(rows) == []
        cur.close.assert_called_once()
        abandoned = session.stream(SQL)
        pool.release.assert_not_called()
    assert cur.close.call_count == 2
    with pytest.raises(SessionClosedError):
        next(abandoned)


def test_stream_cleanup_preserves_consumer_error(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, _, cur = db
    cur.close.side_effect = oracledb.Error()
    with pytest.raises(ValueError, match="consumer") as caught, helper.query_iterator(SQL):
        raise ValueError("consumer")
    assert caught.value.__notes__
    pool.release.assert_called_once()


def test_transaction_uses_one_connection(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, cur = db
    cur.fetchone.return_value = (5,)
    conn.commit.side_effect = lambda: assert_closed(cur, 4)
    with helper.transaction("mes") as tx:
        assert tx.execute(DML, {"id": 4}).rowcount == 1
        assert tx.execute_many(DML, [{"id": 5}, {"id": 6}], 1).rowcount == 2
        assert tx.scalar(SQL, {"id": 5}) == 5
        tx.stream(SQL, {"id": 6})
        conn.commit.assert_not_called()
        pool.release.assert_not_called()
    pool.acquire.assert_called_once()
    conn.commit.assert_called_once()
    pool.release.assert_called_once_with(conn)
    with pytest.raises(SessionClosedError):
        tx.execute(DML)


def assert_closed(cur: Mock, count: int) -> None:
    assert cur.close.call_count == count


@pytest.mark.parametrize("stage", ["execute", "batch", "query", "stream", "iterator", "close"])
def test_caught_failure_forces_rollback(
    db: tuple[OracleDbHelper, Mock, Mock, Mock], stage: str
) -> None:
    helper, pool, conn, cur = db
    conn.transaction_in_progress = True

    def broken_input() -> Iterator[dict[str, int]]:
        yield {"id": 2}
        raise ValueError("producer")

    with pytest.raises(TransactionError) as outcome, helper.transaction() as tx:
        tx.execute(DML, {"id": 1})
        with pytest.raises((ExecutionError, ValueError)) as operation:
            if stage == "batch":
                cur.getbatcherrors.return_value = [SimpleNamespace(offset=0, code=1)]
                tx.execute_many(DML, [{"id": 3}])
            elif stage == "iterator":
                tx.execute_many(DML, broken_input(), 1)
            elif stage == "query":
                cur.fetchone.side_effect = oracledb.Error()
                tx.query_one(SQL)
            elif stage == "stream":
                cur.fetchmany.side_effect = oracledb.Error()
                next(tx.stream(SQL))
            elif stage == "close":
                cur.close.side_effect = oracledb.Error()
                tx.stream(SQL).close()
            else:
                cur.execute.side_effect = oracledb.Error()
                tx.execute(DML)
        with pytest.raises(TransactionError):
            tx.query(SQL)
    assert outcome.value.__cause__ is operation.value
    if stage == "batch":
        assert isinstance(operation.value, BatchError)
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    pool.release.assert_called_once()


def test_rollback_failure_keeps_original(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, _ = db
    conn.transaction_in_progress = True
    conn.rollback.side_effect = oracledb.Error()
    with pytest.raises(KeyError) as original, helper.transaction() as tx:
        tx.execute(DML, {"id": 1})
        raise KeyError("operation")
    assert original.value.__notes__
    conn.commit.assert_not_called()
    pool.drop.assert_called_once_with(conn)
    pool.release.assert_not_called()


def test_ambiguous_commit(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, cur = db
    failure = oracledb.Error()
    conn.commit.side_effect = failure
    with pytest.raises(CommitOutcomeUnknownError) as caught, helper.transaction() as tx:
        tx.execute(DML, {"id": 1})
    assert caught.value.__cause__ is failure
    cur.execute.assert_called_once()
    conn.commit.assert_called_once()
    pool.drop.assert_called_once_with(conn)


def test_wrong_thread_rejected_even_for_buffered_rows(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, _, conn, cur = db
    cur.fetchmany.return_value = [(1,), (2,)]
    with helper.transaction() as tx, ThreadPoolExecutor(1) as ex:
        stream = tx.stream(SQL)
        assert next(stream) == (1,)
        with pytest.raises(ThreadOwnershipError):
            ex.submit(next, stream).result()
        with pytest.raises(ThreadOwnershipError):
            ex.submit(stream.close).result()
        with pytest.raises(ThreadOwnershipError):
            ex.submit(tx.execute, DML).result()
        assert next(stream) == (2,)
    cur.execute.assert_called_once()
    conn.commit.assert_called_once()


def test_all_streams_cleaned_before_rollback(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, _ = db
    cursors = [Mock(), Mock()]
    for cursor in cursors:
        cursor.description = []
        cursor.close.side_effect = oracledb.Error()
    conn.cursor.side_effect = cursors
    conn.transaction_in_progress = True
    with pytest.raises(ExecutionError), helper.transaction() as tx:
        tx.stream(SQL)
        tx.stream(SQL)
    for cursor in cursors:
        cursor.close.assert_called_once()
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    pool.release.assert_called_once()


def test_empty_stream_and_caught_lookup_miss(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    from oracle_db_helper import NoDataError

    helper, _, conn, cur = db
    cur.fetchmany.return_value = []
    cur.fetchone.return_value = None
    with helper.transaction() as tx:
        assert list(tx.stream(SQL)) == []
        with pytest.raises(NoDataError):
            tx.scalar(SQL)
        tx.execute(DML, {"id": 1})
    conn.commit.assert_called_once()


def test_helper_requires_application_scope(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, _ = db
    with pytest.raises(TransactionError):
        helper.execute(DML)
    with pytest.raises(TransactionError):
        helper.execute_many(DML, [])
    pool.acquire.assert_not_called()
    with helper.transaction(), ThreadPoolExecutor(1) as executor:
        with pytest.raises(TransactionError):
            executor.submit(helper.execute, DML).result()
        helper.execute(DML, {"id": 1})
        conn.commit.assert_not_called()
    with pytest.raises(TransactionError):
        helper.execute(DML)
    pool.acquire.assert_called_once()


def test_wrong_thread_exit_aborts_scope(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, cur = db
    conn.transaction_in_progress = True
    scope = helper.transaction()
    tx = scope.__enter__()
    tx.execute(DML, {"id": 2})
    tx.stream(SQL, {"id": 2})
    with ThreadPoolExecutor(1) as executor, pytest.raises(ThreadOwnershipError):
        executor.submit(scope.__exit__, None, None, None).result()
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    assert cur.close.call_count == 2
    pool.release.assert_called_once()
    with pytest.raises(TransactionError):
        helper.execute(DML)


def test_confirmed_commit_cleanup_failure(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, cur = db
    failure = oracledb.Error()
    pool.release.side_effect = failure
    with pytest.raises(PostCommitCleanupError) as caught, helper.transaction() as tx:
        tx.execute(DML, {"id": 3})
    assert caught.value.__cause__ is not None
    assert caught.value.__cause__.__cause__ is failure
    conn.commit.assert_called_once()
    cur.execute.assert_called_once()
    pool.drop.assert_called_once_with(conn)


def test_helper_write_follows_innermost_alias_only() -> None:
    config = OracleConfig(user="app", password="fixture", dsn="localhost:1521/local")
    first, second = Mock(), Mock()
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool", side_effect=[first, second]),
    ):
        helper = OracleDbHelper({"first": config, "second": config})
        with helper.transaction("first"):
            with helper.transaction("second"):
                with pytest.raises(TransactionError):
                    helper.execute(DML, alias="first")
                helper.execute(DML, {"id": 1}, alias="second")
            helper.execute(DML, {"id": 2}, alias="first")
        helper.close()
    for pool, value in ((first, 2), (second, 1)):
        pool.acquire.assert_called_once()
        conn = pool.acquire.return_value
        conn.cursor.return_value.execute.assert_called_once_with(DML, {"id": value})
        conn.commit.assert_called_once()


@pytest.mark.parametrize("db", [False, True], indirect=True)
def test_task_isolation(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, first, _ = db
    second = Mock()
    second.transaction_in_progress = False
    pool.acquire.side_effect = [first, second]

    async def run() -> None:
        with helper.transaction() as tx:
            stream = tx.stream(SQL, {"id": 0})

            async def worker() -> None:
                with pytest.raises(TransactionError):
                    helper.execute(DML)
                with pytest.raises(ThreadOwnershipError):
                    tx.query(SQL)
                with pytest.raises(ThreadOwnershipError):
                    tx.execute(DML)
                with pytest.raises(ThreadOwnershipError):
                    next(stream)
                with pytest.raises(ThreadOwnershipError):
                    stream.close()
                with helper.transaction():
                    helper.execute(DML, {"id": 2})
                    await asyncio.sleep(0)

            task = asyncio.create_task(worker())
            await asyncio.sleep(0)
            helper.execute(DML, {"id": 1})
            await task

    asyncio.run(run())
    for i, conn in enumerate((first, second), 1):
        conn.cursor.return_value.execute.assert_called_with(DML, {"id": i})
        conn.commit.assert_called_once()


def test_cancelled_task_rolls_back(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, conn, _ = db
    conn.transaction_in_progress = True

    async def worker() -> None:
        with helper.transaction() as tx:
            tx.execute(DML, {"id": 5})
            await asyncio.Event().wait()

    async def run() -> None:
        task = asyncio.create_task(worker())
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    pool.release.assert_called_once()


def test_out_of_order_scope_exit(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, first, _ = db
    second = Mock()
    first.transaction_in_progress = second.transaction_in_progress = True
    pool.acquire.side_effect = [first, second]
    outer, inner = helper.transaction(), helper.transaction()
    outer.__enter__().execute(DML, {"id": 1})
    inner.__enter__().execute(DML, {"id": 2})
    for scope in (outer, inner):
        with pytest.raises(TransactionError):
            scope.__exit__(None, None, None)
    for conn in (first, second):
        conn.commit.assert_not_called()
        conn.rollback.assert_called_once()
    with pytest.raises(TransactionError):
        helper.execute(DML)


def test_cancellation_requested_before_commit(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, conn, _ = db
    conn.transaction_in_progress = True

    async def work() -> None:
        with helper.transaction() as tx:
            tx.execute(DML, {"id": 10})
            task = asyncio.current_task()
            assert task is not None
            task.cancel()

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(work())
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()


def test_plain_session_task_ownership(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, _, _, cur = db

    async def run() -> None:
        with helper.session() as session:

            async def misuse() -> None:
                with pytest.raises(ThreadOwnershipError):
                    session.scalar(SQL)

            await asyncio.create_task(misuse())

    asyncio.run(run())
    cur.execute.assert_not_called()


@pytest.mark.parametrize("db", [False, True], indirect=True)
def test_interleaved_generators_use_explicit_leases(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, first, cur = db
    second = Mock(transaction_in_progress=False)
    second.cursor.return_value.rowcount = 1
    second.cursor.return_value.getbatcherrors.return_value = []
    pool.acquire.side_effect = [first, second]
    first.transaction_in_progress = True

    def write(product: str) -> Generator[None, None, None]:
        with helper.transaction() as tx:
            tx.execute(DML, {"id": product + "1"})
            yield
            tx.execute_many(DML, [{"id": product + "2"}])
            yield

    with closing(write("A")) as a, closing(write("B")) as b:
        next(a)
        next(b)
        next(a)
        next(b)
        with pytest.raises(StopIteration):
            next(b)
        # Closing A at its second yield rolls it back after B commits.

    for cursor, product in ((cur, "A"), (second.cursor.return_value, "B")):
        cursor.execute.assert_called_once_with(DML, {"id": product + "1"})
        cursor.executemany.assert_called_once_with(DML, [{"id": product + "2"}], batcherrors=True)
    first.rollback.assert_called_once()
    first.commit.assert_not_called()
    second.commit.assert_called_once()
    second.rollback.assert_not_called()


@pytest.mark.parametrize("db", [True], indirect=True)
def test_strict_writes_require_one_scope(db: tuple[OracleDbHelper, Mock, Mock, Mock]) -> None:
    helper, pool, first, cur = db
    second = Mock(transaction_in_progress=False)
    pool.acquire.side_effect = [first, second]

    def unread() -> Iterator[dict[str, int]]:
        pytest.fail("ambiguous batch consumed input")
        yield {}

    with helper.transaction():
        with helper.transaction():
            with pytest.raises(TransactionError, match="Multiple active"):
                helper.execute(DML, {"id": 1})
            with pytest.raises(TransactionError, match="Multiple active"):
                helper.execute_many(DML, unread())
            first.cursor.assert_not_called()
            second.cursor.assert_not_called()
        helper.execute(DML, {"id": 2})
        helper.execute_many(DML, [{"id": 3}])
    cur.execute.assert_called_once_with(DML, {"id": 2})
    cur.executemany.assert_called_once_with(DML, [{"id": 3}], batcherrors=True)


def test_default_nested_writes_select_innermost(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, first, _ = db
    second = Mock(transaction_in_progress=False)
    pool.acquire.side_effect = [first, second]
    with helper.transaction(), helper.transaction():
        helper.execute(DML, {"id": 1})
    first.cursor.assert_not_called()
    second.cursor.return_value.execute.assert_called_once_with(DML, {"id": 1})


@pytest.mark.parametrize(
    ("db", "route", "expected_a", "expected_b"),
    [
        (False, "implicit", ["A1"], ["B1", "A2"]),
        (True, "blocked", ["A1"], ["B1"]),
        (False, "explicit", ["A1", "A2"], ["B1"]),
        (True, "explicit", ["A1", "A2"], ["B1"]),
    ],
    indirect=["db"],
)
def test_resuming_outer_generator_before_inner_commit(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
    route: str,
    expected_a: list[str],
    expected_b: list[str],
) -> None:
    helper, pool, first, _ = db
    first.transaction_in_progress = True
    second = Mock(transaction_in_progress=False)
    pool.acquire.side_effect = [first, second]

    def write(product: str) -> Generator[None, None, None]:
        with helper.transaction() as tx:
            tx.execute(DML, {"id": product + "1"})
            yield
            if product == "A":
                if route == "blocked":
                    with pytest.raises(TransactionError, match="Multiple active"):
                        helper.execute(DML, {"id": "A2"})
                elif route == "implicit":
                    # Compatibility mode selects B even though A resumed.
                    helper.execute(DML, {"id": "A2"})
                else:
                    tx.execute(DML, {"id": "A2"})
                yield
                raise ValueError("reject A")

    with closing(write("A")) as a, closing(write("B")) as b:
        next(a)
        next(b)
        next(a)
        with pytest.raises(StopIteration):
            next(b)
        second.commit.assert_called_once()
        first.rollback.assert_not_called()
        with pytest.raises(ValueError, match="reject A"):
            next(a)

    for conn, expected in ((first, expected_a), (second, expected_b)):
        assert conn.cursor.return_value.execute.call_args_list == [
            call(DML, {"id": value}) for value in expected
        ]
    first.rollback.assert_called_once()
    first.commit.assert_not_called()
    second.rollback.assert_not_called()
    assert pool.release.call_args_list == [call(second), call(first)]
    with pytest.raises(TransactionError):
        helper.execute(DML, {"id": "expired"})


def test_ambiguous_live_session_rolls_back_pending_work_before_drop(
    db: tuple[OracleDbHelper, Mock, Mock, Mock],
) -> None:
    helper, pool, conn, cursor = db
    conn.transaction_in_progress = True
    failure = oracledb.Error()
    conn.commit.side_effect = failure
    with pytest.raises(CommitOutcomeUnknownError) as caught, helper.transaction() as tx:
        tx.execute(DML, {"id": 1})
    assert caught.value.__cause__ is failure
    cursor.execute.assert_called_once()
    conn.commit.assert_called_once()
    conn.rollback.assert_called_once()
    pool.drop.assert_called_once_with(conn)
    pool.release.assert_not_called()
    assert pool.mock_calls.index(call.acquire().rollback()) < pool.mock_calls.index(call.drop(conn))
