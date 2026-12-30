# MES capacity, monitoring and recovery

These are local reference settings for TASK-00. The factory DBA owns capacity and reserves. Operations owns alert routing and windows. Neither set of values has production approval. See [validation results](../../../docs/PROGRESS.md) and the [MES receipt contract](MES_RECONCILIATION.md).

## DEV-013 · Connection worksheet

Use [worksheet](../examples/mes_budget.py) before opening pools. Give each actual pool a row with a process group, alias, logical database, minimum, maximum and three concurrent process counts. Count replicas × workers and include the old and new versions together during overlap. Use separate groups if their pool sizes differ. Count direct station connections and background workers, including standalone connections as one-slot rows or in other workloads. HTTP-only stations have no database pool.

For each destination, subtract other usage and the protected reserve from the limit. Sum process count × pool minimum for initial demand and process count × pool maximum for maximum demand. Reject any scenario with negative headroom. Verify both session and process limits with the DBA, using the tighter effective allocation. Recalculate for changes to deployments, jobs, direct stations, alias routing, limits or pool settings.

| Destination and scenario | Processes | Pools per process (min–max) | Initial | Maximum | Available | Headroom |
|---|---:|---|---:|---:|---:|---:|
| Local normal | 1 | line 1–2, report 1–1 | 2 | 3 | 6 | 3 |
| Local peak, all slots occupied | 1 | same | 2 | 3 | 6 | 3 |
| Local overlap | 2 | same | 4 | 6 | 6 | 0 |
| Example primary normal | 2 | line 1–4, report 1–2 | 4 | 12 | 35 | 23 |
| Example primary peak | 3 | same | 6 | 18 | 35 | 17 |
| Example primary overlap | 6 | same | 12 | 36 | 35 | **−1, block** |
| Example archive normal / peak / overlap | 1 / 1 / 2 | worker 0–1 | 0 | 1 / 1 / 2 | 2 | 1 / 1 / 0 |

Local allocation uses 10 minus 2 other and 2 reserved. The offline examples use 50 minus 10 and 5, and 5 minus 1 and 2 respectively. None is a measured server ceiling.

**Local candidate.** Increment 1, one acquire attempt, 200 ms pool wait, 10 s transport timeout and 30,000 ms per call. The 150–1,000 ms timeout assertion allows scheduling variance. Set factory limits from measured peak arrival rate × lease duration, concurrent bursts and the remaining station deadline after scanning, measurement, network and application work. Per-call limits do not enforce an end-to-end deadline.

**Rollback.** Drain the additional helper, close it and restore a single helper with line 1–2 only if report traffic is disabled. Keep the same timeout settings. Otherwise restore the last approved topology and recheck capacity before admitting work.

