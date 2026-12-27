"""Explicitly opt-in, disposable schema on the TASK-00 Colima Oracle container."""

import os
import re
import secrets
import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path

import oracledb
import pytest

from examples.mes_runs import SCHEMA
from oracle_db_helper import OracleConfig, OracleDbHelper

LOCAL = Path(__file__).resolve().parents[2] / "infra" / "oracle-local"
DOCKER = ["docker", "--context", "colima-oracle-helper"]
DSN = "127.0.0.1:1521/FREEPDB1"
IDENTITY = """select user, sys_context('USERENV','CON_NAME'),
                     sys_context('USERENV','DB_NAME') from dual"""


def admin(container: str, statement: str) -> str:
    sql = f"""whenever oserror exit failure
whenever sqlerror exit failure
set echo off verify off define off heading off feedback off
alter session set container=FREEPDB1;
{statement};
exit success
"""
    result = subprocess.run(
        [*DOCKER, "exec", "-i", container, "sqlplus", "-s", "/ as sysdba"],
        input=sql,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode:
        codes = re.findall(r"(?:ORA|SP2)-[0-9]+", result.stdout + result.stderr)
        raise RuntimeError(f"Local schema administration failed: {codes}")
    return result.stdout.strip()


@pytest.fixture(scope="session")
def local_config() -> Iterator[OracleConfig]:
    if os.environ.get("ORACLE_HELPER_LOCAL_TEST") != "1":
        pytest.skip("set ORACLE_HELPER_LOCAL_TEST=1 to use the TASK-00 test database")
    secret_file = Path(
        os.environ.get("ORACLE_HELPER_LOCAL_SECRET_FILE", LOCAL / "secrets/test-password")
    )
    if not secret_file.is_file():
        pytest.skip("TASK-00 local connection secret is missing")
    container = subprocess.check_output(
        [*DOCKER, "compose", "ps", "-q", "db"], cwd=LOCAL, text=True, timeout=10
    ).strip()
    assert re.fullmatch("[a-f0-9]{64}", container)
    endpoint = subprocess.check_output(
        [*DOCKER, "port", container, "1521/tcp"], text=True, timeout=10
    ).strip()
    assert endpoint == "127.0.0.1:1521"
    with (
        oracledb.connect(
            user="ORACLE_HELPER_TEST", password=secret_file.read_text().strip(), dsn=DSN
        ) as probe,
        probe.cursor() as cursor,
    ):
        cursor.execute(IDENTITY)
        assert probe.thin and cursor.fetchone() == ("ORACLE_HELPER_TEST", "FREEPDB1", "FREEPDB1")
        cursor.execute("select default_tablespace from user_users")
        space = cursor.fetchone()
        assert space and re.fullmatch(r"[A-Z][A-Z0-9_]*", space[0])
        tablespace = space[0]
        print(f"Oracle {probe.version}, Thin, python-oracledb {oracledb.__version__}")

    owner = "ODH_IT_" + secrets.token_hex(8).upper()
    password = "A" + secrets.token_hex(14)
    admin(
        container,
        f'create user {owner} identified by "{password}"'
        f"default tablespace {tablespace} quota 8M on {tablespace}",
    )
    try:
        admin(container, f"grant create session, create table, create procedure to {owner}")
        cfg = OracleConfig(
            user=owner,
            password=password,
            dsn=DSN,
            pool_max=2,
            acquire_attempts=1,
            acquire_timeout_ms=200,
        )
        with oracledb.connect(user=owner, password=password, dsn=DSN) as conn, conn.cursor() as c:
            c.execute(IDENTITY)
            assert c.fetchone() == (owner, "FREEPDB1", "FREEPDB1")
            c.execute(
                "create table samples (id number primary key, val number, txt clob, rawval blob)"
            )
            c.execute("create table station_events (event_id number primary key, voltage number)")
            c.execute("create table station_log (event_id number)")
            for statement in SCHEMA:
                c.execute(statement)
            c.execute("""create procedure list_samples(p_rows out sys_refcursor) as
                         begin open p_rows for select id, val from samples order by id; end;""")
            c.execute("""create function get_samples return sys_refcursor as r sys_refcursor;
                         begin open r for select count(*) from samples; return r; end;""")
        yield cfg
    finally:
        admin(container, f"drop user {owner} cascade")


@pytest.fixture
def db(local_config: OracleConfig) -> Iterator[OracleDbHelper]:
    helper = OracleDbHelper({"local": local_config})
    try:
        yield helper
    finally:
        helper.close()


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
