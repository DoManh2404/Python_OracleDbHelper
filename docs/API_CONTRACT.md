# OracleDbHelper public API · 0.2.2

[Documentation](README.md) · [Architecture](ARCHITECTURE.md) · [Release guide](RELEASE.md)

Import public names from `oracle_db_helper`. A helper owns pools. A session borrows one connection. A transaction extends the session API with writes and commits once on successful exit. The application owns its queries, binds and business rules.

| Owner | Operations | Reference |
|---|---|---|
| `OracleConfig`, `DriverConfig` | Connection targets, driver mode, pool limits | [Configuration](#configuration) |
| `OracleDbHelper` | `open`, `session`, `transaction`, `close_alias`, `close` | [Connections and shutdown](#connections-and-shutdown) |
| `Session`, `Transaction` | `query`, `query_one`, `query_scalar`, `scalar` | [Queries](#queries-and-row-mapping) |
| Session or helper | `query_iterator`, plus `stream` on sessions | [Streaming](#streaming) |
| Transaction or helper | `execute`, `execute_many` within an active scope | [Writes](#transactions-and-writes) |
| `Transaction` | `savepoint`, `rollback_to`, `call_procedure`, `call_function` | [Savepoints](#savepoints) · [PL/SQL](#procedures-and-functions) |
| Application | Handle cursors, LOBs, RETURNING and exceptions | [Oracle results](#oracle-results) · [Failures](#failures-and-retry) |
| `OracleDbHelper` | `health_check`, `pool_stats` | [Operations](#operations) |

## Configuration

Import OracleConfig and ConfigurationError from oracle_db_helper. Construct OracleConfig with keyword arguments. It validates local values at construction and is immutable. All target names, user and password are omitted from repr. Treat the actual fields as sensitive, including when serializing the dataclass.

| Fields | Contract |
|---|---|
| user, password | Required nonblank strings, preserved verbatim. Password authentication is the first supported configuration. |
| dsn or tns_alias | One nonblank Oracle DSN or net service alias supplied by the application. Pass host components only in the separate host form. Driver resolution is deferred. |
| host, port, service_name or sid | Host requires exactly one of service_name and sid. Port defaults to 1521 and ranges from 1 to 65535. |
| pool_min, pool_max, pool_increment | Defaults 1, 4, 1. Minimum may be zero. Maximum is positive and at least the minimum. A growing pool requires a positive increment. A fixed pool also accepts zero increment. |
| connect_timeout_s | Positive integer seconds for transport connection establishment. Default 10. |
| acquire_timeout_ms | Positive integer milliseconds to wait for a pool slot. Default 5000. |
| call_timeout_ms | Positive integer milliseconds per database round trip. Default 30000. |
| acquire_attempts | 1–5 attempts, default 2. See [retry policy](#failures-and-retry). |
| max_lob_size | Positive integer, default 8,388,608 units per value. See [Oracle results](#oracle-results). |
| slow_operation_ms | Positive integer, default 1000 ms. |
| allowed_routines | Optional frozenset of validated names. An empty set disables routine calls. |
| protocol, wallet_location, wallet_password | Default tcp. Explicit tcps requires a host target. A wallet requires tcps and a wallet password requires a location. |

Invalid values and conflicting fields raise ConfigurationError, a subtype of OracleDbHelperError and ValueError. Validation performs no DNS, TNS lookup or database I/O. Timeout enforcement belongs to the connection and pool implementation.

The minimum driver is oracledb 26.2.0. The installed package includes py.typed. The upper limit for pool sizes, increments, `acquire_timeout_ms` and `call_timeout_ms` is 2,147,483,647. The transport timeout accepts at most 2,147,483 seconds.

DriverConfig defaults to Thin. For Thick, select mode="thick" and optionally supply lib_dir. The driver owns process mode selection, including conflicts with Oracle clients initialized elsewhere. ConfigurationError retains the original driver failure.

A pool resolves its DSN or TNS alias once before opening. Conflicting pool limits, wait mode, timeout, retry and server DN matching settings raise ConnectionConfigurationError before pool creation. While open, pool_stats reports the native pool maximum.

## Connections and shutdown

Construct `OracleDbHelper(databases, driver=..., *, strict_transaction=False)` with a mapping or an iterable of (alias, OracleConfig) pairs. Aliases are nonblank, case-sensitive and unique, with no outer whitespace. Use pairs when importing entries from a source where duplicates may occur. A Python dictionary has already collapsed duplicate keys. Driver mode is shared across aliases in the process.

Entering helper.session(alias) initializes only that pool and borrows one connection. Omit the alias only for a single configured database. Explicit helper.open() warms all enabled pools. If warm-up fails, the helper initiates shutdown and reports the original failure. Concurrent sessions on different pools can initialize independently.

### Lease ownership

The internal standalone_connection scope owns and closes its physical connection. NativePool owns a single native driver pool. Its acquire scope borrows a connection on behalf of the execution layer. That layer must use the handle synchronously on its owning thread, inside the scope. Applications borrow sessions using OracleDbHelper.session().

Borrow sets call_timeout and disables autocommit. Standalone close lets the driver roll back uncommitted work. Pool cleanup checks health and rolls back pending work on a healthy handle before release or disposal. A discarded handle does not prove rollback. If cleanup also fails, stop writes and reconcile independently. See [failed rollback disposal](#failed-rollback-disposal). A cleanup failure during another exception is recorded on the primary exception. PoolTimeoutError distinguishes a timed-out pool wait from other ConnectionError failures.

### Shutdown

Helper `close()`, `close_alias()` and native pool `close()` accept timeouts from zero through `threading.TIMEOUT_MAX` seconds inclusive. Zero skips waiting for busy leases. Negative, oversized, infinite and NaN values raise `ValueError` before any shutdown state changes.

Pool close(timeout) uses seconds, with 30 seconds by default, for waiting on initialization, pending acquires, borrowed handles and another closing thread. The final native close is synchronous. Shutdown is terminal for this owner. After ShutdownTimeoutError or a native close failure, another close call can finish cleanup. Construct a new owner to open a new pool.

close_alias(alias, timeout=30) disables that alias for the lifetime of the helper. Other aliases keep serving sessions. close(timeout=30) blocks admission across the registry and attempts every pool using one drain budget in seconds. Existing sessions finish their scope. Retry close after a drain timeout. An alias closed individually still counts toward the requirement to specify an alias on a multi-database helper.

## Queries and row mapping

| Session operation | Result on success | No row |
|---|---|---|
| query(sql, binds=None) | QueryResult with columns (name, Oracle type) and rows in projection order | `rows == ()`, metadata retained |
| query_one(sql, binds=None) | First row as a tuple, including a row of NULL values | None |
| query_scalar(sql, binds=None), also named scalar | First column of first row, including None for SQL NULL | NoDataError |

Pass application-controlled SELECT or WITH queries and a mapping of names to bind values. Use keys without the colon, as in `session.query_one("select :id from dual", {"id": item_id})`. Map dynamic identifiers to an application allowlist.

Query methods own and close their cursor. The session retains the connection for subsequent operations until scope exit. Invalid bind shapes raise BindError. Driver execution/fetch failures raise ExecutionError with their cause. A closed or foreign-thread session rejects access before touching the driver. Use a database account with read-only privileges when read-only access must be enforced by Oracle.

QueryResult.rows keeps tuples in projection order. QueryResult.as_dicts() returns a tuple of dictionaries preserving exact column labels and case. Duplicate labels raise ValueError even for an empty result. Use explicit SQL aliases to resolve them. SQL NULL remains None and datetime values retain the representation supplied by the driver. The query cursor requests int for a declared integral NUMBER (positive precision, zero scale) and Decimal for other NUMBER metadata. Binary floating-point types use the driver's normal mapping.

Query values are detached before the connection is returned. See [Oracle results](#oracle-results) for LOB limits and supported cursor types.

## Streaming

Use `with session.stream(sql, binds, fetch_size=100) as rows` to iterate ordered tuples with column metadata at `rows.columns`. `session.query_iterator` is the same operation. A stream fetches its next batch on demand and uses the same exact-number mapping as query. Set fetch_size to a positive integer. Iteration retains one batch in Python; driver fetch and prefetch buffers are also sized in rows. Memory per batch depends on row width. Exhaustion, explicit close and context exit close the cursor. An early break inside a with block closes it at block exit. The session closes abandoned streams before returning its connection.

For a single query use `with helper.query_iterator(sql, binds, fetch_size=100, alias="main") as rows`. The helper borrows the connection at context entry and releases it at context exit. An enclosing session or transaction retains its own lease after a stream closes.

## Transactions and writes

Version 0.2.0 supersedes the independent writes in 0.1.0. Open a transaction explicitly, even for a single write. Prefer tx.execute and tx.execute_many. The helper methods `execute(sql, binds=None, *, alias=None)` and `execute_many(sql, rows, batch_size=1000, *, alias=None, allow_partial=False)` retain their signatures and delegate to the innermost transaction of that helper on the current thread and asyncio task by default. Its alias must match the requested alias. Specify the alias on multi-database helpers. A missing or mismatched transaction raises TransactionError before SQL execution or batch iteration.

Each session, transaction and stream belongs to its opening thread and asyncio task. With `strict_transaction=True`, after checking the innermost alias, helper writes raise `TransactionError` if this helper has more than one transaction for that owner, even across aliases. This check precedes SQL execution and batch iteration. Generators share their owner's stack across `yield`. Prefer passing explicit handles and calling `tx.execute()` or `tx.execute_many()` to keep each write on its intended connection. Closing nested transactions out of order invalidates the affected scopes. Each rolls back on exit. Cancellation escaping a transaction or pending at commit prevents commit. Driver calls remain synchronous.

Pass the transaction to each collaborating function. In this example `measurements` yields mappings with keys `id` and `value`.

```python
with helper.transaction("main") as tx:
    tx.execute("UPDATE test_runs SET status=:status WHERE id=:id",
               {"status": "complete", "id": run_id})
    tx.execute_many("INSERT INTO measurements (run_id, value) VALUES (:id, :value)",
                    measurements, batch_size=200)
    count = tx.scalar("SELECT COUNT(*) FROM measurements WHERE run_id=:id", {"id": run_id})
```

### Single and batch DML

- tx.execute(sql, binds=None) runs INSERT, UPDATE, DELETE or MERGE. It returns DmlResult with the affected row count, including zero.
- tx.execute_many(sql, rows, batch_size=1000, *, allow_partial=False) consumes an iterable of named mappings with matching keys. Empty input returns DmlResult(0). All chunks use the transaction connection.
- By default, reported row failures raise BatchError and the scope rolls back pending work across chunks. BatchError.errors contains zero-based input indexes and Oracle error codes from the failing chunk. With allow_partial=True, reported row-level failures are collected, and successful writes remain pending until the application exits the transaction successfully. DmlResult.errors contains those rejected indexes and codes. Iterator, binding, cursor and statement-level failures still abort the whole operation. A fatal batch error may have no row index.

### Failed rollback disposal

Thin leases require an emergency disconnect capability before application SQL. Missing support raises ConnectionConfigurationError. On a failed rollback the helper disconnects the transport before dropping the handle. No SQL fallback, second rollback or replay occurs. If disconnect fails or the handle still reports healthy, that pool stops admission and retains the handle. Close raises ConnectionError while the quarantined handle remains healthy. Thick uses native disposal. See [tested versions and limits](PROGRESS.md#dev-015).

Keep the affected alias offline and let other leases drain. Ask the DBA to identify and disconnect the affected session before retrying close. Verify the persisted state independently before authorizing further writes.

### Transaction completion

Queries, streams, DML and batch calls on a transaction share one connection. All cursors close before the outer scope commits. Operations run on the borrowing thread. Helper read sessions still own separate scopes. A caught driver execution/fetch error or failed write operation leaves the transaction rollback-only. Subsequent operations and successful-looking scope exit raise TransactionError with the initial failure as the cause. Catching NoDataError for a valid empty SELECT permits the transaction to continue.

An exception escaping the scope skips commit. Pool cleanup rolls back pending work before release, drops a connection if rollback fails and preserves the original exception. PostCommitCleanupError means Oracle confirmed commit before connection cleanup failed. Record the cleanup failure and never replay the write. Exiting a transaction normally on a different thread raises ThreadOwnershipError and aborts pending work.

A known Oracle transaction rollback at commit raises TransactionError. An unconfirmed commit raises CommitOutcomeUnknownError and discards the connection. Reconcile the business key before any subsequent write. The helper never retries DML.

Shared nested transactions and distributed commit are outside this contract.

## Savepoints

Within an active transaction, `tx.savepoint(name)` issues SAVEPOINT and `tx.rollback_to(name)` issues ROLLBACK TO SAVEPOINT on the same connection. A successful partial rollback leaves the outer transaction open. Reusing a name moves its mark. Rolling back retains the target mark and invalidates later ones. Oracle checks whether a mark exists. A rollback-only transaction still requires full rollback. Opening another helper.transaction() inside a scope uses an independent lease and commit boundary; pass the original tx to collaborate on the same work. Oracle DDL implicitly commits; a routine's internal COMMIT or autonomous work can likewise escape the outer rollback guarantee. [Oracle transaction processing](https://docs.oracle.com/en/database/oracle/oracle-database/19/lnpls/transaction-processing-and-control.html)

## Procedures and functions

`tx.call_procedure(name, binds=None)` and `tx.call_function(name, return_type, binds=None)` execute once on the transaction connection. Both may change data. Use unquoted identifiers starting with an ASCII letter and continuing with ASCII letters, digits, underscore, dollar or hash (up to 128 characters per component, subject to the database's own limits). Routine names accept one to three components, for example APP.PKG_TEST.SCORE. Savepoints and formal parameter names each accept one component. Formal parameter names must be unique ignoring case. Choose trusted routine names in the application.

| Argument | Contract |
|---|---|
| Plain scalar or None | Named IN argument. An omitted key lets Oracle apply any formal default. |
| TypedIn(value, type) | Bind IN explicitly, including typed NULL for overloaded routines. |
| Out(type, size=None) | Allocate a driver variable. Supply a positive size for text or bytes. |
| InOut(value, type, size=None) | Initialize the driver variable before the call and read its final value afterward. The initial text/raw value must fit the declared capacity. |
| CallResult | value holds the function return or None for procedures. outputs holds OUT/IN OUT values keyed by the caller's original spelling. The input mapping remains unchanged. |

Supported scalar declarations include Python str, bytes, int, float, Decimal, bool, date, datetime and timedelta, and corresponding scalar Oracle types supported by the driver. Oracle NUMBER declarations use Decimal. Use explicit Oracle timestamp types for timezone-sensitive signatures. Text/RAW OUT sizes follow cursor.var conventions. Function return types use the native callfunc return buffer. See [Oracle results](#oracle-results) for REF CURSOR and LOB handling.

```python
from decimal import Decimal

from oracle_db_helper import Out

with helper.transaction("main") as tx:
    tx.savepoint("before_check")
    status = tx.call_procedure("PKG_TEST.CHECK_RUN", {
        "P_RUN_ID": run_id,
        "P_STATUS": Out(str, 16),
    }).outputs["P_STATUS"]
    if status == "RECHECK":
        tx.rollback_to("before_check")
    score = tx.call_function("PKG_TEST.SCORE", Decimal, {"P_RUN_ID": run_id}).value
```

A caught driver error during either call marks the transaction rollback-only. The helper closes its cursor before returning and never retries the call.

## Oracle results

### REF CURSOR

Declare a named OUT cursor with `Out(oracledb.DB_TYPE_CURSOR)`, or pass `oracledb.DB_TYPE_CURSOR` as the function return type. Each populated cursor becomes a RowStream in CallResult.outputs or CallResult.value. Consume its rows inside the transaction. Multiple cursors can be read independently. The scope closes all open streams before commit, rollback or release. Empty open cursors iterate zero rows. Scalar NULL remains None.

```python
import oracledb

from oracle_db_helper import Out

with helper.transaction("main") as tx:
    result = tx.call_procedure("APP.PKG_REPORT.READ_RUN", {
        "P_RUN": run_id,
        "P_ROWS": Out(oracledb.DB_TYPE_CURSOR),
    })
    with result.outputs["P_ROWS"] as rows:
        for row in rows:
            process(row)
```

### LOBs and numeric values

CLOB/NCLOB materialize as str and BLOB as bytes on the borrowed connection. OracleConfig.max_lob_size defaults to 8,388,608 per value, measured in Oracle LOB.size() units (bytes for BLOB and UCS-2 units for character LOBs). Values over the limit raise ExecutionError before reading the payload. This is a per-value limit; query() can still load many rows. NUMBER uses the existing int/Decimal conversion. Timestamp values retain the driver's representation. BFILE and Oracle object handles remain unsupported.

### DML RETURNING

For single-row DML RETURNING, include an Out descriptor in the bind mapping, for example `tx.execute("insert into t (v) values (:v) returning id into :key", {"v": v, "key": Out(int)})`. DmlResult.outputs holds the returned value by name, including None for a returned SQL NULL. Zero affected rows yields an empty output mapping. Multiple affected rows with declared OUT values raise ExecutionError and mark the transaction rollback-only. Batch RETURNING is outside this contract.

## Failures and retry

OracleDbHelperError is the base class for configuration, lifecycle, connection, execution and transaction errors. Subtypes distinguish closed/wrong-thread sessions, shutdown or acquire timeout, bind/integrity/batch errors, no data and unknown commit. Keep business status codes separate from row counts and function return values.

| Outcome | Caller action |
|---|---|
| `PoolTimeoutError` | Check pool saturation and lease duration. |
| `ShutdownTimeoutError` | Let leases finish and retry close. |
| `SessionClosedError` or `ThreadOwnershipError` | Use a live scope on its opening thread and task. |
| `CommitOutcomeUnknownError` | Reconcile by business key before any subsequent write. Catch this before the broader `TransactionError`. |
| `PostCommitCleanupError` | The commit succeeded. Record the cleanup failure and do not repeat the write. |

OracleDbHelperError.code exposes a validated ORA, DPY or DPI identifier from the chained driver cause when available. Unknown codes retain the stage-specific exception and original cause. IntegrityError covers common constraint failures. CallTimeoutError covers DPY-4024 and DPI-1067. PoolTimeoutError covers exhausted pool waits. ConnectionConfigurationError covers rejected credentials and selected client/target configuration errors. A commit failure other than confirmed transaction rollback is conservatively treated as CommitOutcomeUnknownError and the handle is discarded.

Only native pool acquire before application SQL is eligible for retry. OracleConfig.acquire_attempts is 1–5 (default 2). Only DPY-4011, ORA-03113, ORA-03114 and ORA-12541 are retried. Backoff uses full jitter, starting at 25 ms and doubling per retry. The native timed-wait slice is acquire_timeout_ms divided by the configured attempts (at least 1 ms). Pool exhaustion ends the request on its first timeout; transient retries require room for another slice within the overall acquire budget. Shutdown interrupts backoff. Active connection establishment, native ping and database calls have separate transport/call timeouts. Pool creation, fetches, SQL, routines and commits are never replayed by the helper.

## Operations

Configure handlers on the standard oracle_db_helper logger in the application. Use `with correlation_id(run_id)` for a nonsecret operation identifier. Structured records carry alias, operation, duration_ms, outcome, error_code and correlation_id. Normal operations use DEBUG, durations at or above OracleConfig.slow_operation_ms (default 1000) use WARNING and failed operations use ERROR. Acquire and query durations are measured separately. SQL, parameter values, DSN, passwords and exception tracebacks are omitted from library records.

`helper.pool_stats(alias)` snapshots opened, busy and maximum without creating a pool. Counters default to zero for unavailable native statistics, with maximum retained from configuration. `helper.health_check(alias)` borrows and pings using the ordinary bounded pool. HealthStatus includes alias, healthy, latency_ms (including acquire and release), reason and pool statistics. Reasons are ok, pool_timeout, closed, configuration_error or database_unreachable. Ping failure discards the suspect handle. An unknown/ambiguous alias raises ConfigurationError. A closed helper or disabled alias reports closed. Readiness is point-in-time and checks connectivity only.

Security controls, deployment assumptions and review limitations are recorded in the [security review](SECURITY_REVIEW.md).
