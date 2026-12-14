"""DML operations on a caller-owned connection; transaction completion is external."""

from collections.abc import Iterable, Mapping
from itertools import batched

import oracledb

from .errors import BatchError, BindError, ExecutionError
from .routines import bind_variable
from .sql import named_binds, operation_cursor
from .types import BatchRowError, DmlResult, Out, TypedIn
from .values import materialize

DML_VERBS = ("INSERT", "UPDATE", "DELETE", "MERGE")


def validate_batch_size(batch_size: int) -> None:
    """Validate the chunk size before starting array DML."""
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")


def execute(conn: oracledb.Connection, sql: str, binds: dict[str, object], limit: int) -> DmlResult:
    """Execute one validated statement without committing."""
    with operation_cursor(conn) as cursor:
        params = binds.copy()
        outputs: dict[str, oracledb.Var] = {}
        for key, value in binds.items():
            if isinstance(value, (Out, TypedIn)):
                var = bind_variable(cursor, value)
                params[key] = var
                if isinstance(value, Out):
                    outputs[key] = var
        cursor.execute(sql, params)
        count = cursor.rowcount
        if outputs and count > 1:
            raise ExecutionError("RETURNING supports at most one affected row")
        values: dict[str, object] = {}
        if count:
            for key, var in outputs.items():
                returned = var.getvalue()
                if not isinstance(returned, list) or len(returned) != 1:
                    raise ExecutionError("Expected one DML RETURNING value")
                values[key] = materialize(returned[0], limit)
        return DmlResult(count, outputs=values)


def execute_many(
    conn: oracledb.Connection,
    sql: str,
    rows: Iterable[Mapping[str, object]],
    batch_size: int,
    allow_partial: bool,
) -> DmlResult:
    """Aggregate affected rows and translate chunk-local errors into input offsets."""
    affected = offset = 0
    errors: list[BatchRowError] = []
    names: set[str] | None = None
    with operation_cursor(conn) as cursor:
        for chunk in batched((named_binds(row) for row in rows), batch_size):
            binds = list(chunk)
            if names is None:
                names = set(binds[0])
            if any(row.keys() != names for row in binds):
                raise BindError("Batch rows must have identical bind names")
            try:
                cursor.executemany(sql, binds, batcherrors=True)
                reported = cursor.getbatcherrors()
            except oracledb.Error as exc:
                raise BatchError() from exc
            errors.extend(BatchRowError(offset + item.offset, item.code) for item in reported)
            if reported and not allow_partial:
                raise BatchError(tuple(errors))
            affected += cursor.rowcount
            offset += len(chunk)
    return DmlResult(affected, tuple(errors))
