# Progress

| Task | Status | Evidence |
|---|---|---|
| 00 | Complete, user-confirmed | Prior local Thin smoke test returned 1 from DUAL on FREEPDB1 as ORACLE_HELPER_TEST. |
| 01 | Complete | Static inspection recorded in CSHARP_ANALYSIS.md. |
| 02 | Approved | ARCHITECTURE.md, API_CONTRACT.md and DECISIONS.md preserve the design. |
| 03 | Complete | Editable install of oracle-db-helper 0.1.0 imported from outside the repository. |
| 04 | Complete | Initial smoke suite 1 passed, Ruff clean, strict mypy clean (2 files). Development rules, reports and contracts saved. |
| 05 | Complete | OracleConfig validates targets, pool bounds, timeout units and credentials offline. Combined suite 30 passed, Ruff clean, strict mypy clean (5 files). |
| 06 | Complete | Standalone lifecycle, process mode selection, timeout and cleanup tested offline. 35 tests passed at this stage. |
| 07 | Complete | Native timed-wait pool, concurrent open/close, in-flight acquire, shutdown deadline, release/drop and failure recovery tested with driver mocks. Full suite 49 passed; Ruff and strict mypy clean. |
| 08 | Complete | Lazy alias registry, isolated activation, concurrent first use, eager startup cleanup and per-alias/global shutdown tested with mocked driver pools. |
| 09 | Complete | Named binds, ordered results, no row vs NULL, session ownership and cursor/connection cleanup covered offline. Combined suite 63 passed. Ruff and strict mypy clean. |
| 10 | Complete | Tuple/dict output, duplicate labels, empty results, dates and exact NUMBER handling tested offline. |
| 11 | Complete | Independent DML, rowcount, named binds, commit outcomes, rollback/drop and cursor cleanup tested with driver mocks. |
| 12 | Complete | Chunked array DML, global row offsets, atomic rollback, opt-in partial success, fatal errors and commit loss tested offline. Combined suite 83 passed. Ruff and strict mypy clean. |
| 13 | Complete | On-demand fetchmany, bounded buffers, metadata, early close, exhaustion, abandoned streams and exception cleanup tested offline. |
| 14 | Complete | Single lease, commit ordering, rollback-only state, rollback failure and ambiguous commit tested with driver mocks. |
| 15 | Complete | Query, streaming, DML and atomic batch share one transaction connection. Wrong-thread and expired handle access tested. Full suite 98 passed; Ruff and strict mypy clean. |
| 16 | Complete | Explicit savepoint/partial rollback statements on one lease, nested scope independence, invalid names and rollback-only behavior tested offline. |
| 17 | Complete | Named scalar IN/OUT/IN OUT and typed NULL, package identifiers, sizes, failure and cleanup tested using mocked Oracle cursors. |
| 18 | Complete | Explicit typed function results, SQL NULL, simultaneous named OUT values, thread/scope ownership and no retry. Combined suite 127 passed, Ruff and strict mypy clean. |
| 19 | Complete | Multiple OUT cursors, empty sets, function return, adoption failures, close ordering and fetch failure covered by mocked driver tests. |
| 20 | Complete | Unicode character/binary LOB materialization, limits, precision, timestamps, NULL, and single-row DML RETURNING covered offline. |
| 21 | Complete | Code mapping, masking, chaining, timeout, integrity, configuration and commit ambiguity verified. |
| 22 | Complete | Pre-execution acquire retry, jitter, time and attempt limits, unsafe replay prevention and recovery covered offline. |
| 23 | Complete | Structured slow/error/normal logs, correlation, redaction and isolation from a failing log handler tested. |
| 24 | Complete | Security review recorded in SECURITY_REVIEW.md. Validated identifiers, routine allowlist, bind usage, credentials and explicit TCPS parameters reviewed. |
| 25 | Complete | Pool counters, repeated readiness, shutdown, timeout and failed-probe disposal tested. Combined suite 152 passed; Ruff and strict mypy clean. |
| 26 | Complete | 155 offline passes, 94% branch-aware coverage, Ruff and strict mypy passed. |
| 27 | Complete | Verified Thin CRUD, exact NUMBER, LOB, RETURNING, batch rollback, savepoint, procedure/function cursors and cleanup on Oracle Free 23.26.3.0.0. |
| 28 | Complete | Pool of two, 144 reads across 1/2/4 threads, zero failures, timeout and recovery confirmed. See RELEASE.md for timings. |
| 29 | Complete | Basic and station examples ran on the local schema. FastAPI readiness and lifespan passed an isolated smoke test. |
| 30 | Complete locally | Internal 0.1.0 wheel/sdist, offline installation and build workflow. Hosted CI and factory acceptance are pending. |
| 31 | Complete | Application-owned transaction scopes, confirmed-commit cleanup error and thread ownership checks. |
| 32 | Complete locally | Internal 0.2.0 built and verified offline and on FREEPDB1. |
| 33 | Packages built | Windows x64 CPython 3.12 and 3.13. Native Windows validation pending. |

