# C# migration reference

[Documentation](../README.md) · [Current Python contract](../API_CONTRACT.md)

**TASK-01 · Historical static review**. The observations below describe the original SQL Server helper. For current write semantics, see [Python transactions](../API_CONTRACT.md#transactions-and-writes).

## Mapping the original API

Inventory from the static review of DotNet_WebAPI/WebApi/DbHelper. The two classes use Microsoft.Data.SqlClient 4.1.0 under .NET 5. The source has no Oracle provider, Oracle function contract or REF CURSOR implementation.

| C# member | Observed behavior | Python design |
|---|---|---|
| CDbCommonSql(), Dispose() | Opens Startup.ConnectionString immediately, owns and disposes connection | Helper owns pools, scope borrows one connection |
| CDbHelperSql(SqlConnection) | Keeps the caller's connection | Pass a Session for reads or a Transaction for related writes |
| BeginTransaction() | Stores and returns transaction; caller commits or rolls back, field remains set | Explicit `with helper.transaction() as tx` scope |
| ExecReader / ExecReaderSql | Open reader from procedure / SQL, command omits transaction | procedure OUT cursor / stream |
| ExexScalarSql | First scalar via ExecuteScalar, command omits transaction | scalar |
| ExecDataSet / ExecDataSetSql | Both configure command but call Fill on adapter without SelectCommand | named procedure cursors / explicit queries |
| ExecDataTable / ExecDataTableSql | Select first table or null; depend on broken Fill path | consume named cursor / query |
| ExecUpdate | Executes procedure, returns Int32 RETURN, mutates OUT parameters | named routine outputs |
| ExecUpdateSql | Returns ExecuteNonQuery result, supports OUT | DML rowcount and outputs |

## Limits of the original implementation

The two readers and scalar have zero-, single- and multiple-parameter overloads. Each DataSet, DataTable and update family also has an IN collection plus OUT array overload. In total there are two constructors and 35 public method signatures. Binding passes SqlParameter instances directly. OUT direction is overwritten. Reader/scalar iterate a null collection without a guard. DataSet/update commands attach the transaction. Reader/scalar commands lack deterministic disposal.

The provider controls pooling. The helper defines no pool limits, retry, timeout policy, logging or exception translation. Sharing its mutable connection and transaction across threads risks cross-talk. Parameter binding supports safe values, but raw caller-built SQL is accepted. DataSet materialization can cost memory even when only the first table is wanted.

## Migration checks

External dependencies to check before migration include Startup.ConnectionString (empty in reviewed source), provider settings, actual MES callers, package signatures and self-committing routines. Common/WriteLog is present outside DbHelper and unused by it. No production caller or runtime benchmark was established by the review.
