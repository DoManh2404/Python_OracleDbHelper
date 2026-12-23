import logging
from collections.abc import Iterator
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock, PropertyMock, patch

import oracledb
import pytest

from oracle_db_helper import (
    BindError,
    CallTimeoutError,
    CommitOutcomeUnknownError,
    ConfigurationError,
    ConnectionError,
    ExecutionError,
    IntegrityError,
    OracleConfig,
    OracleDbHelper,
    Out,
    PoolStats,
    RowStream,
    SessionClosedError,
    correlation_id,
)


def error(code: str) -> oracledb.DatabaseError:
    return oracledb.DatabaseError(SimpleNamespace(full_code=code, message="sensitive-marker"))


@pytest.fixture
def native() -> Iterator[Mock]:
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "create_pool") as create,
    ):
        pool = create.return_value
        pool.opened, pool.busy, pool.max = 2, 0, 4
        pool.acquire.return_value.transaction_in_progress = False
        yield pool


def helper(**options: Any) -> OracleDbHelper:
    return OracleDbHelper(
        {
            "mes": OracleConfig(
                user="app",
                password="sensitive-marker",
                host="localhost",
                service_name="test",
                **options,
            )
        }
    )


def ref() -> Mock:
    child = Mock(spec=oracledb.Cursor)
    child.description = [SimpleNamespace(name="RESULT", type_code=oracledb.DB_TYPE_NUMBER)]
    return child


@pytest.mark.parametrize("fail", [False, True])
def test_multiple_ref_cursors(native: Mock, fail: bool) -> None:
    db = helper()
    parent = native.acquire.return_value.cursor.return_value
    left, right = ref(), ref()
    parent.connection.cursor.side_effect = [left, right]
    left.fetchmany.side_effect = [[(Decimal("0.123456789123456789"),)], []]
    right.fetchmany.side_effect = error("DPY-4024") if fail else [[]]

    def consume() -> None:
        with db.transaction() as tx:
            result = tx.call_procedure(
                "pkg.read", {"a": Out(oracledb.DB_TYPE_CURSOR), "b": Out(oracledb.DB_TYPE_CURSOR)}
            )
            a, b = result.outputs.values()
            assert isinstance(a, RowStream) and isinstance(b, RowStream)
            assert a.columns[0].name == "RESULT"
            assert next(a) == (Decimal("0.123456789123456789"),)
            assert list(b) == []
        with pytest.raises(SessionClosedError):
            next(a)

    if fail:
        with pytest.raises(CallTimeoutError):
            consume()
        native.acquire.return_value.commit.assert_not_called()
    else:
        consume()
    for cursor in [parent, left, right]:
        cursor.close.assert_called_once()
    native.release.assert_called_once()


def test_function_ref_and_failure_during_adoption(native: Mock) -> None:
    db = helper()
    parent = native.acquire.return_value.cursor.return_value
    child = ref()
    parent.callfunc.return_value = child
    with db.transaction() as tx:
        value = tx.call_function("p.f", oracledb.DB_TYPE_CURSOR).value
        assert isinstance(value, RowStream)
    child.close.assert_called_once()
    one, two = ref(), ref()
    type(two).description = PropertyMock(side_effect=error("ORA-03113"))
    parent.connection.cursor.side_effect = [one, two]
    with pytest.raises(ExecutionError), db.transaction() as tx:
        tx.call_procedure(
            "p.r", {"a": Out(oracledb.DB_TYPE_CURSOR), "b": Out(oracledb.DB_TYPE_CURSOR)}
        )
    one.close.assert_called_once()
    two.close.assert_called_once()


@pytest.mark.parametrize(
    ("typ", "content"), [(oracledb.DB_TYPE_CLOB, "測試😀"), (oracledb.DB_TYPE_BLOB, b"\0\xff")]
)
def test_lobs_and_returning(native: Mock, typ: oracledb.DbType, content: str | bytes) -> None:
    db = helper(max_lob_size=4)
    cur = native.acquire.return_value.cursor.return_value
    lob = Mock(spec=oracledb.LOB)
    lob.type, lob.size.return_value, lob.read.return_value = typ, 3, content
    ts = datetime.now(timezone.utc)
    cur.fetchone.return_value = (lob, None, ts)
    with db.session() as ses:
        assert ses.query_one("select a,b,c from t") == (content, None, ts)
    cur.rowcount = 1
    cur.var.return_value.getvalue.return_value = [lob]
    with db.transaction() as tx:
        result = tx.execute(
            "insert into t values (:x) returning a into :out", {"x": content, "out": Out(typ)}
        )
    assert result.outputs == {"out": content}
    lob.size.return_value = 8
    with pytest.raises(ExecutionError, match="size limit"), db.session() as ses:
        ses.query_one("select a from t")
    assert lob.read.call_count == 2


