# OracleDbHelper 0.2.2 · Windows x64 station guide

Use PowerShell and standard x64 CPython 3.12 or 3.13 with venv and ensurepip. Install Python before disconnecting the station. ARM64, 32-bit and free-threaded Python builds are unsupported. The kits use Thin mode. Supply Python, the MES application and any Oracle Client separately.

| ZIP suffix | Purpose |
|---|---|
| `cp312-win_amd64.zip` | Persistent installation for Python 3.12 |
| `cp313-win_amd64.zip` | Persistent installation for Python 3.13 |
| `QA-win_amd64.zip` | Both installers, checksums, pytest and the offline test suite |

## 1. Verify and extract

Put the ZIP and its matching `.zip.sha256` file in the same directory. Compare the sidecar digest with the approved build manifest before running the commands. Multiple 0.2.2 builds share the same filenames. Stop if the digest belongs to another build. Open PowerShell in that directory. For a single runtime kit, replace `QA` in the filename with `cp312` or `cp313` and proceed to step 3 after extraction.

```powershell
$zip = "oracle_db_helper-0.2.2-QA-win_amd64.zip"
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw -ErrorAction Stop) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw "SHA-256 mismatch" }
$dest = Join-Path $PWD ("Test station " + [IO.Path]::GetFileNameWithoutExtension($zip))
if (Test-Path -LiteralPath $dest) { throw "Choose a new directory" }
Expand-Archive -LiteralPath $zip -DestinationPath $dest -ErrorAction Stop
Set-Location -LiteralPath $dest
```

## 2. Run offline acceptance tests

Disconnect from package repositories. Run the command for each installed interpreter. To qualify both targets, use one station with both versions or two suitable stations. If the Python launcher is unavailable, replace `py -3.12` or `py -3.13` with `& "full path to python.exe"`.

```powershell
py -3.12 -I .\verify.py *> .\qa-312.log
if ($LASTEXITCODE -ne 0) { throw "Check qa-312.log" }
Get-Content .\qa-312.log -Tail 8
```

```powershell
py -3.13 -I .\verify.py *> .\qa-313.log
if ($LASTEXITCODE -ne 0) { throw "Check qa-313.log" }
Get-Content .\qa-313.log -Tail 8
```

Expect all bundled tests to pass (285 in the TASK-33 rebuild including the DEV-015 fix) and a final line starting with `PASS cp312` or `PASS cp313`. The verifier checks the inner ZIP, creates a temporary environment, installs offline and runs pip check. It verifies version 0.2.2, Thin mode and py.typed, runs pytest and confirms that pip rejects a modified wheel copy. It cleans up the temporary environment on exit. No Oracle account is required. Use a fresh extraction for each acceptance run.

## 3. Install for ongoing use

If you started with the QA kit, repeat step 1 in the extracted QA directory with the appropriate inner ZIP. In the directory containing `install.py`, choose one command pair below. Each installation requires a new virtual environment path.

```powershell
$venv = "$env:LOCALAPPDATA\MES\odh-022-task33-py312"
py -3.12 -I .\install.py $venv
```

```powershell
$venv = "$env:LOCALAPPDATA\MES\odh-022-task33-py313"
py -3.13 -I .\install.py $venv
```

Continue only if the installer exited with code 0 and printed the interpreter path. Check the new interpreter directly.

```powershell
$python = Join-Path $venv "Scripts\python.exe"
& $python -I -m pip check
& $python -I -c "from importlib.metadata import version; import oracledb, oracle_db_helper; print(version('oracle-db-helper'), oracledb.is_thin_mode())"
```

Expect `No broken requirements found.` and `0.2.2 True`. Check MES application dependencies separately before switching the station configuration.

## 4. Record acceptance and verify rollback

Record station name, date, x64 Python version, ZIP checksum, installation result, QA log and startup result for the previous environment. Keep the old application, configuration and virtual environment together. If validation fails, restore the previous interpreter and application paths and check startup. Never automatically resubmit production data.

Record Oracle test connectivity and station operation separately. When authorized, run `SELECT 1 FROM DUAL` using the approved test configuration. Keep credentials out of logs. For Thick mode, verify the x64 Oracle Client in a separate process. Mark unexecuted checks as pending.
