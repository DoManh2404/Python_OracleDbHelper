# Progress · OracleDbHelper 0.2.2

[Documentation](README.md) · [Roadmap](ROADMAP.md) · [Release guide](RELEASE.md) · [Earlier runs](history/VALIDATION.md)

## Current status

| Scope | Result | Evidence |
|---|---|---|
| DEV-008 to DEV-010 | Complete on Python 3.12 and 3.13 | [228 offline tests and 8 Oracle Thin tests per interpreter](#acceptance-review) |
| DEV-011 | Reference application verified locally | [Concurrency and reconciliation](#dev-011) |
| DEV-012 | Local isolation experiment complete, factory checks pending | [State matrix and session IDs](#dev-012) |
| DEV-013 | Two-process overlap verified locally, DBA allocation pending | [Session counts](#dev-013) |
| DEV-014 | Local telemetry verified, factory routing pending | [Alert checks](#dev-014) |
| DEV-015 | Failed rollback fixed locally on Thin 26.2.0 | [Fault matrix](#dev-015) |
| DEV-016 | Phase 4 macOS rehearsal passed, physical acceptance pending | [Scan to confirmation](#dev-016) |
| DEV-017 | Policy B verified locally, field load test pending | [Station handoff](#dev-017) |
| DEV-018 | TASK-00 exploration complete, field approval pending | [Load and recovery](#dev-018) |
| DEV-019 | uv development and workflow changes verified locally | [Python matrix and packaging](#dev-019) |
| TASK-33 | Rebuilt with DEV-015 and checked on macOS, Windows pending | [Package checks and SHA-256](#windows-kits) |
| Factory deployment | Pending | [Release gates](RELEASE.md#release-gates) |

## Acceptance review

- DEV-008 follow-up passed. With default implicit routing the resumed A write goes to B. Strict mode blocks it before execution. Explicit handles in either mode route A1/A2 to A and B1 to B. Mock calls confirm one B commit, then one A rollback and both releases. On Oracle, a standalone observer saw only B1 (3203). Busy leases fell from two to one to zero. The separate duplicate-key rollback test also passed.
- DEV-009 follow-up passed offline. Negative values, both infinities, NaN and four times TIMEOUT_MAX raise ValueError on all three paths. Both aliases remain usable. Zero on a busy alias rejects new leases during drain and allows a later close. Zero, 30 and TIMEOUT_MAX work on idle pools.
- DEV-010 aligned AGENTS.md, public guidance, release instructions, Windows paths and the MES checklist. Empty query assertions now check the exact tuple and metadata. The supplied MES plan ended in a partial DEV-011 row. Remaining requirements are unresolved.
- Python 3.12.16 (installed 0.2.2 wheel) and 3.13.18 (editable dev venv) each passed 228 offline tests with eight deselected, 96.62% branch-aware coverage, Ruff and strict mypy on 28 files. The initial default 3.13 run skipped the eight opt-in cases. Separate integration runs passed 8/8 on both versions against local FREEPDB1, Oracle 23.26.3.0.0 Thin with driver 26.2.0. See [commands and coverage threshold](RELEASE.md#reproduce-the-checks).
- [Hosted checks at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux jobs and native Windows x64 cp312/cp313 jobs. The optional Oracle job was skipped. These results predate DEV-010. TASK-33 remains open for the distributed ZIPs, rollback, Oracle and station checks.

## Windows kits

### TASK-33 rebuild · 2026-12-27

Use `dist/0.2.2/task33-7c3e42f/windows` for the next station check. This local
build uses the code at `7c3e42f` with updated station instructions. It includes
the DEV-015 rollback fix. Earlier kits have identical filenames and different
contents. Keep each archive with its own sidecar and manifest. The helper
wheel SHA-256 is `9c9b5e2f7c7d3dac2819848bd137f4ac3cd251b4a49840e9b28aa9c4c4d092d1`.

| Windows ZIP target | SHA-256 |
|---|---|
| QA | `8c1f3cf5374f2a55c3717c5eb7382f6055fabe76d3ed1f7ebe1398aedc55a27e` |
| cp312 | `8ed0f83f6bf67c5feb9a9a67cebc7de2e45306e52d3adb865cb31485b41b2b1f` |
| cp313 | `97a0fdd9210c054b19689ac0628053bd32f6419336da8ea12b83184f023cf52b` |

- Verified the earlier ZIPs before reusing pinned wheelhouses. Used `uv build --offline` in a fresh output directory and the [release builders](RELEASE.md#windows-x64-offline-kits) with `--offline` for both targets and QA. Original archives were preserved.
- macOS arm64 verified all three SHA-256 sidecars, ZIP CRCs, identical nested installers, the same typed helper wheel in both kits and six AMD64 PE binaries per target. Both Windows pip dry runs with `--no-index --require-hashes --ignore-installed` resolved all six wheels. Both modified copies were rejected by hash.
- In separate macOS environments with spaces in their paths, installed the helper from each kit with native macOS dependencies and the bundled QA wheels. Python 3.12.16 and 3.13.18 each passed `pip check`, Thin import, installed type checks and all 285 extracted tests. The 3.13 uv cache lacked the native driver. Used the checksum-verified 0.2.1 macOS wheelhouse for driver 26.2.0 and its dependencies only.
- Both interpreters passed locked uv sync, dependency checks, 285 offline tests (30 deselected), 96.73% branch-aware coverage, Ruff and strict mypy (44 files). Default Python 3.13 pytest passed 285 and skipped 30 opt-in tests.
- Windows execution is deferred by request. Follow the [station guide](../deploy/windows/STATION_GUIDE.md) for both interpreters. Native DLL loading, persistent installation, previous MES startup, Oracle connectivity, station operation and any required Thick checks remain pending. No database was accessed for this rebuild.

### Historical kits before the DEV-015 fix

- Built the wheel and sdist with `uv build --offline`. Preserved the earlier 0.2.2 archives and manifest in dist/0.2.2/pre-task33. Both Windows kits use helper wheel SHA-256 `f7720b522bbfa7c037ff1bdc1d4b75ce85c0e2a0f2921623f6e619cdb8c5c136`. Reused only pinned driver dependencies from the verified 0.2.1 Windows archives through `bundle.py --offline`.
- dist/0.2.2/windows contains the two runtime ZIPs, a combined QA ZIP, SHA256SUMS, individual sidecars and [station instructions](../deploy/windows/STATION_GUIDE.md). The QA kit includes the exact runtime ZIPs, six pinned test wheels and 228 offline cases. Use `verify.py` in the extracted QA folder on standard Windows x64 CPython 3.12 and 3.13.
- On macOS ARM64, all three archives passed SHA-256 and CRC checks. Each runtime kit contained six wheels and six AMD64 PE binaries. Both target-specific pip offline dry runs passed and both modified wheel copies failed hash validation. The packaged suite passed 228/228 on Python 3.12.16 and 3.13.18 using the rebuilt wheel, bundled pytest dependencies and native macOS driver dependencies. Development pytest passed 228 with eight opt-in Oracle skips. Ruff and strict mypy passed on both versions (30 files checked by mypy).
- No Windows station was available. Native execution of these exact ZIPs, previous-environment startup, Oracle connectivity, station operation and Thick mode remain unverified. No database was accessed for this task.

The checksums below identify the English station kits. The original ZIPs and their sidecars are retained under `dist/0.2.2/pre-english/windows`.

| Windows ZIP target | SHA-256 |
|---|---|
| cp312 | `ad69274b4afd72f37747a5f5088500bb6eac6fb0dc99a7488dad970806ba3079` |
| cp313 | `11f1176e9ab8bf95aa4cba8a7d8cf63a8da2d4674a55f0b18d0f20bcbfecfad3` |
| QA | `a4caae9253463da4b1dc6e0494b2bb20029f24ad093dfb83e5c8e25469f7f99c` |

## Earlier 0.2.2 checks

The following results predate the expanded DEV-010 suite. They are retained for regression tracking.

### DEV-008

- Added opt-in strict routing for implicit DML. Interleaved generators keep separate explicit leases and finish in reverse opening order. Tested A rollback after B commit, rejection before SQL or iteration, default nesting, single scope and independent tasks.
- Initial generator tests failed on a missing mock rowcount and left a lease open. Added deterministic generator cleanup and corrected the generator type for mypy. All 29 transaction/stream tests and targeted Ruff and mypy checks passed.

### DEV-009

- Shared validation covers helper, alias and native pool shutdown. Busy owners remain available after invalid waits. Idle owners accept zero, 30 and the platform maximum. Existing shutdown timeout and retry tests remain in place.
- First full Python 3.13 run passed 220 tests with seven opt-in skips and 96.62% branch-aware coverage. Corrected one Ruff line length violation.

### Initial validation

- Python 3.12.16 (installed wheel in a temporary target) and 3.13.18 (editable development venv) each passed 220 offline tests, including the 194 existing cases, with seven opt-in skips. Both measured 96.62% using `coverage run --branch --source=oracle_db_helper -m pytest -q` and `coverage report --precision=2`. Both passed `ruff check .` and `mypy --strict src tests deploy/windows` (28 files).
- `ORACLE_HELPER_LOCAL_TEST=1 python -m pytest -q -s -m integration` passed 7/7 on each interpreter. Local FREEPDB1, Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0. Verified separate-session rollback after the second write failed, batch rejection, savepoints, CRUD, LOB, RETURNING, routines, cursors, station example and concurrency. Generator routing and timeout boundaries used offline driver mocks.
- Built wheel and sdist with `uv build --offline --out-dir dist/0.2.2`. No new runtime dependencies. TASK-33 native Windows validation remains pending.

## Documentation review

- Reorganized all guides around the current API, release workflow and station checks. Preserved earlier measurements in the historical validation log. The original MES proposal remains incomplete from DEV-011 onward.
- Checked 131 local link targets across the guides, root README and AGENTS.md, and parsed four Python examples. Development pytest passed 228 tests with eight opt-in Oracle skips. Ruff, strict mypy (30 files), diff whitespace checks and all three Windows ZIP checksums passed. A temporary sdist included the public guides and historical records and excluded the MES plan. This review changed documentation only. No Oracle or Windows station run was performed.

## MES planning review · DEV-011 through DEV-018

- Expanded the repository MES plan with proposed owners, sequencing, dependencies, acceptance checks and evidence for all eight tasks. DEV-016 starts with a minimal flow and finishes after fault and load testing. Request identity, offline permissions and performance limits require stakeholder confirmation. No new API or production policy was approved.
- Documentation only. Development coverage run passed 228 offline tests with eight integration tests deselected and 96.62% branch-aware coverage. Ruff, strict mypy (30 files) and diff whitespace checks passed. No Oracle, Windows station, fault injection or load tests ran for this review.

## English project review

- Translated the full MES plan, station guide, PowerShell messages and documentation index. Updated both Windows packaging scripts to include STATION_GUIDE.md. Kept the multilingual CLOB test payload to preserve Unicode coverage.
- Rebuilt the two runtime ZIPs and the combined QA ZIP using the same 0.2.2 wheel and pinned dependencies. Verified CRC, SHA-256, unchanged wheel bytes, offline pip resolution for both Windows targets and rejection of tampered wheel copies.
- Python 3.12 and 3.13 on macOS each passed 228 offline tests with eight integration tests deselected, 96.62% branch-aware coverage, Ruff and strict mypy (30 files). The extracted QA suite also passed 228 tests on each interpreter. Windows station checks and live Oracle integration were outside this language review.

## DEV-019

- Added a universal uv lock, Python 3.13 default and isolated packaging tools. The dev group reuses the existing pip extra. Windows station installation still uses pip with pinned hashes. No runtime API, dependency range or version change.
- uv 0.13.14 passed `uv lock --check`, clean `uv sync --locked` and dependency checks on Python 3.12.16 and 3.13.18. The initial sandbox cache lock failed and the authorized retry succeeded. On each interpreter the [release checks](RELEASE.md#reproduce-the-checks) passed 228 offline tests with eight integration cases deselected, 96.62% branch-aware coverage, Ruff and strict mypy (30 files). The default 3.13 pytest run skipped eight opt-in cases. Separate minimum and latest driver runs each passed 228 tests on both interpreters. Both resolved to oracledb 26.2.0.
- Each locked environment passed eight separate Oracle Thin integration tests against local FREEPDB1, Oracle 23.26.3.0.0. Coverage included independent rollback observation, interleaved commits, routines, cursors, LOBs, batch handling and concurrency. Restored the initially stopped TASK-00 container and Colima profile.
- Temporary wheel and sdist builds succeeded on both versions. Both pip-installed wheels exposed py.typed and passed pip check and 228 extracted QA tests on macOS. Both Windows runtime ZIPs and the combined QA ZIP passed checksums. Offline pip dry runs targeting Windows accepted both dependency sets and rejected modified wheels. Existing release artifacts were preserved. Hosted Actions and physical Windows execution remain unverified for DEV-019.

## DEV-011

- Implemented [MES duplicate prevention and reconciliation](MES_RECONCILIATION.md) in the application examples. The installed helper API, dependency range and version remain unchanged. All four reference acceptance criteria passed locally. Factory permissions, retention, cancellation policy and measurement requirements still need confirmation.
- The first integration attempt stopped at setup because the TASK-00 Colima profile was stopped. Started the existing profile and container, verified the disposable test schemas and restored the stopped state. A preliminary mypy check found conflicting module names, resolved by making examples a package. A validation regression allowed an empty key during refactoring. Restored the explicit empty check before the final runs.
- Both locked environments (Python 3.12.16 and 3.13.18) passed uv dependency checks, 245 offline tests with 12 integration tests deselected, 96.62% branch-aware library coverage, Ruff and strict mypy (33 files). The combined runs with ORACLE_HELPER_LOCAL_TEST=1 passed 257/257 each. The MES module separately reached 100% branch-aware coverage across the combined runs.
- Oracle 23.26.3.0.0 Thin with driver 26.2.0 verified simultaneous empty lookups before duplicate inserts, competing stations and result keys, retest history, late submissions and independent observation of rollback after ORA-01400 on the second write. Lost responses were simulated by ignoring returned confirmations. Commit ambiguity and post-commit cleanup errors were mocked.
- Temporary wheel and sdist builds passed on both interpreters. Installed wheels exposed py.typed and passed pip check. Both sets of ZIP checksums passed and the extracted QA suites passed 245 tests each on macOS. Existing distribution files were preserved. No native Windows station, production schema or hosted CI run was used.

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

## DEV-013

The [worksheet and rollback plan](MES_OPERATIONS.md) cover two aliases on TASK-00 and an offline multi-destination example. The latter flags a one-slot overlap excess. No factory inventory or approved allocation was available.

### Two-process overlap on macOS · 2026-12-27

The [capacity test](../tests/integration/test_mes_operations_oracle.py) now spawns
a second interpreter. Each process opens independent pools for line (1–2)
and report (1–1). Both report identical per-alias counts. SQL*Plus counts
sessions for the disposable owner independently on TASK-00 Oracle 23.26.3.0.0
Thin with driver 26.2.0.

| Stage | Observed sessions | Result |
|---|---:|---|
| Before open / first process warm | 0 / 2 | Matches the normal initial allocation |
| Both warm / both fully leased | 4 / 6 | Zero spare slots in the local application allowance |
| Extra line borrow | 6 | PoolTimeoutError after 206.0 ms on 3.12.16 and 205.8 ms on 3.13.18 for a 200 ms wait |
| Return one parent lease | 6 | Two healthy probes clear the alert. A new lease executes SELECT 1 FROM DUAL while the child holds three |
| Child drained / parent closed | 3 / 0 | No busy leases after return and no remaining owner sessions after close |
| Fresh line-only startup | 1 | Report stays unopened. A new MES start and finalization succeed |

The six-slot limit is the local worksheet allocation. This test does not
determine Oracle's server ceiling or authorize factory limits. No production
settings or library code changed. The offline worksheet still flags a one-slot
shortfall in its separate example.

Both Python versions passed locked uv sync and dependency checks, 285 offline
tests (31 deselected), 96.73% branch-aware coverage, Ruff, strict mypy (44
files) and 31 Oracle tests (285 deselected, zero skips). Default Python 3.13
pytest passed 285 with 31 opt-in skips. See [commands](RELEASE.md#reproduce-the-checks).

### Earlier single-process simulation

The earlier capacity test observed 0 disposable-user sessions before opening, 2 initial, 3 full, 6 during overlap, 3 after draining the second helper and 0 after closing both. A fresh helper opened only line (1 session). SQL*Plus read V$SESSION independently. The fourth borrow on the original helper timed out after 206.6 ms in a Python 3.13 sample with a 200 ms wait. After release both readiness and a new run succeeded. Overlap used two independent helpers in a single process.

## DEV-014

The [monitor and dashboard](MES_OPERATIONS.md) tracked an authorized synthetic scan, a measurement outside the lease and one confirmed submission. Two starts and three finalizations yielded one new run, one new result, two duplicate confirmations and one conflict. Both lookups matched. API and driver logs shared the trace and omitted sensitive inputs. An initial capture filter hid DEBUG events. Correcting the test capture level restored all eight events. Both log sinks then failed under injection without changing the observed commit.

Real saturation and simulated driver ping loss opened separate alerts after two samples. Both cleared after two healthy samples. Cached probes did not advance the window. Factory incident delivery, actual network loss, production thresholds and offline queue metrics remain unverified.

## DEV-015

**Resolved locally on Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0.** Before the fix, the unchanged rollback regression reproduced PASS with one receipt and detail after a cancelled transaction. The simulated failure intercepted rollback before it reached Oracle. An earlier standalone experiment observed pending DML become visible after a delayed pool drop.

The [pool](../src/oracle_db_helper/pool.py) now checks for a Thin disconnect hook before admitting SQL. If rollback fails, it disconnects the transport and checks that the handle is unusable before dropping it. The original cancellation or database error and cleanup note survive. There is one rollback call, no fallback SQL, no DML replay and no change in commit classification. If disconnect also fails, the pool stops admission and keeps the handle quarantined. See [operator recovery](MES_OPERATIONS.md#dev-015--recovery-procedure).

**Driver limitation.** This workaround uses the private Thin implementation's terminate method outside its documented asynchronous use. The [26.2.0 connection source](https://github.com/oracle/python-oracledb/blob/v26.2.0/src/oracledb/impl/thin/connection.pyx) shows the transport disconnect and the [pool source](https://github.com/oracle/python-oracledb/blob/v26.2.0/src/oracledb/impl/thin/pool.pyx) shows the separate disposal path. A missing hook rejects the Thin lease before business SQL. Recheck driver changes and the actual station configuration. Thick mode retains native disposal and was tested only with mocks. DEV-018 load testing has not been authorized or run in this follow-up.

### Follow-up validation

- [MES cancellation](../tests/integration/test_mes_runs_oracle.py) stayed OPEN with zero receipts and zero details after the one-second delay. [Second-write failure](../tests/integration/test_mes_operations_oracle.py) preserved ORA-00001 and the chained driver error. A standalone observer successfully inserted the same unique key and rolled back its own probe. The neighboring transaction retained its session and committed successfully. A replacement used a new Oracle session. Independent reads found only the neighboring and replacement rows. Busy returned to zero. Both cases passed in three further disposable schemas on Python 3.13.
- The [release checks](RELEASE.md#reproduce-the-checks) passed with locked Python 3.12.16 and 3.13.18. Each passed dependency checks, 285 offline tests (30 deselected), 96.73% branch-aware coverage, Ruff, strict mypy on 43 files and 30 Oracle tests (285 deselected, no skips). Default 3.13 pytest passed 285 and skipped 30 opt-in cases. An initial mypy error on the optional driver implementation was resolved by validating the callable. The sandbox initially blocked Docker inspection. The authorized run succeeded. Restored the TASK-00 container and Colima profile to stopped.
- Temporary wheel, sdist and offline ZIP builds succeeded. Both installed wheel environments exposed py.typed, passed uv pip check and ran 285 extracted QA tests on macOS. Existing release artifacts were preserved. No physical Windows, hosted CI or Oracle Thick run was performed.

### Fault matrix

For [test_recovery](../tests/integration/test_mes_runs_oracle.py), each synthetic run began OPEN with zero receipts and details. The identifier suffix is the fault name. The driver method failures were injected in Python. DML, independent reads and successful commits ran against Oracle. Counts are attempted writes / commits / rollbacks / releases / drops, including release of the initial lookup. Timings are a Python 3.13 sample through independent verification of a fresh run, including a deliberate one-second observation delay for before and rollback. Every fresh run had one receipt and detail and no busy leases.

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
- Each separate Oracle 23.26.3.0.0 Thin integration run with python-oracledb 26.2.0 had 22 passes, one failure, zero skips and 251 deselected. Reproduce with the [release commands](RELEASE.md#reproduce-the-checks) and select `tests/integration/test_mes_runs_oracle.py::test_recovery[rollback]` for the blocker.
- A temporary sdist, wheel and three offline ZIPs built. The extracted QA suite passed 251 tests on each installed wheel environment on macOS. Both exposed py.typed and passed uv pip check. A Python 3.13 offline resolver cache miss was resolved using the locked dependency environment. Existing ZIP checksums passed and distribution files were preserved. No native Windows, Thick mode, hosted CI or factory tests ran.

## DEV-016

### Phase 4 preparation · 2026-12-27

- [Station matrix and field worksheet](MES_STATION.md#phase-4-macos-rehearsal). The three TASK-33 ZIP checksums passed. Verified installed helper files against the identical 0.2.2 wheel in each runtime ZIP. Used native macOS arm64 driver dependencies and the checkout's simulated station.
- On Python 3.12.16 and 3.13.18, `ORACLE_HELPER_LOCAL_TEST=1 "$PYTHON" -I -m pytest -qs -m integration` passed 31 tests per interpreter, 285 deselected and zero skips. Oracle 23.26.3.0.0 Thin 26.2.0 on TASK-00 verified all seven station cases. The new D16-E case recovered a lost PASS via read-only lookup, blocked offline and denied access, and invalidated the old gate as soon as a retest opened. The observer confirmed both histories and the final FAIL. No borrowed leases remained.
- Rechecked DEV-012 isolation, DEV-015 rollback disposal including the neighboring session, and DEV-017 recovery in the same suite. Reviewed [DEV-018](MES_LOAD.md) and retained the local two-connection maximum. No load rerun or field capacity claim. Restored TASK-00 and Colima to stopped.
- Locked uv sync, dependency checks, 285 offline tests (31 deselected), 96.73% branch-aware coverage, Ruff and strict mypy (44 files) passed on both interpreters. Default 3.13 pytest passed 285 with 31 opt-in skips.
- Windows, Thick mode, actual scanner, instrument, interlock, station outages and owner approvals remain pending. No library, installer or station policy change.

### Earlier phase 2 simulation

- [Simulated station acceptance](MES_STATION.md) passed on Oracle 23.26.3.0.0 Thin with driver 26.2.0. The new application example uses a separate station rule table. No library API, runtime dependency or version changed. Factory rules, Windows station evidence and MES, station and QA sign-off are pending.
- Eleven offline cases and three new Oracle scenarios passed. A standalone connection verified scan identity, run history, timestamps, verdict and voltage. Busy leases returned to zero before measurement. A prior PASS stopped granting advancement after retest. Lost start and result responses were simulated after commit. Read-only reconciliation recovered one receipt without replay. See the [captured simulation output](mes-station.png).
- On Python 3.12.16 and 3.13.18, uv lock and sync checks, dependency checks, Ruff and strict mypy (41 files) passed. Initial mypy findings concerned the history list annotation and state narrowing in the new tests. Both were corrected. Each interpreter passed 262 offline tests with 26 integration cases deselected and 96.61% branch-aware library coverage. Default 3.13 pytest passed 262 with 26 opt-in skips.
- Each full integration run passed 25 cases with one existing failure, 262 deselected and zero skips. The [DEV-015 rollback failure](#dev-015) was still open at the DEV-016 review. Retry policy was unchanged. TASK-00 and Colima were restored to their initial stopped state.
- Temporary wheel, sdist and Windows QA builds passed. The sdist contains the walkthrough, screenshot and simulator. Both installed wheels exposed py.typed and passed uv pip check and 262 extracted offline QA tests on macOS. Existing release archives were preserved. No physical station, Thick mode or hosted CI verification was performed.

## DEV-017

- [Station recovery](MES_OUTAGE.md) now handles refused and reset connections during start, submission, lookup and gate verification. The test injected a response loss after Oracle commit, refused two reads and recovered the exact receipt without another write. A separate observer verified one receipt and one detail. A subsequent loss during authorization held the product.
- Python 3.12.16 and 3.13.18 passed locked uv sync, dependency checks, 264 offline tests (26 deselected), branch-aware coverage of 96.61%, Ruff and strict mypy (41 files). Default 3.13 pytest passed 264 with 26 opt-in skips. On each interpreter Oracle Thin passed 25 tests with one existing [DEV-015 failure](#dev-015) and 264 deselected. DEV-018 was blocked at that review.
- Temporary wheel, sdist and QA builds succeeded. Both installed wheels exposed py.typed and passed dependency checks and 264 extracted QA tests on macOS. No Windows station or physical network interruption was tested.
- Restored the stopped TASK-00 container and Colima profile. These initial tests covered the in-memory cycle before policy B was selected.

### DEV-017 policy B

- The project owner approved local retention for results of existing acknowledged runs only. The [SQLite outbox and handoff](MES_OUTAGE.md) block offline starts and release. No library API, driver, dependency or version change. The application records each payload before dispatch, then stores the unresolved marker before any possible write. Recovery reads by the original key and never replays uncertain DML.
- Sixteen dedicated offline cases passed, including abrupt child process termination, storage limits, simulated disk full, corruption, scope mismatch, repeated outages, operator lookup, throttling and retention. Four distinct requests reconciled to two pending, one confirmed and one conflicting. Fixed an initial Ruff line length finding and a mypy type error on the station permission check.
- All six station Oracle tests passed on both interpreters. Three new tests exercised restart after local storage, interruption without a receipt and interruption after a real Oracle commit. The observer found OPEN with zero receipts or PASS with one receipt and detail as expected. Three queued results cleared in 2.121 s on Python 3.12.16 and 2.113 s on 3.13.18 with one additional active reader, at most two connections and zero busy at rest. This timed functional sample includes two scheduled 1.02 s pauses. Factory backlog thresholds and load testing were pending at the DEV-017 review.
- Each locked interpreter passed dependency checks, 280 offline tests (29 deselected), 96.61% branch-aware coverage, Ruff and strict mypy on 43 files. Default 3.13 pytest passed 280 and skipped 29 opt-in tests. Both full Oracle Thin runs on TASK-00 passed 28 with one existing failure in test_recovery[rollback], 280 deselected and zero skips. Restored the initially stopped container and Colima profile.
- Temporary wheel, sdist and three ZIPs built. Both installed wheels exposed py.typed and passed uv pip check and 280 extracted QA tests on macOS. Distribution archives were preserved. Physical station permissions, power loss, Windows and Thick mode remain unverified.

## DEV-018

**2026-12-27 · Local exploration complete.** See the [protocol, time series,
reconciliation and rollback procedure](MES_LOAD.md) and [manual runner](../tests/integration/mes_load.py).
Python 3.13.18 on TASK-00 Oracle 23.26.3.0.0 Thin 26.2.0 passed both explicit
pytest runs (83.77 s and 82.88 s). Each pool verified 606/606 runs including
64 expected FAIL verdicts and six queued results. No technical errors in 1800
timed requests per variant. Both sustained four stations for 60 seconds and
completed the eight-station burst. Busy returned to zero after every phase.
Keep pool 2 as the local reference. Pool 3 improved steady latency at the cost
of one more session. Field limits, long-duration tests and DEV-016 phase 4
remain open. No library default changed.

Locked uv sync and dependency checks passed on 3.12.16 and 3.13.18. Each
passed 285 offline tests (30 deselected), branch-aware coverage 96.73%,
Ruff, strict mypy (44 files) and 30 Oracle tests (285 deselected, zero skips).
Default 3.13 pytest passed 285 with 30 opt-in skips. An initial Ruff B905
finding was fixed by enforcing equal sample widths. Load ran separately
from regression testing. No Windows station or Thick mode was exercised.
