# OracleDbHelper 0.2.2 for Windows x64

Install standard x64 CPython with venv and ensurepip first. Choose cp312 for Python 3.12 or cp313 for Python 3.13. Each ZIP includes the library, Thin driver and all required wheels. Manage Python, the MES application and any Oracle Client for Thick mode separately.

## Install at a test station

1. Transfer the ZIP and obtain its SHA-256 checksum from a trusted internal release channel. In PowerShell, run `Get-FileHash .\oracle_db_helper-0.2.2-cp313-win_amd64.zip -Algorithm SHA256` with the matching filename. Compare the result before extraction.
2. Extract into a fresh directory and open PowerShell in the directory containing install.py. Choose the command for your Python version. If using the full path to python.exe instead of py, omit the version selector.

```powershell
py -3.13 -I .\install.py "$env:LOCALAPPDATA\MES\odh-022-task33-py313"
```

```powershell
py -3.12 -I .\install.py "$env:LOCALAPPDATA\MES\odh-022-task33-py312"
```

3. The installer uses only bundled wheels, verifies hashes, runs pip check and tests the Thin import. The Interpreter line shows the path to python.exe on success. Installation runs offline without an Oracle account.
4. Verify all application dependencies in the new virtual environment. Switch the launch configuration after validation on a test station. For Windows services, choose a directory the service account can read and execute. Keep the previous application and virtual environment together for rollback.

If installation stops midway, retain the old environment and retry with a fresh destination. Replace the bundle if a hash fails. For missing DLLs, verify x64 Python and the factory-approved runtimes. Enclose writes in `with db.transaction() as tx`. The application supplies configuration and credentials. Test connectivity only against an authorized Oracle test database.

## Build from the repository

From the repository root, use uv with the packaging group on the build host and the release wheel for 0.2.2. The station needs only standard Python with pip and venv. These commands download wheels using pinned hashes and create ZIP files in dist/0.2.2/windows.

```powershell
uv run --locked --group packaging python deploy/windows/bundle.py cp312 dist/0.2.2
uv run --locked --group packaging python deploy/windows/bundle.py cp313 dist/0.2.2
```

For an offline build, add `--offline` followed by the matching extracted Windows wheelhouse directory. Verify the helper wheel's SHA-256 before distributing a new build.

## TASK-33 evidence

Hosted Windows x64 CI passed both Python targets at commit `58c5d66`. The jobs built their own bundles and checked installation, Thin import, version, `py.typed`, offline tests and rejection of an altered wheel. CI installs pytest separately. For a disconnected station, stage test dependencies and the matching tests in advance.

Record the distributed ZIP checksums, test both extracted bundles in paths containing spaces, verify the previous installation still starts and check connectivity against the authorized Oracle test schema. Record station results separately. Validate Thick in a separate process if deployed.

## Disconnected station tests

After building both release ZIPs, run `uv run --locked --group packaging python deploy/windows/build_qa.py dist/0.2.2` from the repository root. For offline assembly append `--offline PATH` pointing to the extracted QA wheelhouse. The QA ZIP includes both release ZIPs, pinned test wheels, the offline test files and [station instructions](STATION_GUIDE.md). Verify the outer checksum before extraction. Run `py -3.12 -I verify.py` and `py -3.13 -I verify.py` from its extracted directory. Each run installs into a temporary venv and leaves existing installations unchanged. Use the matching inner ZIP for a persistent installation.