See [release validation and deployment gates](RELEASE.md).

## Post-roadmap review · 2026-12-14

Offline review against the revised AGENTS.md. Pytest passed 155 cases and skipped five opt-in Oracle tests. Branch-aware coverage was 94%. Ruff and strict mypy passed. Both archives matched the package source and six wheelhouse checksums passed.

Findings from mocked driver checks, subsequently addressed in TASK-31:

- Independent helper writes commit separately even inside an outer transaction. TASK-11/12 compatibility conflicts with the new application-owned commit rule.
- A release failure after confirmed commit surfaces as generic ConnectionError. Replaying that write could duplicate data.
- A transaction context exited on another thread can commit despite the session ownership rule.

The existing integration rollback case raises an application exception. Verification of a failed second SQL write followed by a read on a separate physical connection remains pending. No live database was used for this review.

Local environment maintenance: moved the Oracle Compose project, account and connection scripts, secret directory and test venv to `infra/oracle-local/`. Verified the same healthy container and volume, the Thin Mode query on FREEPDB1, 63 unit tests, Ruff and strict mypy.

## TASK-31 · Transaction Ownership & Reliability Hardening

- Coverage run with pytest passed 159 offline tests and skipped seven opt-in tests. Branch-aware coverage reached 94%. Ruff, strict mypy (25 files) and git diff --check passed.
- All seven integration cases passed on local FREEPDB1, Oracle Free 23.26.3.0.0 with python-oracledb 26.2.0 Thin. With distinct writer and observer SIDs, the second insert failed with ORA-00001. The observer found zero rows after rollback. An application exception also rolled back the accepted part of a partial batch.
- Mocked tests verified cleanup failure after a successful commit, wrong-thread exit with an open stream, nested alias routing and rejection of writes outside transaction scopes.
- Existing TASK-30 distribution files predate these changes. Use the edited checkout for TASK-31 validation.

## TASK-32 · Final API Review & Rebuild Release Package

- Compared 0.1.0 and 0.2.0. All 34 existing exports remain. PostCommitCleanupError is new. Transaction.execute_many accepts optional keyword-only allow_partial. Standalone helper writes now require a transaction.
- Development venv checks passed with 159 offline passes and seven opt-in skips, 94% branch-aware coverage, clean Ruff and strict mypy (25 files).
- Built wheel and sdist under dist/0.2.0. Verified package sources against both archives, SHA-256 for both artifacts and all six offline wheels, and pip check after a clean no-index install on macOS ARM64 with Python 3.13.18.
- The installed wheel passed 159 offline tests and seven local integration tests using pytest from the dev venv. Oracle Free 23.26.3.0.0 Thin, driver 26.2.0. The four-thread run completed 48 reads at p95 1.85 ms with zero errors and zero busy sessions at the end.
- The 0.1.0 bundle is retained. Hosted CI, Thick mode and factory acceptance remain pending.

## TASK-33 · Windows compatibility and offline deployment

- Generated separate 0.2.0 ZIPs and SHA-256 sidecars in dist/0.2.0/windows. Each archive includes six wheels, hash-pinned requirements, installer and Vietnamese operator instructions.
- On macOS ARM64 both ZIPs passed checksum and CRC checks. Six PE binaries per package reported AMD64. Targeted pip install --dry-run --ignore-installed --no-index --require-hashes resolved both sets. A modified wheel failed hash validation in each set and the installer rejected the non-Windows host before creating a venv.
- Development pytest passed 159 tests and skipped seven opt-in Oracle tests. Ruff passed and strict mypy passed on 27 files including deployment scripts.
- A Windows CI matrix now builds, installs and tests each target. This checkout has no native Windows runner. Actual Windows installation, native DLL loading, Oracle connectivity and Thick mode remain unverified. No database was accessed for TASK-33.

## English documentation review

- Translated the main README, changelog, original task prompts, roadmap milestones, Windows deployment guide and local Oracle guide. The original roadmap retains its historical status. Use docs/ROADMAP.md for current milestones.
- Verified all 31 prompt titles and acceptance sections and compared the three guides' fenced code blocks with their originals. Preserved the multilingual Oracle test values.
- Offline pytest passed 159 tests and skipped seven opt-in integration tests. Ruff and strict mypy passed. The English package output directory is dist/0.2.0/en.

## 0.2.1 · DEV-001 through DEV-007

