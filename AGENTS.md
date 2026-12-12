# Development rules

Read docs/PROGRESS.md, then the sections of docs/API_CONTRACT.md and docs/ARCHITECTURE.md relevant to the assigned task. Use docs/ROADMAP.md for the task sequence.

- Limit changes and dependencies to the assigned scope. Preserve approved contracts. Prefer composition, type annotations for public APIs, and English docstrings.
- Bind SQL values and validate dynamic identifiers. Keep credentials out of code, logs and exception messages. Omit bind values from default logs and preserve the original cause of driver exceptions.
- Manage cursor, connection and transaction cleanup from the first implementation. Give each session a single thread owner. Never replay DML after an ambiguous commit.
- Use offline unit tests by default. Use only an authorized test database for integration. Preserve existing data and containers. Commit or push only on request.
- In the development venv run pytest, ruff check, and mypy. Record actual passes, skips, failures and blockers. Update docs/PROGRESS.md after each task and docs/DECISIONS.md for new decisions.
- Report task ID, status, files, tests, issues, suggested commit message and next task ID. Stop after the assigned work.
