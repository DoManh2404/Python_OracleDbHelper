"""Ordered query results for the synchronous read API."""

from dataclasses import dataclass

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
