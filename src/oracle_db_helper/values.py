"""Detach Oracle values while the owning connection is still borrowed."""

import oracledb

from .errors import ExecutionError, execution_error


def materialize(value: object, limit: int) -> object:
    if isinstance(value, oracledb.LOB):
        if value.type not in (oracledb.DB_TYPE_CLOB, oracledb.DB_TYPE_NCLOB, oracledb.DB_TYPE_BLOB):
            raise ExecutionError("Unsupported connection-bound Oracle value")
        try:
            size = value.size()
            if size > limit:
                raise ExecutionError("LOB exceeds the configured size limit")
            if size == 0:
                return b"" if value.type == oracledb.DB_TYPE_BLOB else ""
            return value.read(amount=size)
        except oracledb.Error as exc:
            raise execution_error(exc) from exc
    if isinstance(value, (oracledb.Cursor, oracledb.DbObject)):
        raise ExecutionError("Unsupported connection-bound Oracle value")
    return value
