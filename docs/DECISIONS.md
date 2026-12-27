# Technical decisions

[Documentation](README.md) · [Public contract](API_CONTRACT.md) · [Validation history](history/VALIDATION.md)

The sections below group decisions by subject. Use the public contract for the exact behavior of the current release.

## Runtime and compatibility

- TASK-02 approved a synchronous, framework-independent API using python-oracledb, native pools, per-process mode, one connection per scope and thread-confined sessions.
- TASK-03 selected Python 3.12+ and setuptools. The development environment uses Python 3.13 separately from the local Oracle smoke-test venv.
- TASK-04 keeps pytest, Ruff and mypy in the optional dev extra. DEV-019 reuses that extra from the default uv development group to keep pip callers compatible.
- DEV-001–007 target 0.2.1. Pin the driver floor at 26.2.0, separate task stacks within each thread, validate parsed pool targets once, bound native integers, and derive offline package versions from pyproject.toml. The Windows installer reads the generated requirement. The wheel exposes PEP 561 types.
- DEV-019 uses a version-controlled universal `uv.lock` and Python 3.13 by default. CI also covers 3.12 and isolates minimum/latest driver overrides from the locked baseline. The packaging group provides pip on demand. Keep station installation independent of uv and retain the Windows hash manifests.

## Connections and shutdown

- TASK-05 names the per-database configuration OracleConfig as specified in the task. Driver mode remains process-wide. TNS alias identifies an Oracle Net destination, while the helper registry alias selects a configured pool.
- Pool sizing and bounded timeouts are configurable starting values, not measured capacity targets. Use seconds for connect timeout and milliseconds for pool wait and per-round-trip call timeout.
- TASK-06/07 keep raw connection scopes internal. DriverConfig selects process-wide Thin or Thick mode. The original minimum driver of 3.0 was superseded by 26.2.0 in 0.2.1.
- TASK-07 delegates slot waiting to the native timed-wait pool. Owner synchronization covers lifecycle and outstanding borrows, including in-flight acquire calls. Shutdown never force-closes a borrowed connection. Driver initialization, database operations and native close run outside the pool lifecycle lock.
- TASK-08 reconciles lazy creation with explicit startup. Session entry opens only its requested alias. Explicit open warms all enabled aliases and cleans up partial startup on failure. Pool-level synchronization keeps unrelated databases independent.
- DEV-009 validates all shutdown budgets against the platform threading limit before disabling admission. Cap the remaining shared budget at the original timeout to avoid rounding above the limit when subtracting monotonic timestamps.

## Transactions and commit outcomes

- A transaction owns commit/rollback. Retry is limited to acquire. Ambiguous commit requires application reconciliation.
- TASK-31 supersedes the implicit commit behavior of TASK-11/12/15. Applications open transaction scopes. Helper writes retain their signatures and delegate only to the current transaction of the same helper, alias, thread and asyncio task. Explicit partial batch success remains subject to the application's transaction boundary.
- TASK-15 uses a Transaction subtype of Session. Reads and writes share the borrowed connection and lower-level statement executors.
- TASK-14 reuses the existing write and pool lifecycle for commit, ambiguity, rollback and drop. A transaction retains its first operation failure even if the application catches it.
- TASK-16 adds explicit Oracle savepoint statements on the active transaction. Oracle owns the marks and their lifetime. A savepoint is for partial rollback during a healthy transaction; it cannot clear an earlier rollback-only failure.
- PostCommitCleanupError is separate from connection and transaction failures because the write is durable. Cross-thread scope completion aborts pending work.
- DEV-008 keeps innermost routing by default. Strict mode counts all transactions on this helper for the current thread and task, including different aliases. Explicit handles identify the intended connection even when generators share an owner. Reverse-order exit remains required.

## Queries and Oracle values

- Keep ordered tuples with metadata, named routine outputs and typed function results. Batch writes are atomic by default. REF CURSOR lifetime ends with the owning transaction.
- TASK-09 retains scalar from the approved API as an alias of query_scalar. query_one distinguishes a missing row (None) from a present tuple whose first value is None. All three fetch APIs run within the existing session scope.
- TASK-10 uses a cursor-local NUMBER output handler compatible with the supported driver floor. Dictionary mapping rejects duplicate exact labels and requires explicit projection aliases.
- TASK-13 uses fetchmany with per-cursor arraysize and prefetchrows. Read sessions and transactions track open streams and reclaim them at scope exit. A one-shot helper iterator owns its own session context.
- TASK-17/18 use driver-native named arguments, scalar bind variables and an explicit function return type. The transaction owns the cursor and commit boundary for both procedures and functions. Character and raw OUT/IN OUT binds require a positive capacity. Routine and formal identifiers are validated before invoking PL/SQL.
- TASK-19/20 keep REF CURSORs as transaction-owned streams and materialize bounded character/binary LOBs before release. Single-row DML RETURNING uses the existing Out descriptor and a separate DmlResult.outputs mapping.

