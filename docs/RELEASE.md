# Internal release candidate 0.2.2

## Upgrade from 0.2.1

Existing callers retain default transaction routing. Prefer explicit transaction handles and enable `strict_transaction=True` for new MES deployments. Invalid shutdown timeouts now raise `ValueError` before disabling admission. See the [changelog](../CHANGELOG.md).

## Upgrade from 0.2.0

Use oracledb 26.2.0 or later. Remove DSN options that conflict with pool configuration. Within asyncio, open each session and transaction in its owning task and close nested scopes in reverse order. The API remains synchronous. See the [Windows installation guide](../deploy/windows/README.md) for offline validation.

## Migration from 0.1.0

Move each standalone write into an explicit transaction before upgrading. Use the same transaction for related changes. The helper rejects unscoped DML with TransactionError. Handle PostCommitCleanupError separately because the write already committed. See [transaction examples](../README.md) and [the API contract](API_CONTRACT.md). For rollback restore the matching application and library together.

## TASK-31 validation on 2026-12-14

macOS ARM64, Python 3.13.18, python-oracledb 26.2.0 Thin. Oracle AI Database Free Lite ARM64 reported 23.26.3.0.0 on FREEPDB1. Colima profile configured for two vCPUs and 4 GiB RAM. Each integration run verifies the Docker endpoint, PDB and login before creating a disposable schema with an 8 MiB quota. Fixtures remove that schema at teardown. The existing application account retains its original grants.

| Threads | SELECTs | p50 ms | p95 ms | Requests/s | Errors | Opened before → after | Busy before → after |
|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 48 | 0.74 | 0.95 | 1268.3 | 0 | 1 → 1 | 0 → 0 |
| 2 | 48 | 0.75 | 2.31 | 1633.0 | 0 | 1 → 2 | 0 → 0 |
| 4 | 48 | 1.47 | 1.85 | 2551.6 | 0 | 2 → 2 | 0 → 0 |

One warm pool, maximum two sessions. Latency includes the acquire, SELECT and release. Rates include thread scheduling. Holding both sessions deliberately produced pool_timeout. Releasing them restored readiness with zero busy sessions. This short run covers saturation and recovery on localhost. It does not establish factory capacity, network failover behavior or long-running leak rates.

## Reproduce the checks

From the repository root, activate the development venv for each supported Python version. Run the same offline checks as CI.

```sh
python -m coverage run --branch --source=oracle_db_helper -m pytest -m 'not integration'
python -m coverage report --precision=2 --fail-under=95
ruff check src tests deploy/windows/*.py
mypy --strict src tests deploy/windows/*.py
```

For integration, start the TASK-00 profile, provision the local test account and run `ORACLE_HELPER_LOCAL_TEST=1 python -m pytest -s -m integration`. Its password file defaults to the TASK-00 secrets directory. The optional protected self-hosted CI runner needs Python 3.12+, the TASK-00 Docker context and a runner-local password file path configured through the environment variable ORACLE_HELPER_LOCAL_SECRET_FILE. Enable the manual integration input on the default branch. Use a dedicated runner and require approval on its GitHub environment.

## Build and install offline

On a connected staging machine matching the destination OS, architecture and Python version, activate the development venv. Build the sdist and wheel, then collect binary dependencies for that target:

```sh
python -m build --outdir dist/0.2.2
python -m pip download --only-binary=:all: --dest dist/0.2.2/wheelhouse \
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

- DEV-010 local checks for 0.2.2 passed 228 offline cases with 96.62% branch-aware coverage and eight separate Oracle Thin tests on each of Python 3.12 and 3.13. A standalone observer saw only B1 after B committed and A rolled back. See [validation history](PROGRESS.md).
- The TASK-29 FastAPI example was smoke-tested with a test client and a simulated helper for lifespan, readiness and HTTP 503. The library has no FastAPI runtime dependency.
- CI runs unit tests, Ruff, strict mypy and build for Python 3.12 and 3.13. [Hosted CI at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux and two Windows jobs before the DEV-010 test additions. Its protected Oracle job was skipped. Station acceptance remains open.
- Before approving 1.0, record actual factory Oracle version, driver/client versions, OS, authentication/TLS, schema grants and representative routines. Repeat the integration suite on an authorized staging equivalent, including Thick if deployed, multi-database routing, station load, sustained duration, rollback/reconciliation and operational sign-off.
- Publish, tag or deploy only after explicit release approval.
