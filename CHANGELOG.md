# Changelog

## 0.2.1 · Internal build

- Require oracledb 26.2.0 or later and ship inline type information.
- Isolate transactions by thread and asyncio task. Reject out-of-order completion and pending cancellation.
- Reject conflicting DSN settings and oversized configuration values. Report live pool limits.
- Derive Windows bundle versions from project metadata and verify wheel integrity.

## 0.2.0 · Internal build · 2026-12-14

- Applications must open a transaction before calling helper methods for single or batch writes. See the migration guide in the README.
- Added PostCommitCleanupError for cleanup failures after a confirmed commit. Exiting a transaction on another thread now prevents commit.
- Applications can inspect individual row errors with `tx.execute_many(..., allow_partial=True)` before deciding whether to commit.

## 0.1.0 · Internal build

- Created the `oracle_db_helper` package using a `src/` layout, setuptools and the `oracledb` driver.
- Added per-alias pools, Thin and Thick modes, queries, streaming, batches, transactions and savepoints.
- Added procedures and functions with named binds and REF CURSOR support, bounded LOB reads and DML RETURNING.
- Added health checks, pool statistics, correlation IDs in logs and connection acquisition retries.
- Added local Oracle Free tests, light load tests, MES and FastAPI examples and offline wheel installation instructions.