- Implemented thread and task ownership, rollback on cancellation and invalid nesting, validated DSN policy, native pool counters, integer bounds, py.typed and metadata-driven packaging. Public call signatures are preserved.
- Earlier runs exposed two stale tests (positional DSN and pinned package version), long lines and a packaging variable type conflict. Corrected these and reran checks.
- Python 3.12.16 and 3.13.18 each passed 194 offline tests with seven opt-in skips and 96.61% branch-aware coverage. Both ran seven integration tests successfully on local Oracle 23.26.3.0.0 Thin, including separate-session rollback after a duplicate insert. Python 3.12 used the installed wheel for the final rerun.
- Ruff and strict mypy passed, including packaging scripts. A separate Python 3.12 consumer passed strict mypy using the installed wheel. Minimum and latest driver resolution both selected 26.2.0.
- Source archive, typed wheel, macOS ARM64 Python 3.13 wheelhouse and Windows x64 cp312/cp313 ZIPs are in dist/0.2.1. Offline pip target checks accepted both bundles and rejected modified wheels. Windows native installation remains open under TASK-33. The CI matrix has been updated but has not run on hosted runners.

## 0.2.2 · DEV-008

- Added opt-in strict routing for implicit DML. Interleaved generators keep separate explicit leases and finish in reverse opening order. Tested A rollback after B commit, rejection before SQL or iteration, default nesting, single scope and independent tasks.
- Initial generator tests failed on a missing mock rowcount and left a lease open. Added deterministic generator cleanup and corrected the generator type for mypy. All 29 transaction/stream tests and targeted Ruff and mypy checks passed.

## 0.2.2 · DEV-009

- Shared validation covers helper, alias and native pool shutdown. Busy owners remain available after invalid waits. Idle owners accept zero, 30 and the platform maximum. Existing shutdown timeout and retry tests remain in place.
- First full Python 3.13 run passed 220 tests with seven opt-in skips and 96.62% branch-aware coverage. Corrected one Ruff line length violation.

### 0.2.2 validation · DEV-008 and DEV-009 complete

- Python 3.12.16 (installed wheel in a temporary target) and 3.13.18 (editable development venv) each passed 220 offline tests, including the 194 existing cases, with seven opt-in skips. Both measured 96.62% using `coverage run --branch --source=oracle_db_helper -m pytest -q` and `coverage report --precision=2`. Both passed `ruff check .` and `mypy --strict src tests deploy/windows` (28 files).
- `ORACLE_HELPER_LOCAL_TEST=1 python -m pytest -q -s -m integration` passed 7/7 on each interpreter. Local FREEPDB1, Oracle 23.26.3.0.0 Thin, python-oracledb 26.2.0. Verified separate-session rollback after the second write failed, batch rejection, savepoints, CRUD, LOB, RETURNING, routines, cursors, station example and concurrency. Generator routing and timeout boundaries used offline driver mocks.
- Built wheel and sdist with `uv build --offline --out-dir dist/0.2.2`. No new runtime dependencies. TASK-33 native Windows validation remains pending.

## DEV-010 · 0.2.2 acceptance review

- DEV-008 follow-up passed. With default implicit routing the resumed A write goes to B. Strict mode blocks it before execution. Explicit handles in either mode route A1/A2 to A and B1 to B. Mock calls confirm one B commit, then one A rollback and both releases. On Oracle, a standalone observer saw only B1 (3203). Busy leases fell from two to one to zero. The separate duplicate-key rollback test also passed.
- DEV-009 follow-up passed offline. Negative values, both infinities, NaN and four times TIMEOUT_MAX raise ValueError on all three paths. Both aliases remain usable. Zero on a busy alias rejects new leases during drain and allows a later close. Zero, 30 and TIMEOUT_MAX work on idle pools.
- DEV-010 aligned AGENTS.md, public guidance, release instructions, Windows paths and the MES checklist. Empty query assertions now check the exact tuple and metadata. The MES source ends in a partial DEV-011 row. Remaining requirements are unresolved.
- Python 3.12.16 (installed 0.2.2 wheel) and 3.13.18 (editable dev venv) each passed 228 offline tests with eight deselected, 96.62% branch-aware coverage, Ruff and strict mypy on 28 files. The initial default 3.13 run skipped the eight opt-in cases. Separate integration runs passed 8/8 on both versions against local FREEPDB1, Oracle 23.26.3.0.0 Thin with driver 26.2.0. See [commands and coverage threshold](RELEASE.md#reproduce-the-checks).
- [Hosted checks at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux jobs and native Windows x64 cp312/cp313 jobs. The optional Oracle job was skipped. These results predate DEV-010. TASK-33 remains open for the distributed ZIPs, rollback, Oracle and station checks.
