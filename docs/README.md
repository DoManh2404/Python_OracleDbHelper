# OracleDbHelper documentation

**0.2.2 · Internal release candidate** · Python 3.12+ · python-oracledb 26.2.0+

Start with the [installation and usage examples](../README.md). The library owns Oracle access. The application owns business SQL, transaction boundaries and reconciliation.

## Find a guide

| I want to… | Start here |
|---|---|
| Configure a pool or choose a timeout | [Configuration](API_CONTRACT.md#configuration) and [shutdown](API_CONTRACT.md#connections-and-shutdown) |
| Handle empty rows, SQL NULL or large results | [Queries](API_CONTRACT.md#queries-and-row-mapping) and [streams](API_CONTRACT.md#streaming) |
| Write a batch or recover from a failed commit | [Transactions](API_CONTRACT.md#transactions-and-writes) and [failure handling](API_CONTRACT.md#failures-and-retry) |
| Call a stored routine | [PL/SQL](API_CONTRACT.md#procedures-and-functions) and [Oracle results](API_CONTRACT.md#oracle-results) |
| Prevent duplicate station results | [MES reconciliation](MES_RECONCILIATION.md) |
| Simulate a station scan and verify confirmation | [Station walkthrough](MES_STATION.md) |
| Handle lost station responses | [Outage handoff and recovery](MES_OUTAGE.md) |
| Compare station load and outbox drain time | [Local load protocol and measurements](MES_LOAD.md) |
| Budget pools, monitor MES or investigate a failed rollback | [MES operations](MES_OPERATIONS.md) · [DEV-015 recovery evidence](PROGRESS.md#dev-015) |
| Review ownership, retry or session state | [Architecture](ARCHITECTURE.md) · [Security review](SECURITY_REVIEW.md) · [Decisions](DECISIONS.md) |
| Run checks and prepare a build | [Release guide](RELEASE.md) · [Windows packaging](../deploy/windows/README.md) |
| Verify a Windows x64 installation | [Station guide](../deploy/windows/STATION_GUIDE.md) · [SHA-256](PROGRESS.md#windows-kits) |
| Check what passed and what remains open | [Progress](PROGRESS.md) · [Roadmap](ROADMAP.md) |

## Repository planning

For [open work](ROADMAP.md#open-work), see `docs/OracleDbHelper_MES_Plan.md` in the repository. This internal plan is excluded from source distributions. It records the completed 0.2.2 checks and outstanding station work. DEV-011 has a tested application example. [DEV-012](PROGRESS.md#dev-012) records a local session isolation experiment. DEV-013 and DEV-014 have local reference results. DEV-015 passed locally on Thin. [DEV-018](MES_LOAD.md) covers local exploration. Target qualification and approved limits remain open.

## Historical reference

[Earlier validation runs](history/VALIDATION.md) preserve results through 0.2.1. The [C# migration review](history/CSHARP_ANALYSIS.md) describes the original SQL Server implementation. Use the [public contract](API_CONTRACT.md) for current Python behavior.
