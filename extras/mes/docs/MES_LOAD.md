# DEV-018 · Exploratory station load on TASK-00

## Decision for DEV-016

On 2026-12-27 Codex ran one local comparison on base `69c550f` with the
working-tree DEV-015 fix. Both pools delivered 8 runs/s for 60 seconds
and 40 runs in a one-second burst. Keep maximum 2 as the local reference
when conserving sessions. Test maximum 3 next if latency matters and the DBA
can allocate the extra connection per pool. Its steady p99 fell from 28.129
to 21.857 ms for start, 15.562 to 12.042 ms for finalize and 10.777 to
6.387 ms for lookup. Its short four-station peak had slower starts.
The six-item drain differed by only 10 ms under the one-second send interval.

Both pools reached full occupancy briefly. No missed phase deadline or
acquisition timeout established a saturation point. Eight stations was the
highest burst tested. Only four ran for a full minute. Steady cursor counts
held at 26 and 37 respectively, with flat peak RSS and no sustained PGA
increase. Including the observer, sample counts peaked at 3 and 4 sessions,
within the [six-slot local budget](MES_OPERATIONS.md). This topology excludes
the report alias, a second process and deployment overlap.

The first health probe after steady traffic succeeded in 9.088 and 7.489 ms
from the scheduled end respectively. All three operation p95s were below
the cold baseline in the final five-second window. Ten samples, setup gaps
and cold startup prevent a precise time-to-baseline claim. Pool 2 ran first.
Repeat in alternating order over production-length shifts on approved hardware
with realistic data, network, station limits and server monitoring before
selecting a field configuration. No factory sign-off follows from this run.

**Rollback procedure.** Stop new admissions, preserve pending outbox items,
drain borrowers and close the changed helper. Reconcile uncertain receipts by
key. Restore the prior approved pool topology and timeouts, check allocation,
readiness and an independently confirmed test cycle before resuming.
Keep release blocked for unresolved records or a failed check.

## Protocol

The requester selected 1, 2, 4 and 8 simulated stations, 60 seconds of steady
load and pool maxima 2 and 3. The remaining settings below are local test
choices. Production, MES, stations, QA, operations and DBA limits remain open.

OracleDbHelper 0.2.2 working tree including the DEV-015 fix, Python 3.13.18,
python-oracledb 26.2.0 Thin, macOS arm64, Oracle Free 23.26.3.0.0 FREEPDB1
through Colima loopback. One process and shared helper, one thread per station,
one separate observer and one temporary 8 MiB schema per variant. Pool minimum
and increment 1, one acquisition attempt, wait 200 ms, connect 10 s, call 30 s.
Each run uses a distinct synthetic product, one integer voltage and one receipt.

| Input | Local protocol and stop rules |
|---|---|
| Offered load | Synchronized waves every 500 ms at 1, 2, 4 stations for 5 s each (120, 240, 480 runs/min), 8 every 200 ms for 1 s (2400/min), 4 for 60 s, then 1 for 5 s |
| Latency | Nearest-rank p95/p99 in ms for start, finalize and receipt lookup. Report even small samples. No agreed latency ceiling. |
| Errors | Stop on first technical error, timeout, integrity mismatch or missed phase deadline. Separate business FAIL from failed requests. |
| Resources | Stop on any sampled breach of pool maximum plus one observer, 400 current cursors, 256 MiB session PGA or 512 MiB client peak RSS, or nonzero busy at rest. Observe client CPU per phase. No approved CPU threshold. |
| Recovery | Check readiness after each phase. Compare final single-station latency with baseline. Drain six stored results during steady load, one at a time at least 1 s apart. Require zero pending at end. |

## Reproduction

