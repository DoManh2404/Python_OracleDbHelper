"""Application-owned Oracle workflow for one voltage measurement per MES run."""

from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

from oracle_db_helper import IntegrityError, OracleDbHelper, Transaction

# Provision once in an approved application schema, outside business transactions.
SCHEMA = (
    """create table mes_runs (
        run_id varchar2(32) primary key,
        start_request_id varchar2(64) not null unique,
        station varchar2(64) not null, route_id varchar2(64) not null,
        step_id varchar2(64) not null, sn varchar2(64) not null,
        previous_run_id varchar2(32) unique references mes_runs(run_id),
        started_at timestamp with time zone default systimestamp not null
    )""",
    """create table mes_products (
        route_id varchar2(64) not null, step_id varchar2(64) not null, sn varchar2(64) not null,
        run_id varchar2(32) not null unique references mes_runs(run_id),
        status varchar2(4) not null check (status in ('OPEN','PASS','FAIL')),
        primary key (route_id, step_id, sn)
    )""",
    """create table mes_results (
        run_id varchar2(32) primary key references mes_runs(run_id),
        result_request_id varchar2(64) not null unique,
        verdict varchar2(4) not null check (verdict in ('PASS','FAIL')),
        recorded_at timestamp with time zone default systimestamp not null
    )""",
    """create table mes_details (
        run_id varchar2(32) primary key references mes_results(run_id),
        voltage_uv number(12,0) not null
    )""",
)


class Conflict(Exception):
    """A request conflicts with an existing identity or product state."""


def _identifier(value: str) -> None:
    if (
        not isinstance(value, str)
        or not value
        or not value.isascii()
        or not value.isprintable()
        or value.strip() != value
    ):
        raise ValueError("Expected a nonblank printable ASCII identifier without outer spaces")
    if len(value) > 64:
        raise ValueError("Identifier exceeds 64 characters")


def _one(count: int) -> None:
    if count != 1:
        raise Conflict("Request cannot be applied to the current product state")


@dataclass(frozen=True)
class Start:
    """Persist this request before the first call. Supply a predecessor only for retests."""

    start_request_id: str
    sn: str
    previous_run_id: str | None = None

    def __post_init__(self) -> None:
        _identifier(self.start_request_id)
        _identifier(self.sn)
        if self.previous_run_id is not None:
            _identifier(self.previous_run_id)


@dataclass(frozen=True)
class Result:
    """Immutable result payload with exact integer microvolts."""

    result_request_id: str
    run_id: str
    verdict: Literal["PASS", "FAIL"]
    voltage_uv: int

    def __post_init__(self) -> None:
        _identifier(self.result_request_id)
        _identifier(self.run_id)
        if self.verdict not in ("PASS", "FAIL"):
            raise ValueError("Invalid verdict")
        if type(self.voltage_uv) is not int or abs(self.voltage_uv) >= 10**12:
            raise ValueError("Expected integer microvolts with at most 12 digits")