def test_returning_cardinality(native: Mock) -> None:
    db = helper()
    cur = native.acquire.return_value.cursor.return_value
    sql = "update t set a=1 returning a into :a"
    cur.rowcount = 0
    with db.transaction() as tx:
        assert tx.execute(sql, {"a": Out(int)}).outputs == {}
    cur.var.return_value.getvalue.return_value = [None]
    cur.rowcount = 1
    with db.transaction() as tx:
        assert tx.execute(sql, {"a": Out(int)}).outputs == {"a": None}
    cur.rowcount = 2
    with pytest.raises(ExecutionError), db.transaction() as tx:
        tx.execute(sql, {"a": Out(int)})
    assert native.acquire.return_value.commit.call_count == 2


@pytest.mark.parametrize(
    ("code", "kind"),
    [
        ("ORA-00001", IntegrityError),
        ("DPI-1067", CallTimeoutError),
        ("DPY-4024", CallTimeoutError),
        ("ORA-99999", ExecutionError),
    ],
)
def test_safe_error_code(native: Mock, code: str, kind: type[ExecutionError]) -> None:
    failure = error(code)
    native.acquire.return_value.cursor.return_value.execute.side_effect = failure
    with pytest.raises(kind) as caught, helper().session() as ses:
        ses.query("select 1 from dual")
    assert caught.value.code == code
    assert caught.value.__cause__ is failure
    assert "sensitive-marker" not in str(caught.value)


def test_transient_retry_backoff(native: Mock) -> None:
    db = helper(acquire_attempts=3)
    conn = native.acquire.return_value
    native.acquire.side_effect = [error("ORA-12541"), error("DPY-4011"), conn]
    with patch("oracle_db_helper.pool.uniform", return_value=0) as jitter:
        with db.session():
            pass
    assert [c.args for c in jitter.call_args_list][:2] == [(0, 0.025), (0, 0.05)]
    assert native.acquire.call_count == 3
    native.release.assert_called_once_with(conn)


@pytest.mark.parametrize(("code", "count"), [("ORA-01017", 1), ("DPY-4011", 2), ("DPY-4005", 1)])
def test_acquire_attempt_limits(native: Mock, code: str, count: int) -> None:
    native.acquire.side_effect = error(code)
    with patch("oracle_db_helper.pool.uniform", return_value=0), pytest.raises(ConnectionError):
        with helper().session():
            pytest.fail()
    assert native.acquire.call_count == count


def test_no_replay_of_sent_routine_or_commit(native: Mock) -> None:
    db = helper()
    conn = native.acquire.return_value
    cur = conn.cursor.return_value
    cur.callproc.side_effect = error("DPY-4011")
    with pytest.raises(ExecutionError), db.transaction() as tx:
        tx.call_procedure("pkg.p")
    cur.callproc.assert_called_once()
    conn.commit.side_effect = error("DPY-4011")
    with pytest.raises(CommitOutcomeUnknownError) as caught, db.transaction() as tx:
        tx.execute("delete from t")
    assert caught.value.code == "DPY-4011"
    cur.execute.assert_called_once()
    conn.commit.assert_called_once()
    native.drop.assert_called_once()


def test_sanitized_logs_and_slow_query(native: Mock, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="oracle_db_helper")
    db = helper()
    cur = native.acquire.return_value.cursor.return_value
    cur.description = []
    cur.fetchall.return_value = []
    with correlation_id("run-42"), db.session() as ses:
        with patch("oracle_db_helper.telemetry.monotonic", side_effect=[1, 3]):
            ses.query("select :v from dual /* sensitive-marker */", {"v": "sensitive-marker"})
        cur.execute.side_effect = error("ORA-00001")
        with pytest.raises(IntegrityError):
            ses.query("select :v from dual", {"v": "sensitive-marker"})
    records = [r.__dict__ for r in caplog.records if r.name == "oracle_db_helper"]
    assert [r["levelno"] for r in records] == [logging.DEBUG, logging.WARNING, logging.ERROR]
    assert all(r["alias"] == "mes" and r["correlation_id"] == "run-42" for r in records)
    assert records[-1]["error_code"] == "ORA-00001"
    assert records[1]["duration_ms"] == 2000
    assert "sensitive-marker" not in repr(records)


def test_security_boundaries(native: Mock) -> None:
    db = helper(allowed_routines=frozenset({"PKG.OK"}))
    cur = native.acquire.return_value.cursor.return_value
    text = "sample ' text; --"
    with db.transaction() as tx:
        tx.call_procedure("pkg.ok", {"p": text})
    cur.callproc.assert_called_once_with("pkg.ok", keyword_parameters={"p": text})
    for name in ("pkg.other", "pkg.ok)", "pkg.ok@other"):
        with pytest.raises(BindError), db.transaction() as tx:
            tx.call_procedure(name)
    assert cur.callproc.call_count == 1
    cfg = OracleConfig(
        user="app",
        password="marker",
        host="localhost",
        service_name="p",
        protocol="tcps",
        wallet_location="private-path",
        wallet_password="secret",
    )
    assert "private-path" not in repr(cfg) and "secret" not in repr(cfg)
    with pytest.raises(ConfigurationError):
        helper(wallet_password="marker")


