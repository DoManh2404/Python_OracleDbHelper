"""DEV-016 synthetic voltage station. One cycle per scan, no automatic write retries."""

from collections.abc import Callable
from dataclasses import dataclass, field
from time import monotonic
from typing import Literal

from oracle_db_helper import OracleDbHelperError, Transaction

from .mes_monitor import Monitor
from .mes_runs import Conflict, MesRuns, Result, Start

STATION_SCHEMA = """create table mes_station_rules (
    run_id varchar2(32) primary key references mes_runs(run_id),
    rule_version varchar2(32) not null, unit varchar2(8) not null,
    expires_at timestamp with time zone not null
)"""
VERSION = "VOLTAGE-1"
UNIT = "uV"


def verdict(voltage_uv: int) -> Literal["PASS", "FAIL"]:
    """Apply the inclusive 3.2–3.4 V demonstration limits to integer microvolts."""
    if type(voltage_uv) is not int:
        raise ValueError("An integer voltage reading is required")
    return "PASS" if 3_200_000 <= voltage_uv <= 3_400_000 else "FAIL"


@dataclass(frozen=True)
class Reading(Result):
    """Bind a measurement to the original scan and the rule used by the station."""

    start_request_id: str
    sn: str
    rule_version: str
    unit: str


@dataclass(frozen=True, kw_only=True)
class StationRuns(MesRuns):
    """Server-side scope. Resolve permission from trusted state on every operation."""

    authorized: Callable[[], bool] = field(repr=False)
    serials: frozenset[str]

    def _authorize(self, sn: str) -> None:
        if self.authorized() is not True:
            raise PermissionError("Station access denied")
        if (self.route_id, self.step_id) != ("R1", "VOLTAGE") or sn not in self.serials:
            raise Conflict("Product is outside the station route")

    def lookup_start(self, request: Start) -> str | None:
        """Authorize before any lookup, including duplicate and retest requests."""
        self._authorize(request.sn)
        rid = super().lookup_start(request)
        if rid is not None:
            with self.db.session(self.alias) as session:
                current = session.query_one(
                    """select p.run_id from mes_products p
                       join mes_station_rules m on m.run_id=p.run_id
                       where p.run_id=:rid and p.status='OPEN' and m.expires_at>systimestamp
                       and m.rule_version=:version and m.unit=:unit""",
                    {"rid": rid, "version": VERSION, "unit": UNIT},
                )
            if current is None:
                raise Conflict("This scan is no longer available for measurement")
        return rid

    def _record_start(self, tx: Transaction, request: Start, run_id: str) -> None:
        self._authorize(request.sn)
        tx.execute(
            """insert into mes_station_rules (run_id,rule_version,unit,expires_at)
               values (:rid,:version,:unit,systimestamp + numtodsinterval(:ttl,'SECOND'))""",
            {"rid": run_id, "version": VERSION, "unit": UNIT, "ttl": 300},
        )

    def _validate(self, request: Result) -> Reading:
        if not isinstance(request, Reading):
            raise ValueError("Scan and measurement metadata are required")
        self._authorize(request.sn)
        if (request.rule_version, request.unit) != (VERSION, UNIT):
            raise Conflict("Unexpected rule version or unit")
        if request.verdict != verdict(request.voltage_uv):
            raise Conflict("Verdict differs from the measured voltage")
        return request

    def lookup_result(self, request: Result) -> str | None:
        """Match the exact scan as well as the submitted receipt, including historical runs."""
        reading = self._validate(request)
        receipt = super().lookup_result(reading)
        if receipt is not None:
            with self.db.session(self.alias) as session:
                row = session.query_one(
                    """select s.start_request_id, s.sn, m.rule_version, m.unit
                       from mes_runs s join mes_station_rules m on m.run_id=s.run_id
                       where s.run_id=:rid""",
                    {"rid": reading.run_id},
                )
            if row != (reading.start_request_id, reading.sn, reading.rule_version, reading.unit):
                raise Conflict("Receipt does not match this scan")
        return receipt

    def _check_result(self, tx: Transaction, request: Result) -> None:
        reading = self._validate(request)
        if (
            tx.query_one(
                """select s.run_id from mes_runs s
               join mes_station_rules m on m.run_id=s.run_id
               join mes_products p on p.run_id=s.run_id
               where s.run_id=:rid and s.start_request_id=:req and s.sn=:sn
               and s.station=:station and s.route_id=:route_id and s.step_id=:step_id
               and m.rule_version=:version and m.unit=:unit and m.expires_at>systimestamp
               and p.status='OPEN'""",
                {
                    **self._scope(),
                    "rid": reading.run_id,
                    "req": reading.start_request_id,
                    "sn": reading.sn,
                    "version": reading.rule_version,
                    "unit": reading.unit,
                },
            )
            is None
        ):
            raise Conflict("Run is expired, mismatched or no longer open")

    def current_pass(self, reading: Reading) -> bool:
        """Require a matching receipt and the latest authorized PASS in Oracle."""
        if reading.verdict != "PASS":
            return False
        try:
            if self.lookup_result(reading) is None:
                return False
            with self.db.session(self.alias) as session:
                return session.query_one(
                    "select status from mes_products where run_id=:rid",
                    {"rid": reading.run_id},
                ) == ("PASS",)
        except (OracleDbHelperError, PermissionError, Conflict, ConnectionError, TimeoutError):
            return False


