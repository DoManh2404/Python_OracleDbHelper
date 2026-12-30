"""Run from the checkout with python -m extras.mes.examples.mes to check a database."""

import os
from decimal import Decimal

from oracle_db_helper import OracleConfig, OracleDbHelper


def configured_helper() -> OracleDbHelper:
    config = OracleConfig(
        dsn=os.environ["ORACLE_DSN"],
        user=os.environ["ORACLE_USER"],
        password=os.environ["ORACLE_PASSWORD"],
    )
    return OracleDbHelper({"mes": config})


def check_connection(db: OracleDbHelper) -> bool:
    with db.session() as session:
        return session.scalar("select 1 from dual") == 1


def record_measurement(db: OracleDbHelper, event_id: int, voltage: Decimal) -> None:
    """The station supplies a persistent event ID; station_events.event_id is unique."""
    with db.transaction() as tx:
        tx.execute(
            "insert into station_events(event_id, voltage) values (:id, :voltage)",
            {"id": event_id, "voltage": voltage},
        )
        tx.execute(
            "insert into station_log(event_id) values (:id)",
            {"id": event_id},
        )


if __name__ == "__main__":
    helper = configured_helper()
    try:
        print("OK" if check_connection(helper) else "Unexpected query result")
    finally:
        helper.close()
