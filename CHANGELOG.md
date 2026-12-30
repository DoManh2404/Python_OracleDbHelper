# Changelog

## Unreleased

- DEV-020 moves the MES reference application and Windows tooling into `extras/mes` and `extras/windows` in the checkout. Both are excluded from source and wheel distributions. Django and FastAPI examples use application-supplied configuration. The library API and dependency range are unchanged.

- DEV-017 adds a station-side SQLite outbox for existing run results and read-only reconciliation after interrupted dispatch.

- DEV-016 adds a simulated voltage station with authorization, expiry, retest history and read-only recovery of lost confirmations.

- DEV-013 and DEV-014 add application examples for sizing pools and monitoring MES requests.
- DEV-015 disconnects failed Thin transactions before pool disposal to prevent late persistence after rollback failure. See [verified driver and limitations](docs/PROGRESS.md#dev-015).

## 0.2.2 · Internal build

- DEV-011 adds an application example for idempotent MES starts, result reconciliation and retests, with offline and Oracle tests. The helper API is unchanged.

- DEV-008 adds opt-in `strict_transaction=True` to reject implicit single and batch writes across overlapping transactions. The default keeps 0.2.1 routing. Use explicit transaction handles when generators interleave.
- DEV-009 rejects shutdown timeouts outside `[0, threading.TIMEOUT_MAX]`, including NaN, before disabling a helper, alias or pool.
- DEV-010 aligns contributor and release guidance and extends regression coverage for interleaved transactions and shutdown boundaries.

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
