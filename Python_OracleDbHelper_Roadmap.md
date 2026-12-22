# Python_OracleDbHelper — Roadmap & Codex Tasks

- **Goal** Build a shared Python library for Oracle, MES, FastAPI and factory test programs.
- **Development machine** Mac mini M2 Pro with 16 GB RAM.
- **Original status** The user reported TASK-00 complete without independent verification. TASK-01 through TASK-30 were pending confirmation. See [current progress](docs/PROGRESS.md) for subsequent work.
- **Reference C# source** /Users/manhdx/Documents/GitHub/DotNet_WebAPI/WebApi/DbHelper
- **Python repository** /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

## Using these prompts with Codex Plus

1. Run tasks in order. Copy only the prompt for the assigned task.
2. TASK-01 and TASK-02 cover analysis and design only. Review the architecture before TASK-03 and retain both reports for documentation in TASK-04.
3. From TASK-04 onward, read AGENTS.md, docs/PROGRESS.md and the relevant contract sections. Limit reading to the material needed.
4. Review the diff and test results. Commit manually or request a separate commit after approval. Push only on request.
5. Split large tasks when useful, for example TASK-17A and TASK-17B. Complete dependencies before proceeding.
6. Low, Medium and High are reasoning recommendations. Quota use can vary. Prefer mocked unit tests and enable Oracle for integration tests only.
7. Report blockers if the C# source or test database is inaccessible. Report only verified results.

## Technical baseline for confirmation in TASK-02

- Use an installed compatible Python 3.12+ interpreter, python-oracledb and a synchronous v1 API. Default to Thin and select Thick when required by Oracle versions or features. Choose one mode per process.
- Use the oracle-db-helper distribution, oracle_db_helper import, OracleDbHelper class, src layout, setuptools, dataclasses, standard logging, pytest, Ruff and mypy.
- Use native pools, explicit connection ownership for operations and transactions, multiple aliases, named binds and raw SQL. Avoid global connections. An ORM is optional.
- Keep the library independent of FastAPI and GUI frameworks. Target Windows, macOS and Linux with minimal dependencies. Use private Git and wheels.
- Run Oracle Free ARM64 locally through Colima on localhost with a dedicated test account. Oracle driver tests require Oracle. Verify the factory Oracle version before production.

## Common rules for AGENTS.md in TASK-04

- Limit edits and dependencies to the assigned task. Preserve the approved contract.
- Use type hints for public APIs and English docstrings. Favor composition and simple, readable code.
- Bind values and validate dynamic identifiers. Keep credentials out of source and logs. Omit bind values from default logs and preserve exception causes.
- Implement cursor, connection and transaction cleanup from the first release.
- Never retry DML after an ambiguous commit. Confine transactions and connections to one thread at a time.
- Keep production databases off limits. Preserve existing data and containers. Commit or push only on request.
- Add unit tests for each task. Run relevant tests, lint and type checks when available. Record passes, skips and failures.
- Update PROGRESS.md after each task once it exists. Record decisions in DECISIONS.md.
- Report the task ID, status, files, tests, known issues or blockers, suggested commit message and next task ID. Keep the report brief and stop after the task.

## Roadmap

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

## Checklist
- [x] TASK-00 — Local Oracle Environment
- [ ] TASK-01 — Analyze C# DbHelper
- [ ] TASK-02 — Architecture & API contracts
- [ ] TASK-03 — Initialize repository
- [ ] TASK-04 — Development rules & documentation
- [ ] TASK-05 — Database Configuration
- [ ] TASK-06 — Connection Manager
- [ ] TASK-07 — Native Connection Pool
- [ ] TASK-08 — Multiple Database
- [ ] TASK-09 — Query Executor
- [ ] TASK-10 — Result Mapping
- [ ] TASK-11 — DML Executor
- [ ] TASK-12 — Batch Execution
- [ ] TASK-13 — Streaming Query
- [ ] TASK-14 — Transaction Manager
- [ ] TASK-15 — Transaction Integration
- [ ] TASK-16 — Savepoints
- [ ] TASK-17 — Stored Procedure
- [ ] TASK-18 — Oracle Function
- [ ] TASK-19 — REF CURSOR
- [ ] TASK-20 — Oracle Types & Returning
- [ ] TASK-21 — Exception Handling
- [ ] TASK-22 — Retry & Recovery
- [ ] TASK-23 — Logging
- [ ] TASK-24 — Security Review
- [ ] TASK-25 — Health Check
- [ ] TASK-26 — Unit Test Review
- [ ] TASK-27 — Oracle Integration Test
- [ ] TASK-28 — Concurrency & Reliability
- [ ] TASK-29 — Documentation & Examples
- [ ] TASK-30 — Packaging & Release

