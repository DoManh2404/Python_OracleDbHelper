from dataclasses import replace
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from extras.mes.examples.mes_runs import Conflict, MesRuns, Result, Start
from oracle_db_helper import (
    CommitOutcomeUnknownError,
    IntegrityError,
    OracleDbHelper,
    PostCommitCleanupError,
)

REQUEST = Result("submit-1", "run-1", "PASS", 3300000)
ROW = ("run-1", "submit-1", "PASS", 3300000)


@pytest.mark.parametrize("invalid", ["", " leading", "x\n", "x" * 65])
def test_invalid_identity(invalid: str) -> None:
    with pytest.raises(ValueError):
        Start(invalid, "SN")


@pytest.mark.parametrize("value", [True, 10**12, -(10**12)])
def test_voltage_must_fit_exact_integer_units(value: int) -> None:
    with pytest.raises(ValueError):
        replace(REQUEST, voltage_uv=value)


def test_retest_permission_before_lookup() -> None:
    db = MagicMock(spec=OracleDbHelper)
    with pytest.raises(PermissionError):
        MesRuns(db, "A", "route", "op").lookup_start(Start("key", "sn", "prior"))
    db.session.assert_not_called()


@pytest.mark.parametrize("failure", [CommitOutcomeUnknownError, PostCommitCleanupError])
def test_commit_failure_never_replays(failure: type[Exception]) -> None:
    db = MagicMock(spec=OracleDbHelper)
    client = MesRuns(db, "A", "route", "op")
    query = db.session.return_value.__enter__.return_value.query_one
    query.side_effect = [None, None, ROW]
    scope = db.transaction.return_value
    execute = scope.__enter__.return_value.execute
    execute.return_value.rowcount = 1
    scope.__exit__.side_effect = failure("commit boundary")
    with pytest.raises(failure):
        client.finalize(REQUEST)
    assert client.lookup_result(REQUEST) is None
    assert client.lookup_result(REQUEST) == "submit-1"
    db.transaction.assert_called_once()
    assert execute.call_count == 3


@pytest.mark.parametrize("stored", [None, ROW, (*ROW[:3], 1)])
def test_unique_race_checks_committed_content_after_exit(stored: object) -> None:
    db = MagicMock(spec=OracleDbHelper)
    client = MesRuns(db, "A", "route", "op")
    scope = db.transaction.return_value
    scope.__enter__.return_value.execute.side_effect = IntegrityError("duplicate")
    initial, observer = MagicMock(), MagicMock()
    initial.__enter__.return_value.query_one.return_value = None
    observer.__enter__.return_value.query_one.return_value = stored
    db.session.side_effect = [initial, observer]
    with patch.object(IntegrityError, "code", new_callable=PropertyMock, return_value="ORA-00001"):
        if stored == ROW:
            assert client.finalize(REQUEST) == "submit-1"
        else:
            with pytest.raises(Conflict):
                client.finalize(REQUEST)
    scope.__exit__.assert_called_once()
    observer.__enter__.assert_called_once()
    db.transaction.assert_called_once()


def test_failed_transition_aborts_transaction() -> None:
    db = MagicMock(spec=OracleDbHelper)
    scope = db.transaction.return_value
    db.session.return_value.__enter__.return_value.query_one.return_value = None
    scope.__enter__.return_value.execute.side_effect = [
        MagicMock(rowcount=count) for count in (1, 1, 0)
    ]
    with pytest.raises(Conflict):
        MesRuns(db, "A", "route", "op").finalize(REQUEST)
    assert scope.__exit__.call_args.args[0] is Conflict


def test_invalid_verdict() -> None:
    with pytest.raises(ValueError, match="verdict"):
        Result("req", "run", "UNKNOWN", 0)  # type: ignore[arg-type]


def test_retest_permission_rejects_truthy_strings() -> None:
    with pytest.raises(ValueError, match="boolean"):
        MesRuns(MagicMock(), "A", "R", "S", allow_retest="false")  # type: ignore[arg-type]


def test_unrelated_start_error_is_not_reconciled_as_duplicate() -> None:
    db = MagicMock(spec=OracleDbHelper)
    db.session.return_value.__enter__.return_value.query_one.return_value = None
    failure = IntegrityError("constraint failure")
    db.transaction.return_value.__enter__.return_value.execute.side_effect = failure
    with pytest.raises(IntegrityError) as caught:
        MesRuns(db, "A", "R", "S").start(Start("key", "sn"))
    assert caught.value is failure
    db.session.assert_called_once()
