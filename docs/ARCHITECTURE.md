# Architecture and resource ownership

[Documentation](README.md) · [API contract](API_CONTRACT.md) · [Design decisions](DECISIONS.md)

Applications share a synchronous `OracleDbHelper` across threads within one process. Each process creates its own pools and chooses one python-oracledb mode. Thin is the default. Initialize Thick before opening any pool. Driver calls block the calling thread.

## Lifetime of a connection

```mermaid
flowchart TD
  App[Application] --> H[OracleDbHelper]
  H --> P[Native pool for the selected alias]
  P --> S[Session on one lease]
  P --> T[Transaction on one lease]
  S --> R[Queries and streams]
  T --> R
  T --> W[DML and PL/SQL]
```

1. Entering a scope opens its pool lazily. Explicit `open()` warms enabled aliases and starts cleanup if one fails.
2. The native pool waits for a slot. Only eligible transient acquisition errors can trigger a bounded retry before application SQL. Each lease disables autocommit and sets the call timeout.
3. A session, transaction and its streams belong to their opening thread and asyncio task. Queries and writes on the same transaction share the connection. A new session or nested transaction borrows a separate connection.
4. Close outstanding streams before transaction completion. A successful transaction commits once. On failure, pool cleanup rolls back pending work. An unusable connection or one with an uncertain commit outcome is discarded. If the handle remains healthy and reports pending work, cleanup attempts rollback before disposal. The original commit classification stands. On rollback failure, Thin disconnects the transport before drop. If disconnect cannot be verified the pool stops admission and quarantines the handle. See [disposal and driver compatibility](PROGRESS.md#dev-015).
5. A valid shutdown request blocks new leases and waits for active operations. A timeout leaves admission closed. Retry close after returning leases. See [shutdown semantics](API_CONTRACT.md#connections-and-shutdown).

## Transaction routing

Each helper maintains a transaction stack per thread and asyncio task. Generators can share a stack while suspended. An implicit write checks the innermost alias. With `strict_transaction=True` it also requires a single active scope. Pass `tx` to collaborating functions to identify the intended lease. Close nested scopes in reverse order.

A confirmed commit followed by cleanup failure raises `PostCommitCleanupError`. An uncertain commit raises `CommitOutcomeUnknownError`. The application must reconcile the business key before deciding on another write. See [failure handling](API_CONTRACT.md#failures-and-retry).

## Implementation map

| Modules under `src/oracle_db_helper/` | Responsibility |
|---|---|
| `config`, `connection` | Validate settings, select the driver mode and apply connection defaults |
| `helper`, `_timeouts` | Route aliases and transactions, coordinate commit and shutdown, validate drain budgets |
| `pool` | Own the native pool, acquire retries, lease accounting, rollback, release and disposal |
| `session`, `sql` | Enforce scope ownership, validate statements and binds, manage cursors and streams |
| `dml`, `routines` | Execute single and batch writes, bind PL/SQL arguments and adopt cursors |
| `types`, `values` | Describe results and materialize values before releasing the lease |
| `errors`, `telemetry` | Preserve driver causes, classify failures and emit structured diagnostics |

## Application responsibilities

The caller supplies credentials, database privileges, business SQL, commit boundaries and log handlers. Pooled rollback alone cannot establish a clean application context for every PL/SQL package. Agree a reset policy with the DBA before sharing stateful sessions. See [security review](SECURITY_REVIEW.md) and [verification scope](PROGRESS.md).
