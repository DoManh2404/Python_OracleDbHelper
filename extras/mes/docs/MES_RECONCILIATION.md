# DEV-011 · Duplicate prevention and result reconciliation

[MesRuns](../examples/mes_runs.py) is a synchronous application example for one station voltage reading per run. It uses the public OracleDbHelper API. The application code is available in the checkout only. The library wheel retains its existing API and has no MES schema dependency.

## Trust boundary and setup

- Authenticate the caller and authorize each operation in the MES API. Construct `MesRuns` on the server using the authorized station, route, step and database alias. Never take these permissions or `allow_retest` directly from a request body. The example checks ownership against this scope on reads and writes.
- A DBA provisions the four tables in `extras.mes.examples.mes_runs.SCHEMA` once in a dedicated schema outside business transactions. The integration fixture provisions them only in its disposable schema. Keep the application on a separate least-privilege account with read and insert access to runs, results and details, and read, insert and update access to products. Preserve history.
- Use printable, case-sensitive ASCII identifiers up to 64 characters with no outer spaces. Start and result keys are independently unique across the schema, including stations. Persist each key and payload at the station before sending. Use the same authoritative database for submission and reconciliation.
- This example retains keys and history indefinitely. Before deployment agree on retention covering the longest offline and reconciliation window. Confirm station permissions, units, required measurements, completion rules and retest policy with the factory. There is no automatic cancellation, expiry or replacement for an open run. Escalate abandoned runs to the MES owner.

## Request and response examples

These synthetic values illustrate application calls. The example supplies no HTTP server or station storage.

```python
from extras.mes.examples.mes_runs import MesRuns, Result, Start

# db is an application-owned OracleDbHelper. Scope comes from server authorization.
client = MesRuns(db, station="TEST-A", route_id="R1", step_id="VOLTAGE", alias="mes")
start = Start(start_request_id="start-001", sn="DEMO-001")
run_id = client.start(start)  # persisted 32-character run ID

# Measure after start returns and the lease is released.
result = Result("result-001", run_id, "PASS", voltage_uv=3_320_000)
receipt = client.finalize(result)  # "result-001"
```

| Operation | Matching stored request | No visible match |
|---|---|---|
| `lookup_start(start)` | Original run ID | `None` |
| `lookup_result(result)` | Original result request ID | `None` |
| `start(start)` | Original run ID, including after a retest | Attempt a new authorized start |
| `finalize(result)` | Original receipt | Attempt one atomic finalization |

The start comparison includes SN and predecessor within the authorized scope. The result comparison includes run, request key, verdict and voltage. Convert volts to exact integer microvolts before submission. For example, 3.32 V is 3320000 µV. Reject nonintegral microvolts upstream. The example accepts signed integers with at most 12 digits and an explicit PASS or FAIL. The application owns measurement limits and verdict rules.

## State and constraints

```mermaid
stateDiagram-v2
    [*] --> OPEN: Unique start
    OPEN --> PASS: Complete result committed
    OPEN --> FAIL: Complete result committed
    OPEN --> OPEN: Finalization rolled back
    PASS --> OPEN: Authorized new run
    FAIL --> OPEN: Authorized new run
```

The diagram tracks the current product at one route and step. Retesting creates a new run. Earlier receipts remain immutable. A pending station confirmation is a client state independent of the stored verdict.

| Table | Invariant |
|---|---|
| `mes_runs` | Primary key on run ID, unique start key and unique optional predecessor. The self-reference records the retest chain. |
| `mes_products` | One current run per (route, step, SN), with a unique run reference. A competing initial start rolls back its new run. |
| `mes_results` | One timestamped receipt per run and one owner per result request key. |
| `mes_details` | Exactly one required voltage row per successful finalization, linked to its receipt. |

Start inserts the run and claims the product in one transaction. A retest requires explicit permission, the same station, the same product scope and the current completed predecessor. Use fresh start and result keys. A stale predecessor cannot replace the current run.

Finalization inserts the scoped receipt, writes its detail and conditionally transitions the current OPEN product. Each statement must affect exactly one row. Any failure rolls back the entire block. On ORA-00001, exit the failed scope first and re-read through a fresh session. Return a receipt only on an exact match. Other integrity errors propagate with their driver cause.

## Lost responses and failures

1. If the start response is lost, use `lookup_start(start)`. If final confirmation is lost, use `lookup_result(result)`. Both are read-only. A matching result completes reconciliation without further DML.
2. On `CommitOutcomeUnknownError`, stop writes and use only bounded read-only lookups. A missing row, inaccessible scope or unavailable database leaves the request pending. One empty read cannot prove rollback. Escalate unresolved cases after the station's lookup budget. Never generate a replacement key to bypass a conflict.
3. Only after independent confirmation that prior processing ended without committing may the application authorize resubmission with the original key and content. A confirmed rollback of the second write is one example.
4. `PostCommitCleanupError` means the write committed. Report the cleanup problem and retrieve the receipt without resubmitting. On `Conflict`, stop and investigate mismatched content, another result key or stale product state. Do not log payloads or credentials.

## Independent verification

Use a separate connection after writer scopes close. Bind the original start key and the authorized scope. An open run has no receipt or detail. A finalized run has one of each. For a historical run the current product may point to a newer run.

```sql
select s.run_id, s.previous_run_id, p.run_id as current_run_id, p.status,
       r.result_request_id, r.verdict, r.recorded_at, d.voltage_uv
from mes_runs s
join mes_products p on p.route_id = s.route_id and p.step_id = s.step_id and p.sn = s.sn
left join mes_results r on r.run_id = s.run_id
left join mes_details d on d.run_id = r.run_id
where s.start_request_id = :start_request_id and s.station = :station
  and s.route_id = :route_id and s.step_id = :step_id
```

See the [offline cases](../tests/test_mes_runs.py), [Oracle race and rollback tests](../tests/integration/test_mes_runs_oracle.py) and [release commands](../../../docs/RELEASE.md#reproduce-the-checks). The tests discard responses after a confirmed Oracle commit and simulate ambiguous commit errors offline. Physical network fault injection belongs to DEV-015.
