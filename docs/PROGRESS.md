# Progress · OracleDbHelper 0.2.2

[Documentation](README.md) · [Roadmap](ROADMAP.md) · [Release guide](RELEASE.md) · [Earlier runs](history/VALIDATION.md)

## Current status

| Scope | Result | Evidence |
|---|---|---|
| DEV-008 to DEV-010 | Complete on Python 3.12 and 3.13 | [228 offline tests and 8 Oracle Thin tests per interpreter](#acceptance-review) |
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
- dist/0.2.2/windows contains the two runtime ZIPs, a combined QA ZIP, SHA256SUMS, individual sidecars and [Vietnamese instructions](../deploy/windows/HUONG_DAN.md). The QA kit includes the exact runtime ZIPs, six pinned test wheels and 228 offline cases. Use `verify.py` in the extracted QA folder on standard Windows x64 CPython 3.12 and 3.13.
- On macOS ARM64, all three archives passed SHA-256 and CRC checks. Each runtime kit contained six wheels and six AMD64 PE binaries. Both target-specific pip offline dry runs passed and both modified wheel copies failed hash validation. The packaged suite passed 228/228 on Python 3.12.16 and 3.13.18 using the rebuilt wheel, bundled pytest dependencies and native macOS driver dependencies. Development pytest passed 228 with eight opt-in Oracle skips. Ruff and strict mypy passed on both versions (30 files checked by mypy).
- No Windows station was available. Native execution of these exact ZIPs, previous-environment startup, Oracle connectivity, station operation and Thick mode remain unverified. No database was accessed for this task.

| Windows ZIP target | SHA-256 |
|---|---|
| cp312 | `6d577a42c3a8ebeb0a921b7f695a0e82242e368be7bf6f09e51111174afbdbb7` |
| cp313 | `5c5af6855bf8c172123351886db62638aab51dc1d85be27f0488e8d72df43ebd` |
| QA | `8a1e3215a615e000bba8797904eaefede4caaf2fc1f81fe1afad9189fee46e99` |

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