@dataclass(frozen=True)
class MesRuns:
    """Bind a trusted station authorization to one route, operation and database."""

    db: OracleDbHelper
    station: str
    route_id: str
    step_id: str
    alias: str | None = None
    allow_retest: bool = False

    def __post_init__(self) -> None:
        if type(self.allow_retest) is not bool:
            raise ValueError("Retest permission must be boolean")
        for value in (self.station, self.route_id, self.step_id):
            _identifier(value)

    def _scope(self) -> dict[str, str]:
        return {"station": self.station, "route_id": self.route_id, "step_id": self.step_id}

    def lookup_start(self, request: Start) -> str | None:
        """Return the original run ID. None means unconfirmed, even after a timeout."""
        if request.previous_run_id is not None and not self.allow_retest:
            raise PermissionError("Retest permission required")
        with self.db.session(self.alias) as session:
            row = session.query_one(
                """select run_id, sn, previous_run_id from mes_runs
                   where start_request_id=:req and station=:station
                   and route_id=:route_id and step_id=:step_id""",
                {**self._scope(), "req": request.start_request_id},
            )
        if row is None:
            return None
        if row[1:] != (request.sn, request.previous_run_id):
            raise Conflict("Start request content differs")
        return str(row[0])

    def _record_start(self, tx: Transaction, request: Start, run_id: str) -> None:
        """Allow a station to record its measurement rule in the same transaction."""

    def _check_result(self, tx: Transaction, request: Result) -> None:
        """Allow a station to validate the open run before inserting its receipt."""

    def start(self, request: Start) -> str:
        """Open one run or return a matching committed start after a duplicate race."""
        return self.start_with_status(request)[0]

    def start_with_status(self, request: Start) -> tuple[str, bool]:
        """Return the confirmation and whether this call committed a new record."""
        existing = self.lookup_start(request)
        if existing is not None:
            return existing, False
        run_id = uuid4().hex
        product = {
            "route_id": self.route_id,
            "step_id": self.step_id,
            "sn": request.sn,
            "rid": run_id,
        }
        values = {**product, "station": self.station, "prev": request.previous_run_id}
        try:
            with self.db.transaction(self.alias) as tx:
                _one(
                    tx.execute(
                        """insert into mes_runs
                       (run_id, start_request_id, station, route_id, step_id, sn, previous_run_id)
                       values (:rid,:req,:station,:route_id,:step_id,:sn,:prev)""",
                        {**values, "req": request.start_request_id},
                    ).rowcount
                )
                if request.previous_run_id is None:
                    change = tx.execute(
                        """insert into mes_products (route_id,step_id,sn,run_id,status)
                           values (:route_id,:step_id,:sn,:rid,'OPEN')""",
                        product,
                    )
                else:
                    change = tx.execute(
                        """update mes_products set run_id=:rid, status='OPEN'
                           where route_id=:route_id and step_id=:step_id and sn=:sn
                           and run_id=:prev and status in ('PASS','FAIL')
                           and exists (select 1 from mes_runs
                                       where run_id=:prev and station=:station)""",
                        values,
                    )
                _one(change.rowcount)
                self._record_start(tx, request, run_id)
        except IntegrityError as exc:
            if exc.code != "ORA-00001":
                raise
            existing = self.lookup_start(request)
            if existing is None:
                raise Conflict("Start key or product already claimed") from exc
            return existing, False
        return run_id, True

    def lookup_result(self, request: Result) -> str | None:
        """Read a matching committed receipt without writing. None leaves the request pending."""
        with self.db.session(self.alias) as session:
            row = session.query_one(
                """select r.run_id, r.result_request_id, r.verdict, d.voltage_uv
                   from mes_runs s join mes_results r on r.run_id=s.run_id
                   join mes_details d on d.run_id=r.run_id
                   where s.station=:station and s.route_id=:route_id and s.step_id=:step_id
                   and (r.result_request_id=:req or r.run_id=:rid)""",
                {**self._scope(), "req": request.result_request_id, "rid": request.run_id},
            )
        if row is None:
            return None
        if row != (request.run_id, request.result_request_id, request.verdict, request.voltage_uv):
            raise Conflict("Run or result content differs")
        return str(row[1])

    def finalize(self, request: Result) -> str:
        """Persist one outcome and return its request ID only after confirmed commit."""
        return self.finalize_with_status(request)[0]

    def finalize_with_status(self, request: Result) -> tuple[str, bool]:
        """Return the confirmation and whether this call committed a new record."""
        existing = self.lookup_result(request)
        if existing is not None:
            return existing, False
        try:
            with self.db.transaction(self.alias) as tx:
                self._check_result(tx, request)
                _one(
                    tx.execute(
                        """insert into mes_results (run_id,result_request_id,verdict)
                       select run_id,:req,:verdict from mes_runs
                       where run_id=:rid and station=:station
                       and route_id=:route_id and step_id=:step_id""",
                        {
                            **self._scope(),
                            "rid": request.run_id,
                            "req": request.result_request_id,
                            "verdict": request.verdict,
                        },
                    ).rowcount
                )
                _one(
                    tx.execute(
                        "insert into mes_details (run_id,voltage_uv) values (:rid,:uv)",
                        {"rid": request.run_id, "uv": request.voltage_uv},
                    ).rowcount
                )
                _one(
                    tx.execute(
                        """update mes_products set status=:verdict
                       where run_id=:rid and status='OPEN'""",
                        {"rid": request.run_id, "verdict": request.verdict},
                    ).rowcount
                )
        except IntegrityError as exc:
            if exc.code != "ORA-00001":
                raise
            existing = self.lookup_result(request)
            if existing is None:
                raise Conflict("Result key or run already claimed") from exc
            return existing, False
        return request.result_request_id, True