## Individual task prompts

### TASK-00 — Local Oracle Environment

**Reasoning:** Low | **Original status:** Installed — verify as needed

```text
TASK-00: Local Oracle Environment
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Check only on request. Preserve the existing environment.

Scope:
Check the user-confirmed setup only when needed. Preserve the installation. Verify Colima, Docker, Oracle Free ARM64, the volume, localhost:1521, FREEPDB1 and the dedicated test account.

Acceptance criteria:
Run SELECT 1 FROM DUAL in Thin mode. Record Oracle version and resource use if missing. Claim only verified results.

Constraints:
- Complete only TASK-00. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-01 — Analyze C# DbHelper

**Reasoning:** High | **Original status:** Pending

```text
TASK-01: Analyze C# DbHelper
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Analysis only. Leave C# untouched and stay offline.

Scope:
Read only /Users/manhdx/Documents/GitHub/DotNet_WebAPI/WebApi/DbHelper and related dependencies. Inventory files, classes, interfaces and public methods. Review connections, pools, SQL parameters, transactions, procedures, functions, types, exceptions, logging, thread safety, security and performance. Map C# to Python and recommend what to keep, improve or remove. Cite source paths and line numbers. Leave C# unchanged and write no implementation.

Acceptance criteria:
Separate findings from proposals. List dependencies and open questions. Retain the report for TASK-02 if the Python repository is unavailable.

Constraints:
- Complete only TASK-01. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-02 — Architecture & API contracts

**Reasoning:** High | **Original status:** Pending

```text
TASK-02: Architecture & API contracts
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read the TASK-01 report. Design only.

Scope:
Use TASK-01 to design modules, classes, public APIs, inputs, outputs, C# mappings, pool and cursor lifecycles, connection ownership, transaction and commit policies, exceptions, security, thread safety and testing. Define target Oracle versions and Thin and Thick limitations. Deliver the design only.

Acceptance criteria:
List decisions requiring approval. Agree on synchronous APIs, ownership, process mode, result types and ambiguous commit handling. Await approval before TASK-03.

Constraints:
- Complete only TASK-02. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-03 — Initialize repository

**Reasoning:** Low | **Original status:** Pending

```text
TASK-03: Initialize repository
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Use the approved TASK-02 design and stay offline.

Scope:
Create the repository at the target path if missing. Inspect installed Python, use a dedicated venv, src layout and pyproject.toml with oracle-db-helper, oracle_db_helper and version 0.1.0. Include README, CHANGELOG, gitignore, .env.example, tests, docs and examples. Initialize Git if needed. Install minimal dependencies in the venv and preserve existing files.

Acceptance criteria:
Verify package import in the venv. Exclude credentials and avoid empty placeholder modules.

Constraints:
- Complete only TASK-03. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-04 — Development rules & documentation

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-04: Development rules & documentation
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Use the common rules and TASK-01 through TASK-03 results. Defer Oracle connections.

Scope:
Create AGENTS.md from these rules. Save TASK-01 and TASK-02 in docs and create ARCHITECTURE.md, API_CONTRACT.md, ROADMAP.md, PROGRESS.md and DECISIONS.md. Configure pytest, Ruff and mypy. Add a smoke test. Record the user confirmation for TASK-00.

