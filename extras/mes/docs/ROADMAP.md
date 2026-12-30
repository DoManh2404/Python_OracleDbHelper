# Application and station roadmap

## MES reference implementation

- [x] DEV-011 — [Duplicate prevention and reconciliation](MES_RECONCILIATION.md) verified on local Oracle.
- [x] DEV-012 — [Pooled session isolation](../../../docs/PROGRESS.md#dev-012) tested on local Oracle Thin.
- [x] DEV-013 — [Local connection budget](PROGRESS.md#dev-013), two-process saturation and recovery.
- [x] DEV-014 — [Reference monitoring](PROGRESS.md#dev-014) and alert simulation.
- [x] DEV-015 — [Failed rollback disposal](../../../docs/PROGRESS.md#dev-015) verified locally on Thin 26.2.0.
- [x] DEV-016 phase 2 — [Simulation and independent Oracle verification](MES_STATION.md).
- [x] DEV-017 — [Policy B local storage and restart checks](MES_OUTAGE.md).
- [x] DEV-018 — [Exploratory TASK-00 comparison](MES_LOAD.md) with pool maxima 2 and 3.
- [x] DEV-016 phase 4 preparation — [macOS rehearsal using the TASK-33 helper wheel](MES_STATION.md#phase-4-macos-rehearsal).

## Open work

- [ ] TASK-33 — Windows x64 CI passed cp312 and cp313 at `58c5d66`. [Rebuilt 0.2.2 kits](../../windows/PROGRESS.md#windows-kits) passed macOS preflight. Verify both kits, rollback and Oracle connectivity at a test station.
- [ ] Confirm factory-specific authorization, retention and retest rules before deployment.
- [ ] Obtain DBA and operations approval of DEV-013 capacity and DEV-014 alert thresholds for the factory.
- [ ] DEV-017 field validation — Confirm retention, ACLs and backlog performance on the target station under the approved field workload.
- [ ] DEV-018 field qualification and DEV-016 phase 4 — Measure load against agreed limits, then complete end-to-end station acceptance. See the repository file `extras/mes/docs/OracleDbHelper_MES_Plan.md` for scope and evidence.
- [ ] Factory acceptance — verify the actual client mode, grants, workload, recovery and station procedures before release approval.
