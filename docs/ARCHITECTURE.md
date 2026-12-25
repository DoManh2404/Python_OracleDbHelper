# TASK-02 — Synchronous Oracle architecture

```mermaid
flowchart LR
  App[MES, test station or service] --> H[OracleDbHelper]
  H --> P[Native pool per alias]
  P --> S[Session on one borrowed connection]
  S --> C[Cursor per operation]
  C --> O[(Oracle)]
```

Applications own the helper lifecycle. One process uses one python-oracledb mode. Thin is the default. Thick initializes Oracle Client before opening the first pool. Each process creates its own pools. Publish a helper across threads, but confine each session and its streams to their borrowing thread and asyncio task. Each thread keeps a separate transaction stack per active task and releases it when the last scope exits.

| Module | Responsibility |
|---|---|
| config | Immutable driver and database settings validated before pool creation |
| helper | Pool registry, open/close, borrowing, acquire retry and health |
| session | Driver calls, cursor and stream ownership, transaction boundaries |
| types | Bind specifications, results, metadata and health status |
| errors | Public exceptions with context and preserved driver causes |

On open, reclaim pools already created if a later alias fails. Acquire with bounded wait, set session defaults and disable autocommit. Release after closing cursors and resolving the transaction. Drop connections after failed cleanup. Packages carrying session state require an explicit reset policy. Shutdown blocks new borrowing, drains active sessions to a deadline and allows a later close attempt.

Applications select the commit boundary by opening a transaction. Helper DML delegates to the innermost matching scope on the calling thread and task by default and fails if the current scope belongs to another alias. Strict mode requires exactly one active scope for implicit DML. A confirmed commit followed by cleanup failure raises PostCommitCleanupError. An unconfirmed commit requires reconciliation.

Only acquire before application SQL is eligible for bounded transient retry. Preserve an unknown commit outcome for reconciliation by the MES run ID. Log alias, operation, correlation ID, duration, stage and sanitized error code. Separate pool wait time from execution time. Applications supply credentials, transport configuration and logger handlers.

Test lifecycle failures, result shapes, thread ownership and retries offline. Use dedicated Oracle environments for driver behavior, batch atomicity, package signatures, timeout and commit failure scenarios. Thin and Thick integration suites run in separate processes. Implementation status is tracked in PROGRESS.md.
