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

Roadmap ends at TASK-30. See [release validation and deployment gates](RELEASE.md).

Local environment maintenance: moved the Oracle Compose project, account and connection scripts, secret directory and test venv to `infra/oracle-local/`. Verified the same healthy container and volume, the Thin Mode query on FREEPDB1, 63 unit tests, Ruff and strict mypy.
