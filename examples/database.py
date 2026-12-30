"""Application configuration and a read-only Oracle connectivity check."""

import os

from oracle_db_helper import OracleConfig, OracleDbHelper


def configured_helper() -> OracleDbHelper:
    """Read the application's settings without opening a connection."""
    config = OracleConfig(
        user=os.environ["ORACLE_USER"],
        password=os.environ["ORACLE_PASSWORD"],
        dsn=os.environ["ORACLE_DSN"],
    )
    return OracleDbHelper({"main": config}, strict_transaction=True)


if __name__ == "__main__":
    db = configured_helper()
    try:
        with db.session() as session:
            print(session.scalar("select 1 from dual"))
    finally:
        db.close()
