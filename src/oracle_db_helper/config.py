"""Offline configuration for a single Oracle database and its pool."""

from dataclasses import dataclass, field
from typing import Literal

from .errors import BindError, ConfigurationError
from .sql import oracle_identifier


def _integer(name: str, value: int, minimum: int) -> None:
    if type(value) is not int or value < minimum:
        raise ConfigurationError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True, slots=True, kw_only=True)
class OracleConfig:
    """Settings for one pool using password authentication and one Oracle target.

    Choose a DSN, a TNS alias, or a host with either a service name or SID.
    An omitted port in host mode selects 1521. Timeout suffixes give the units.
    """

    user: str = field(repr=False)
    password: str = field(repr=False)
    dsn: str | None = field(default=None, repr=False)
    tns_alias: str | None = field(default=None, repr=False)
    host: str | None = field(default=None, repr=False)
    port: int | None = None
    service_name: str | None = field(default=None, repr=False)
    sid: str | None = field(default=None, repr=False)
    pool_min: int = 1
    pool_max: int = 4
    pool_increment: int = 1
    connect_timeout_s: int = 10
    acquire_timeout_ms: int = 5000
    call_timeout_ms: int = 30000
    max_lob_size: int = 8 * 1024 * 1024
    acquire_attempts: int = 2
    slow_operation_ms: int = 1000
    allowed_routines: frozenset[str] | None = None
    protocol: Literal["tcp", "tcps"] = "tcp"
    wallet_location: str | None = field(default=None, repr=False)
    wallet_password: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        for name in ("user", "password"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ConfigurationError(f"{name} must be a nonblank string")

        for name in ("dsn", "tns_alias", "host", "service_name", "sid"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ConfigurationError(f"{name} must be a nonblank string when supplied")

        if sum(value is not None for value in (self.dsn, self.tns_alias, self.host)) != 1:
            raise ConfigurationError("Supply exactly one of dsn, tns_alias or host")
        if self.host is None:
            if any(value is not None for value in (self.port, self.sid, self.service_name)):
                raise ConfigurationError("port, sid and service_name require host")
        else:
            if (self.sid is None) == (self.service_name is None):
                raise ConfigurationError("Host requires exactly one of sid or service_name")
            if self.port is None:
                object.__setattr__(self, "port", 1521)
            else:
                _integer("port", self.port, 1)
                if self.port > 65535:
                    raise ConfigurationError("port must be <= 65535")

        # Keep native integer fields and seconds-to-milliseconds conversions in range.
        for name in (
            "pool_min",
            "pool_max",
            "pool_increment",
            "acquire_timeout_ms",
            "call_timeout_ms",
            "connect_timeout_s",
        ):
            maximum = 2_147_483 if name == "connect_timeout_s" else 2_147_483_647
            value = getattr(self, name)
            if type(value) is int and value > maximum:
                raise ConfigurationError(f"{name} must be <= {maximum}")
        _integer("pool_min", self.pool_min, 0)
        _integer("pool_max", self.pool_max, 1)
        if self.pool_min > self.pool_max:
            raise ConfigurationError("pool_min must be <= pool_max")
        _integer("pool_increment", self.pool_increment, int(self.pool_min < self.pool_max))
        _integer("connect_timeout_s", self.connect_timeout_s, 1)
        _integer("acquire_timeout_ms", self.acquire_timeout_ms, 1)
        _integer("call_timeout_ms", self.call_timeout_ms, 1)
        _integer("max_lob_size", self.max_lob_size, 1)
        _integer("slow_operation_ms", self.slow_operation_ms, 1)
        _integer("acquire_attempts", self.acquire_attempts, 1)
        if self.acquire_attempts > 5:
            raise ConfigurationError("acquire_attempts must be at most 5")
        if self.allowed_routines is not None:
            if not isinstance(self.allowed_routines, frozenset):
                raise ConfigurationError("allowed_routines requires a frozenset of routine names")
            try:
                names = frozenset(
                    oracle_identifier(name, max_parts=3).upper() for name in self.allowed_routines
                )
            except BindError as exc:
                raise ConfigurationError("Invalid routine allowlist") from exc
            object.__setattr__(self, "allowed_routines", names)
        if self.protocol == "tcps" and self.host is None:
            raise ConfigurationError("Explicit TCPS settings require a structured host target")
        if self.protocol not in ("tcp", "tcps"):
            raise ConfigurationError("Invalid transport protocol")
        if self.wallet_location is not None and (
            self.protocol != "tcps" or not self.wallet_location
        ):
            raise ConfigurationError("Wallet requires TCPS and a wallet location")
        if self.wallet_location is not None and (
            not isinstance(self.wallet_location, str) or not self.wallet_location.strip()
        ):
            raise ConfigurationError("Invalid wallet location")
        if self.wallet_password is not None and not isinstance(self.wallet_password, str):
            raise ConfigurationError("Invalid wallet password")
        if self.wallet_password is not None and not self.wallet_location:
            raise ConfigurationError("Wallet password requires a wallet location")


@dataclass(frozen=True, slots=True, kw_only=True)
class DriverConfig:
    """Process-wide Oracle driver mode and optional Thick client directory."""

    mode: Literal["thin", "thick"] = "thin"
    lib_dir: str | None = None

    def __post_init__(self) -> None:
        if self.mode not in ("thin", "thick"):
            raise ConfigurationError("mode must be thin or thick")
        if self.lib_dir is not None and (
            self.mode != "thick" or not isinstance(self.lib_dir, str) or not self.lib_dir.strip()
        ):
            raise ConfigurationError("lib_dir requires Thick mode and a nonblank directory")
