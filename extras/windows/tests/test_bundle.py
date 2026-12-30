import runpy
import tomllib
from pathlib import Path
from zipfile import ZipFile

import pytest

HERE = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((HERE.parents[1] / "pyproject.toml").read_text())["project"]["version"]


@pytest.mark.parametrize("issue", ["version", "marker", "none"])
def test_offline_wheel_validation(tmp_path: Path, issue: str) -> None:
    check = runpy.run_path(str(HERE / "bundle.py"))["checked_wheel"]
    wheel = tmp_path / f"oracle_db_helper-{VERSION}-py3-none-any.whl"
    with ZipFile(wheel, "w") as archive:
        metadata_version = "0.0.0" if issue == "version" else VERSION
        archive.writestr(
            f"oracle_db_helper-{VERSION}.dist-info/METADATA",
            f"Name: oracle-db-helper\nVersion: {metadata_version}\n",
        )
        if issue != "marker":
            archive.writestr("oracle_db_helper/py.typed", "")
    if issue == "none":
        assert check(tmp_path, VERSION) == wheel
    else:
        with pytest.raises(ValueError):
            check(tmp_path, VERSION)