Acceptance criteria:
Pass the smoke test, lint and type checks. Document the contract and status. Leave business logic to applications.

Constraints:
- Complete only TASK-04. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-05 — Database Configuration

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-05: Database Configuration
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Use dataclasses for OracleConfig. Support DSN, SID, service name, TNS alias, pool settings and timeouts. Validate values and mask credentials. Never retrieve secrets from logs.

Acceptance criteria:
Test valid, invalid and missing settings, timeout units and secret masking in repr.

Constraints:
- Complete only TASK-05. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-06 — Connection Manager

**Reasoning:** High | **Original status:** Pending

```text
TASK-06: Connection Manager
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Provide a standalone connection context manager, process-wide Thin or Thick initialization, call timeouts and cleanup on errors. Prevent automatic mode changes within a process.

Acceptance criteria:
Mock open, close, mode conflicts, connection failures and cleanup.

Constraints:
- Complete only TASK-06. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-07 — Native Connection Pool

**Reasoning:** High | **Original status:** Pending

```text
TASK-07: Native Connection Pool
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Use the native python-oracledb pool. Manage acquisition, release, bounded waits, lifecycle, shutdown, thread safety, ownership and connection errors.

Acceptance criteria:
Test pool initialization, acquisition, release, timeouts, concurrent initialization, shutdown and failures.

Constraints:
- Complete only TASK-07. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-08 — Multiple Database

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-08: Multiple Database
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Manage independent pools by alias with synchronized lazy initialization and individual or global shutdown. Avoid global connections.

Acceptance criteria:
Test duplicate and unknown aliases, concurrent initialization, shutdown and isolation.

Constraints:
- Complete only TASK-08. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-09 — Query Executor

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-09: Query Executor
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement query, query_one and query_scalar according to the contract. Bind parameters, close cursors and release connections. Distinguish empty results, NULL and errors.

Acceptance criteria:
Test binding, empty results, NULL, cursor failures and cleanup.

Constraints:
- Complete only TASK-09. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-10 — Result Mapping

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-10: Result Mapping
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Map tuples and dictionaries with explicit column naming and duplicate handling. Preserve Decimal precision, datetime and NULL. Prevent silent overwrites.

Acceptance criteria:
Test duplicate columns, NUMBER and Decimal, datetime, NULL and empty results.

Constraints:
- Complete only TASK-10. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-11 — DML Executor

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-11: DML Executor
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement execute for INSERT, UPDATE, DELETE and MERGE. Return rowcount. Follow the original independent commit and rollback contract and prepare for TASK-14 and TASK-15 ownership. Never retry DML. TASK-31 later superseded independent commits.

Acceptance criteria:
Test rowcount, binds, commit, rollback, commit failures and cleanup.

Constraints:
- Complete only TASK-11. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-12 — Batch Execution

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-12: Batch Execution
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement execute_many with executemany, chunk sizing and batch errors. Default to atomic execution with explicit opt-in for partial success. Avoid intermediate commits for atomic batches.

Acceptance criteria:
Test empty batches, chunking, partial errors, rollback and rowcount.

Constraints:
- Complete only TASK-12. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-13 — Streaming Query

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-13: Streaming Query
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement query_iterator with fetchmany, explicit context management and close. Hold the connection throughout streaming and clean up on early exit or error.

Acceptance criteria:
Test exhaustion, early close, exceptions and bounded memory.

Constraints:
- Complete only TASK-13. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-14 — Transaction Manager

**Reasoning:** High | **Original status:** Pending

```text
TASK-14: Transaction Manager
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Give the transaction context manager one connection. Commit on success and roll back on failure. Preserve the original error and distinguish ambiguous commits. Implement basic ownership and exceptions immediately.

Acceptance criteria:
Test commit, rollback, commit and rollback failures and release.

Constraints:
- Complete only TASK-14. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-15 — Transaction Integration

**Reasoning:** High | **Original status:** Pending

```text
TASK-15: Transaction Integration
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Run queries, DML and batches on the transaction connection without reacquiring or committing inside the block. Confine each transaction to one thread.

