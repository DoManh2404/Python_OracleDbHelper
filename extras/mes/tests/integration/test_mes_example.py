from decimal import Decimal

import pytest

from extras.mes.examples.mes import check_connection, record_measurement
from oracle_db_helper import OracleDbHelper

pytestmark = pytest.mark.integration


def test_station_example(db: OracleDbHelper) -> None:
    assert check_connection(db)
    record_measurement(db, 1001, Decimal("3.32"))
    with db.session() as session:
        assert session.scalar("select voltage from station_events where event_id=1001") == Decimal(
            "3.32"
        )
        assert session.scalar("select count(*) from station_log where event_id=1001") == 1
