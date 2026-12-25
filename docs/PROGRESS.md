# Progress · OracleDbHelper 0.2.2

[Documentation](README.md) · [Roadmap](ROADMAP.md) · [Release guide](RELEASE.md) · [Earlier runs](history/VALIDATION.md)

## Current status

| Scope | Result | Evidence |
|---|---|---|
| DEV-008 to DEV-010 | Complete on Python 3.12 and 3.13 | [228 offline tests and 8 Oracle Thin tests per interpreter](#acceptance-review) |
| DEV-011 | Reference application verified locally | [Concurrency and reconciliation](#dev-011) |
| DEV-019 | uv development and workflow changes verified locally | [Python matrix and packaging](#dev-019) |
| TASK-33 | Kits built, station verification pending | [Package checks and SHA-256](#windows-kits) |
| Factory deployment | Pending | [Release gates](RELEASE.md#release-gates) |

## Acceptance review

- DEV-008 follow-up passed. With default implicit routing the resumed A write goes to B. Strict mode blocks it before execution. Explicit handles in either mode route A1/A2 to A and B1 to B. Mock calls confirm one B commit, then one A rollback and both releases. On Oracle, a standalone observer saw only B1 (3203). Busy leases fell from two to one to zero. The separate duplicate-key rollback test also passed.
- DEV-009 follow-up passed offline. Negative values, both infinities, NaN and four times TIMEOUT_MAX raise ValueError on all three paths. Both aliases remain usable. Zero on a busy alias rejects new leases during drain and allows a later close. Zero, 30 and TIMEOUT_MAX work on idle pools.
- DEV-010 aligned AGENTS.md, public guidance, release instructions, Windows paths and the MES checklist. Empty query assertions now check the exact tuple and metadata. The supplied MES plan ended in a partial DEV-011 row. Remaining requirements are unresolved.
- Python 3.12.16 (installed 0.2.2 wheel) and 3.13.18 (editable dev venv) each passed 228 offline tests with eight deselected, 96.62% branch-aware coverage, Ruff and strict mypy on 28 files. The initial default 3.13 run skipped the eight opt-in cases. Separate integration runs passed 8/8 on both versions against local FREEPDB1, Oracle 23.26.3.0.0 Thin with driver 26.2.0. See [commands and coverage threshold](RELEASE.md#reproduce-the-checks).
- [Hosted checks at 58c5d66](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed four Linux jobs and native Windows x64 cp312/cp313 jobs. The optional Oracle job was skipped. These results predate DEV-010. TASK-33 remains open for the distributed ZIPs, rollback, Oracle and station checks.

## Windows kits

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
