# Roadmap

[Documentation](README.md) · [Test evidence](PROGRESS.md) · [Release gates](RELEASE.md#release-gates)

## MES reference implementation

- [x] DEV-011 — [Duplicate prevention and reconciliation](MES_RECONCILIATION.md) verified on local Oracle.
- [x] DEV-012 — [Pooled session isolation](PROGRESS.md#dev-012) tested on local Oracle Thin.
- [x] DEV-013 — [Local connection budget](PROGRESS.md#dev-013), two-process saturation and recovery.
- [x] DEV-014 — [Reference monitoring](PROGRESS.md#dev-014) and alert simulation.
- [x] DEV-015 — [Failed rollback disposal](PROGRESS.md#dev-015) verified locally on Thin 26.2.0.
- [x] DEV-016 phase 2 — [Simulation and independent Oracle verification](MES_STATION.md).
- [x] DEV-017 — [Policy B local storage and restart checks](MES_OUTAGE.md).
- [x] DEV-018 — [Exploratory TASK-00 comparison](MES_LOAD.md) with pool maxima 2 and 3.
- [x] DEV-016 phase 4 preparation — [macOS rehearsal using the TASK-33 helper wheel](MES_STATION.md#phase-4-macos-rehearsal).

## Open work

- [ ] TASK-33 — Windows x64 CI passed cp312 and cp313 at `58c5d66`. [Rebuilt 0.2.2 kits](PROGRESS.md#windows-kits) passed macOS preflight. Verify both kits, rollback and Oracle connectivity at a test station.
- [ ] Confirm factory-specific authorization, retention and retest rules before deployment.
- [ ] Obtain DBA and operations approval of DEV-013 capacity and DEV-014 alert thresholds for the factory.
- [ ] DEV-017 field validation — Confirm retention, ACLs and backlog performance on the target station under the approved field workload.
- [ ] DEV-018 field qualification and DEV-016 phase 4 — Measure load against agreed limits, then complete end-to-end station acceptance. See the repository file `docs/OracleDbHelper_MES_Plan.md` for scope and evidence.
- [ ] Factory acceptance — verify the actual client mode, grants, workload, recovery and station procedures before release approval.

## Development infrastructure

- [x] DEV-019 — Locked uv development environments, CI matrix and pip-based Windows packaging verified locally. Hosted workflow execution and native station checks are tracked separately.

## Completed patches

- [x] DEV-001 to DEV-007 — 0.2.1 ownership, configuration, pool statistics and packaging.
- [x] DEV-008 — Explicit and strict transaction routing, including Oracle observer verification.
- [x] DEV-009 — Shutdown timeout validation, admission and retry checks.
- [x] DEV-010 — Align agent instructions, API examples, release checks and evidence.

## Completed library tasks

- [x] TASK-00 — Local Oracle Environment
- [x] TASK-01 — Analyze C# DbHelper
- [x] TASK-02 — Architecture & API contracts
- [x] TASK-03 — Initialize repository
- [x] TASK-04 — Development rules & documentation
- [x] TASK-05 — Database Configuration
- [x] TASK-06 — Connection Manager
- [x] TASK-07 — Native Connection Pool
- [x] TASK-08 — Multiple Database
- [x] TASK-09 — Query Executor
- [x] TASK-10 — Result Mapping
- [x] TASK-11 — DML Executor
- [x] TASK-12 — Batch Execution
- [x] TASK-13 — Streaming Query
- [x] TASK-14 — Transaction Manager
- [x] TASK-15 — Transaction Integration
- [x] TASK-16 — Savepoints
- [x] TASK-17 — Stored Procedure
- [x] TASK-18 — Oracle Function
- [x] TASK-19 — REF CURSOR
- [x] TASK-20 — Oracle Types & Returning
- [x] TASK-21 — Exception Handling
- [x] TASK-22 — Retry & Recovery
- [x] TASK-23 — Logging
- [x] TASK-24 — Security Review
- [x] TASK-25 — Health Check
- [x] TASK-26 — Unit Test Review
- [x] TASK-27 — Oracle Integration Test
- [x] TASK-28 — Concurrency & Reliability
- [x] TASK-29 — Documentation & Examples
- [x] TASK-30 — Packaging & Release
- [x] TASK-31 — Transaction Ownership & Reliability Hardening
- [x] TASK-32 — Final API Review & Rebuild Release Package

## Original milestone estimates

The initial plan assigned tentative version numbers to each phase. Several features shipped earlier. Use the [changelog](../CHANGELOG.md) to identify the content of a particular build.

| Phase | Task | Proposed milestone |
|---|---|---|
| Local environment | 00 | Installed |
| Planning & Foundation | 01–04 | v0.1.0 |
| Connection Management | 05–08 | v0.2.0 |
| SQL Execution | 09–13 | v0.3.0 |
| Transaction Management | 14–16 | v0.4.0 |
| Oracle Advanced Features | 17–20 | v0.5.0 |
| Enterprise Reliability | 21–25 | v0.6.0 |
| Testing & Release | 26–30 | v0.9.0 → v1.0.0 if eligible |
