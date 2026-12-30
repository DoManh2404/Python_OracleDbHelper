# Progress · OracleDbHelper 0.2.2

[Documentation](README.md) · [Roadmap](ROADMAP.md) · [Release guide](RELEASE.md) · [Earlier runs](history/VALIDATION.md)

## Current status

| Scope | Result | Evidence |
|---|---|---|
| DEV-020 | Library separated, 285 offline and 31 local Oracle tests passed per interpreter | [Packaging and web examples](#dev-020) · [Local integration](#dev-020-oracle-integration) |
| DEV-008 to DEV-010 | Complete on Python 3.12 and 3.13 | [228 offline tests and 8 Oracle Thin tests per interpreter](#acceptance-review) |
| DEV-012 | Local isolation experiment complete, factory checks pending | [State matrix and session IDs](#dev-012) |
| DEV-015 | Failed rollback fixed locally on Thin 26.2.0 | [Fault matrix](#dev-015) |
| DEV-019 | uv development and workflow changes verified locally | [Python matrix and packaging](#dev-019) |

Reference project results are tracked separately in the [MES validation history](../extras/mes/docs/PROGRESS.md) and [Windows kit history](../extras/windows/PROGRESS.md).

## DEV-020

- Moved MES and Windows code, tests, guides and release evidence to `extras/`. Kept independent rollback and session isolation checks in the library suite. Neither the library nor its tests require the optional projects. No runtime API, version or dependency change.
- On Python 3.12.16 and 3.13.18, `uv lock --check`, isolated `uv sync --locked --offline --group packaging` and `uv pip check` passed. Default `pytest -q` passed 232 tests and skipped 11 Oracle cases per interpreter. The [release coverage checks](RELEASE.md#reproduce-the-checks) measured 96.73% branch-aware coverage from the library suite alone. `pytest tests extras -m "not integration"` passed 285 tests with 31 deselected. All 31 integration cases skipped with the opt-in disabled. Ruff passed for src, tests, examples and extras. Strict mypy passed for src, tests, examples/database.py and extras (56 files).
- Built the wheel and sdist with `uv build --offline` in a temporary directory. Verified a typed library-only wheel, one direct runtime dependency and no extras directory in either archive. On both interpreters the installed wheel passed pip check, isolated import and construction without connection calls, strict consumer typing and 232 tests from the extracted sdist. Rebuilt both offline Windows bundles and QA with verified local wheelhouses. Checksums and CRCs passed. Both macOS interpreters passed all 285 extracted QA tests. Existing distribution files were preserved.
- On Python 3.13, Django 6.1.4 and FastAPI 0.170.7 test clients verified readiness HTTP 200 and 503, pool reuse, release, failed ping disposal and shutdown using a simulated Oracle driver. The frameworks were installed in a temporary directory only. A first FastAPI probe inherited the Django mock's failed ping. Independent mocks fixed the test. Starlette warned about the temporary HTTPX client. Two initial Ruff import formatting findings were fixed. The uv cache initially required access outside the sandbox.
- The initial packaging checks ran offline. The follow-up below covers local Oracle. Native Windows and hosted CI remain separate.

### DEV-020 Oracle integration

2026-12-30 · TASK-00 FREEPDB1 on macOS ARM64, Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0. Ran `uv lock --check`, then `uv sync --locked --offline --python <version>` and `uv pip check` in separate temporary environments. The initial shell wrapper used a read-only zsh variable and exited before pytest. The corrected command ran sequentially with each environment's Python.

```sh
ORACLE_HELPER_LOCAL_TEST=1 "$PYTHON" -I -m pytest -qs tests extras -m integration --tb=short --show-capture=no
```

| Python | Library | MES | Failed | Skipped | Deselected | Duration |
|---|---|---|---|---|---|---|
| 3.12.16 | 11 passed | 20 passed | 0 | 0 | 285 | 14.41 s |
| 3.13.18 | 11 passed | 20 passed | 0 | 0 | 285 | 13.51 s |

- Both suites exercised their own disposable schema. Verified CRUD, LOBs, RETURNING, routines, REF CURSORs, savepoints, batch rollback, concurrency and session isolation. A separate observer confirmed the first write was absent after the second failed. A simulated rollback failure discarded the affected session and preserved the neighboring transaction.
- MES tests covered duplicate requests, lost responses, station history, interrupted dispatch and recovery. The three queued results cleared in 2.121 s and 2.124 s respectively. The manual load scenario is separate.
- On each interpreter, `python -I -m pytest -q tests extras -m 'not integration'` passed 285 tests with 31 deselected. `ruff check src tests examples extras` and `mypy --strict src tests examples/database.py extras` passed (56 files checked by mypy).
- Verified zero disposable test owners and sessions before and after both runs. Restored the existing container and Colima profile to stopped. Docker's default context remained unchanged.

## Acceptance review

- DEV-008 follow-up passed. With default implicit routing the resumed A write goes to B. Strict mode blocks it before execution. Explicit handles in either mode route A1/A2 to A and B1 to B. Mock calls confirm one B commit, then one A rollback and both releases. On Oracle, a standalone observer saw only B1 (3203). Busy leases fell from two to one to zero. The separate duplicate-key rollback test also passed.
- DEV-009 follow-up passed offline. Negative values, both infinities, NaN and four times TIMEOUT_MAX raise ValueError on all three paths. Both aliases remain usable. Zero on a busy alias rejects new leases during drain and allows a later close. Zero, 30 and TIMEOUT_MAX work on idle pools.
- DEV-010 aligned AGENTS.md, public guidance, release instructions, Windows paths and the MES checklist. Empty query assertions now check the exact tuple and metadata. The supplied MES plan ended in a partial DEV-011 row. Remaining requirements are unresolved.
- Python 3.12.16 (installed 0.2.2 wheel) and 3.13.18 (editable dev venv) each passed 228 offline tests with eight deselected, 96.62% branch-aware coverage, Ruff and strict mypy on 28 files. The initial default 3.13 run skipped the eight opt-in cases. Separate integration runs passed 8/8 on both versions against local FREEPDB1, Oracle 23.26.3.0.0 Thin with driver 26.2.0. See [commands and coverage threshold](RELEASE.md#reproduce-the-checks).
- [Hosted checks at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux jobs and native Windows x64 cp312/cp313 jobs. The optional Oracle job was skipped. These results predate DEV-010. TASK-33 remains open for the distributed ZIPs, rollback, Oracle and station checks.

## Earlier 0.2.2 checks

The following results predate the expanded DEV-010 suite. They are retained for regression tracking.

### DEV-008

- Added opt-in strict routing for implicit DML. Interleaved generators keep separate explicit leases and finish in reverse opening order. Tested A rollback after B commit, rejection before SQL or iteration, default nesting, single scope and independent tasks.
- Initial generator tests failed on a missing mock rowcount and left a lease open. Added deterministic generator cleanup and corrected the generator type for mypy. All 29 transaction/stream tests and targeted Ruff and mypy checks passed.

### DEV-009

- Shared validation covers helper, alias and native pool shutdown. Busy owners remain available after invalid waits. Idle owners accept zero, 30 and the platform maximum. Existing shutdown timeout and retry tests remain in place.
- First full Python 3.13 run passed 220 tests with seven opt-in skips and 96.62% branch-aware coverage. Corrected one Ruff line length violation.

### Initial validation

- Python 3.12.16 (installed wheel in a temporary target) and 3.13.18 (editable development venv) each passed 220 offline tests, including the 194 existing cases, with seven opt-in skips. Both measured 96.62% using `coverage run --branch --source=oracle_db_helper -m pytest -q` and `coverage report --precision=2`. Both passed `ruff check .` and `mypy --strict src tests extras/windows` (28 files).
- `ORACLE_HELPER_LOCAL_TEST=1 python -m pytest -q -s -m integration` passed 7/7 on each interpreter. Local FREEPDB1, Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0. Verified separate-session rollback after the second write failed, batch rejection, savepoints, CRUD, LOB, RETURNING, routines, cursors, station example and concurrency. Generator routing and timeout boundaries used offline driver mocks.
- Built wheel and sdist with `uv build --offline --out-dir dist/0.2.2`. No new runtime dependencies. TASK-33 native Windows validation remains pending.

## Documentation review

- Reorganized all guides around the current API, release workflow and station checks. Preserved earlier measurements in the historical validation log. The original MES proposal remains incomplete from DEV-011 onward.
- Checked 131 local link targets across the guides, root README and AGENTS.md, and parsed four Python examples. Development pytest passed 228 tests with eight opt-in Oracle skips. Ruff, strict mypy (30 files), diff whitespace checks and all three Windows ZIP checksums passed. A temporary sdist included the public guides and historical records and excluded the MES plan. This review changed documentation only. No Oracle or Windows station run was performed.

## English project review

- Translated the full MES plan, station guide, PowerShell messages and documentation index. Updated both Windows packaging scripts to include STATION_GUIDE.md. Kept the multilingual CLOB test payload to preserve Unicode coverage.
- Rebuilt the two runtime ZIPs and the combined QA ZIP using the same 0.2.2 wheel and pinned dependencies. Verified CRC, SHA-256, unchanged wheel bytes, offline pip resolution for both Windows targets and rejection of tampered wheel copies.
- Python 3.12 and 3.13 on macOS each passed 228 offline tests with eight integration tests deselected, 96.62% branch-aware coverage, Ruff and strict mypy (30 files). The extracted QA suite also passed 228 tests on each interpreter. Windows station checks and live Oracle integration were outside this language review.

## DEV-019

- Added a universal uv lock, Python 3.13 default and isolated packaging tools. The dev group reuses the existing pip extra. Windows station installation still uses pip with pinned hashes. No runtime API, dependency range or version change.
- uv 0.13.14 passed `uv lock --check`, clean `uv sync --locked` and dependency checks on Python 3.12.16 and 3.13.18. The initial sandbox cache lock failed and the authorized retry succeeded. On each interpreter the [release checks](RELEASE.md#reproduce-the-checks) passed 228 offline tests with eight integration cases deselected, 96.62% branch-aware coverage, Ruff and strict mypy (30 files). The default 3.13 pytest run skipped eight opt-in cases. Separate minimum and latest driver runs each passed 228 tests on both interpreters. Both resolved to oracledb 26.2.0.
- Each locked environment passed eight separate Oracle Thin integration tests against local FREEPDB1, Oracle 23.26.3.0.0. Coverage included independent rollback observation, interleaved commits, routines, cursors, LOBs, batch handling and concurrency. Restored the initially stopped TASK-00 container and Colima profile.
- Temporary wheel and sdist builds succeeded on both versions. Both pip-installed wheels exposed py.typed and passed pip check and 228 extracted QA tests on macOS. Both Windows runtime ZIPs and the combined QA ZIP passed checksums. Offline pip dry runs targeting Windows accepted both dependency sets and rejected modified wheels. Existing release artifacts were preserved. Hosted Actions and physical Windows execution remain unverified for DEV-019.

## DEV-012

**A reused session retained the previous station's CLIENT_IDENTIFIER.** Commit, application rollback, ORA-01476 and early stream exit all left the marker visible. The [test-only preflight](../tests/integration/test_session_isolation.py) cleared it and verified the same session before the next station ran business SQL. The library performs no automatic application reset.

| State and owner | Initial baseline | Raw reuse after A | Before B and factory action |
|---|---|---|---|
| Client identifier · MES | NULL | A's marker | NULL after DBMS_SESSION.CLEAR_IDENTIFIER and readback. Initialize explicitly if used. |
| NLS date format and numeric characters · DBA | Login values | Unchanged | Both matched. Keep typed binds and avoid session changes. Inventory other NLS dependencies before deployment. |
| Session time zone · DBA | Login zone | Unchanged | Matched. Avoid changing the zone or use a dedicated pool with a verified zone. |
| Current schema · DBA | Login schema setting | Unchanged | Matched. Avoid schema switching and use fixed object names. |
| Custom application context · MES and DBA | None defined | No custom namespace | If introduced, clear and verify each attribute via the approved context package. |
| Package variables · package owner | No stateful application package | No package globals in this schema | Require a package-specific reset and readback before sharing. |
| Session temporary data · schema owner | No temporary tables | No temporary rows applicable | Prefer transaction-scoped rows. Explicitly clear and check any session-preserved rows. |

Only the identifier was deliberately mutated. The other measured settings were compared with the initial snapshot. Repeat the inventory with factory packages, privileges and client mode.

Both aliases used independent fixed pools of one. Across 12 alternating writes per interpreter, DBMS_SESSION.UNIQUE_SESSION_ID stayed constant per alias. Only commit and normal early exit persisted rows. The partially consumed stream closed and both busy counts returned to zero. In a separate run a simulated no-op reset left a marker after a confirmed insert. Verification prevented entry, preserved the mismatch as the cause and triggered internal connection disposal. The replacement saw one committed row. The [offline test](../tests/test_pool.py) also checks drop versus release.

| Python | Reused line | Independent alias | Discarded | Replacement |
|---|---|---|---|---|
| 3.13.18 | 004482320001 | 0043203F0001 | 004392B00001 | 0044C59B0001 |
| 3.12.16 | 00E4DEFF0001 | 00437A880001 | 004335AF0001 | 00448E980001 |

Keep the DEV-011 application stateless. A separate preliminary lease cannot guarantee a clean business connection. For stateful deployments, propose an opt-in initialization step inside acquisition that discards on failure before handing out a session. Keep current defaults and avoid retrying writes. The internal UnusableConnectionError in this probe is outside the supported application API.

The [release checks](RELEASE.md#reproduce-the-checks) passed on both locked environments. Each passed dependency checks, 246 offline tests (14 deselected), 96.62% branch-aware coverage, Ruff, strict mypy (33 files) and 14 separate integration tests (246 deselected, zero skips) on TASK-00 Oracle 23.26.3.0.0 Thin with driver 26.2.0. The sandbox initially blocked the uv cache lock and the authorized retry succeeded. Fixed one preliminary Ruff line-length finding. Windows and Thick mode remain unverified.

## DEV-015

**Resolved locally on Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0.** Before the fix, the unchanged rollback regression reproduced PASS with one receipt and detail after a cancelled transaction. The simulated failure intercepted rollback before it reached Oracle. An earlier standalone experiment observed pending DML become visible after a delayed pool drop.

The [pool](../src/oracle_db_helper/pool.py) now checks for a Thin disconnect hook before admitting SQL. If rollback fails, it disconnects the transport and checks that the handle is unusable before dropping it. The original cancellation or database error and cleanup note survive. There is one rollback call, no fallback SQL, no DML replay and no change in commit classification. If disconnect also fails, the pool stops admission and keeps the handle quarantined. See [operator recovery](../extras/mes/docs/MES_OPERATIONS.md#dev-015--recovery-procedure).

**Driver limitation.** This workaround uses the private Thin implementation's terminate method outside its documented asynchronous use. The [26.2.0 connection source](https://github.com/oracle/python-oracledb/blob/v26.2.0/src/oracledb/impl/thin/connection.pyx) shows the transport disconnect and the [pool source](https://github.com/oracle/python-oracledb/blob/v26.2.0/src/oracledb/impl/thin/pool.pyx) shows the separate disposal path. A missing hook rejects the Thin lease before business SQL. Recheck driver changes and the actual station configuration. Thick mode retains native disposal and was tested only with mocks. DEV-018 load testing has not been authorized or run in this follow-up.

### Follow-up validation

- [MES cancellation](../extras/mes/tests/integration/test_mes_runs_oracle.py) stayed OPEN with zero receipts and zero details after the one-second delay. [Second-write failure](../tests/integration/test_recovery.py) preserved ORA-00001 and the chained driver error. A standalone observer successfully inserted the same unique key and rolled back its own probe. The neighboring transaction retained its session and committed successfully. A replacement used a new Oracle session. Independent reads found only the neighboring and replacement rows. Busy returned to zero. Both cases passed in three further disposable schemas on Python 3.13.
- The [release checks](RELEASE.md#reproduce-the-checks) passed with locked Python 3.12.16 and 3.13.18. Each passed dependency checks, 285 offline tests (30 deselected), 96.73% branch-aware coverage, Ruff, strict mypy on 43 files and 30 Oracle tests (285 deselected, no skips). Default 3.13 pytest passed 285 and skipped 30 opt-in cases. An initial mypy error on the optional driver implementation was resolved by validating the callable. The sandbox initially blocked Docker inspection. The authorized run succeeded. Restored the TASK-00 container and Colima profile to stopped.
- Temporary wheel, sdist and offline ZIP builds succeeded. Both installed wheel environments exposed py.typed, passed uv pip check and ran 285 extracted QA tests on macOS. Existing release artifacts were preserved. No physical Windows, hosted CI or Oracle Thick run was performed.

### Fault matrix

For [test_recovery](../extras/mes/tests/integration/test_mes_runs_oracle.py), each synthetic run began OPEN with zero receipts and details. The identifier suffix is the fault name. The driver method failures were injected in Python. DML, independent reads and successful commits ran against Oracle. Counts are attempted writes / commits / rollbacks / releases / drops, including release of the initial lookup. Timings are a Python 3.13 sample through independent verification of a fresh run, including a deliberate one-second observation delay for before and rollback. Every fresh run had one receipt and detail and no busy leases.

| Fault | Calls | Expected → observed status, receipts, details | Elapsed ms |
|---|---|---|---:|
| before · commit never sent | 3 / 1 / 1 / 1 / 1 | OPEN 0 0 → OPEN 0 0, original key unconfirmed | 1104.6 |
| after · commit sent and response withheld | 3 / 1 / 0 / 1 / 1 | PASS 1 1 → PASS 1 1, original key confirmed | 56.2 |
| cleanup · release fails after commit | 3 / 1 / 0 / 2 / 1 | PASS 1 1 → PASS 1 1, PostCommitCleanupError | 48.6 |
| rollback · cancellation and rollback failure | 3 / 0 / 1 / 1 / 1 | OPEN 0 0 → OPEN 0 0, original key unconfirmed | 1097.9 |
| cancel · cancellation with working rollback | 3 / 0 / 1 / 2 / 0 | OPEN 0 0 → OPEN 0 0 | 50.8 |

| Additional case | Observation |
|---|---|
| Transient acquisition | Mock only. Two eligible errors then success on attempt three, one release and no business SQL. Rejected credentials stop at one attempt. |
| Pool exhaustion | One blocked borrow, no business SQL. See DEV-013 for counts and recovery. |
| Second write | ORA-01400 on the detail insert after receipt creation. Independent observation stayed OPEN 0 0. Fresh run PASS 1 1. |
| Atomic batch | Two one-row chunks used the same key. A separate connection counted zero rows after rollback and one for a new key after recovery. |
| Lost API response | Ignored confirmation after one three-write finalization. Lookup and duplicate submission returned the original receipt. Independent observation PASS 1 1. |
| Shutdown | One outstanding lease, immediate ShutdownTimeoutError at zero seconds. Retry after release drained to zero. A new helper passed readiness and finalized a new run. |

### Initial DEV-013 to DEV-015 validation before the fix

- Python 3.12.16 and 3.13.18 each passed locked uv sync and dependency checks, 251 offline tests (23 deselected), 96.61% branch-aware coverage, Ruff and strict mypy on 38 files including the three MES modules. A separate broad mypy run over all examples reported two errors in the optional FastAPI example because FastAPI was absent. No new dependency was added. The default 3.13 pytest run passed 251 and skipped 23 opt-in cases. Restored the initially stopped TASK-00 container and Colima profile.
- Each separate Oracle 23.26.3.0.0 Thin integration run with python-oracledb 26.2.0 had 22 passes, one failure, zero skips and 251 deselected. Reproduce with the [release commands](RELEASE.md#reproduce-the-checks) and select `extras/mes/tests/integration/test_mes_runs_oracle.py::test_recovery[rollback]` for the blocker.
- A temporary sdist, wheel and three offline ZIPs built. The extracted QA suite passed 251 tests on each installed wheel environment on macOS. Both exposed py.typed and passed uv pip check. A Python 3.13 offline resolver cache miss was resolved using the locked dependency environment. Existing ZIP checksums passed and distribution files were preserved. No native Windows, Thick mode, hosted CI or factory tests ran.
