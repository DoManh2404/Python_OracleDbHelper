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
