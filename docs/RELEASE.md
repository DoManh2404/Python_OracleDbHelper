# Internal release candidate 0.2.2

[Documentation](README.md) · [Validation evidence](PROGRESS.md) · [Release gates](#release-gates)

Use a fresh output directory for each rebuild. Save existing archives and their checksums before reusing a versioned path. Keep applications paired with the wheel they were tested against.

## Upgrade from 0.2.1

Existing callers retain default transaction routing. Prefer explicit transaction handles and enable `strict_transaction=True` for new applications. Invalid shutdown timeouts now raise `ValueError` before disabling admission. See the [changelog](../CHANGELOG.md).

## Upgrade from 0.2.0

Use oracledb 26.2.0 or later. Remove DSN options that conflict with pool configuration. Within asyncio, open each session and transaction in its owning task and close nested scopes in reverse order. The API remains synchronous. See the [Windows installation guide](../extras/windows/README.md) for offline validation.

## Migration from 0.1.0

Move each standalone write into an explicit transaction before upgrading. Use the same transaction for related changes. The helper rejects unscoped DML with TransactionError. Handle PostCommitCleanupError separately because the write already committed. See [transaction examples](../README.md) and [the API contract](API_CONTRACT.md). For rollback restore the matching application and library together.

## Reproduce the checks

Use uv 0.13.14 to match CI. From the repository root, run the following with Python 3.13 (the default in `.python-version`). Repeat with 3.12 by changing the sync argument. The commands below use a POSIX shell.

```sh
uv lock --check
uv sync --locked --python 3.13
uv pip check --python .venv/bin/python
.venv/bin/python -m coverage run --branch --source=oracle_db_helper -m pytest -m 'not integration'
.venv/bin/python -m coverage report --precision=2 --fail-under=95
.venv/bin/ruff check src tests examples
.venv/bin/mypy --strict src tests examples/database.py
```

For the full checkout, also run `.venv/bin/python -m pytest -q extras -m "not integration"`, `.venv/bin/ruff check extras` and `.venv/bin/mypy --strict extras`. CI selects both `tests` and `extras` explicitly. To include MES in an authorized Oracle run, pass `tests extras` as the pytest paths. Use the [Windows release procedure](../extras/windows/RELEASE.md) only for station kits.

Build the library with `uv build --out-dir <fresh-directory>`. Verify that the source distribution excludes `extras/` and the installed wheel exposes `oracle_db_helper/py.typed`. Test import and type hints from outside the repository.

To keep both interpreters available, use a separate shell for 3.12, set `export UV_PROJECT_ENVIRONMENT="$(mktemp -d)/venv"`, and substitute that path for `.venv` in the commands above. Changing Python versions in a shared environment can recreate it. Exact sync removes unselected packages. Never target a station or shared service environment.

The default dev group reuses the pip-compatible `dev` extra. Use `uv lock` after changing dependency declarations or `uv lock --upgrade-package oracledb` for an intentional driver update. Review and commit the lockfile with the relevant project changes. The library retains its runtime range. The lockfile governs development, while the Windows kits use their own pinned hashes.

Linux CI syncs locked tools for each Python version. The locked job keeps the selected driver. Separate minimum and latest jobs use pip to override the driver in disposable environments and invoke the environment directly so another sync cannot undo the override.

For integration, start the TASK-00 profile, provision the local test account and run `ORACLE_HELPER_LOCAL_TEST=1 .venv/bin/python -m pytest -s -m integration`. Its password file defaults to the TASK-00 secrets directory. The optional protected self-hosted CI runner needs Python 3.12+, the TASK-00 Docker context and a runner-local password file path configured through the environment variable ORACLE_HELPER_LOCAL_SECRET_FILE. Enable the manual integration input on the default branch. Use a dedicated runner and require approval on its GitHub environment.

## Target-specific wheelhouse

On a connected staging machine matching the destination OS, architecture and Python version, use the repository checkout and uv. Build the sdist and wheel, then collect binary dependencies for that target:

```sh
uv build --out-dir dist/0.2.2
uv run --locked --group packaging python -m pip download --only-binary=:all: --dest dist/0.2.2/wheelhouse \
    dist/0.2.2/oracle_db_helper-0.2.2-py3-none-any.whl 'oracledb==26.2.0'
(cd dist/0.2.2/wheelhouse && shasum -a 256 *.whl > SHA256SUMS)
```

Transfer the wheelhouse through your approved distribution channel. Verify its manifest against the one from staging. In a new venv on the station:

```sh
(cd wheelhouse && shasum -a 256 -c SHA256SUMS)
python -m pip install --no-index --find-links=wheelhouse oracle-db-helper==0.2.2
python -m pip check
python -I -c "import oracle_db_helper; from importlib.metadata import version; print(version('oracle-db-helper'))"
```

The helper wheel is pure Python. Driver and cryptography wheels are target-specific. Thick deployments also require a compatible Oracle Client managed outside this wheelhouse. Retain the previous approved wheelhouse and venv for rollback.

## Release gates

**DEV-015 passed locally on Thin 26.2.0.** Before qualifying a different driver, mode or target, run both [rollback regressions](PROGRESS.md#dev-015) against an approved schema. The Thin disconnect hook is internal and can change independently of the public driver API.

For historical latency measurements see the [TASK-31 benchmark](history/VALIDATION.md#task-31-validation-on-2026-12-14).

- DEV-010 local checks for 0.2.2 passed 228 offline cases with 96.62% branch-aware coverage and eight separate Oracle Thin tests on each of Python 3.12 and 3.13. A standalone observer saw only B1 after B committed and A rolled back. See [validation history](PROGRESS.md).
- The TASK-29 FastAPI example was smoke-tested with a test client and a simulated helper for lifespan, readiness and HTTP 503. The library has no FastAPI runtime dependency.
- CI runs unit tests, Ruff, strict mypy and build for Python 3.12 and 3.13. [Hosted CI at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux and two Windows jobs before the DEV-010 test additions. Its protected Oracle job was skipped. Station acceptance remains open.
- Before approving 1.0, record target Oracle version, driver/client versions, OS, authentication/TLS, schema grants and representative routines. Repeat the integration suite on an authorized staging equivalent, including Thick if deployed, multi-database routing, representative load, sustained duration, rollback/reconciliation and operational sign-off.
- Publish, tag or deploy only after explicit release approval.
