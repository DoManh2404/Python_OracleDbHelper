"""DEV-012 probes for the disposable TASK-00 schema only."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from unittest.mock import patch

import pytest

from oracle_db_helper import (
    ExecutionError,
    OracleConfig,
    OracleDbHelper,
    Session,
    SessionClosedError,
    Transaction,
)
from oracle_db_helper.errors import UnusableConnectionError

pytestmark = pytest.mark.integration

STATE = """select dbms_session.unique_session_id, sys_context('USERENV','CLIENT_IDENTIFIER'),
                  sys_context('USERENV','CURRENT_SCHEMA'), sessiontimezone,
                (select value from nls_session_parameters where parameter='NLS_DATE_FORMAT'),
                (select value from nls_session_parameters where parameter='NLS_NUMERIC_CHARACTERS')
           from dual"""
INSERT = "insert into station_log(event_id) values (:id)"
COUNT = "select count(*) from station_log where event_id=:id"


@pytest.fixture
def pools(local_config: OracleConfig) -> Iterator[OracleDbHelper]:
    fixed = replace(local_config, pool_min=1, pool_max=1, acquire_timeout_ms=5000)
    helper = OracleDbHelper({"line": fixed, "other": fixed})
    try:
        yield helper
    finally:
        helper.close()


def snapshot(session: Session) -> tuple[object, ...]:
    row = session.query_one(STATE)
    assert row and row[0]
    return row


@contextmanager
def checked_transaction(db: OracleDbHelper, baseline: tuple[object, ...]) -> Iterator[Transaction]:
    """Test a preflight on the actual business lease, including internal pool disposal."""
    with db.transaction("line") as tx:
        try:
            tx.call_procedure("dbms_session.clear_identifier")
            if snapshot(tx)[1:] != baseline[1:]:
                raise ValueError("Unexpected Oracle session state")
        except Exception as exc:
            # Internal signal for this experiment only, not a public application API.
            raise UnusableConnectionError("Session preflight failed") from exc
        yield tx


class AbortRun(Exception):
    pass


def test_station_handoffs(pools: OracleDbHelper) -> None:
    with pools.session("line") as first, pools.session("other") as second:
        baseline, other = snapshot(first), snapshot(second)
        assert baseline[1] is other[1] is None
        assert baseline[0] != other[0]
        print(f"line={baseline[0]} other={other[0]}")

    for index, outcome in enumerate(("commit", "rollback", "failure", "early") * 3):
        marker = ("A", "B")[index % 2]
        binds = {"id": 12000 + index}
        try:
            with checked_transaction(pools, baseline) as tx:
                assert snapshot(tx) == baseline
                tx.call_procedure("dbms_session.set_identifier", {"client_id": marker})
                assert snapshot(tx)[1] == marker
                tx.execute(INSERT, binds)
                with pools.session("other") as independent:
                    assert snapshot(independent) == other
                if outcome == "rollback":
                    raise AbortRun
                if outcome == "failure":
                    tx.scalar("select 1 / :denominator from dual", {"denominator": 0})
                    pytest.fail("Expected Oracle division error")
                if outcome == "early":
                    stream = tx.stream("select level from dual connect by level <= 3")
                    assert next(stream) == (1,)
        except AbortRun:
            assert outcome == "rollback"
        except ExecutionError as exc:
            assert outcome == "failure" and exc.code == "ORA-01476"

        if outcome == "early":
            assert stream._cursor is None
            with pytest.raises(SessionClosedError):
                next(stream)
        # Observe the raw handoff before applying the proposed application policy.
        with pools.session("line") as raw:
            assert snapshot(raw) == (baseline[0], marker, *baseline[2:])
        with checked_transaction(pools, baseline) as incoming:
            assert snapshot(incoming) == baseline
            assert incoming.scalar(COUNT, binds) == int(outcome in ("commit", "early"))
        for alias in ("line", "other"):
            assert pools.pool_stats(alias).busy == 0


def test_failed_reset_discards_session_after_confirmed_commit(pools: OracleDbHelper) -> None:
    binds = {"id": 12100}
    with pools.transaction("line") as tx:
        baseline = snapshot(tx)
        assert baseline[1] is None
        tx.call_procedure("dbms_session.set_identifier", {"client_id": "A"})
        tx.execute(INSERT, binds)

    # A reset that silently does nothing must still fail verification before B enters.
    with (
        patch.object(Transaction, "call_procedure", autospec=True),
        pytest.raises(UnusableConnectionError) as failure,
        checked_transaction(pools, baseline),
    ):
        pytest.fail("Dirty connection reached business code")
    assert pools.pool_stats("line").busy == 0
    with checked_transaction(pools, baseline) as incoming:
        clean = snapshot(incoming)
        print(f"discarded={baseline[0]} replacement={clean[0]}")
        assert clean[0] != baseline[0] and clean[1:] == baseline[1:]
        assert incoming.scalar(COUNT, binds) == 1
    assert isinstance(failure.value.__cause__, ValueError)
    assert pools.pool_stats("line").busy == 0
