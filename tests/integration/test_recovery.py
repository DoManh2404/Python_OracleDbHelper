"""Verify rollback and lease disposal using an independent Oracle observer."""

from unittest.mock import patch

import oracledb
import pytest

from oracle_db_helper import BatchError, IntegrityError, OracleConfig, OracleDbHelper

pytestmark = pytest.mark.integration


def test_batch_rollback_and_recovery(db: OracleDbHelper, local_config: OracleConfig) -> None:

    sql = "insert into samples (id) values (:id)"
    bind = {"id": 15101}
    with pytest.raises(BatchError), db.transaction() as tx:
        tx.execute_many(sql, [bind, bind], batch_size=1)
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as observer,
        observer.cursor() as cursor,
    ):
        cursor.execute("select count(*) from samples where id=:id", bind)
        assert cursor.fetchone() == (0,)
        assert db.health_check().healthy
        with db.transaction() as tx:
            tx.execute(sql, {"id": 15102})
        cursor.execute("select count(*) from samples where id=:id", {"id": 15102})
        assert cursor.fetchone() == (1,)
    assert db.pool_stats().busy == 0


def test_failed_rollback_isolated_from_neighbor(
    db: OracleDbHelper, local_config: OracleConfig
) -> None:
    """Fail a second write and rollback while another lease has pending work."""
    insert = "insert into samples (id) values (:id)"
    identity = "select dbms_session.unique_session_id from dual"
    victim, adjacent, fresh = ({"id": key} for key in (15201, 15202, 15203))
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as observer,
        observer.cursor() as cursor,
    ):
        observer.call_timeout = 5000
        with db.transaction() as other:
            other.execute(insert, adjacent)
            neighbor_id = other.scalar(identity)
            with (
                patch.object(oracledb.Connection, "rollback", side_effect=oracledb.Error()) as undo,
                pytest.raises(IntegrityError) as primary,
                db.transaction() as tx,
            ):
                victim_id = tx.scalar(identity)
                assert victim_id != neighbor_id
                tx.execute(insert, victim)
                tx.execute(insert, victim)
            assert primary.value.code == "ORA-00001"
            assert isinstance(primary.value.__cause__, oracledb.Error)
            assert any("cleanup" in note for note in primary.value.__notes__)
            undo.assert_called_once()
            assert db.pool_stats().busy == 1
            # Reclaim the same unique key. A late logoff commit would cause ORA-00001
            # and a lingering unresolved transaction would hold the lock.
            cursor.execute(insert, victim)
            observer.rollback()
            assert other.scalar(identity) == neighbor_id
            assert other.scalar("select count(*) from samples where id=:id", adjacent) == 1
            with db.transaction() as replacement:
                assert replacement.scalar(identity) not in (victim_id, neighbor_id)
                replacement.execute(insert, fresh)
        cursor.execute(
            "select id from samples where id in (:victim,:adjacent,:fresh) order by id",
            {"victim": victim["id"], "adjacent": adjacent["id"], "fresh": fresh["id"]},
        )
        assert cursor.fetchall() == [(adjacent["id"],), (fresh["id"],)]
    assert db.pool_stats().busy == 0
    assert db.health_check().healthy
