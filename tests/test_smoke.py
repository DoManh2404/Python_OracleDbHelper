from importlib.metadata import version

import oracle_db_helper


def test_installed_package() -> None:
    assert oracle_db_helper.__name__ == "oracle_db_helper"
    assert version("oracle-db-helper") == "0.1.0"
