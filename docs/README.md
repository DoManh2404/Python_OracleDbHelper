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
| Review ownership, retry or session state | [Architecture](ARCHITECTURE.md) · [Security review](SECURITY_REVIEW.md) · [Decisions](DECISIONS.md) |
| Run checks and prepare a build | [Release guide](RELEASE.md) |
| Check what passed and what remains open | [Progress](PROGRESS.md) · [Roadmap](ROADMAP.md) |

## Optional projects in the checkout

The [MES reference application](../extras/mes/README.md) and [Windows offline kits](../extras/windows/README.md) have separate tests and instructions. Both are excluded from the wheel and source distribution.

## Historical reference

[Earlier validation runs](history/VALIDATION.md) preserve results through 0.2.1. The [C# migration review](history/CSHARP_ANALYSIS.md) describes the original SQL Server implementation. Use the [public contract](API_CONTRACT.md) for current Python behavior.