Acceptance criteria:
Test connection identity, atomic rollback, batches, ownership and cross-thread misuse.

Constraints:
- Complete only TASK-15. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-16 — Savepoints

**Reasoning:** High | **Original status:** Pending

```text
TASK-16: Savepoints
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement savepoint and rollback_to with identifier validation and the contractual nesting policy. Document rollback limits for implicit DDL commits and self-committing procedures.

Acceptance criteria:
Test partial rollback, nesting and invalid identifiers.

Constraints:
- Complete only TASK-16. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-17 — Stored Procedure

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-17: Stored Procedure
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement call_procedure with IN, OUT, IN OUT, typed parameters, Oracle packages, transaction ownership and output sizing. Disable automatic retries.

Acceptance criteria:
Test parameter directions, output mapping, invalid types and procedure failure.

Constraints:
- Complete only TASK-17. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-18 — Oracle Function

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-18: Oracle Function
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Implement call_function with explicit return types, binds, packaged functions and NULL. Allow for functions with side effects.

Acceptance criteria:
Test scalar and NULL results, return types, errors and transaction policy.

Constraints:
- Complete only TASK-18. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-19 — REF CURSOR

**Reasoning:** High | **Original status:** Pending

```text
TASK-19: REF CURSOR
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Support SYS_REFCURSOR from procedures and functions. Map results and close every cursor before connection release. Define streaming scope explicitly.

Acceptance criteria:
Test multiple cursors, empty results and cleanup when a cursor fails.

Constraints:
- Complete only TASK-19. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-20 — Oracle Types & Returning

**Reasoning:** High | **Original status:** Pending

```text
TASK-20: Oracle Types & Returning
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Support CLOB, BLOB, NUMBER, TIMESTAMP, RETURNING INTO, Unicode and NULL. Materialize LOBs before release or define an explicit streaming scope.

Acceptance criteria:
Test precision, binary data, Unicode, datetime, NULL, returning values and LOB lifetime.

Constraints:
- Complete only TASK-20. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-21 — Exception Handling

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-21: Exception Handling
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Complete the exception hierarchy and ORA, DPY and DPI mappings. Preserve causes and codes. Distinguish timeout, integrity, configuration and ambiguous commit errors. Protect secrets.

Acceptance criteria:
Test error mapping, unknown errors, chaining and masking.

Constraints:
- Complete only TASK-21. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-22 — Retry & Recovery

**Reasoning:** High | **Original status:** Pending

```text
TASK-22: Retry & Recovery
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Use bounded exponential backoff with jitter only for identified safe operations. Never replay DML, procedures, ambiguous commits or transactions during recovery.

Acceptance criteria:
Mock transient and permanent failures, limits, backoff, unsafe retries and ambiguous outcomes.

Constraints:
- Complete only TASK-22. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-23 — Logging

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-23: Logging
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Use standard logging with alias, duration, slow query detection, correlation ID and error code. Exclude passwords and bind values by default. Leave root logger configuration to the application.

Acceptance criteria:
Test masking, levels, correlation, slow queries and secret leakage.

Constraints:
- Complete only TASK-23. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-24 — Security Review

**Reasoning:** High | **Original status:** Pending

