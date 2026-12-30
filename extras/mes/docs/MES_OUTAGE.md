# DEV-017 · Station outage recovery

[Station simulation](MES_STATION.md) · [Receipt identity](MES_RECONCILIATION.md) · [Incident routing](MES_OPERATIONS.md)

## Approved policy B

The station may persist one measurement for an existing, acknowledged run. Offline starts, replacement runs and offline product release are forbidden. A local save means QUEUED. MES confirmation and permission to advance are separate checks. An unconfirmed start has no eligible run ID. Reconcile it online before measuring.

[Outbox](../examples/mes_outbox.py) is an application example using the Python standard library. It does not change the helper wheel or Oracle schema. Use a single station service and one synchronization worker per database file. Keep the alias mapped to the same authoritative MES destination. The store checks alias, station, route and operation on every access.

### Station example

Use the authorized [DEV-016 monitor](MES_STATION.md) as `api`. Provision the path once via `Outbox.provision(path, api)` during installation. On every normal startup open that same file. Stop on a missing file. Never provision automatically as a recovery action.

```python
from extras.mes.examples.mes_outbox import Outbox
from extras.mes.examples.mes_runs import Start

box = Outbox(path, api)
cycle = box.scan(Start(start_key, serial), online=is_online())
if cycle.state == "READY":
    # No Oracle connection is held during measurement or the SQLite commit.
    box.record(cycle, result_key, measure_microvolts())

# The station scheduler calls this once per tick after connectivity returns.
box.sync_one(online=is_online())
if cycle.run_id and box.can_advance(result_key, cycle.run_id, online=is_online()):
    show_authorized_pass()
else:
    hold_product()
```

Use box.record instead of Cycle.submit for this policy. After recording, use box.status and box.can_advance. The original cycle remains QUEUED and rejects direct submission and reconciliation. The caller must hold the product on exceptions, including Conflict and StorageError. A run can expire while offline. The server revalidates its authorization, current state, unit, version and expiry before writing. No local clock extension applies.

### Durable states

```mermaid
stateDiagram-v2
    [*] --> UNSENT: SQLite commits the measurement
    UNSENT --> UNSENT: Preflight unavailable
    UNSENT --> CONFIRMED: Exact receipt already exists
    UNSENT --> UNRESOLVED: Commit dispatch marker before calling MES
    UNRESOLVED --> UNRESOLVED: No proof of confirmation
    UNRESOLVED --> CONFIRMED: Matching reply or receipt
    UNSENT --> CONFLICT: Mismatch or rejection
    UNRESOLVED --> CONFLICT: Mismatch or rejection
    CONFIRMED --> [*]: Explicit maintenance after retention
```

- Each immutable record includes start and result keys, run, SN, integer voltage, verdict, unit and rule version. The store adds creation and confirmation times in Unix seconds, attempt count, next eligible time and state. Credentials and connection strings are excluded. Unique run and result keys prevent a second payload from replacing the first.
- SQLite commits the dispatch marker before the MES call. Even a crash immediately before transmission leaves an unresolved item. All subsequent attempts for that item are read-only. No automatic DML replay is allowed. A local failure while saving confirmation leaves the prior durable state available for reconciliation.
- A worker selects at most one eligible record per second across restarts. It prioritizes fewer attempts and then earlier due time and arrival. Automatic processing stops after five attempts, including unavailable preflight reads. Backoff intervals are 1, 2, 4 and 8 seconds. A read before first dispatch checks for an existing receipt. No SQLite transaction spans Oracle I/O.
- Export box.counts() to DEV-014. Pending equals unsent plus unresolved. Add confirmed and conflicting to get the total retained. Exhausted is a subset of pending. Oldest pending age is in seconds. Route fixed mes.outbox error events to the operator. Use a supervisor alert on any conflict or exhausted item, the 60-second incident window for older pending items, and the remaining capacity before each new scan.

### Storage and restoration

- Store the SQLite file outside the checkout in a private station directory with space for its journal. Restrict the directory and backups to the station service and authorized administrators. POSIX files are created with mode 0600. On Windows provision the directory ACL before use. SQLite stores plaintext. Use an approved encrypted volume for data and backups. Keep raw records out of logs.
- Startup checks SQLite integrity, record checksums and scope. SHA-256 detects accidental changes. It provides no authentication against deliberate modification. FULL synchronization relies on the storage device honoring flushes. Maintain a synchronized clock for rate limits and retention.
- Reference limits are 1,000 retained records and at least seven days after local confirmation. Confirm capacity, retention and the clock with operations before deployment. The service never purges automatically. Only authorized maintenance may call purge_confirmed after checking retained copies and clock accuracy. Pending and conflicting items are never purged.
- If storage is full or a write fails, stop taking new work. Keep the affected product and original measurement under operator control. A failure before local commit gives no durability guarantee. Restore capacity and verify the original key before further action. Never free space by deleting pending records.
- For corruption or loss, stop all writers and quarantine the original file and journal. Restore a consistent SQLite backup separately, validate it with the same scope, then independently reconcile against MES and production history before enabling synchronization. A stale backup may predate dispatch. Never automatically send a restored UNSENT row without establishing whether its original was submitted.
- After restart, inspect outstanding_keys() only through the authorized station UI. Use status(key) and sync_one(online=True, review_key=key) for an operator-requested read-only check, even after the automatic limit. A missing receipt keeps the hold in place. Escalate exhausted and conflicting records to MES and QA. Never edit state flags, reset counters or create replacement keys to force dispatch.

