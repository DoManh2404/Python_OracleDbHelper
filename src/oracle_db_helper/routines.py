"""Scalar PL/SQL parameter binding for transaction-owned cursors."""

from collections.abc import Mapping
from datetime import date, datetime, timedelta
from decimal import Decimal

import oracledb

from .errors import BindError
from .sql import named_binds, oracle_identifier
from .types import BindType, CallResult, InOut, Out, TypedIn

_SIZED = (
    str,
    bytes,
    oracledb.DB_TYPE_VARCHAR,
    oracledb.DB_TYPE_NVARCHAR,
    oracledb.DB_TYPE_CHAR,
    oracledb.DB_TYPE_NCHAR,
    oracledb.DB_TYPE_RAW,
)
_SCALARS = (
    *_SIZED,
    bool,
    int,
    float,
    Decimal,
    date,
    datetime,
    timedelta,
    oracledb.DB_TYPE_NUMBER,
    oracledb.DB_TYPE_BINARY_FLOAT,
    oracledb.DB_TYPE_BINARY_DOUBLE,
    oracledb.DB_TYPE_BINARY_INTEGER,
    oracledb.DB_TYPE_BOOLEAN,
    oracledb.DB_TYPE_DATE,
    oracledb.DB_TYPE_TIMESTAMP,
    oracledb.DB_TYPE_TIMESTAMP_TZ,
    oracledb.DB_TYPE_TIMESTAMP_LTZ,
    oracledb.DB_TYPE_INTERVAL_DS,
)


def scalar_type(spec: BindType) -> BindType:
    """Resolve a supported scalar bind type while preserving NUMBER precision."""
    if spec not in _SCALARS:
        raise BindError("Expected a supported scalar Oracle or Python bind type")
    return Decimal if spec is oracledb.DB_TYPE_NUMBER else spec


def _variable(cursor: oracledb.Cursor, param: Out | InOut | TypedIn) -> oracledb.Var:
    typ = scalar_type(param.type)
    size = None if isinstance(param, TypedIn) else param.size
    if not isinstance(param, TypedIn) and typ in _SIZED:
        if type(size) is not int or size < 1:
            raise BindError("Character and RAW outputs require a positive size")
    elif size is not None:
        raise BindError("Size is only supported for character and RAW outputs")
    if isinstance(param, TypedIn) and typ in _SIZED and isinstance(param.value, (str, bytes)):
        size = len(param.value)
    if (
        isinstance(param, InOut)
        and isinstance(param.value, (str, bytes))
        and size is not None
        and len(param.value) > size
    ):
        raise BindError("Initial IN OUT value exceeds its declared capacity")
    var = cursor.var(typ, size=size or 0)
    if isinstance(param, (TypedIn, InOut)):
        var.setvalue(0, param.value)
    return var


def call(
    cursor: oracledb.Cursor,
    name: str,
    binds: Mapping[str, object] | None,
    *,
    return_type: BindType | None = None,
) -> CallResult:
    """Invoke a validated routine once and extract variable values before cursor close."""
    oracle_identifier(name, max_parts=3)
    arguments = named_binds(binds) if binds is not None else {}
    seen: set[str] = set()
    outputs: dict[str, oracledb.Var] = {}
    for key, param in arguments.items():
        oracle_identifier(key)
        if key.upper() in seen:
            raise BindError("Duplicate named routine parameter")
        seen.add(key.upper())
        if isinstance(param, (Out, InOut, TypedIn)):
            var = _variable(cursor, param)
            if isinstance(param, (Out, InOut)):
                outputs[key] = var
            arguments[key] = var
        elif param is not None and not isinstance(
            param, (bool, int, float, Decimal, str, bytes, date, timedelta)
        ):
            raise BindError("Expected a scalar IN value or a typed routine parameter")

    value = None
    if return_type is None:
        cursor.callproc(name, keyword_parameters=arguments)
    else:
        value = cursor.callfunc(name, return_type, keyword_parameters=arguments)
    return CallResult(value, {key: var.getvalue() for key, var in outputs.items()})
