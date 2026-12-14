"""Ordered query results for the synchronous read API."""

from dataclasses import dataclass, field

import oracledb

type Row = tuple[object, ...]


@dataclass(frozen=True, slots=True)
class Column:
    """Name and Oracle type of a projected column, in result order."""

    name: str
    type_code: oracledb.DbType


@dataclass(frozen=True, slots=True)
class QueryResult:
    """Materialized rows and their column metadata, including for empty results."""

    columns: tuple[Column, ...]
    rows: tuple[Row, ...]

    def as_dicts(self) -> tuple[dict[str, object], ...]:
        """Map rows by exact column name, requiring unique projection labels."""
        names = tuple(column.name for column in self.columns)
        if len(names) != len(set(names)):
            raise ValueError("Dictionary rows require unique column names; use SQL aliases")
        return tuple(dict(zip(names, row, strict=True)) for row in self.rows)


@dataclass(frozen=True, slots=True)
class BatchRowError:
    """Zero-based input index and Oracle code for one rejected row."""

    index: int
    code: int


@dataclass(frozen=True, slots=True)
class DmlResult:
    """Affected row count and row errors from opt-in partial batch execution."""

    rowcount: int
    errors: tuple[BatchRowError, ...] = ()
    outputs: dict[str, object] = field(default_factory=dict, repr=False)


type BindType = type | oracledb.DbType


@dataclass(frozen=True, slots=True)
class TypedIn:
    """An IN value with an explicit driver bind type, including typed NULL."""

    value: object = field(repr=False)
    type: BindType


@dataclass(frozen=True, slots=True)
class Out:
    """An OUT bind with an explicit capacity for character or raw values."""

    type: BindType
    size: int | None = None


@dataclass(frozen=True, slots=True)
class InOut:
    """An IN OUT bind initialized with the supplied value."""

    value: object = field(repr=False)
    type: BindType
    size: int | None = None


@dataclass(frozen=True, slots=True)
class CallResult:
    """Function return value and caller-named OUT and IN OUT values."""

    value: object = field(repr=False)
    outputs: dict[str, object] = field(repr=False)


@dataclass(frozen=True, slots=True)
class PoolStats:
    """Snapshot of native open and borrowed connections."""

    opened: int
    busy: int
    maximum: int


@dataclass(frozen=True, slots=True)
class HealthStatus:
    """Readiness at the time of a bounded local probe."""

    alias: str
    healthy: bool
    latency_ms: float
    reason: str
    pool: PoolStats
