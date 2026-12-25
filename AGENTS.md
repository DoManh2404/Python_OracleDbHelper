# AGENTS.md

## Development rules

Read docs/PROGRESS.md, then the sections of docs/API_CONTRACT.md and docs/ARCHITECTURE.md relevant to the assigned task. Use docs/ROADMAP.md for the task sequence.

- Limit changes and dependencies to the assigned scope. Preserve approved contracts. Prefer composition, type annotations for public APIs, and English docstrings.
- Bind SQL values and validate dynamic identifiers. Keep credentials out of code, logs and exception messages. Omit bind values from default logs and preserve the original cause of driver exceptions.
- Manage cursor, connection and transaction cleanup from the first implementation. Give each session a single thread owner. Never replay DML after an ambiguous commit.
- Use offline unit tests by default. Use only an authorized test database for integration. Preserve existing data and containers. Commit or push only on request.
- Use `uv sync --locked` for the development environment. Run pytest, ruff check, and mypy. Record actual passes, skips, failures and blockers. Update docs/PROGRESS.md after each task and docs/DECISIONS.md for new decisions.
- Report task ID, status, files, tests, issues, suggested commit message and next task ID. Stop after the assigned work.

## Purpose and scope

- This shared Python library provides Oracle Database access for applications.
- The library manages connections, executes SQL, and fetches results. The calling
  application owns queries against its business tables, data processing rules,
  and the decision to commit a transaction.
- Before making a change, read the README, package configuration, current API,
  relevant tests, and at least one existing caller if available. Make the smallest
  change that fully meets the requirement.

## Public API

- Preserve compatibility with existing callers. When a function signature, return
  type, or exception type must change, identify affected callers and update usage
  examples in the same change.
- Add type hints to new public APIs and document the behavior callers can rely on.
  On an empty SELECT, `session.query_one()` returns `None` and `session.query()`
  retains column metadata with `rows == ()`. `session.query_scalar()` (also
  `scalar()`) raises `NoDataError` for no row and returns `None` for SQL NULL.
  Preserve the library exception hierarchy and chain driver failures.
- Add an abstraction or dependency only when a concrete use case calls for it.

## Connections and transactions

- Use the python-oracledb driver specified in pyproject.toml.
  Accept connection settings from the application. Importing the package must
  never open a database connection.
- Code that opens a cursor must close it, including on exceptions. Code that
  acquires a pooled connection must return it to the pool. When a caller passes
  in a connection, leave it open and usable by that caller.
- Execute all statements in a transaction on the same connection. A helper that
  executes an individual statement must never enable autocommit, commit, or
  roll back on its own.
- Keep sessions, streams and transactions on their opening thread and asyncio task.
  Pass `tx` to functions that write. Avoid keeping scopes open across `yield`.
  Close overlapping scopes in reverse order. By default, helper DML selects the
  innermost scope and requires a matching alias. With `strict_transaction=True`,
  reject implicit writes when that owner has multiple scopes on the helper,
  before executing SQL or consuming batch input.
- In `transaction()`, commit only after the entire block succeeds. If an exception
  escapes, roll back and re-raise it. A caught driver execution error still
  leaves the transaction rollback-only.
- Keep DDL such as `CREATE` and `ALTER` outside business transactions because
  Oracle can commit implicitly. If the connection drops during commit and the
  outcome is unknown, raise `CommitOutcomeUnknownError` and reconcile before
  another write. `PostCommitCleanupError` means commit succeeded. Never replay
  DML automatically. Only transient acquisition failures before SQL may be retried.
- Validate close timeouts in seconds against `[0, threading.TIMEOUT_MAX]` before
  changing admission state. Invalid values raise `ValueError`. After a valid
  drain timeout, retry close when leases are returned.

## SQL, credentials, and logging

- Pass data values as named bind variables, as in
  `cursor.execute("SELECT status FROM jobs WHERE id = :id", {"id": job_id})`.
- For dynamic table names, column names, or sort directions, map each input
  choice to an identifier or SQL keyword explicitly allowed by the code.
- Keep passwords, tokens, and connection strings containing credentials out of
  source code, test fixtures, and logs. For diagnostics, prefer the operation
  name, elapsed time, and Oracle error code. Omit full bind values and result
  data from logs by default.
- When wrapping a driver error in a library exception, use `raise ... from exc`
  so callers can inspect the original cause.

## Testing and handoff

- Unit tests must run without an Oracle database. For changes involving cursors
  or connections, cover both successful execution and exception handling.
- Test transaction changes against a dedicated Oracle test schema. Execute two
  writes in one transaction and deliberately make the second write fail. After
  rollback, use a separate connection to verify that the first write was not persisted.
- Keep `uv.lock` under version control. Update it deliberately when dependencies
  change. Use `uv run --locked --group packaging python` for builders that call
  pip. Preserve the station installer’s offline pip and hash checks.
- Follow the commands in [RELEASE.md](docs/RELEASE.md) from the repository root.
  CI covers Python 3.12 and 3.13, branch-aware coverage of at least 95%, Ruff,
  strict mypy, builds and installed types. Keep the version in pyproject.toml
  and verify `py.typed` in the wheel. Separate Windows CI from station acceptance.
- At handoff, report the commands, results and behaviors verified against Oracle.
  If only unit tests ran, identify the integration behavior that remains unverified.
