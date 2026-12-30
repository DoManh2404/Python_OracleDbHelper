"""Policy B. A private SQLite outbox for one station and one authorized MES scope."""

import hashlib
import json
import logging
import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from time import monotonic, time
from typing import Literal

from oracle_db_helper import OracleDbHelperError

from .mes_monitor import Monitor
from .mes_runs import Conflict, Start
from .mes_station import UNIT, VERSION, Cycle, Reading, StationRuns, verdict

type State = Literal["UNSENT", "UNRESOLVED", "CONFIRMED", "CONFLICT"]
MAX_ATTEMPTS = 5
INTERVAL_S = 1
RETENTION_S = 7 * 86400
_LOG = logging.getLogger("mes.outbox")


class StorageError(Exception):
    """Stop the station until local storage has been checked."""


@dataclass(frozen=True)
class Counts:
    """Aggregate station gauges without identifiers or measurements."""

    unsent: int
    unresolved: int
    confirmed: int
    conflicting: int
    exhausted: int
    oldest_pending_s: float

    @property
    def pending(self) -> int:
        """Count outstanding items, including those awaiting operator review."""
        return self.unsent + self.unresolved


@dataclass(frozen=True, repr=False)
class _Item:
    reading: Reading
    created: float
    state: State = "UNSENT"
    attempts: int = 0
    due: float = 0.0
    confirmed: float | None = None

    def values(self) -> tuple[object, ...]:
        payload = json.dumps(asdict(self.reading), sort_keys=True)
        return (
            self.reading.result_request_id,
            self.reading.run_id,
            payload,
            self.created,
            self.state,
            self.attempts,
            self.due,
            self.confirmed,
        )


def _digest(values: tuple[object, ...]) -> str:
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def _decode(row: tuple[str, str, str, float, State, int, float, float | None, str]) -> _Item:
    if _digest(row[:-1]) != row[-1]:
        raise StorageError("Outbox record failed verification")
    reading = Reading(**json.loads(str(row[2])))
    item = _Item(reading, row[3], row[4], row[5], row[6], row[7])
    if item.values() != row[:-1]:
        raise StorageError("Outbox record does not match its key")
    return item


def _alert(message: str) -> None:
    try:
        _LOG.error(message)
    except Exception:
        pass


