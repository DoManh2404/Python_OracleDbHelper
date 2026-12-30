# MES reference application

This optional application owns the station schema, workflow, monitoring and
SQLite outbox. It imports the public `oracle_db_helper` package. Run commands
from the repository root with the development environment installed.

```sh
uv run --locked pytest -q extras/mes/tests -m "not integration"
uv run --locked python -m extras.mes.examples.mes
```

The second command checks connectivity with the application's Oracle environment
variables. For integration tests, follow the [authorized test setup](../../docs/RELEASE.md#reproduce-the-checks)
and select `extras/mes/tests`. The MES fixtures extend the disposable test
schema. The [load runner](docs/MES_LOAD.md) remains an explicit separate step.

- [Data model and reconciliation](docs/MES_RECONCILIATION.md)
- [Station walkthrough](docs/MES_STATION.md) and [outage recovery](docs/MES_OUTAGE.md)
- [Pool sizing and monitoring](docs/MES_OPERATIONS.md)
- [Roadmap](docs/ROADMAP.md), [work plan](docs/OracleDbHelper_MES_Plan.md), [decisions](docs/DECISIONS.md) and [validation](docs/PROGRESS.md)
- [Windows installation](../windows/README.md) and [station checks](../windows/STATION_GUIDE.md)
