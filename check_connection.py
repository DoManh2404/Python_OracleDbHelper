from pathlib import Path

import oracledb

password_file = Path(__file__).parent / "secrets" / "test-password"
with oracledb.connect(
    user="ORACLE_HELPER_TEST",
    password=password_file.read_text().strip(),
    dsn="127.0.0.1:1521/FREEPDB1",
) as connection, connection.cursor() as cursor:
    cursor.execute("SELECT 1 FROM DUAL")
    result = cursor.fetchone()
    cursor.execute("SELECT USER, SYS_CONTEXT('USERENV', 'CON_NAME') FROM DUAL")
    identity = cursor.fetchone()
    if not connection.thin or result != (1,) or identity != ("ORACLE_HELPER_TEST", "FREEPDB1"):
        raise RuntimeError("Unexpected connection mode, identity or query result")
    print("Thin Mode |", *identity, "| SELECT 1 FROM DUAL =", result[0])
