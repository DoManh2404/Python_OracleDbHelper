from unittest.mock import Mock, PropertyMock, patch

import oracledb
import pytest

from oracle_db_helper.config import DriverConfig, OracleConfig
from oracle_db_helper.connection import initialize_driver, standalone_connection
from oracle_db_helper.errors import ConfigurationError, ConnectionError


def test_standalone_owns_and_configures_connection() -> None:
    config = OracleConfig(user="fixture", password="fixture", host="localhost", sid="FREE")
    with patch.object(oracledb, "enable_thin_mode") as thin, patch.object(oracledb, "connect") as c:
        with standalone_connection(config) as conn:
            assert conn is c.return_value
            assert conn.call_timeout == config.call_timeout_ms
            assert conn.autocommit is False
            params = c.call_args.kwargs["params"]
            assert params.sid == "FREE"
            assert params.tcp_connect_timeout == config.connect_timeout_s
        thin.assert_called_once()
        c.return_value.close.assert_called_once()


def test_thick_and_driver_conflict() -> None:
    with patch.object(oracledb, "init_oracle_client") as init:
        initialize_driver(DriverConfig(mode="thick", lib_dir="/fixture/client"))
        init.assert_called_once_with(lib_dir="/fixture/client")
    with patch.object(oracledb, "enable_thin_mode", side_effect=oracledb.Error()) as thin:
        with pytest.raises(ConfigurationError) as caught:
            initialize_driver(DriverConfig())
        assert caught.value.__cause__ is thin.side_effect


def test_connection_failure_preserves_cause() -> None:
    config = OracleConfig(user="fixture", password="fixture", tns_alias="testdb")
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "connect", side_effect=oracledb.Error()) as c,
        pytest.raises(ConnectionError) as caught,
        standalone_connection(config),
    ):
        pytest.fail("unexpected connection")
    assert caught.value.__cause__ is c.side_effect


def test_cleanup_on_setup_failure() -> None:
    config = OracleConfig(user="fixture", password="fixture", dsn="testdb")
    conn = Mock()
    type(conn).call_timeout = PropertyMock(side_effect=oracledb.Error())
    with (
        patch.object(oracledb, "enable_thin_mode"),
        patch.object(oracledb, "connect", return_value=conn),
        pytest.raises(ConnectionError),
        standalone_connection(config),
    ):
        pytest.fail("unexpected connection")
    conn.close.assert_called_once()


def test_cleanup_failure_preserves_body_error() -> None:
    config = OracleConfig(user="fixture", password="fixture", dsn="testdb")
    with patch.object(oracledb, "enable_thin_mode"), patch.object(oracledb, "connect") as c:
        c.return_value.close.side_effect = oracledb.Error()
        with pytest.raises(ValueError) as caught, standalone_connection(config):
            raise ValueError("body")
        assert caught.value.__notes__
        c.return_value.close.assert_called_once()
