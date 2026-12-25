# Technical decisions

- TASK-02 approved a synchronous, framework-independent API using python-oracledb, native pools, per-process mode, one connection per scope and thread-confined sessions.
- A transaction owns commit/rollback. Retry is limited to acquire. Ambiguous commit requires application reconciliation.
- Keep ordered tuples with metadata, named routine outputs and typed function results. Batch writes are atomic. REF CURSOR lifetime ends with the session.
- TASK-03 selected Python 3.12+ and setuptools. The development environment uses Python 3.13 separately from the local Oracle smoke-test venv.
- TASK-04 keeps pytest, Ruff and mypy in the optional dev extra. Install with uv pip install --python .venv-dev/bin/python -e '.[dev]'.
- TASK-05 names the per-database configuration OracleConfig as specified in the task. Driver mode remains process-wide. TNS alias identifies an Oracle Net destination, while the future helper registry alias selects a configured pool.
- Pool sizing and bounded timeouts are configurable starting values, not measured capacity targets. Use seconds for connect timeout and milliseconds for pool wait and per-round-trip call timeout.
- TASK-06/07 keep raw connection scopes internal for use by the future helper/session layer. DriverConfig is process-wide. Driver calls use explicit Thin selection and driver-parsed connection descriptors in Thick mode. The runtime dependency floor is python-oracledb 3.0 for thick_mode_dsn_passthrough.
- TASK-07 delegates slot waiting to the native timed-wait pool. Owner synchronization covers lifecycle and outstanding borrows, including in-flight acquire calls. Shutdown never force-closes a borrowed connection. Driver initialization, database operations and native close run outside the pool lifecycle lock.
- TASK-08 reconciles lazy creation with explicit startup. Session entry opens only its requested alias. Explicit open warms all enabled aliases and cleans up partial startup on failure. Pool-level synchronization keeps unrelated databases independent.
- TASK-09 retains scalar from the approved API as an alias of query_scalar. query_one distinguishes a missing row (None) from a present tuple whose first value is None. All three fetch APIs run within the existing session scope.
- TASK-10 uses a cursor-local NUMBER output handler compatible with the supported driver floor. Dictionary mapping rejects duplicate exact labels and requires explicit projection aliases.
- TASK-11 exposes independent writes on OracleDbHelper. Each operation owns a single transaction and delegates rollback/drop on failure to the existing pool cleanup. The internal statement executors never commit, allowing later transaction scope reuse.
- TASK-12 implements explicit partial success for independent batches only. The default remains atomic. All chunks share one commit boundary, including when collecting row-level errors in opt-in mode.
- TASK-13 uses fetchmany with per-cursor arraysize and prefetchrows. Read sessions and transactions track open streams and reclaim them at scope exit. A one-shot helper iterator owns its own session context.
- TASK-14 reuses the existing write and pool lifecycle for commit, ambiguity, rollback and drop. A transaction retains its first operation failure even if the application catches it.
- TASK-15 uses a Transaction subtype of Session. Reads and writes share the borrowed connection and lower-level statement executors. Independent helper writes retain their original commit boundary.
- TASK-16 adds explicit Oracle savepoint statements on the active transaction. Oracle owns the marks and their lifetime. A savepoint is for partial rollback during a healthy transaction; it cannot clear an earlier rollback-only failure.
- TASK-17/18 use driver-native named arguments, scalar bind variables and an explicit function return type. The transaction owns the cursor and commit boundary for both procedures and functions. Character and raw OUT/IN OUT binds require a positive capacity. Routine and formal identifiers are validated before invoking PL/SQL.
- TASK-19/20 keep REF CURSORs as transaction-owned streams and materialize bounded character/binary LOBs before release. Single-row DML RETURNING uses the existing Out descriptor and a separate DmlResult.outputs mapping.
- TASK-21/22 preserve driver causes with sanitized error codes and allow bounded jittered retry only on the native pre-execution acquire boundary. No pool-wide wait settings change during a borrow.
- TASK-23/24 use standard structured logs, context-local correlation IDs, per-database optional routine allowlists and explicit TCPS configuration for structured endpoints.
- TASK-25 checks readiness through the existing alias pool, separates pool starvation from reachability failure, discards failed ping handles, and exposes pool statistics without opening new connections.
- TASK-27–28 use a disposable, quota-limited schema inside the verified TASK-00 PDB. Real load tests exercise pool saturation and recovery without restarting Oracle. The application login receives no extra privileges.
- TASK-30 retains 0.1.0 for internal validation until the deployment environment and factory release gates in RELEASE.md have been verified.
- TASK-31 supersedes the implicit commit behavior of TASK-11/12/15. Applications open transaction scopes. Helper writes retain their signatures and delegate only to the current transaction of the same helper, alias and thread. Explicit partial batch success remains subject to the application's transaction boundary.
- PostCommitCleanupError is separate from connection and transaction failures because the write is durable. Cross-thread scope completion aborts pending work.

- TASK-32 uses internal version 0.2.0 to identify the change in transaction ownership. Keep the 0.1.0 artifacts separate and pair each application with its compatible wheel. Factory release approval remains pending.

- TASK-33 targets standard CPython 3.12 and 3.13 on Windows x64 using the 0.2.0 helper wheel and separately pinned Windows dependencies. The station supplies Python. Each offline install targets a new venv and checks Thin import without opening a database. Thick deployments supply their own approved client.

- DEV-001–007 target 0.2.1. Pin the driver floor at 26.2.0, separate task stacks within each thread, validate parsed pool targets once, bound native integers, and derive offline package versions from pyproject.toml. The Windows installer reads the generated requirement. The wheel exposes PEP 561 types.

- DEV-008 keeps innermost routing by default. Strict mode counts all transactions on this helper for the current thread and task, including different aliases. Explicit handles identify the intended connection even when generators share an owner. Reverse-order exit remains required.
- DEV-009 validates all shutdown budgets against the platform threading limit before disabling admission. Cap the remaining shared budget at the original timeout to avoid rounding above the limit when subtracting monotonic timestamps.
- DEV-010 keeps the internal MES work plan in the repository and excludes it from source distributions. Public guides and tests remain packaged. Track hosted Windows CI and acceptance of the distributed bundles at a station separately.