def test_repeated_health_and_shutdown(native: Mock) -> None:
    db = helper()
    assert db.pool_stats() == PoolStats(0, 0, 4)
    for _ in range(2):
        status = db.health_check()
        assert status.healthy and status.reason == "ok" and status.latency_ms >= 0
        assert status.pool == PoolStats(2, 0, 4)
    assert native.acquire.return_value.ping.call_count == native.release.call_count == 2
    db.close()
    assert db.health_check().reason == "closed"
    assert native.acquire.call_count == 2
    with pytest.raises(ConfigurationError):
        db.health_check("unknown")


def test_unhealthy_probe_and_exhaustion(native: Mock) -> None:
    db = helper()
    conn = native.acquire.return_value
    conn.ping.side_effect = error("DPI-1067")
    assert not db.health_check().healthy
    native.drop.assert_called_once_with(conn)
    native.acquire.side_effect = error("DPY-4005")
    assert db.health_check().reason == "pool_timeout"
    assert native.acquire.call_count == 2


def test_health_configuration_error_and_host_tcps(native: Mock) -> None:
    db = helper(protocol="tcps", wallet_location="/fixture", wallet_password="marker")
    native.acquire.side_effect = error("ORA-01017")
    assert db.health_check().reason == "configuration_error"
    create = oracledb.create_pool
    assert isinstance(create, Mock)
    params = create.call_args.kwargs["params"]
    assert params.protocol == "tcps" and params.ssl_server_dn_match
    assert native.acquire.call_count == 1


def test_invalid_config_and_masked_unknown_code(native: Mock) -> None:
    with pytest.raises(ConfigurationError):
        helper(acquire_attempts=10)
    with pytest.raises(ConfigurationError):
        helper(allowed_routines=frozenset({"pkg.p --test"}))
    cur = native.acquire.return_value.cursor.return_value
    cur.execute.side_effect = error("ORA-00001 sensitive-marker")
    with helper().session() as ses, pytest.raises(ExecutionError) as caught:
        ses.query("select 1 from dual")
    assert caught.value.code is None
    assert "sensitive-marker" not in str(caught.value)


def test_ref_cursor_primary_failure_survives_cleanup(native: Mock) -> None:
    parent = native.acquire.return_value.cursor.return_value
    child = ref()
    parent.connection.cursor.return_value = child
    primary = error("ORA-06550")
    parent.callproc.side_effect = primary
    child.close.side_effect = error("DPY-1001")
    with pytest.raises(ExecutionError) as caught, helper().transaction() as tx:
        tx.call_procedure("pkg.read", {"p": Out(oracledb.DB_TYPE_CURSOR)})
    assert caught.value.__cause__ is primary
    assert caught.value.__notes__
    child.close.assert_called_once()


def test_acquire_retry_respects_budget(native: Mock) -> None:
    db = helper()
    native.acquire.side_effect = error("ORA-12541")
    with (
        patch("oracle_db_helper.pool.monotonic", side_effect=[1, 6]),
        pytest.raises(ConnectionError),
    ):
        with db.session():
            pytest.fail()
    native.acquire.assert_called_once()


def test_log_sink_failure_cannot_change_commit_outcome(native: Mock) -> None:
    cur = native.acquire.return_value.cursor.return_value
    cur.rowcount = 1
    with patch("oracle_db_helper.telemetry._logger.log", side_effect=RuntimeError("sink offline")):
        with helper().transaction() as tx:
            assert tx.execute("delete from t").rowcount == 1
    native.acquire.return_value.commit.assert_called_once()


def test_stream_lob_failure_preserves_driver_cause(native: Mock) -> None:
    cur = native.acquire.return_value.cursor.return_value
    cur.description = []
    lob = Mock(spec=oracledb.LOB)
    lob.type = oracledb.DB_TYPE_BLOB
    lob.size.return_value = 1
    failure = error("DPI-1067")
    lob.read.side_effect = failure
    cur.fetchmany.return_value = [(lob,)]
    with (
        pytest.raises(CallTimeoutError) as caught,
        helper().query_iterator("select payload from t") as rows,
    ):
        next(rows)
    assert caught.value.__cause__ is failure
    cur.close.assert_called_once()


@pytest.mark.parametrize(
    "kind,expected", [(oracledb.DB_TYPE_CLOB, ""), (oracledb.DB_TYPE_BLOB, b"")]
)
def test_empty_lob_is_detached_without_read(
    native: Mock, kind: oracledb.DbType, expected: object
) -> None:
    lob = Mock(spec=oracledb.LOB)
    lob.type, lob.size.return_value = kind, 0
    cur = native.acquire.return_value.cursor.return_value
    cur.fetchone.return_value = (lob,)
    with helper().session() as session:
        assert session.scalar("select v from samples") == expected
    lob.read.assert_not_called()


def test_unsupported_db_object_closes_query_cursor(native: Mock) -> None:
    cur = native.acquire.return_value.cursor.return_value
    cur.fetchone.return_value = (Mock(spec=oracledb.DbObject),)
    with helper().session() as session, pytest.raises(ExecutionError, match="connection-bound"):
        session.query_one("select v from samples")
    cur.close.assert_called_once()
