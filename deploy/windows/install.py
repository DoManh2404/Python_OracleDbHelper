"""Install this bundle into a fresh Windows x64 virtual environment."""

import argparse
import subprocess
import sys
import sysconfig
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    target = f"cp{sys.version_info.major}{sys.version_info.minor}"
    if (
        target not in {"cp312", "cp313"}
        or sys.implementation.name != "cpython"
        or sysconfig.get_platform() != "win-amd64"
        or sysconfig.get_config_var("Py_GIL_DISABLED")
        or not (root / f"{target}.txt").is_file()
    ):
        parser.error("Use standard Windows x64 CPython matching the bundle name.")

    requirement = (root / "requirements.txt").read_text(encoding="ascii").splitlines()[-1]
    expected = requirement.split()[0].removeprefix("oracle-db-helper==")
    destination = args.destination.resolve()
    if destination.exists():
        parser.error("Choose a new venv directory. The destination already exists.")
    destination.mkdir(parents=True)
    subprocess.run([sys.executable, "-I", "-m", "venv", str(destination)], check=True)
    python = destination / "Scripts" / "python.exe"
    pip = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check"]
    subprocess.run(
        [
            *pip,
            "install",
            "--no-index",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--require-hashes",
            "--find-links",
            str(root / "wheelhouse"),
            "-r",
            str(root / "requirements.txt"),
        ],
        check=True,
    )
    subprocess.run([*pip, "check"], check=True)
    smoke = (
        "import sys\n"
        "from importlib.resources import files\n"
        "from importlib.metadata import version\n"
        "from oracle_db_helper import OracleDbHelper, PostCommitCleanupError\n"
        "import oracledb\n"
        "assert version('oracle-db-helper') == sys.argv[1] and oracledb.is_thin_mode()\n"
        "assert files('oracle_db_helper').joinpath('py.typed').is_file()\n"
        "print('OracleDbHelper', sys.argv[1], 'Thin, driver', oracledb.__version__)"
    )
    subprocess.run([str(python), "-I", "-c", smoke, expected], check=True)
    print("Interpreter:", python)


if __name__ == "__main__":
    main()