### Recovery evidence

| Failure or restart point | Durable outcome | Oracle or operator check |
|---|---|---|
| Process exited immediately after recording | UNSENT | Fresh process read the original key. An Oracle test drained three stored items once each. |
| Process exited at dispatch without proof of commit | UNRESOLVED | The independent Oracle reader found OPEN and zero receipts in the absent case. No second write was made. |
| Oracle commit completed before local acknowledgment | UNRESOLVED then CONFIRMED | A read-only lookup matched one receipt and one detail. |
| Local confirmation failed with simulated disk full | UNRESOLVED | The original record survived reopening. |
| Capacity reached, damaged bytes or changed fields | Station stops | No replacement file or silent discard. |
| Mixed four-request sample | 1 unsent, 1 unresolved, 1 confirmed, 1 conflicting | 2 pending + 1 confirmed + 1 conflicting = 4. After retention only the confirmed row was removed. |

The [SQLite tests](../tests/test_mes_outbox.py) terminate child processes on local boundaries. The [Oracle tests](../tests/integration/test_mes_station_oracle.py) interrupt Python calls around real commits and reopen SQLite. The [local timings](PROGRESS.md#dev-017) are a functional check within the DEV-013 pool budget. See [DEV-018](MES_LOAD.md) for a six-item drain under simulated load. Field validation is pending.

## Operator handoff

1. Hold the product at the station when the start or result response is missing. Separate the instrument verdict from the MES receipt. Do not rescan to create a replacement run.
2. Identify whether the interruption occurred before start confirmation, during measurement, during submission or after confirmation. Keep the original request available in the active cycle where possible. Never paste serial numbers, measurements, keys or credentials into logs or alert labels.
3. Once connectivity returns, use a read-only lookup in the same authorized scope. For a start, verify the original start key, serial and predecessor and check that the run is still open and unexpired. For a result, match the original result key, run, scan, unit, rule, voltage and verdict.
4. If no exact receipt is visible, keep the product on hold. An empty lookup does not establish rollback. Escalate conflicting records immediately and unresolved requests after the reference 60-second window to the MES owner and DBA. Include the station, incident time and nonsecret trace reference through the approved incident channel.
5. After a restart with missing request details, have the MES owner compare the authorized production record with the [independent verification query](MES_STATION.md#independent-verification). Review the full retest chain. Never infer confirmation from the latest PASS alone. If the original data cannot be verified, require a documented disposition by the MES owner and QA.
6. Check authorization and current product state again before release. A confirmed FAIL, revoked permission or superseded run stays on hold. A new successful ping does not resolve a prior request.

For an uncertain commit, do not issue another write. For a confirmed commit followed by cleanup failure, retrieve the existing receipt and alert operations. See [DEV-015 rollback recovery](../../../docs/PROGRESS.md#dev-015) for disposal and reconciliation evidence.

## Direct online cycle without the outbox

```mermaid
stateDiagram-v2
    [*] --> PENDING: Submit original start
    PENDING --> PENDING: Disconnected or no exact receipt
    PENDING --> READY: Confirm current open start
    READY --> PENDING: Submit result once
    PENDING --> REJECTED: Conflict or denied access
    PENDING --> SAVED: Confirm matching result
    SAVED --> HOLD: FAIL or current authorization unavailable
    SAVED --> ADVANCE: Current authorized PASS verified
```

HOLD and ADVANCE describe the gate at the time of the check. Repeated reads do not create a new run. A process exit loses in-memory state.

## Recovery observations

The [Oracle test](../tests/integration/test_mes_station_oracle.py) simulates a lost start reply, then a reset immediately after result commit and two refused receipt lookups. An independent connection observes one product, one run, one receipt and one detail for the synthetic scan. The station holds the product until the original result matches. Only one start and one finalization were submitted. A later connection reset during the release check also holds the product.

| Point in the result flow | Unique submissions | Pending | Confirmed | Conflicting | Gate |
|---|---:|---:|---:|---:|---|
| Reply lost and two reads refused | 1 | 1 | 0 | 0 | HOLD |
| Exact receipt recovered | 1 | 0 | 1 | 0 | ADVANCE |
| Release check disconnected | 1 | 0 | 1 | 0 | HOLD |

These counts describe one live cycle. Driver and API interruptions were simulated. Oracle persistence and independent receipt checks were real.
