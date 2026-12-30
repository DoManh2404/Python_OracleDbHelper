import tomllib
from importlib.metadata import version
from importlib.resources import files
from pathlib import Path

import oracle_db_helper

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]


def test_installed_package() -> None:
    assert oracle_db_helper.__name__ == "oracle_db_helper"
    assert version("oracle-db-helper") == VERSION
    assert files(oracle_db_helper).joinpath("py.typed").is_file()