class Cycle:
    """Simulate a single station scan. Keep the original requests for read-only recovery."""

    def __init__(self, api: Monitor, scan: Start) -> None:
        if not isinstance(api.runs, StationRuns):
            raise TypeError("A station policy is required")
        self.api = api
        self.scan = scan
        self.run_id: str | None = None
        self.reading: Reading | None = None
        self.state: Literal["READY", "PENDING", "REJECTED", "SAVED", "QUEUED"] = "PENDING"
        self._since = monotonic()
        try:
            self.run_id = api.start(scan)
            self.state = "READY"
        except (Conflict, PermissionError, ValueError):
            self.state = "REJECTED"
        except (OracleDbHelperError, ConnectionError, TimeoutError):
            self.state = "PENDING"

    def submit(self, key: str, voltage_uv: int | None) -> None:
        """Measure outside database scopes and send at most once for this cycle."""
        if self.state != "READY" or self.run_id is None:
            raise Conflict("Station cannot submit in this state")
        try:
            if voltage_uv is None:
                raise ValueError("Missing measurement")
            self.reading = Reading(
                key,
                self.run_id,
                verdict(voltage_uv),
                voltage_uv,
                self.scan.start_request_id,
                self.scan.sn,
                VERSION,
                UNIT,
            )
            self._since = monotonic()
            self.state = "PENDING"
            if self.api.finalize(self.reading) == key:
                self.state = "SAVED"
        except (Conflict, PermissionError, ValueError):
            self.state = "REJECTED"
        except (OracleDbHelperError, ConnectionError, TimeoutError):
            self.state = "PENDING"

    def reconcile(self) -> None:
        """Use only a read for a missing confirmation. Never submit a replacement write."""
        if self.state != "PENDING":
            raise Conflict("No outstanding confirmation")
        try:
            found = self.api.reconcile(self.reading or self.scan, since=self._since)
            if found is not None:
                if self.reading is None:
                    self.run_id = found
                    self.state = "READY"
                elif found == self.reading.result_request_id:
                    self.state = "SAVED"
        except (Conflict, PermissionError, ValueError):
            self.state = "REJECTED"
        except (OracleDbHelperError, ConnectionError, TimeoutError):
            self.state = "PENDING"

    def can_advance(self) -> bool:
        """Check the current authorized product before displaying permission to proceed."""
        if self.state != "SAVED" or self.reading is None or self.reading.verdict != "PASS":
            return False
        runs = self.api.runs
        return isinstance(runs, StationRuns) and runs.current_pass(self.reading)

    def display(self) -> str:
        """Render the station verdict separately from the MES confirmation and gate."""
        measured = self.reading.verdict if self.reading else "—"
        gate = "ADVANCE" if self.can_advance() else "HOLD"
        return f"Measurement  {measured}    MES  {self.state}    Station  {gate}"
