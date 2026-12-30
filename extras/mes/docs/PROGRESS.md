# MES validation history

## MES planning review · DEV-011 through DEV-018

- Expanded the repository MES plan with proposed owners, sequencing, dependencies, acceptance checks and evidence for all eight tasks. DEV-016 starts with a minimal flow and finishes after fault and load testing. Request identity, offline permissions and performance limits require stakeholder confirmation. No new API or production policy was approved.
- Documentation only. Development coverage run passed 228 offline tests with eight integration tests deselected and 96.62% branch-aware coverage. Ruff, strict mypy (30 files) and diff whitespace checks passed. No Oracle, Windows station, fault injection or load tests ran for this review.

## DEV-011

- Implemented [MES duplicate prevention and reconciliation](MES_RECONCILIATION.md) in the application examples. The installed helper API, dependency range and version remain unchanged. All four reference acceptance criteria passed locally. Factory permissions, retention, cancellation policy and measurement requirements still need confirmation.
- The first integration attempt stopped at setup because the TASK-00 Colima profile was stopped. Started the existing profile and container, verified the disposable test schemas and restored the stopped state. A preliminary mypy check found conflicting module names, resolved by making examples a package. A validation regression allowed an empty key during refactoring. Restored the explicit empty check before the final runs.
- Both locked environments (Python 3.12.16 and 3.13.18) passed uv dependency checks, 245 offline tests with 12 integration tests deselected, 96.62% branch-aware library coverage, Ruff and strict mypy (33 files). The combined runs with ORACLE_HELPER_LOCAL_TEST=1 passed 257/257 each. The MES module separately reached 100% branch-aware coverage across the combined runs.
- Oracle 23.26.3.0.0 Thin with driver 26.2.0 verified simultaneous empty lookups before duplicate inserts, competing stations and result keys, retest history, late submissions and independent observation of rollback after ORA-01400 on the second write. Lost responses were simulated by ignoring returned confirmations. Commit ambiguity and post-commit cleanup errors were mocked.
- Temporary wheel and sdist builds passed on both interpreters. Installed wheels exposed py.typed and passed pip check. Both sets of ZIP checksums passed and the extracted QA suites passed 245 tests each on macOS. Existing distribution files were preserved. No native Windows station, production schema or hosted CI run was used.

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
pytest passed 285 with 31 opt-in skips. See [commands](../../../docs/RELEASE.md#reproduce-the-checks).

### Earlier single-process simulation

The earlier capacity test observed 0 disposable-user sessions before opening, 2 initial, 3 full, 6 during overlap, 3 after draining the second helper and 0 after closing both. A fresh helper opened only line (1 session). SQL*Plus read V$SESSION independently. The fourth borrow on the original helper timed out after 206.6 ms in a Python 3.13 sample with a 200 ms wait. After release both readiness and a new run succeeded. Overlap used two independent helpers in a single process.

## DEV-014

The [monitor and dashboard](MES_OPERATIONS.md) tracked an authorized synthetic scan, a measurement outside the lease and one confirmed submission. Two starts and three finalizations yielded one new run, one new result, two duplicate confirmations and one conflict. Both lookups matched. API and driver logs shared the trace and omitted sensitive inputs. An initial capture filter hid DEBUG events. Correcting the test capture level restored all eight events. Both log sinks then failed under injection without changing the observed commit.

Real saturation and simulated driver ping loss opened separate alerts after two samples. Both cleared after two healthy samples. Cached probes did not advance the window. Factory incident delivery, actual network loss, production thresholds and offline queue metrics remain unverified.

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
- Each full integration run passed 25 cases with one existing failure, 262 deselected and zero skips. The [DEV-015 rollback failure](../../../docs/PROGRESS.md#dev-015) was still open at the DEV-016 review. Retry policy was unchanged. TASK-00 and Colima were restored to their initial stopped state.
- Temporary wheel, sdist and Windows QA builds passed. The sdist contains the walkthrough, screenshot and simulator. Both installed wheels exposed py.typed and passed uv pip check and 262 extracted offline QA tests on macOS. Existing release archives were preserved. No physical station, Thick mode or hosted CI verification was performed.

## DEV-017

- [Station recovery](MES_OUTAGE.md) now handles refused and reset connections during start, submission, lookup and gate verification. The test injected a response loss after Oracle commit, refused two reads and recovered the exact receipt without another write. A separate observer verified one receipt and one detail. A subsequent loss during authorization held the product.
- Python 3.12.16 and 3.13.18 passed locked uv sync, dependency checks, 264 offline tests (26 deselected), branch-aware coverage of 96.61%, Ruff and strict mypy (41 files). Default 3.13 pytest passed 264 with 26 opt-in skips. On each interpreter Oracle Thin passed 25 tests with one existing [DEV-015 failure](../../../docs/PROGRESS.md#dev-015) and 264 deselected. DEV-018 was blocked at that review.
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
