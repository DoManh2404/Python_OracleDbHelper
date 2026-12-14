# AGENTS.md

## Development rules

Read docs/PROGRESS.md, then the sections of docs/API_CONTRACT.md and docs/ARCHITECTURE.md relevant to the assigned task. Use docs/ROADMAP.md for the task sequence.

- Limit changes and dependencies to the assigned scope. Preserve approved contracts. Prefer composition, type annotations for public APIs, and English docstrings.
- Bind SQL values and validate dynamic identifiers. Keep credentials out of code, logs and exception messages. Omit bind values from default logs and preserve the original cause of driver exceptions.
- Manage cursor, connection and transaction cleanup from the first implementation. Give each session a single thread owner. Never replay DML after an ambiguous commit.
- Use offline unit tests by default. Use only an authorized test database for integration. Preserve existing data and containers. Commit or push only on request.
- In the development venv run pytest, ruff check, and mypy. Record actual passes, skips, failures and blockers. Update docs/PROGRESS.md after each task and docs/DECISIONS.md for new decisions.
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
  For example, if a query succeeds with no rows, `fetch_one()` should return
  `None` and `fetch_all()` should return `[]` by default. If Oracle reports an
  error, propagate the exception to the caller.
- Add an abstraction or dependency only when a concrete use case calls for it.

## Connections and transactions

- If the project has not selected a driver, use `python-oracledb` (`import oracledb`).
  Accept connection settings from the application. Importing the package must
  never open a database connection.
- Code that opens a cursor must close it, including on exceptions. Code that
  acquires a pooled connection must return it to the pool. When a caller passes
  in a connection, leave it open and usable by that caller.
- Execute all statements in a transaction on the same connection. A helper that
  executes an individual statement must never enable autocommit, commit, or
  roll back on its own.
- If the library provides a `transaction()` context manager, commit only after
  the entire block succeeds. If an operation raises an exception that leaves the
  block, roll back and re-raise the exception.
- Keep DDL such as `CREATE` and `ALTER` outside business transactions because
  Oracle can commit implicitly. If the connection drops during commit and the
  outcome is unknown, report that uncertainty and do not retry the write automatically.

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
- Run the checks defined in the repository. At handoff, report the commands,
  their results, and which behaviors were verified against an Oracle database.
  If only unit tests ran, identify the integration behavior that remains unverified.
