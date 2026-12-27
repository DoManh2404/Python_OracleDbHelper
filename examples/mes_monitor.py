"""Application metrics for one trusted MES scope. Export snapshots per alias."""

import logging
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from math import isfinite
from threading import Lock
from time import monotonic
from uuid import uuid4

from oracle_db_helper import (
    CommitOutcomeUnknownError,
    HealthStatus,
    OracleDbHelperError,
    PoolTimeoutError,
    PostCommitCleanupError,
    correlation_id,
)

from .mes_runs import Conflict, MesRuns, Result, Start


class Monitor:
    """Count confirmed transitions separately from requests and read-only reconciliation."""

    def __init__(self, runs: MesRuns, *, interval_s: float = 5) -> None:
        if not isfinite(interval_s) or interval_s <= 0:
            raise ValueError("Probe interval must be positive and finite")
        self.runs = runs
        self._interval = interval_s
        self._counts: Counter[str] = Counter()
        self._lock = Lock()
        self._probe_lock = Lock()
        self._next = 0.0
        self._last: HealthStatus | None = None
        self._streak = 0
        self._alerts: set[str] = set()

    def counts(self) -> Counter[str]:
        """Return a process-local snapshot without request or product identifiers."""
        with self._lock:
            return self._counts.copy()

    def _count(self, key: str) -> None:
        with self._lock:
            self._counts[key] += 1

    def readiness(self) -> tuple[HealthStatus, frozenset[str]]:
        """Cache probes and open or clear readiness alerts after two matching samples."""
        with self._probe_lock:
            if self._last is None or monotonic() >= self._next:
                status = self.runs.db.health_check(self.runs.alias)
                self._next = monotonic() + self._interval
                self._count("probe_" + status.reason)
                self._streak = (
                    self._streak + 1 if self._last and self._last.reason == status.reason else 1
                )
                self._last = status
                if self._streak >= 2:
                    if status.healthy:
                        self._alerts.clear()
                    else:
                        self._alerts.add(status.reason)
            return self._last, frozenset(self._alerts)

    @contextmanager
    def _request(self, operation: str) -> Iterator[None]:
        trace = uuid4().hex
        began = monotonic()
        outcome = "error"
        code = None
        self._count(operation + "_requests")
        with correlation_id(trace):
            try:
                yield
                outcome = "ok"
            except Conflict:
                self._count("conflicts")
                raise
            except OracleDbHelperError as exc:
                code = exc.code
                self._count(code or "uncoded_error")
                if isinstance(exc, CommitOutcomeUnknownError):
                    self._count("unknown_commit")
                elif isinstance(exc, PostCommitCleanupError):
                    self._count("cleanup_failure")
                    self._count(operation + "_new")
                elif isinstance(exc, PoolTimeoutError):
                    self._count("pool_timeout")
                raise
            finally:
                try:
                    logging.getLogger("mes.api").info(
                        "MES request",
                        extra={
                            "alias": self.runs.alias,
                            "operation": operation,
                            "duration_ms": 1000 * (monotonic() - began),
                            "correlation_id": trace,
                            "error_code": code,
                            "outcome": outcome,
                        },
                    )
                except Exception:
                    # A broken log sink cannot change the outcome of a write.
                    pass

    def start(self, request: Start) -> str:
        """Open a run and count duplicate confirmations separately."""
        with self._request("start"):
            rid, created = self.runs.start_with_status(request)
            self._count("start_new" if created else "start_duplicate")
            return rid

    def finalize(self, request: Result) -> str:
        """Finalize once. Propagate all commit and cleanup exceptions."""
        with self._request("finalize"):
            receipt, created = self.runs.finalize_with_status(request)
            self._count("finalize_new" if created else "finalize_duplicate")
            return receipt

    def reconcile(self, request: Start | Result, *, since: float) -> str | None:
        """Look up the original request. Supply the monotonic time uncertainty began."""
        if not isfinite(since) or since > monotonic():
            raise ValueError("Invalid reconciliation start time")
        with self._request("reconcile"):
            receipt = (
                self.runs.lookup_start(request)
                if isinstance(request, Start)
                else self.runs.lookup_result(request)
            )
            self._count("unconfirmed" if receipt is None else "reconciled")
            if receipt is not None:
                with self._lock:
                    self._counts["reconciliation_ms_total"] += int(1000 * (monotonic() - since))
            return receipt
