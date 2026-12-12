# Technical decisions

- TASK-02 approved a synchronous, framework-independent API using python-oracledb, native pools, per-process mode, one connection per scope and thread-confined sessions.
- A transaction owns commit/rollback. Retry is limited to acquire. Ambiguous commit requires application reconciliation.
- Keep ordered tuples with metadata, named routine outputs and typed function results. Batch writes are atomic. REF CURSOR lifetime ends with the session.
- TASK-03 selected Python 3.12+ and setuptools. The development environment uses Python 3.13 separately from the local Oracle smoke-test venv.
- TASK-04 keeps pytest, Ruff and mypy in the optional dev extra. Install with uv pip install --python .venv-dev/bin/python -e '.[dev]'.
- TASK-05 names the per-database configuration OracleConfig as specified in the task. Driver mode remains process-wide. TNS alias identifies an Oracle Net destination, while the future helper registry alias selects a configured pool.
- Pool sizing and bounded timeouts are configurable starting values, not measured capacity targets. Use seconds for connect timeout and milliseconds for pool wait and per-round-trip call timeout.
