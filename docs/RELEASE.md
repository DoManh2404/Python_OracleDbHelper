# Internal release candidate 0.1.0

## Validation on 2026-12-14

macOS ARM64, Python 3.13.18, python-oracledb 26.2.0 Thin. Oracle AI Database Free Lite ARM64 reported 23.26.3.0.0 on FREEPDB1. Colima profile configured for two vCPUs and 4 GiB RAM. Each integration run verifies the Docker endpoint, PDB and login before creating a disposable schema with an 8 MiB quota. Fixtures remove that schema at teardown. The existing application account retains its original grants.

| Threads | SELECTs | p50 ms | p95 ms | Requests/s | Errors | Opened before → after | Busy before → after |
|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 48 | 0.66 | 1.12 | 1301.5 | 0 | 1 → 1 | 0 → 0 |
| 2 | 48 | 0.73 | 2.33 | 1670.2 | 0 | 1 → 2 | 0 → 0 |
| 4 | 48 | 1.43 | 1.63 | 2696.9 | 0 | 2 → 2 | 0 → 0 |

One warm pool, maximum two sessions. Latency includes the acquire, SELECT and release. Rates include thread scheduling. Holding both sessions deliberately produced pool_timeout. Releasing them restored readiness with zero busy sessions. This short run covers saturation and recovery on localhost. It does not establish factory capacity, network failover behavior or long-running leak rates.

## Reproduce the checks

Run `pytest`, `ruff check`, and `mypy` in the development venv. Measure offline coverage with `coverage run --branch --source=oracle_db_helper -m pytest -m 'not integration'` then `coverage report`.

For integration, start the TASK-00 profile, provision the local test account and run `ORACLE_HELPER_LOCAL_TEST=1 .venv-dev/bin/python -m pytest -s -m integration`. Its password file defaults to the TASK-00 secrets directory. The optional protected self-hosted CI runner needs Python 3.12+, the TASK-00 Docker context and a runner-local password file path configured through the environment variable ORACLE_HELPER_LOCAL_SECRET_FILE. Enable the manual integration input on the default branch. Use a dedicated runner and require approval on its GitHub environment.

## Build and install offline

On a connected staging machine matching the destination OS, architecture and Python version, activate the development venv. Build the sdist and wheel, then collect binary dependencies for that target:

```sh
python -m build
python -m pip download --only-binary=:all: --dest dist/wheelhouse \
    dist/oracle_db_helper-0.1.0-py3-none-any.whl 'oracledb==26.2.0'
(cd dist/wheelhouse && shasum -a 256 *.whl > SHA256SUMS)
```

Transfer the wheelhouse through your approved distribution channel. Verify its manifest against the one from staging. In a new venv on the station:

```sh
(cd wheelhouse && shasum -a 256 -c SHA256SUMS)
python -m pip install --no-index --find-links=wheelhouse oracle-db-helper==0.1.0
python -m pip check
python -I -c "import oracle_db_helper; from importlib.metadata import version; print(version('oracle-db-helper'))"
```

The helper wheel is pure Python. Driver and cryptography wheels are target-specific. Thick deployments also require a compatible Oracle Client managed outside this wheelhouse. Retain the previous approved wheelhouse and venv for rollback.

## Release gates

- Offline review covered helpers, alias pools, session/transaction ownership, binds, routines, errors, retry, telemetry and result materialization. The offline suite passed 155 cases. Branch-aware coverage was 94% (987 statements, 39 missed, 264 branches, 31 partial). Five local integration tests passed separately, including the station example.
- FastAPI example smoke-tested with a test client and a simulated helper for lifespan, readiness and HTTP 503. The library has no FastAPI runtime dependency.
- CI runs unit tests, Ruff, strict mypy and build for Python 3.12 and 3.13. Hosted CI and the protected runner require execution in the repository's GitHub environment.
- Before approving 1.0, record actual factory Oracle version, driver/client versions, OS, authentication/TLS, schema grants and representative routines. Repeat the integration suite on an authorized staging equivalent, including Thick if deployed, multi-database routing, station load, sustained duration, rollback/reconciliation and operational sign-off.
- Publish, tag or deploy only after explicit release approval.
