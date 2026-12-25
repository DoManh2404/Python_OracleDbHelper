# Internal release candidate 0.2.2

[Documentation](README.md) · [Validation evidence](PROGRESS.md) · [Release gates](#release-gates)

Use a fresh output directory for each rebuild. Save existing archives and their checksums before reusing a versioned path. Keep applications paired with the wheel they were tested against.

## Upgrade from 0.2.1

Existing callers retain default transaction routing. Prefer explicit transaction handles and enable `strict_transaction=True` for new MES deployments. Invalid shutdown timeouts now raise `ValueError` before disabling admission. See the [changelog](../CHANGELOG.md).

## Upgrade from 0.2.0

Use oracledb 26.2.0 or later. Remove DSN options that conflict with pool configuration. Within asyncio, open each session and transaction in its owning task and close nested scopes in reverse order. The API remains synchronous. See the [Windows installation guide](../deploy/windows/README.md) for offline validation.

## Migration from 0.1.0

Move each standalone write into an explicit transaction before upgrading. Use the same transaction for related changes. The helper rejects unscoped DML with TransactionError. Handle PostCommitCleanupError separately because the write already committed. See [transaction examples](../README.md) and [the API contract](API_CONTRACT.md). For rollback restore the matching application and library together.

## Reproduce the checks

From the repository root, activate the development venv for each supported Python version. Run the same offline checks as CI.

```sh
python -m coverage run --branch --source=oracle_db_helper -m pytest -m 'not integration'
python -m coverage report --precision=2 --fail-under=95
ruff check src tests deploy/windows/*.py
mypy --strict src tests deploy/windows/*.py
```

For integration, start the TASK-00 profile, provision the local test account and run `ORACLE_HELPER_LOCAL_TEST=1 python -m pytest -s -m integration`. Its password file defaults to the TASK-00 secrets directory. The optional protected self-hosted CI runner needs Python 3.12+, the TASK-00 Docker context and a runner-local password file path configured through the environment variable ORACLE_HELPER_LOCAL_SECRET_FILE. Enable the manual integration input on the default branch. Use a dedicated runner and require approval on its GitHub environment.

## Windows x64 offline kits

From the repository root, use a build environment with pip and the build tools installed via `.[dev]`. Build one wheel for both targets. The QA step requires both ZIP files and their SHA-256 sidecars.

```sh
python -m build --outdir dist/0.2.2
python deploy/windows/bundle.py cp312 dist/0.2.2
python deploy/windows/bundle.py cp313 dist/0.2.2
python deploy/windows/build_qa.py dist/0.2.2
```

For disconnected assembly, see the [Windows build guide](../deploy/windows/README.md). Verify the [recorded hashes](PROGRESS.md#windows-kits) only against the corresponding build. New builds require new manifests. Follow the [station checklist](../deploy/windows/HUONG_DAN.md) and record installation, the previous environment, Oracle connectivity and station operation separately.

## Target-specific wheelhouse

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

For historical latency measurements see the [TASK-31 benchmark](history/VALIDATION.md#task-31-validation-on-2026-12-14).

- DEV-010 local checks for 0.2.2 passed 228 offline cases with 96.62% branch-aware coverage and eight separate Oracle Thin tests on each of Python 3.12 and 3.13. A standalone observer saw only B1 after B committed and A rolled back. See [validation history](PROGRESS.md).
- The TASK-29 FastAPI example was smoke-tested with a test client and a simulated helper for lifespan, readiness and HTTP 503. The library has no FastAPI runtime dependency.
- CI runs unit tests, Ruff, strict mypy and build for Python 3.12 and 3.13. [Hosted CI at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux and two Windows jobs before the DEV-010 test additions. Its protected Oracle job was skipped. Station acceptance remains open.
- Before approving 1.0, record actual factory Oracle version, driver/client versions, OS, authentication/TLS, schema grants and representative routines. Repeat the integration suite on an authorized staging equivalent, including Thick if deployed, multi-database routing, station load, sustained duration, rollback/reconciliation and operational sign-off.
- Publish, tag or deploy only after explicit release approval.
