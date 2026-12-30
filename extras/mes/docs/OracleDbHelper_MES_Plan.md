# OracleDbHelper and factory MES work plan

[Documentation](../../../docs/README.md) · [Test evidence](../../../docs/PROGRESS.md#acceptance-review) · [Station guide](../../windows/STATION_GUIDE.md)

**Goal.** Trace each valid test run from the station's serial number (SN) check through confirmation by the manufacturing execution system (MES). Store all required measurements and transition the product exactly once when finalizing a run. If the response is lost, the station must distinguish a confirmed save, a confirmed absence and an unresolved outcome.

**Next steps.** DEV-013 and DEV-014 have [local reference results](MES_OPERATIONS.md). Confirm the [DEV-015 fix](../../../docs/PROGRESS.md#dev-015) on the target driver before field load testing. See [DEV-018](MES_LOAD.md) for the local comparison. Continue TASK-33 and confirm the [DEV-011 application policy](MES_RECONCILIATION.md) with station owners. The [DEV-016 simulation](MES_STATION.md) passed locally. Physical station sign-off is pending.

## 1. Scope and delivery sequence

[Version 0.2.2](../../../pyproject.toml) passed 228 offline tests with 96.62% branch-aware coverage and eight separate Oracle Thin tests on each of Python 3.12 and 3.13. See the [validation log](../../../docs/PROGRESS.md).

DEV-013 through DEV-018 require factory approval. Owners still need to confirm the fields, business rules and measurement procedures. The phase indicates when work starts.

| Phase | Task | Scope | Priority | Lead | Prerequisite or status |
|---|---|---|---|---|---|
| 1 | [DEV-008](#dev-008) | Interleaved writes | Medium | Python | Complete |
| 1 | [DEV-009](#dev-009) | Pool shutdown timeout | Low | Python | Complete |
| 1 | [DEV-010](#dev-010) | Documentation review | High | Python and QA | Complete |
| 1 | [TASK-33](#task-33) | Windows x64 | High | Windows QA | Kits built, station checks pending |
| 2 | [DEV-011](#dev-011) | Duplicate prevention and reconciliation | Urgent | MES API | Reference application verified on Oracle |
| 2 | [DEV-012](#dev-012) | Oracle session isolation | High | Python and DBA | [Local Thin experiment complete](../../../docs/PROGRESS.md#dev-012) |
| 2 | [DEV-013](#dev-013) | Connection budgets | High | DBA and operations | Local counts verified, factory limits pending |
| 2 | [DEV-016](#dev-016) | SN scan to confirmation | High | MES API and stations | Simulation verified, station acceptance pending |
| 2 | [DEV-014](#dev-014) | Metrics and alerts | Medium | MES API and operations | Local metrics tested, factory routing pending |
| 3 | [DEV-017](#dev-017) | Offline storage and synchronization | High if applicable | Station software | Policy B verified locally, load acceptance pending |
| 3 | [DEV-015](#dev-015) | Failure and recovery | High | QA and DBA | Rollback disposal verified locally on Thin 26.2.0 |
| 4 | [DEV-018](#dev-018) | Load and endurance | High | Performance QA | [Exploratory data](MES_LOAD.md) available, target qualification and limits pending |

**Acceptance sequence**

1. Settle DEV-011 first. Confirm the DEV-012 inventory at the factory, budget connections under DEV-013 and decide whether offline storage is permitted while TASK-33 proceeds.
2. Build DEV-016 with a simulated station and add DEV-014 metrics. Verify correctness on the test database before increasing load.
3. Run DEV-015. Include disconnection and queue recovery if DEV-017 applies. Resolve data integrity failures before DEV-018.
4. Measure DEV-018, then complete DEV-016 on the qualified station configuration. If connection limits change, revise DEV-013 and repeat measurements. Keep simulation evidence separate from station results.

**Responsibilities**

- OracleDbHelper manages connections, transactions, SQL execution, error classification and database telemetry. Applications own SN rules, production tables, queues and web dependencies.
- The MES API owns authorization, routing, test runs, duplicate prevention, reconciliation and history. Stations persist identifiers, perform tests, submit results and display confirmation status.
- The DBA owns the test schema, connection limits and Oracle environment. QA verifies persisted data through an independent session. Run load, disconnect and restart tests only in authorized test environments. Preserve production data and services.

## 2. Patch verification and Windows deployment

### DEV-008

**Isolate interleaved generator writes.** Python owns routing and QA checks persistence. The [helper](../../../src/oracle_db_helper/helper.py) defaults to the innermost transaction for the current thread and asyncio task. Generators sharing an alias and owner can resume across `yield` in a different transaction. Follow the [MES example](../examples/mes.py) and pass `tx` explicitly.

**Verified scope**

1. In the [regression suite](../../../tests/test_transaction_stream.py), write A1 and suspend A. Write B1 and suspend B. Resume A for A2 while B remains open. Commit B and fail A.
2. Compare `db.execute()` with explicit `tx.execute()` and `tx.execute_many()`. Avoid holding transactions across yields and close scopes on early generator termination.
3. Preserve the [API contract](../../../docs/API_CONTRACT.md). The 0.2.2 option `strict_transaction` defaults to false. When enabled with overlapping scopes on the same helper and owner, reject implicit writes before SQL execution or batch iteration.

**Acceptance criteria**

- [x] Explicit routing gives A both A1 and A2, one rollback and no commit. B commits only B1 once. An independent Oracle connection sees only B1 after both scopes close.
- [x] Cover ordinary nesting, wrong aliases, out-of-order closure, foreign threads, separate tasks and cancellation before commit. No transactions or busy connections remain.
- [x] Test both modes. Strict mode raises `TransactionError` before side effects.

**Evidence.** Default implicit routing sent A2 to B in the [mock reproduction](../../../tests/test_transaction_stream.py). Explicit handles isolated the writes. The [Oracle test](../../../tests/integration/test_local.py) verified B1 independently and observed busy leases fall from two to one to zero.

### DEV-009

**Validate pool shutdown timeouts.** Python owns the [helper](../../../src/oracle_db_helper/helper.py) and [pool](../../../src/oracle_db_helper/pool.py) checks.

**Verified scope**

1. Share one validator for `OracleDbHelper.close()`, `close_alias()` and `NativePool.close()`. Timeouts in seconds must satisfy `0 <= timeout <= threading.TIMEOUT_MAX`.
2. Raise `ValueError` before computing a deadline or changing `_closed`, `_disabled` or `_closing`. Keep one drain budget across aliases.
3. Use parameterized [helper](../../../tests/test_helper.py) and [pool](../../../tests/test_pool.py) tests with idle pools or mocks for the upper boundary.

**Acceptance criteria**

- [x] All three paths reject `-1`, NaN, both infinities and `TIMEOUT_MAX * 4` without `OverflowError`.
- [x] After an invalid timeout with a busy session, release it and borrow again. Other aliases remain available.
- [x] Accept zero, 30 and `TIMEOUT_MAX`. Zero on a busy pool raises `ShutdownTimeoutError` immediately. Closing succeeds after release.

**Evidence.** See the [mock results](../../../docs/PROGRESS.md).

| Input | Outcome | Admission or recovery |
|---|---|---|
| Negative, infinite, NaN or above maximum | `ValueError` before state changes | Existing aliases still accept leases |
| Zero while busy | `ShutdownTimeoutError` | Retry close after release |
| Zero, 30 or maximum while idle | Success | Pool closed |

### DEV-010

**Review development guidance against the patch.** Maintainers and QA checked [AGENTS.md](../../../AGENTS.md) against 0.2.2.

**Verified scope**

1. Compare API, transactions, pools, errors and packaging against the [contract](../../../docs/API_CONTRACT.md), [source](../../../src/oracle_db_helper), [CI](../../../.github/workflows/ci.yml) and DEV-008 decision.
2. Check examples, links and commands from the repository root. Record approved changes in the guides, [decisions](../../../docs/DECISIONS.md) and [changelog](../../../CHANGELOG.md).

**Acceptance criteria**

- [x] Empty results return `None` from `query_one()` and preserve metadata with `rows == ()` from `query()`. `query_scalar()` distinguishes `NoDataError` from SQL NULL.
- [x] Documentation identifies proposals separately, uses supported parameters and reports only checks actually performed.
- [x] CI commands, coverage threshold, DML replay restrictions and handoff rules match the release.

**Evidence.** See the [release procedure](../../../docs/RELEASE.md) and [DEV-010 results](../../../docs/PROGRESS.md).

### TASK-33

**Qualify offline installation on Windows x64.** Windows QA and packaging engineers own station verification. The [roadmap](../../../docs/ROADMAP.md) remains open. [Windows CI](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) passed cp312 and cp313 at `58c5d66`, including tamper rejection. The following checks apply to the actual distributed kits.

Both installers share one 0.2.2 wheel. The QA archive contains both ZIPs, pytest and 228 offline tests. See [checksums and verification scope](../../windows/PROGRESS.md#windows-kits).

**Station procedure**

1. Verify the QA ZIP against the trusted digest before extraction. Prepare standard x64 CPython and disconnect from package repositories.
2. Follow the [station guide](../../windows/STATION_GUIDE.md). Run `py -3.12 -I verify.py` and `py -3.13 -I verify.py` from the extracted QA directory. Save separate logs. The verifier creates a temporary environment, tests a modified wheel copy and cleans up.
3. For persistent installation, run [install.py](../../windows/install.py) from the appropriate inner ZIP into a fresh environment. Check that the old environment starts before switching.

**Acceptance criteria**

- [ ] Both installations complete offline, pass `pip check`, import Thin mode, report the correct version and include `py.typed`. Run the offline suite on each installed wheel.
- [ ] Reject a modified wheel by hash and verify the previous environment still starts.
- [ ] Record installation, test Oracle connectivity and station execution separately. For Thick mode, verify the x64 client version and DLL loading in a separate process. A macOS dry run leaves TASK-33 open.

**Evidence.** Record station name, date, checksum and log location for each row. Exclude credentials.

| Windows x64 | Install and 228 tests | Tamper rejection | Previous version startup | Test Oracle and MES |
|---|---|---|---|---|
| Python 3.12 | Pending | Pending | Pending | Pending |
| Python 3.13 | Pending | Pending | Pending | Pending |

## 3. Data integrity and session isolation

### DEV-011

**Prevent duplicates and reconcile results.** The MES API team leads with station engineers and the DBA. Define who may start, finalize and retest a serial number at a given operation and route.

[record_measurement()](../examples/mes.py) writes two tables in one transaction. [Existing tests](../tests/integration/test_mes_example.py) cover successful writes and rollback. To recover from lost responses, MES must persist the relationship between station requests and saved runs.

| Proposed identifier | Origin | Resubmission | Authorized retest |
|---|---|---|---|
| `sn` | Scanned at the station | Keep | May reuse the SN |
| `start_request_id` | Persisted by the station before starting | Keep across restarts | Generate a new key |
| `run_id` | Assigned by MES | Look up by start key if the response was lost | Issue a new ID linked to the previous run |
| `result_request_id` | Persisted with the result before first submission | Preserve key and content | Generate a new key for the new run |

**Scope and sequence**

1. Agree on start, submit and lookup contracts. Define key uniqueness, fields compared, unit normalization and retention covering the resubmission window. Check station permissions on lookup too.
2. Enforce uniqueness for request keys and one final result per run. Address concurrent starts by different stations with different keys for the same SN and operation. Define open-run, cancellation and retest policies. Keep DDL outside business transactions.
3. Start and finalize in separate short transactions. At finalization, use one `tx` to validate state, write details, conditionally update product status, record history and persist confirmation. Check affected row counts. Abort the entire finalization on missing steps or unexpected counts. Release the connection before physical measurement.
4. After a key conflict, exit the failed transaction and query through a fresh session. Return the stored confirmation for matching keys and content. Reject mismatched content or runs. An `IntegrityError` alone cannot establish a successful duplicate.

| Reconciliation outcome | Station action |
|---|---|
| Saved and matching | Record the existing confirmation and finish |
| Confirmed absent and previous processing finished | Resubmit the business request with the original key only as MES policy allows |
| In progress, unreachable or uncertain commit | Keep pending, bound lookup attempts and escalate. One empty read cannot establish rollback |
| Same key with different content | Stop submission and preserve evidence for conflict resolution |

**Acceptance criteria**

- [x] Sequential and simultaneous duplicate starts from two clients yield one `run_id`. A lost initial response still permits lookup.
- [x] Concurrent result submissions, even with different keys for one run, produce one final result, one detail set and one status transition. Preserve previous records.
- [x] Reject conflicting content. Authorized retests preserve history and create new runs. Late requests cannot change the new run.
- [x] Fail the second write deliberately. An independent connection sees no partial finalization. After a lost post-commit response, recover the confirmation without replaying DML.

**Delivered.** See the [request contract, state diagram, constraints and observer query](MES_RECONCILIATION.md), [application implementation](../examples/mes_runs.py) and [Oracle tests](../tests/integration/test_mes_runs_oracle.py). These checks cover a single voltage reading per run in the reference schema. Factory integration remains separate.

### DEV-012

**Isolate Oracle session state between stations.** Python engineers and the DBA use a test schema with the intended driver mode and packages. [Current cleanup](../../../docs/ARCHITECTURE.md#lifetime-of-a-connection) covers transactions and resources. Verify session-scoped state separately.

**Scope and sequence**

1. Inventory NLS settings, time zone, current schema, client identifiers, application context, package variables and session-specific temporary data where used. Assign a baseline, owner and restoration method to each.
2. Set `pool_min=pool_max=1` for the test alias. Station A sets a marker and returns its connection. Station B borrows again and inspects state before business SQL. Record session identity to prove reuse.
3. Prefer avoiding state changes or initializing explicitly in the application. Propose any shared lease lifecycle change separately with compatible defaults. Discard connections whose clean state cannot be verified. Keep MES SQL in the application.

**Acceptance criteria for the [local preflight experiment](../../../docs/PROGRESS.md#dev-012)**

- [x] On the same session, B sees baseline values after A commits, rolls back, fails or exits early. Record an outcome or an applicability reason per state type.
- [x] Simulate restoration failure. Never give B the failed connection. A subsequent clean lease preserves the original failure evidence without repeating committed work.
- [x] Alternate A and B repeatedly and test independent aliases. No data, cursors or leases leak. At rest, `busy == 0`.

**Deliverables.** Before-and-after state matrix, session identities, failure simulation results and proposed remedies for outstanding isolation gaps.

## 4. Connection budgets and monitoring

### DEV-013

**Budget connections per database.** See the [reference worksheet](MES_OPERATIONS.md) and [local evidence](PROGRESS.md#dev-013). The DBA and operations team start with processes, workers, replicas, directly connected stations, aliases and the allocation for each Oracle destination.

**Scope and sequence**

1. List each process group and actual pool. Group aliases by destination database. Include background workers, direct station connections and overlapping deployments. HTTP-only stations have no Oracle pool of their own.
2. For each database, sum `concurrent processes × matching pools per process × pool_max` across groups. Use `pool_min` for the initial allocation of opened pools. Compare totals with the DBA limit after other workloads and reserves.
3. Choose `pool_min`, `pool_max`, `pool_increment` and [timeouts](../../../docs/API_CONTRACT.md#configuration) using lease duration and station wait budgets. Transport timeouts use seconds. Pool waits and database calls use milliseconds. Include time spent outside the database.

For example, three processes each with two aliases targeting one database and maxima of four and two require up to 18 connections. Two fully overlapping deployments require 36. These figures illustrate the calculation only.

**Acceptance criteria**

- [ ] Calculate normal, peak and overlapping deployment totals. Preserve DBA-approved reserves and flag configurations exceeding limits before testing.
- [x] Open the planned pools. Compare `pool_stats()` per process and alias with DBA session counts. Explain differences, including unopened pools and connections outside the helper.
- [x] [TASK-00 overlap](PROGRESS.md#dev-013) reached all six allocated slots in two processes. A new borrow timed out and recovered after one return while both processes remained active.
- [ ] Occupy every slot in the approved factory test allocation. The next request raises `PoolTimeoutError` within the agreed limit. Borrowing recovers after release without exceeding the budget.

**Deliverables.** Per-database worksheet, candidate and rollback configurations, approver and recalculation triggers for additional workers or aliases.

### DEV-014

**Monitor operations and alert on failures.** See the [sample dashboard](MES_OPERATIONS.md) and [local evidence](PROGRESS.md#dev-014). The MES API and operations teams integrate the factory monitoring system at the application layer using [logging, correlation_id, health_check and pool_stats](../../../docs/API_CONTRACT.md#operations).

**Scope and sequence**

1. Trace each request through database operations using a nonsecret correlation ID. Measure API, acquisition, execution and commit durations separately. Count starts, finalizations, duplicates, conflicts, uncertain outcomes and reconciliation delays.
2. Monitor `opened/busy/maximum`, timeouts, error codes and readiness reasons per alias. For DEV-017 include pending count and oldest item age. Rate-limit `health_check()` because it borrows a connection.
3. Set thresholds, evaluation windows, recovery conditions, recipients and actions for each alert. Prioritize uncertain commits, post-commit cleanup failures, prolonged saturation and reconciliation backlogs. Keep SNs and run IDs out of metric labels.

**Acceptance criteria**

- [x] Trace a test request from API to database. Default logs exclude credentials, DSNs, SQL, binds, measurements and tracebacks containing sensitive data.
- [ ] Induce saturation and connectivity loss separately. Distinguish the causes and trigger and clear alerts at approved thresholds.
- [x] Reconcile counters with test inputs. Duplicate submissions do not increase new finalizations. A logging outage leaves commit behavior unchanged.

**Deliverables.** Metric definitions and units, sample dashboard, alert rules and response instructions.

## 5. Recovery and station acceptance

### DEV-015

**Test failures and recovery.** The [fault matrix](../../../docs/PROGRESS.md#dev-015) records the original failure and verified Thin fix. QA and the DBA need the DEV-011 contract, minimal DEV-016 flow, DEV-014 metrics and an authorized fault-testing environment. Follow the [error and retry contract](../../../docs/API_CONTRACT.md#failures-and-retry).

**Scope and sequence**

1. Record a successful baseline and test identifiers. Use mocks to control fault timing. Repeat permitted cases on the test schema and label mock-only evidence.
2. Introduce one fault at a time. Count SQL, commit, rollback, release and drop calls. Inspect persistent data independently after transaction completion.
3. Restore normal conditions, check readiness and run a new test. If DEV-017 applies, disconnect during synchronization too.

| Failure point | Expected outcome |
|---|---|
| Transient acquisition failure before SQL | Retry eligible errors only within budget. Report a pool timeout when slots are exhausted |
| Second write, batch or pre-commit cancellation | No partial finalization. Drop the connection on rollback failure and preserve the primary error |
| Connection lost at commit | `CommitOutcomeUnknownError`. Stop writes and reconcile through DEV-011. Exercise both persisted and absent outcomes |
| Cleanup fails after confirmed commit | `PostCommitCleanupError`. Record the successful commit, alert operations and never repeat the write |
| API response lost after commit | Look up the confirmation by original key |
| Shutdown with outstanding leases | `ShutdownTimeoutError` at the deadline. Release leases, retry close and use a new helper to resume service |

**Acceptance criteria**

- [x] Record expectations, observations and before-and-after counts for every case. No automatic DML replay, duplicate transitions or false confirmation of uncertain commits.
- [x] Verify second-write rollback on Oracle through another connection. Report limitations for cases that could only run with mocks.
- [x] A new run succeeds after recovery with no stranded leases. Resolve prior runs or assign an owner and deadline. Open integrity failures block DEV-018.

**Deliverables.** Fault matrix, sanitized logs, independent database evidence, recovery durations and procedures for each commit outcome.

### DEV-016

**Verify the complete path from SN scan to confirmation.** MES API and station engineers lead with QA verification. Deliver a minimal flow early for DEV-015 and DEV-018.

**Scope and sequence**

1. **Phase 2 prototype.** After agreement on DEV-011, simulate one station and operation with known SNs and expected measurements. Scan, check permissions, route and state, open the run, receive `run_id` and release the connection before measuring.
2. **Result submission.** Send details, units, verdict and request key. Recheck required fields, rule version, permissions and run state in a separate finalization transaction. Display the measurement verdict (PASS/FAIL) separately from MES confirmation (saved, rejected or pending reconciliation).
3. **Phase 4 acceptance.** Use the intended station configuration after TASK-33 for Windows deployments. Review DEV-012, DEV-015, DEV-018 and DEV-017 where applicable. Exercise normal, rejected, retest and lost-response cases with agreed inputs.

**Acceptance criteria for the [local simulation](MES_STATION.md)**

- [x] Complete at least one valid PASS and FAIL. The flow holds no Oracle transaction or connection during measurement.
- [x] Reject wrong routes, insufficient permissions, expired runs, missing measurements and results for the wrong run at the appropriate step. Prevent unauthorized SN transitions.
- [x] Trace SN, station, operation, timestamps, identifiers, measurements and state history for every accepted run. Station, API and independent database views agree. Retests retain prior history.
- [x] On lost confirmation, never display a false save or allow unauthorized progression. Reconciliation yields one finalization. QA records simulated and physical station results separately.

- [x] [Phase 4 macOS rehearsal](MES_STATION.md#phase-4-macos-rehearsal) with the TASK-33 helper wheel and policy B.
- [ ] Phase 4 requires physical station evidence and sign-off by MES, station and QA owners.

**Deliverables.** Sequence diagram, sanitized test inputs, SN and run outcome matrix, screenshots, verification queries and sign-off by MES, station and QA owners.

### DEV-017

**Store and synchronize results during outages.** The project owner selected [policy B](MES_OUTAGE.md). Retain results only for acknowledged runs. Block offline starts and product release.

**Scope and sequence**

1. If local storage is forbidden, define a safe stop and handoff for unconfirmed runs. If only existing results may be retained, block new offline starts. Offline run allocation requires separate MES approval.
2. Where allowed, persist DEV-011 keys, measurements, version, timestamp, attempt count and status before sending. Define access controls, retention, capacity, corruption detection and full-storage behavior. Exclude credentials.
3. On restart, distinguish unsent, unresolved, confirmed and conflicting items. Look up potentially submitted items before sending again. Preserve keys, bound attempts and send rates, and maintain per-run order. Remove records only after durable confirmation and the required retention period.

**Acceptance criteria**

- [x] Block offline starts and release. No false save or automatic replacement run.
- [x] In the local simulation, disconnect and restart after local persistence, during submission and after MES commit before local confirmation. No durable results are lost or finalized twice.
- [x] Test full storage, corruption, conflicting keys and repeated outages. Alert operators and retain unresolved items. Confirmed, pending and conflicting counts reconcile to unique stored requests.
- [ ] Measure backlog clearance under DEV-013 and DEV-018 limits. Active stations remain within approved thresholds during synchronization.

**Deliverables.** Policy decision, local state diagram, manual recovery procedure, restoration report and count reconciliation.

## 6. Performance and deployment readiness

### DEV-018

**Measure load, capacity and endurance.** Performance QA leads with DBA and operations oversight. Require DEV-013, DEV-014, data integrity evidence from DEV-015 and the minimal DEV-016 flow. Include DEV-017 traffic where permitted. The [historical benchmark](../../../docs/history/VALIDATION.md#task-31-validation-on-2026-12-14) covers only short local queries.

**Scope and sequence**

1. Complete the table before testing. Record application and driver versions, Thin or Thick mode, workers, database, network and data sizes. Treat measurements without agreed limits as exploratory.
2. Establish a single-station baseline, then increase load through normal and peak levels. Include simultaneous startup, bursts and synchronization after outages. Measure start, finalization and lookup separately.
3. Sustain the agreed load and monitor resources over time. Reduce load and measure recovery. Stop increasing load at DBA limits, integrity failures or agreed stop conditions. If saturation is never observed, report only the highest tested level.
4. Reconcile generated inputs through an independent session. Change one configuration factor at a time and repeat the same scenario before recommending deployment.

| Required input | Units or measurement | Approver |
|---|---|---|
| Normal, peak and burst load and duration | Concurrent stations, runs/minute, measurements/run, minutes or hours | Production and QA |
| Start, finalization and reconciliation latency | p95 and p99 in milliseconds per operation | MES and stations |
| Technical errors and timeouts | Failed requests divided by total requests, separate from business FAIL verdicts | MES and operations |
| Resource limits and stop conditions | Sessions/database, cursors, CPU, memory and time above threshold | DBA and operations |
| Recovery and synchronization where applicable | Time to baseline, backlog count and oldest item age | QA and stations |

**Acceptance criteria**

- [ ] Each required level meets the agreed throughput, latency, error rate and duration. Report sample counts, intervals and failing levels too.
- [ ] No missing or duplicate results or excess transitions. Reconcile every interrupted request before declaring success.
- [ ] Stay within session budgets. Explain sustained resource growth under steady load. When all test work stops, `busy` returns to zero. Idle pooled connections may remain open.
- [ ] Readiness and latency recover within the approved time after peak load. Provide a recommended configuration, verified limits and rollback plan.

**Deliverables.** Repeatable scenarios, approved configuration and thresholds, time series, reconciliation table and deployment scope recommendation for DEV-016.

## 7. Acceptance records

- Record task ID, version, environment, tester, sanitized inputs, expected and observed results and evidence links. Distinguish passed, failed, untested and inapplicable cases with reasons.
- For library changes, follow the [release checks](../../../docs/RELEASE.md#reproduce-the-checks) and [project rules](../../../AGENTS.md). Check Python 3.12 and 3.13, at least 95% branch-aware coverage, Ruff and strict mypy. Verify transaction changes against a dedicated Oracle test schema with an independent rollback observer.
- Separate mock, Oracle test, Windows CI and physical station evidence. Require evidence from the specified environment before marking a criterion complete. Keep business SQL, queues and web dependencies in the application.