class Outbox:
    """Open an existing station store. Only provision a new file on first installation."""

    def __init__(self, path: Path, api: Monitor, *, capacity: int = 1000) -> None:
        if not isinstance(api.runs, StationRuns) or not api.runs.alias:
            raise ValueError("An explicit station and database alias are required")
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid station capacity")
        self.api = api
        self._path = path.absolute()
        self._capacity = capacity
        runs = api.runs
        self._runs = runs
        self._scope = json.dumps([runs.alias, runs.station, runs.route_id, runs.step_id])
        with self._db() as db:
            if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise StorageError("Outbox integrity check failed")
            for row in db.execute("select * from items"):
                _decode(row)

    @classmethod
    def provision(cls, path: Path, api: Monitor, *, capacity: int = 1000) -> "Outbox":
        """Create a new private file without replacing or resetting an existing queue."""
        runs = api.runs
        if not isinstance(runs, StationRuns) or not runs.alias:
            raise ValueError("An explicit station and database alias are required")
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid station capacity")
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600))
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("pragma synchronous=FULL")
                db.execute("begin immediate")
                db.execute("create table station(scope text not null, next_sync real not null)")
                db.execute(
                    "insert into station values (?,0)",
                    (json.dumps([runs.alias, runs.station, runs.route_id, runs.step_id]),),
                )
                db.execute("""create table items(
                    request_id text primary key, run_id text not null unique, payload text not null,
                    created real not null, state text not null
                    check(state in ('UNSENT','UNRESOLVED','CONFIRMED','CONFLICT')),
                    attempts integer not null, due real not null,
                    confirmed real, digest text not null
                )""")
        except (OSError, sqlite3.Error) as exc:
            _alert("Station storage provisioning failed.")
            raise StorageError("Cannot provision station storage") from exc
        return cls(path, api, capacity=capacity)

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        try:
            if self.api.runs is not self._runs:
                raise StorageError("Station policy changed. Reopen the outbox.")
            if self._path.is_symlink() or (
                os.name == "posix" and self._path.stat().st_mode & 0o077
            ):
                raise StorageError("Station storage must be private")
            with closing(
                sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True, timeout=1)
            ) as db:
                db.execute("pragma synchronous=FULL")
                with db:
                    db.execute("begin immediate")
                    if db.execute("select scope from station").fetchall() != [(self._scope,)]:
                        raise StorageError("Station storage scope mismatch")
                    yield db
        except StorageError:
            _alert("Station storage unavailable or full. Hold product.")
            raise
        except (OSError, sqlite3.Error, ValueError, TypeError) as exc:
            _alert("Station storage error. Hold product.")
            raise StorageError("Cannot verify or persist station storage") from exc

    def _space(self, db: sqlite3.Connection) -> None:
        if db.execute("select count(*) from items").fetchone()[0] >= self._capacity:
            raise StorageError("Station capacity reached")

    def scan(self, scan: Start, *, online: bool) -> Cycle:
        """Require an online start and space for its future result."""
        if online is not True:
            raise Conflict("Offline starts are forbidden")
        with self._db() as db:
            self._space(db)
        return Cycle(self.api, scan)

    def record(self, cycle: Cycle, key: str, voltage_uv: int) -> None:
        """Persist a result for an acknowledged start without contacting MES."""
        if cycle.api is not self.api or cycle.state != "READY" or not cycle.run_id:
            raise Conflict("An acknowledged run from this station is required")
        reading = Reading(
            key,
            cycle.run_id,
            verdict(voltage_uv),
            voltage_uv,
            cycle.scan.start_request_id,
            cycle.scan.sn,
            VERSION,
            UNIT,
        )
        with self._db() as db:
            rows = db.execute(
                "select * from items where request_id=? or run_id=?", (key, cycle.run_id)
            ).fetchall()
            if rows:
                if len(rows) != 1 or _decode(rows[0]).reading != reading:
                    _alert("Station result key conflict. Hold product.")
                    raise Conflict("Result key or run already recorded")
            else:
                self._space(db)
                values = _Item(reading, time()).values()
                db.execute(
                    "insert into items values (?,?,?,?,?,?,?,?,?)", (*values, _digest(values))
                )
        cycle.reading = reading
        cycle.state = "QUEUED"

    def counts(self) -> Counts:
        """Report counts by unique result and age of the oldest outstanding item."""
        with self._db() as db:
            items = [_decode(row) for row in db.execute("select * from items")]
        pending = [i for i in items if i.state in ("UNSENT", "UNRESOLVED")]
        return Counts(
            sum(i.state == "UNSENT" for i in items),
            sum(i.state == "UNRESOLVED" for i in items),
            sum(i.state == "CONFIRMED" for i in items),
            sum(i.state == "CONFLICT" for i in items),
            sum(i.attempts >= MAX_ATTEMPTS for i in pending),
            max((max(0.0, time() - i.created) for i in pending), default=0.0),
        )

    def _update(self, db: sqlite3.Connection, old: _Item, new: _Item) -> None:
        values = new.values()
        result = db.execute(
            """update items set state=?, attempts=?, due=?, confirmed=?, digest=?
               where request_id=? and digest=?""",
            (*values[4:], _digest(values), values[0], _digest(old.values())),
        )
        if result.rowcount != 1:
            raise StorageError("Station record changed during synchronization")

    def sync_one(self, *, online: bool, review_key: str | None = None) -> State | None:
        """Sync one due item or explicitly check a single pending receipt without writing."""
        if online is not True:
            return None
        with self._db() as db:
            now = time()
            if db.execute("select next_sync from station").fetchone()[0] > now:
                return None
            if review_key is not None:
                row = db.execute(
                    """select * from items where request_id=?
                       and state in ('UNSENT','UNRESOLVED')""",
                    (review_key,),
                ).fetchone()
            else:
                row = db.execute(
                    """select * from items where state in ('UNSENT','UNRESOLVED')
                       and attempts < ? and due <= ?
                       order by attempts, due, created, rowid limit 1""",
                    (MAX_ATTEMPTS, now),
                ).fetchone()
            if row is None:
                return None
            old = _decode(row)
            item = replace(
                old, attempts=old.attempts + 1, due=now + 2 ** min(old.attempts, MAX_ATTEMPTS)
            )
            self._update(db, old, item)
            db.execute("update station set next_sync=?", (now + INTERVAL_S,))

        reading = item.reading
        try:
            if item.state == "UNSENT" and review_key is None:
                receipt = self.api.runs.lookup_result(reading)
                if receipt is None:
                    # Persist the uncertainty boundary before any possible remote write.
                    marked = replace(item, state="UNRESOLVED")
                    with self._db() as db:
                        self._update(db, item, marked)
                    item = marked
                    receipt = self.api.finalize(reading)
            else:
                since = monotonic() - max(0, time() - item.created)
                receipt = self.api.reconcile(reading, since=since)
            if receipt is None:
                new = item
            elif receipt != reading.result_request_id:
                raise Conflict("Receipt key mismatch")
            else:
                new = replace(item, state="CONFIRMED", confirmed=time())
        except (Conflict, PermissionError, ValueError):
            new = replace(item, state="CONFLICT")
            _alert("MES rejected a queued result. Hold product and review.")
        except (OracleDbHelperError, ConnectionError, TimeoutError):
            new = item
        if new != item:
            with self._db() as db:
                self._update(db, item, new)
        elif item.attempts >= MAX_ATTEMPTS:
            _alert("Station synchronization limit reached. Manual review required.")
        return new.state

    def outstanding_keys(self) -> tuple[str, ...]:
        """Return original keys for authorized local handoff. Never log these values."""
        with self._db() as db:
            return tuple(
                _decode(row).reading.result_request_id
                for row in db.execute(
                    "select * from items where state!='CONFIRMED' order by created, rowid"
                )
            )

    def status(self, key: str) -> State | None:
        """Read the durable state without making a network request."""
        with self._db() as db:
            row = db.execute("select * from items where request_id=?", (key,)).fetchone()
            return _decode(row).state if row is not None else None

    def can_advance(self, key: str, run_id: str, *, online: bool) -> bool:
        """Require durable confirmation and a fresh check on the current authorized run."""
        if online is not True:
            return False
        with self._db() as db:
            row = db.execute("select * from items where request_id=?", (key,)).fetchone()
            if row is None:
                return False
            item = _decode(row)
        return (
            item.state == "CONFIRMED"
            and item.reading.run_id == run_id
            and self._runs.current_pass(item.reading)
        )

    def purge_confirmed(self) -> int:
        """Explicit operator maintenance. Retain confirmed results for at least seven days."""
        with self._db() as db:
            cutoff = time() - RETENTION_S
            keys = [
                (_decode(row).reading.result_request_id,)
                for row in db.execute(
                    "select * from items where state='CONFIRMED' and confirmed<=?", (cutoff,)
                )
            ]
            db.executemany("delete from items where request_id=?", keys)
            return len(keys)
