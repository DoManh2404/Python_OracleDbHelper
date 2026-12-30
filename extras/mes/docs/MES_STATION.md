# DEV-016 · Scan to MES confirmation

The [station simulator](../examples/mes_station.py) exercises the [DEV-011 receipt model](MES_RECONCILIATION.md) through the [DEV-014 monitor](MES_OPERATIONS.md). The local exercise passed. Factory acceptance remains open. [DEV-015](../../../docs/PROGRESS.md#dev-015) passed locally on Thin. See [DEV-018](MES_LOAD.md) for simulated station load.

## Reference configuration

TEST-A handles the VOLTAGE step on R1. The server supplies the station identity, serial allowlist, retest permission and authorization callback. The synthetic rule VOLTAGE-1 accepts 3,200,000 through 3,400,000 integer microvolts inclusive. Values outside the range give FAIL. The payload uses uV. Each run expires 300 seconds after the database records its rule. These settings require owner approval before deployment.

Provision the four DEV-011 tables and then STATION_SCHEMA once outside business transactions. The disposable test fixture does this automatically. The service needs insert and read access to mes_station_rules. Only the test fixture alters an expiry to simulate elapsed time. Existing DEV-011 callers retain their four-table workflow. Expose only the station policy to station requests.

```mermaid
sequenceDiagram
    participant S as Station
    participant A as MES API
    participant D as Oracle
    S->>A: Scan SN with original start key and optional predecessor
    A->>A: Check authorization, route, operation and SN
    A->>D: Open run, claim product and record rule in one transaction
    D-->>A: Commit and release
    A-->>S: Run ID
    Note over S: Measure with no Oracle lease
    S->>A: Submit scan, run, key, microvolts, unit, rule and verdict
    A->>D: Check permission and current unexpired OPEN run
    A->>D: Save receipt, detail and transition in one transaction
    alt Confirmation received
        A-->>S: SAVED or REJECTED
    else Response missing
        Note over S: PENDING and HOLD
        S->>A: Look up the original request
        A->>D: Read only
        D-->>A: Matching receipt or no match
        A-->>S: SAVED only for an exact match
    end
```

## Run the simulation

Use the [authorized TASK-00 setup](../../../docs/RELEASE.md#reproduce-the-checks) from the checkout. The second command creates and removes a disposable schema.

```sh
uv run --locked pytest -q extras/mes/tests/test_mes_station.py
ORACLE_HELPER_LOCAL_TEST=1 .venv/bin/python -m pytest -qs extras/mes/tests/integration/test_mes_station_oracle.py
```

A cycle retains the original start and result requests in memory. After a lost start, call cycle.reconcile() before measuring. After a lost result, the same method reads the receipt without resubmitting. An empty or unavailable lookup leaves the cycle pending. Escalate unresolved requests under the [recovery procedure](MES_OPERATIONS.md#dev-015--recovery-procedure). For approved local retention of results from acknowledged runs, use the [DEV-017 SQLite outbox](MES_OUTAGE.md) instead of direct submission.

The display allows ADVANCE only for a confirmed PASS with current authorization and a matching current product. This is a point-in-time indication. A physical station must enforce authorization again at the actual transition. A rejected or expired run stays under MES owner control. No automatic replacement or cancellation occurs.

## Simulated evidence

The screenshot summarizes the station display lines captured from the Python 3.13 Oracle test. The test case suffixes identify successive observations of the same SN.

![Station simulation showing separate measurement, confirmation and gate states](mes-station.png)

| SN | Start and result keys | Input and outcome |
|---|---|---|
| D16-A | a-0 / receipt-a-0 | 3,100,000 uV. Saved FAIL, hold. |
| D16-A | a-1 / receipt-a-1 | Authorized retest at 3,300,000 uV. Saved PASS, advance until superseded. |
| D16-A | a-2 / receipt-a-2 | Retest at 3,400,001 uV. Saved FAIL, hold. All three histories retained. |
| D16-B | start-b / missing | Missing measurement rejected. Wrong run, station, scan, rule, unit and contradictory verdict also rejected. No receipt. |
| D16-C | start-c / expired | 3,300,000 uV. Expired at submission, hold with product still OPEN. |
| D16-D | start-d / result-d | Both replies lost after commit. Lookups recovered the run and one PASS receipt. Revoking permission prevented advancement. |

Wrong route, wrong step, unknown SN and denied access were rejected before opening a run. Tests also revoke permission between the receipt lookup and the write transaction. A completed scan cannot authorize a new measurement. A retest needs explicit permission and the current completed predecessor.

## Phase 4 macOS rehearsal

On 2026-12-27 the [Oracle station tests](../tests/integration/test_mes_station_oracle.py)
repeated D16-A through D16-D and added D16-E on TASK-00 with the [TASK-33
helper wheel](../../windows/PROGRESS.md#windows-kits). The screenshot above is from the
earlier simulation. The following observations are from the new automated
test, with synthetic inputs, a temporary SQLite file and an independent
Oracle reader. No physical device was connected.

| D16-E action | Durable station state | Oracle observation | Gate |
|---|---|---|---|
| Attempt offline scan, then scan online with start-e | Offline rejected before API, online READY | First run OPEN | HOLD |
| Store 3,200,000 uV as result-e while disconnected | PASS queued, UNSENT | No dispatch | HOLD |
| Drop the reply after real commit and reopen the same queue | UNRESOLVED | One matching PASS receipt | HOLD |
| Look up the original receipt with write transactions disabled | CONFIRMED | Current PASS | ADVANCE only while online and authorized |
| Open retest-e against the first run | First receipt still CONFIRMED | New current run OPEN, prior PASS retained | HOLD for prior PASS |
| Store 3,199,999 uV as retest-result-e and synchronize | Both CONFIRMED, zero pending | New current FAIL, first PASS retained | HOLD for both |

The test simulates network status and a lost response in Python. Reopening
SQLite checks persisted state. It does not simulate a station power failure.
After recording, use [outbox status and the live gate](MES_OUTAGE.md#station-example)
instead of the original cycle display. A confirmed historical receipt alone
cannot release the product.

To repeat, use the repository tests with the installed helper and matching
native dependencies in an isolated macOS environment. From the checkout,
set `PYTHON` to that environment's interpreter. Keep the TASK-00 fixture
on the local test host. The offline Windows QA ZIP excludes Oracle tests.

```sh
ORACLE_HELPER_LOCAL_TEST=1 "$PYTHON" -I -m pytest -qs extras/mes/tests/integration/test_mes_station_oracle.py
```

## Independent verification

Use a standalone observer after writer scopes close. Bind the authorized scope and synthetic SN. Each run starts OPEN. A saved receipt records its terminal verdict. The product points to the latest run only. Check the predecessor link to reconstruct order when timestamps coincide.

```sql
select s.sn, s.station, s.route_id, s.step_id, s.start_request_id,
       s.run_id, s.previous_run_id, s.started_at, m.rule_version, m.unit, m.expires_at,
       r.result_request_id, r.recorded_at, r.verdict, d.voltage_uv,
       p.run_id as current_run_id, p.status as current_status
from mes_runs s
join mes_station_rules m on m.run_id = s.run_id
join mes_products p on p.route_id = s.route_id and p.step_id = s.step_id and p.sn = s.sn
left join mes_results r on r.run_id = s.run_id
left join mes_details d on d.run_id = s.run_id
where s.station = :station and s.route_id = :route_id and s.step_id = :step_id and s.sn = :sn
order by s.started_at, s.run_id
```

## Physical acceptance

**Pending.** Complete [TASK-33](../../windows/STATION_GUIDE.md) for the
intended Windows interpreter. Confirm the target session policy, rollback
behavior, local queue permissions and approved load and recovery limits before
sign-off. Use a dedicated test destination and approved synthetic products.

For each station, record date, operator, station ID, application build, ZIP
SHA-256, OS, Python, driver and client mode, scanner, instrument, calibration
reference, rule version and approved limits. Use a fresh copy of this table
for each configuration. Attach sanitized screen captures, independent query
results and physical gate observations. Retain original keys in the authorized
test record only. On a discrepancy hold the product and reconcile before
another write. No automatic resubmission is permitted.

| Case | Required evidence | Actual result and evidence reference |
|---|---|---|
| A | PASS, FAIL, authorized retest and denied retest with preserved history | Pending |
| B | Denied scope, wrong identity and missing or contradictory measurement | Pending |
| C | Expired run, no receipt and physical hold | Pending |
| D | Lost replies, no false save, one exact receipt and revoked access | Pending |
| E | Durable recovery, gate blocked offline and prior PASS blocked by retest | Pending |


| Owner | Outstanding evidence | Sign-off |
|---|---|---|
| MES | Approved route, authorization, measurement rule, expiry and retest policy | Pending |
| Station engineering | TASK-33 where applicable, scanner, instrument, target client and physical gate behavior | Pending |
| QA | Repeat the matrix on the intended station with screenshots and independent observations. Review DEV-012, DEV-015, DEV-017 where applicable and DEV-018. | Pending |
