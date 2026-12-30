# OracleDbHelper

A synchronous Python library for Oracle Database. It manages connection pools,
queries, cursors and transactions. Your application supplies credentials, SQL and
business rules. Importing `oracle_db_helper` opens no connections.

Requires Python 3.12+ and `oracledb>=26.2.0`, the only direct runtime dependency.
Thin mode is the default. For Thick mode, supply a compatible Oracle Client and
select `DriverConfig(mode="thick", lib_dir=...)` before opening any connections.

## Install in an application

From the application directory, with this repository checked out alongside it,
choose one command for local development.

```sh
uv add --editable ../Python_OracleDbHelper
# or
python -m pip install -e ../Python_OracleDbHelper
```

For deployment, build a wheel with `uv build --wheel` in this repository.
Install the resulting wheel in the application's environment.

```sh
python -m pip install ../Python_OracleDbHelper/dist/oracle_db_helper-0.2.2-py3-none-any.whl
```

## Read from Oracle

Set `ORACLE_USER`, `ORACLE_PASSWORD` and `ORACLE_DSN` in the application environment
or supply the values from your secret manager. This standalone example needs
only Oracle's DUAL table.

```python
import os

from oracle_db_helper import OracleConfig, OracleDbHelper

config = OracleConfig(
    user=os.environ["ORACLE_USER"],
    password=os.environ["ORACLE_PASSWORD"],
    dsn=os.environ["ORACLE_DSN"],
)
db = OracleDbHelper({"main": config}, strict_transaction=True)
try:
    with db.session() as session:
        print(session.scalar("select :value from dual", {"value": 42}))
finally:
    db.close()
```

For an empty SELECT, `query_one()` returns `None` and `query()` preserves column
metadata with `rows == ()`. `scalar()` raises `NoDataError` for no row and returns
`None` for SQL NULL. See the [API contract](docs/API_CONTRACT.md) for large
results, multiple databases, batches, PL/SQL and failure handling.

## Write in a transaction

Pass the worker's helper to your application functions. The example assumes
your application owns a table called `jobs`.

```python
def finish_job(db: OracleDbHelper, job_id: int) -> int:
    with db.transaction() as tx:
        result = tx.execute(
            "update jobs set status = :status where id = :id",
            {"status": "done", "id": job_id},
        )
        return result.rowcount
```

The block commits once on success. An escaping exception rolls back pending
work. Pass `tx` to functions that must share this transaction. A new transaction
borrows a separate connection. Reconcile by business key after
`CommitOutcomeUnknownError`. A `PostCommitCleanupError` means the commit succeeded.
Never replay a write automatically in either case.

## Django and FastAPI

Create one helper per worker process after any fork. Share the helper across
threads. Borrow a session or transaction inside the synchronous function that
uses it. Close the helper when the worker shuts down, after requests finish.
Each worker has its own pool limits per alias.

- [Django view](examples/django_views.py) uses a lazy worker helper. Copy it
  with [database.py](examples/database.py) into your application and map
  `path("ready/", django_views.ready)` in your URLconf. The helper owns separate
  Oracle connections. Django ORM transactions and `transaction.atomic()` do
  not control writes made through this helper.
- [FastAPI example](examples/fastapi_app.py) opens and closes the helper in
  lifespan. Run `uvicorn examples.fastapi_app:app` from this checkout with
  FastAPI and Uvicorn installed in the application environment. `GET /ready`
  returns 503 if the database check fails.

Keep each session, transaction and stream on its opening thread and asyncio task.
In async code, send the **whole synchronous operation** to a worker thread.
Avoid keeping a transaction open across `yield` or passing a live cursor to a response.

## Development

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check src tests examples
uv run --locked mypy --strict src tests examples/database.py
```

The default suite tests the library offline. Oracle tests require an explicit
opt-in on the [dedicated test database](infra/oracle-local/README.md).
See the [documentation](docs/README.md) for release checks and optional repository tools.
