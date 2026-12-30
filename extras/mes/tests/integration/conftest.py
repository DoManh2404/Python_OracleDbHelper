"""Extend the disposable Oracle test schema only for MES scenarios."""

import re
import subprocess
from collections.abc import Callable

import oracledb
import pytest

from extras.mes.examples.mes_runs import SCHEMA
from oracle_db_helper import OracleConfig
from tests.integration.fixtures import DOCKER, LOCAL, admin
from tests.integration.fixtures import db as db
from tests.integration.fixtures import local_config as local_config


@pytest.fixture(scope="session", autouse=True)
def mes_schema(local_config: OracleConfig) -> None:
    with (
        oracledb.connect(
            user=local_config.user, password=local_config.password, dsn=local_config.dsn
        ) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute("create table station_events (event_id number primary key, voltage number)")
        cursor.execute("create table station_log (event_id number)")
        for statement in SCHEMA:
            cursor.execute(statement)


@pytest.fixture
def disposable_owner(local_config: OracleConfig) -> tuple[str, str]:
    container = subprocess.check_output(
        [*DOCKER, "compose", "ps", "-q", "db"], cwd=LOCAL, text=True, timeout=10
    ).strip()
    assert re.fullmatch("[a-f0-9]{64}", container)
    owner = local_config.user
    if not re.fullmatch("ODH_IT_[A-F0-9]{16}", owner):
        raise ValueError("Expected a disposable test owner")

    return container, owner


@pytest.fixture
def session_count(disposable_owner: tuple[str, str]) -> Callable[[], int]:
    """Count only disposable schema sessions without granting catalog access to the app."""
    container, owner = disposable_owner

    def count() -> int:
        statement = (
            f"variable owner varchar2(32)\nexec :owner := '{owner}'\n"
            "select count(*) from v$session where username=:owner"
        )
        return int(admin(container, statement))

    return count


@pytest.fixture
def oracle_usage(disposable_owner: tuple[str, str]) -> Callable[[], tuple[int, int, int]]:
    """Sample sessions, current cursors and PGA bytes for the disposable owner."""
    container, owner = disposable_owner

    def sample() -> tuple[int, int, int]:
        statement = (
            f"variable owner varchar2(32)\nexec :owner := '{owner}'\n"
            """select count(distinct s.sid)||','||
               nvl(sum(case when n.name='opened cursors current' then t.value end),0)||','||
               nvl(sum(case when n.name='session pga memory' then t.value end),0)
               from v$session s join v$sesstat t on t.sid=s.sid
               join v$statname n on n.statistic#=t.statistic#
               where s.username=:owner and n.name in ('opened cursors current','session pga memory')
            """
        )
        sessions, cursors, pga = admin(container, statement.strip()).split(",")
        return int(sessions), int(cursors), int(pga)

    return sample