Use the existing [TASK-00](../../../infra/oracle-local/README.md) test account on
macOS. Check the [rollback regressions](../../../docs/PROGRESS.md#dev-015) first. Run from
the repository root with the database healthy and other test traffic stopped.
The [runner](../tests/integration/mes_load.py) requires an explicit file path.
The ordinary integration suite excludes this load.

```sh
uv sync --locked
for maximum in 2 3
do
  ORACLE_HELPER_LOCAL_TEST=1 MES_POOL_MAX="$maximum" .venv/bin/python -m pytest \
    -qs extras/mes/tests/integration/mes_load.py --tb=short --show-capture=no || break
done
```

Require one pass for each maximum. A skip means no measurement. Capture the
`LOAD` JSON lines for each phase. Stop on failure, retain sanitized evidence,
and investigate affected requests before repeating. Never replay uncertain
writes. The local fixture removes its disposable schema on teardown.

The runner schedules threads against a shared monotonic clock. It includes the
first pool open in baseline and enforces the phase deadline on every lookup.
It times the in-process Monitor API, including lease time, SQL and transaction
cleanup where applicable. No device dwell, physical gate, HTTP or WAN is modeled.
The first wave of each ten uses a failing voltage at every station. Queued
products all pass. They start online after the burst, persist locally and
resume during steady traffic. No actual link was disconnected.

The helper is polled about every 5 ms except during SQL*Plus sampling.
The existing admin channel reads V$SESSION and session statistics for the
temporary owner at each phase end and about every five seconds during steady
traffic. Short spikes can be missed. The observer checks cumulative run count,
identities, station, route, keys, measurement, rule, expiry, verdict and current
product state before proceeding. Verification and queue preparation occur
outside timed phases. Online creation counters detect duplicate confirmations.
The run does not audit intermediate database updates or measure server CPU.

## Phase results

Each latency cell shows p95 / p99 in milliseconds. N counts online runs and
also samples per operation. Rates use completed runs per scheduled window.
Ready measures elapsed milliseconds from the scheduled end through the first
successful pool ping. CPU is client process time as a percentage of one core,
including worker setup, polling and the final ping. Busy is the sampled peak.

| Pool | Phase | N | Runs/s | Start | Finalize | Lookup | Busy | CPU % | Ready ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | baseline | 10 | 2 | 103.185 / 103.185 | 18.733 / 18.733 | 6.158 / 6.158 | 1 | 1.59 | 9.416 |
| 2 | normal | 20 | 4 | 15.691 / 28.845 | 8.975 / 9.554 | 4.562 / 5.017 | 2 | 2.07 | 4.19 |
| 2 | peak | 40 | 8 | 21.418 / 21.972 | 13.742 / 14.176 | 8.923 / 9.116 | 2 | 3.45 | 6.557 |
| 2 | burst | 40 | 40 | 29.272 / 31.917 | 21.618 / 21.847 | 12.678 / 13.372 | 2 | 13.6 | 6.467 |
| 2 | steady | 480 | 8 | 21.852 / 28.129 | 14.332 / 15.562 | 9.094 / 10.777 | 2 | 3.89 | 9.088 |
| 2 | recovery | 10 | 2 | 15.288 / 15.288 | 8.394 / 8.394 | 3.341 / 3.341 | 1 | 1.54 | 6.239 |
| 3 | baseline | 10 | 2 | 44.929 / 44.929 | 18.917 / 18.917 | 6.609 / 6.609 | 1 | 1.72 | 4.882 |
| 3 | normal | 20 | 4 | 13.456 / 33.054 | 9.208 / 9.825 | 3.294 / 3.36 | 2 | 1.9 | 6.336 |
| 3 | peak | 40 | 8 | 24.148 / 33.231 | 11.903 / 13.521 | 5.676 / 8.517 | 3 | 4.25 | 8.618 |
| 3 | burst | 40 | 40 | 24.326 / 24.91 | 18.914 / 19.66 | 10.713 / 11.134 | 3 | 15.34 | 3.885 |
| 3 | steady | 480 | 8 | 19.064 / 21.857 | 11.384 / 12.042 | 5.475 / 6.387 | 3 | 3.86 | 7.489 |
| 3 | recovery | 10 | 2 | 14.513 / 14.513 | 8.038 / 8.038 | 3.488 / 3.488 | 1 | 1.72 | 7.21 |

## Steady time series

Each row covers ten scheduled waves, 40 samples per operation. The resource
snapshot time is relative to phase start. Sessions include the observer.
PGA and peak client RSS are in MiB. CPU seconds accumulate within the phase.

| Pool | Start s | Start p95 / p99 | Finalize p95 / p99 | Lookup p95 / p99 | Sample s | Sessions | Cursors | PGA | RSS | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0.0 | 19.836 / 22.018 | 14.639 / 15.102 | 8.784 / 9.675 | 5.119 | 3 | 26 | 10.17 | 55.09 | 0.233 |
| 2 | 5.0 | 20.121 / 21.584 | 16.018 / 21.353 | 9.743 / 14.358 | 10.092 | 3 | 26 | 10.24 | 55.09 | 0.428 |
| 2 | 10.0 | 20.906 / 24.025 | 13.129 / 13.651 | 8.843 / 9.669 | 15.099 | 3 | 26 | 9.92 | 55.09 | 0.615 |
| 2 | 15.0 | 20.186 / 20.663 | 13.707 / 14.675 | 8.823 / 9.087 | 20.091 | 3 | 26 | 9.86 | 55.09 | 0.802 |
| 2 | 20.0 | 24.697 / 28.129 | 13.708 / 14.507 | 9.301 / 10.78 | 25.091 | 3 | 26 | 9.86 | 55.09 | 1.001 |
| 2 | 25.0 | 51.05 / 54.882 | 14.73 / 15.271 | 9.023 / 10.023 | 30.094 | 3 | 26 | 9.86 | 55.09 | 1.198 |
| 2 | 30.0 | 22.722 / 24.038 | 14.209 / 14.649 | 8.944 / 9.152 | 35.096 | 3 | 26 | 9.92 | 55.09 | 1.387 |
| 2 | 35.0 | 21.801 / 26.55 | 14.131 / 14.434 | 8.814 / 9.249 | 40.083 | 3 | 26 | 9.92 | 55.09 | 1.585 |
| 2 | 40.0 | 20.92 / 21.426 | 14.978 / 15.562 | 9.261 / 9.361 | 45.088 | 3 | 26 | 9.92 | 55.09 | 1.776 |
| 2 | 45.0 | 21.258 / 21.887 | 13.838 / 14.047 | 8.861 / 11.621 | 50.092 | 3 | 26 | 9.92 | 55.09 | 1.973 |
| 2 | 50.0 | 21.739 / 24.376 | 13.73 / 14.111 | 8.359 / 9.42 | 55.085 | 3 | 26 | 9.86 | 55.09 | 2.161 |
| 2 | 55.0 | 21.058 / 25.359 | 13.512 / 13.717 | 9.086 / 9.347 | 60.098 | 3 | 26 | 9.86 | 55.09 | 2.34 |
| 3 | 0.0 | 17.365 / 19.108 | 11.628 / 12.282 | 5.927 / 6.146 | 5.088 | 4 | 37 | 10.21 | 55.84 | 0.238 |
| 3 | 5.0 | 20.822 / 23.011 | 10.753 / 11.059 | 5.15 / 6.63 | 10.085 | 4 | 37 | 10.09 | 55.84 | 0.425 |
| 3 | 10.0 | 16.956 / 20.096 | 11.482 / 13.454 | 5.415 / 6.387 | 15.093 | 4 | 37 | 9.84 | 55.84 | 0.624 |
| 3 | 15.0 | 19.909 / 23.195 | 10.781 / 11.129 | 5.057 / 5.322 | 20.097 | 4 | 37 | 9.77 | 55.84 | 0.812 |
| 3 | 20.0 | 17.904 / 21.36 | 11.798 / 12.031 | 6.131 / 7.403 | 25.094 | 4 | 37 | 9.77 | 55.84 | 1.009 |
| 3 | 25.0 | 19.485 / 19.662 | 11.676 / 12.904 | 5.478 / 6.67 | 30.063 | 4 | 37 | 9.84 | 55.84 | 1.189 |
| 3 | 30.0 | 17.147 / 20.164 | 11.057 / 11.355 | 5.202 / 5.57 | 35.086 | 4 | 37 | 9.84 | 55.84 | 1.39 |
| 3 | 35.0 | 17.233 / 20.691 | 11.186 / 11.803 | 5.264 / 6.401 | 40.089 | 4 | 37 | 9.9 | 55.84 | 1.584 |
| 3 | 40.0 | 19.064 / 21.857 | 10.867 / 11.541 | 5.221 / 6.093 | 45.085 | 4 | 37 | 9.9 | 55.84 | 1.783 |
| 3 | 45.0 | 18.862 / 21.484 | 11.384 / 12.075 | 5.154 / 5.408 | 50.093 | 4 | 37 | 9.84 | 55.84 | 1.983 |
| 3 | 50.0 | 19.212 / 21.568 | 10.656 / 11.06 | 4.581 / 5.359 | 55.089 | 4 | 37 | 9.77 | 55.84 | 2.156 |
| 3 | 55.0 | 16.273 / 19.839 | 11.242 / 11.433 | 5.63 / 5.86 | 60.103 | 4 | 37 | 9.77 | 55.84 | 2.323 |

## Outbox during steady traffic

Each entry gives the oldest pending age in seconds just before the next send.
Drain time ends on the sixth confirmation. The last check found zero pending.

| Pool | 6 pending | 5 | 4 | 3 | 2 | 1 | 0 | Drained at s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0.122 | 1.135 | 2.151 | 3.169 | 4.186 | 5.205 | 0.0 | 5.12 |
| 3 | 0.125 | 1.137 | 2.157 | 3.174 | 4.19 | 5.203 | 0.0 | 5.11 |

## Reconciliation

The following cumulative totals apply separately to each maximum. The observer
used a standalone connection to the temporary schema. All runs had one current
product, one matching receipt and one detail. There were no missing, duplicate
or unexpected final records, interrupted requests or extra observed transitions.

| Through phase | Generated | Verified | PASS | Expected FAIL |
|---|---:|---:|---:|---:|
| Baseline | 10 | 10 | 9 | 1 |
| Normal | 30 | 30 | 27 | 3 |
| Peak | 70 | 70 | 63 | 7 |
| Burst | 110 | 110 | 95 | 15 |
| Steady including six queued | 596 | 596 | 533 | 63 |
| Recovery | 606 | 606 | 542 | 64 |

For each pool, all 600 online cycles completed within their windows. Technical
failures and timeouts were each 0/1800 across the three timed operations.
All six outbox scans and all six synchronization attempts succeeded separately.
Every phase ended with zero borrowed connections and a successful probe.