The [local test](../tests/integration/test_mes_operations_oracle.py) compares native counters with V$SESSION filtered to the disposable user. A spawned Python process creates its own helper and pools. Both processes hold one lease per alias before each acquires a second line lease. At full overlap, the parent tests timeout and recovery while the child holds all three leases. See [measured counts and waits](PROGRESS.md#dev-013). No catalog access goes to the application. Unopened aliases contribute zero until first use. Observer connections would add sessions, so keep them outside the measurement window. Check each actual process at deployment.

## DEV-014 · Sample dashboard

Create one [Monitor](../examples/mes_monitor.py) per trusted MES scope with an explicit alias. Aggregate counters across processes by logical alias and operation. Share a probe schedule per alias when serving multiple scopes. Configure the application logging sink for mes.api at INFO and oracle_db_helper at DEBUG to capture successful fast operations. Join logs by the generated correlation ID only. Exclude request keys, serial numbers, run IDs, readings and trace IDs from metric labels.

| Panel | Unit and source | Local sample |
|---|---|---|
| Pool | Connections, opened / busy / maximum from pool_stats | line 2 / 2 / 2, report 1 / 1 / 1 |
| Readiness | Cached reason, latency_ms and probe counts by reason | pool_timeout during saturation, database_unreachable on injected ping failure |
| Request latency | Milliseconds per API call, acquire, query, execute and commit | One finalization has two acquisitions, one query, three writes and one commit. API time includes all phases. |
| Activity | Requests, confirmed new writes and duplicate confirmations | 2 starts → 1 new, 1 duplicate. 3 submissions → 1 new, 1 duplicate, 1 conflict. |
| Recovery | Unknown commits, cleanup failures, pool timeouts and sanitized driver codes | Count confirmed cleanup failures as new writes. Unknown commits stay separate even when later found. |
| Reconciliation | Lookups, unconfirmed responses, confirmations and total milliseconds to confirmation | 2 confirmed lookups in the sample. Divide total delay by confirmed lookups. Missing receipts stay unresolved. |

Sanitized trace excerpt from the local probe, showing only operation and a shortened correlation ID:

```text
880797 local acquire query acquire execute execute execute commit finalize
```

The counters are process-local. A logging outage must leave transaction outcomes unchanged. Use independent durable receipts for reconciliation. Use [DEV-017 outbox counts](MES_OUTAGE.md#durable-states) for pending count, oldest pending age in seconds, conflicts and exhausted attempts.

| Proposed condition | Route and response | Clear condition |
|---|---|---|
| Two consecutive pool_timeout probes | Operations checks busy slots and long leases. Limit admission within the approved budget. | Two consecutive healthy probes |
| Two consecutive database_unreachable probes | DBA checks connectivity, service and listener. For configuration_error check credentials and configuration separately. | Two consecutive healthy probes |
| Any increase in unknown_commit | MES owner freezes writes for the affected key immediately and runs read-only reconciliation. | Matching receipt or documented DBA resolution |
| Any increase in cleanup_failure | Operations investigates the pool immediately and confirms the existing receipt. Never resubmit. | Receipt verified and readiness restored |
| Any unresolved request older than 60 s | MES owner and DBA review pending keys and transaction evidence. | All affected requests resolved |

Readiness uses a minimum five-second interval by default. Integration tests shorten it to 10 ms. Cached responses do not advance alert windows. The last three rules require the factory incident system and durable request tracking. No external notifications are sent by the example.

## DEV-015 · Recovery procedure

Use a known authorized route and operation, scan a synthetic product, start once, release the lease before measuring, then submit one immutable result. The test uses a fixed voltage. Confirm the product state, receipt count and detail count independently. For a new test after recovery use a different product and new keys. A successful new run says nothing about an earlier uncertain write.

1. For an acquisition failure, allow only the helper's bounded pre-SQL retries. For exhaustion release capacity and check readiness. Do not replay SQL.
2. For a failed write or cancellation, check rollback and independently verify OPEN with zero receipts and details. If cleanup failed, preserve the primary error and inspect its notes. Treat the outcome as unresolved until independently verified.
3. For an unknown commit, retain the original key and payload. Stop writes for that run. Check the matching start or result using a fresh read lease. A missing row alone cannot establish rollback. Escalate to the DBA after 60 seconds.
4. For confirmed commit with cleanup failure or a lost API response, retrieve the receipt. A conflict requires MES owner review. Never turn a missing confirmation into a new submission automatically.
5. For a drain timeout, close outstanding scopes, retry close on the same owner, then create a new helper. Verify readiness, a fresh run and zero busy leases.

If a rollback failure also disables the pool, stop the affected alias. Keep the owner alive, drain other leases and ask the DBA to identify and disconnect the affected session under the site procedure. Do not force-close a pool with borrowed handles. Retry close only after disconnect. If the driver still reports a healthy handle, keep the alias offline and escalate. Reconcile persisted state independently before authorizing new writes. Start a new owner after cleanup.

See the [fault matrix and timings](../../../docs/PROGRESS.md#dev-015). The test schema is disposable. The station team must repeat permitted faults on the target deployment before release.
