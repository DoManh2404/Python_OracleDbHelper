# Python_OracleDbHelper

A synchronous Oracle library for MES applications and test stations. Each database alias has its own connection pool. Threads in a process can share a helper. Use each session, transaction and REF CURSOR only on the thread and asyncio task that opened it.

## Install and verify the connection

The internal package `oracle-db-helper` requires Python 3.12+ and `oracledb>=26.2.0`. Applications can install the release wheel with pip. Factory stations can use the [Windows offline installer](deploy/windows/STATION_GUIDE.md) without uv.

For development, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root. The checkout defaults to Python 3.13. CI also tests 3.12.

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check src tests deploy/windows
uv run --locked mypy --strict src tests deploy/windows
```

The default development group selects the same tools as the existing `pip install -e '.[dev]'` extra. uv creates an editable installation in `.venv`. You can keep an existing `.venv-dev` separate. See [release checks](docs/RELEASE.md#reproduce-the-checks) for interpreter selection, lock updates and packaging.

Thin mode is the default. For Thick mode, install Oracle Client for your architecture and pass `DriverConfig(mode="thick", lib_dir=...)` when creating the helper. Choose the mode before the process opens its first connection. See the [release guide](docs/RELEASE.md) for tested configurations and offline installation.

Supply `ORACLE_USER`, `ORACLE_PASSWORD` and `ORACLE_DSN` through your secret manager or runtime environment. For TASK-00, use `127.0.0.1:1521/FREEPDB1`. Run `uv run --locked python -m examples.mes` from the repository root to test a SELECT. See the [local Oracle guide](infra/oracle-local/README.md).

For Windows x64 MES computers and test stations, follow the [offline installation guide for Python 3.12 and 3.13](deploy/windows/README.md).

## Upgrade from 0.1.0 to 0.2.0

Review calls to `db.execute()` and `db.execute_many()` before upgrading. Open a transaction even for a single write. Both methods raise `TransactionError` outside a transaction. Inside a transaction, they use the innermost transaction on this helper for the current thread and asyncio task by default. Its alias must match.

```python
with db.transaction("mes") as tx:
    tx.execute(
        "insert into station_log(event_id) values (:id)",
        {"id": event_id},
    )
```

A successful exit commits once. To reject the successful rows of a batch submitted with `allow_partial=True`, raise an exception and let it leave the block. If you receive `PostCommitCleanupError`, Oracle has confirmed the commit. Log the connection cleanup failure and avoid resubmitting the write.

## Overlapping transactions in 0.2.2

For new MES applications, use `db = OracleDbHelper(databases=configs, strict_transaction=True)`. Pass the transaction object to each function that writes data. Use `tx.execute()` for single statements and `tx.execute_many()` for batches.

Avoid holding a transaction across `yield`. Generators on one thread and asyncio task share the helper's transaction stack. By default (`strict_transaction=False`), a resumed generator calling `db.execute()` or `db.execute_many()` can write into the most recently opened transaction for the same alias. Strict mode raises `TransactionError` when multiple scopes are open on that helper for the current thread and task. If scopes overlap, use explicit handles and close the newest scope first.

## Closing pools

`db.close()` shares a 30-second default wait across pools. `db.close_alias("mes")` disables only that alias. Pass `timeout=0` to skip waiting for leases. If the pool is busy, catch `ShutdownTimeoutError`, let sessions finish and retry close. Invalid timeouts outside `[0, threading.TIMEOUT_MAX]`, including NaN, raise `ValueError` before shutdown starts.

## Examples

- [MES duplicate prevention and reconciliation](docs/MES_RECONCILIATION.md). Use the application example for scoped starts, atomic finalization, read-only receipt lookup and authorized retests.

- [Test station query and transaction](examples/mes.py). The station saves an event ID before submitting a measurement. One transaction writes to `station_events(event_id PRIMARY KEY, voltage)` and `station_log(event_id)`. After `CommitOutcomeUnknownError`, check that ID in a new session before deciding how to proceed.
- [FastAPI](examples/fastapi_app.py). Install `fastapi` and `uvicorn` in the web application's virtual environment. Run `uvicorn examples.fastapi_app:app` from the repository root and call `GET /ready`. Each worker owns a helper. The synchronous endpoint runs on a worker thread and returns HTTP 503 when the pool or database is unavailable.
- The [API reference](docs/API_CONTRACT.md) covers binds, batches, streaming, routines, result types, errors and resource lifetimes. The [architecture guide](docs/ARCHITECTURE.md) describes the components.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `pool_timeout` | Compare busy and maximum in `pool_stats(alias)`. Look for long-held sessions or streams. |
| Thin or Thick initialization fails | Check Oracle Client, its architecture and the selected process mode. Restart the process to switch modes. |
| Local connection fails | Check the Colima profile, container health, port and FREEPDB1 service in the local guide. |
| Commit outcome unknown | Reconcile the unique business key. Repeating DML can create duplicates. |
| Scope or thread error | Open the session on the thread that uses it. Consume REF CURSOR results before leaving the transaction. |

Limit diagnostic logs to the error code, a safe alias and a correlation ID. The original driver exception may contain sensitive information.
