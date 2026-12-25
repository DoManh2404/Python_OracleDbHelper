# Roadmap

[Documentation](README.md) · [Test evidence](PROGRESS.md) · [Release gates](RELEASE.md#release-gates)

## Open work

- [ ] TASK-33 — Windows x64 CI passed cp312 and cp313 at `58c5d66`. 0.2.2 installers and offline QA kit built. Verify both kits, rollback and Oracle connectivity at a test station.
- [ ] DEV-011 — MES API and station owners must confirm the missing request identity and reconciliation rules before implementation. See the repository MES plan for proposed responsibilities.
- [ ] Factory acceptance — verify the actual client mode, grants, workload, recovery and station procedures before release approval.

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
