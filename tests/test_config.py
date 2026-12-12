from dataclasses import FrozenInstanceError, replace
from typing import Any

import pytest

from oracle_db_helper import ConfigurationError, OracleConfig, OracleDbHelperError


def config(**fields: Any) -> OracleConfig:
    return OracleConfig(user="test-user", password="private-marker", **fields)


@pytest.mark.parametrize(
    "target",
    [
        {"dsn": "localhost:1521/FREEPDB1"},
        {"tns_alias": "MES_DEV"},
        {"host": "localhost", "sid": "FREE"},
        {"host": "localhost", "service_name": "FREEPDB1", "port": 1522},
    ],
)
def test_target(target: dict[str, Any]) -> None:
    settings = config(**target)
    assert settings.port == (target.get("port", 1521) if "host" in target else None)
    for name, value in target.items():
        assert getattr(settings, name) == value


@pytest.mark.parametrize(
    "target",
    [
        {},
        {"host": "localhost"},
        {"service_name": "PDB"},
        {"dsn": "db", "tns_alias": "db"},
        {"dsn": "db", "sid": "sid"},
        {"tns_alias": "db", "port": 1521},
        {"dsn": "  "},
        {"tns_alias": ""},
        {"host": "db", "sid": "sid", "service_name": "pdb"},
        {"host": "db", "sid": " "},
        {"host": "db", "sid": "sid", "port": 65536},
        {"host": "db", "sid": "sid", "port": 0},
    ],
)
def test_invalid_target(target: dict[str, Any]) -> None:
    with pytest.raises(ConfigurationError):
        config(**target)


@pytest.mark.parametrize(
    ("field", "invalid"),
    [
        ("user", ""),
        ("password", None),
        ("pool_min", -1),
        ("pool_max", 0),
        ("pool_min", 5),
        ("pool_increment", 0),
        ("call_timeout_ms", True),
        ("connect_timeout_s", 0),
        ("acquire_timeout_ms", 0),
        ("call_timeout_ms", -1),
        ("acquire_timeout_ms", 1.5),
    ],
)
def test_invalid_setting(field: str, invalid: object) -> None:
    with pytest.raises(ConfigurationError, match=field):
        replace(config(dsn="db"), **{field: invalid})  # type: ignore[arg-type]


def test_units_and_fixed_pool() -> None:
    settings = config(
        dsn="db",
        pool_min=2,
        pool_max=2,
        pool_increment=0,
        connect_timeout_s=3,
        acquire_timeout_ms=125,
        call_timeout_ms=750,
    )
    assert (settings.connect_timeout_s, settings.acquire_timeout_ms, settings.call_timeout_ms) == (
        3,
        125,
        750,
    )
    with pytest.raises(FrozenInstanceError):
        setattr(settings, "pool_max", 3)  # noqa: B010


def test_sensitive_fields_hidden() -> None:
    settings = config(dsn="sensitive-target")
    with pytest.raises(OracleDbHelperError) as caught:
        replace(settings, tns_alias="sensitive-alias")
    for text in (repr(settings), str(settings), str(caught.value)):
        for marker in (settings.user, settings.password, "sensitive-target", "sensitive-alias"):
            assert marker not in text