## Reliability and verification

- TASK-21/22 preserve driver causes with sanitized error codes and allow bounded jittered retry only on the native pre-execution acquire boundary. No pool-wide wait settings change during a borrow.
- TASK-23/24 use standard structured logs, context-local correlation IDs, per-database optional routine allowlists and explicit TCPS configuration for structured endpoints.
- TASK-25 checks readiness through the existing alias pool, separates pool starvation from reachability failure, discards failed ping handles, and exposes pool statistics without opening new connections.
- TASK-27–28 use a disposable, quota-limited schema inside the verified TASK-00 PDB. Real load tests exercise pool saturation and recovery without restarting Oracle. The application login receives no extra privileges.

## Packaging and documentation

- TASK-33 targets standard CPython 3.12 and 3.13 on Windows x64 using one versioned helper wheel per release and separately pinned Windows dependencies. The station supplies Python. Each offline install targets a new venv and checks Thin import without opening a database. Thick deployments supply their own approved client.
- DEV-010 keeps the internal MES work plan in the repository and excludes it from source distributions. Public guides and tests remain packaged. Track hosted Windows CI and acceptance of the distributed bundles at a station separately.
- TASK-33 ships QA wheels and offline tests in a separate combined ZIP containing the exact two runtime archives. Station checks install into disposable environments and alter only an extracted wheel copy. Production environments do not require pytest.
- Keep stable paths for the public contract, architecture, decisions, progress, release guide and roadmap. Archive earlier evidence under `history/`. The MES plan stays at the top level of `docs/` so the source distribution exclusion still matches.

## Superseded decisions

These entries describe 0.1.0 and its migration. Since 0.2.0, helper writes require an explicit transaction.

- TASK-11 and TASK-15 originally allowed independent helper writes with their own commit boundaries. TASK-31 transferred ownership to the application.
- TASK-12 originally restricted partial success to independent batches. Today `tx.execute_many(..., allow_partial=True)` leaves accepted rows pending until the transaction exits.
- TASK-30 and TASK-32 kept the 0.1.0 artifacts separate when the transaction contract changed in 0.2.0. Restore a compatible application and wheel together.

- DEV-011 keeps MES identities and SQL in the application example. Use separate unique start and result keys, one current run per route, operation and SN, and one immutable receipt per run. The reference case records one integer microvolt reading. Only an authorized same-station retest may advance a completed predecessor. Read-only lookup returns None for an unconfirmed request. Unknown commit outcomes never cause automatic DML replay. Factory policy remains with the application owner.
- DEV-012 leaves pooled session defaults unchanged. The reference MES application avoids mutable session state. A stateful application must verify its baseline on the same lease before business SQL. The [experiment](PROGRESS.md#dev-012) exercises an internal discard signal. Any public reset or discard hook requires a separate compatibility review.
- DEV-013 and DEV-014 keep sizing inputs, request metrics and alert windows in the application. Use explicit creation status from MES writes to distinguish duplicate confirmations, including concurrent races. Example limits need factory approval.
- DEV-015 keeps retry limited to pre-SQL acquisition. On a healthy handle with pending work, attempt rollback once before disposal even after an uncertain commit. Preserve the original exception and discard the handle. The project owner declined a fallback SQL rollback after a failed driver rollback. The initial integrity failure blocked DEV-018.
- DEV-016 keeps the synthetic rule, unit and database expiry in a station-specific table committed with the run. Existing DEV-011 callers use the original schema. Separate measurement verdict from MES confirmation and require a current, authorized, saved PASS for the simulated gate. [Reference limits and timing](MES_STATION.md) await factory approval.
- DEV-017 follows the project owner's [policy B](MES_OUTAGE.md). Store measurements only for acknowledged runs. Block offline starts and release. Keep SQLite at the station, commit the unresolved marker before submission and use read-only reconciliation after any possible dispatch. Capacity, rate and retention values are local reference choices pending factory validation. DEV-018 was blocked at that review.
- DEV-015 follow-up uses an isolated capability check for the private Thin transport disconnect before admitting business SQL. The synchronous driver has no public abort in 26.2.0. After rollback failure, disconnect before pool drop and verify the handle is unusable. If that fails, quarantine the handle and stop admission to the affected pool. Preserve the primary error and the single rollback limit. Prefer a supported public equivalent when available. Requalify on driver changes. See [evidence and limitations](PROGRESS.md#dev-015).
- DEV-018 uses a [manually invoked TASK-00 scenario](MES_LOAD.md) to compare pool maxima 2 and 3 with the same synthetic workload. Keep timed load outside default testing. The requested exploratory profile sets no production limits and leaves library defaults unchanged.