```text
TASK-24: Security Review
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Review SQL injection defenses, binding, identifier allowlists, credentials, least privilege and any required TCPS or wallet configuration. Limit fixes to relevant findings.

Acceptance criteria:
Test malicious identifiers, binding and log leakage. Record findings and remaining limitations.

Constraints:
- Complete only TASK-24. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-25 — Health Check

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-25: Health Check
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Provide ping, pool statistics, readiness and graceful shutdown. Bound timeouts and connection attempts during outages.

Acceptance criteria:
Test healthy and unhealthy responses, pool exhaustion, shutdown and repeated calls.

Constraints:
- Complete only TASK-25. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-26 — Unit Test Review

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-26: Unit Test Review
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Review the public API and add missing tests and failure paths with a mocked driver. Limit refactoring to what the review requires.

Acceptance criteria:
Run all unit tests, Ruff and mypy. Report measured coverage.

Constraints:
- Complete only TASK-26. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-27 — Oracle Integration Test

**Reasoning:** High | **Original status:** Pending

```text
TASK-27: Oracle Integration Test
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Use the TASK-00 local Oracle Free instance, a dedicated test schema and synthetic data. Cover CRUD, pools, transactions, procedures, functions, REF CURSOR, LOB and RETURNING. Fixtures must clean up only their own objects and skip when configuration is missing. Exclude production.

Acceptance criteria:
Verify the target before writes. Report Oracle version, driver mode and passed, failed and skipped tests.

Constraints:
- Complete only TASK-27. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-28 — Concurrency & Reliability

**Reasoning:** High | **Original status:** Pending

```text
TASK-28: Concurrency & Reliability
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Test multiple threads, pool exhaustion, resource leaks, recovery, latency and throughput. Increase local load gradually. Simulate network loss only in authorized test environments. Preserve containers and data.

Acceptance criteria:
Report environment, load, p50, p95, throughput, errors and connection counts before and after. Limit capacity conclusions to the measured environment.

Constraints:
- Complete only TASK-28. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-29 — Documentation & Examples

**Reasoning:** Low | **Original status:** Pending

```text
TASK-29: Documentation & Examples
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Complete the README, API reference, installation and troubleshooting guides. Provide basic query, transaction, FastAPI synchronous database and test station examples. Cover offline wheels, dependencies and version compatibility.

Acceptance criteria:
Smoke-test examples against the API, keep secrets out and explain how Oracle Free differs from the factory environment.

Constraints:
- Complete only TASK-29. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

### TASK-30 — Packaging & Release

**Reasoning:** Medium | **Original status:** Pending

```text
TASK-30: Packaging & Release
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Read AGENTS.md, docs/PROGRESS.md and relevant API_CONTRACT and ARCHITECTURE sections. Check prerequisites and limit reading to relevant files.

Scope:
Build wheel and sdist, install and import in a clean venv, configure CI for unit tests, lint, type checks and opt-in integration. Prepare the release checklist and CHANGELOG. Prepare v1.0.0 only after approval criteria are met. Push, tag or publish only when authorized.

Acceptance criteria:
Verify build and installation. Report blockers. Test the factory Oracle version in an authorized environment or record the outstanding production validation.

Constraints:
- Complete only TASK-30. Stop before the next task.
- Preserve the architecture and public API. Keep dependencies within scope.
- Keep credentials out of code and logs. Avoid production databases and preserve existing data.
- Retain results for later tasks. Create or edit only files within scope.
- Commit, push or publish only on request.
- Report blockers accurately and claim only verified results.
- Add or update unit tests, run applicable tests, Ruff and mypy, and update docs/PROGRESS.md and DECISIONS.md as appropriate.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Be brief and stop.
```

## Required release checks

- [ ] Verify cursor and connection cleanup, concurrent access, pool timeouts and graceful shutdown.
- [ ] Verify commit, rollback, batches, savepoints and ambiguous outcomes against the contract. Prevent blind write retries.
- [ ] Test procedures, functions, REF CURSOR, Oracle types and multiple databases.
- [ ] Protect credentials and verify binds and dynamic identifier policies.
- [ ] Meet agreed unit, integration, lint, typing and load targets. Record skips and failures.
- [ ] Validate the factory Oracle version and driver mode in an authorized environment. Until then, limit releases to internal testing.
- [ ] Verify documentation, examples, wheel, sdist, clean installation, offline dependencies and rollback to the previous version.
- [ ] Enforce MES idempotency with appropriate keys or unique constraints. Exactly-once processing requires application support.

**Original starting point** Begin with TASK-01. TASK-00 was already installed.
