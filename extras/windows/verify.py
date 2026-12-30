"""Run the disconnected Windows acceptance suite in a disposable environment."""

import hashlib
import os
import subprocess
import sys
import sysconfig
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def main() -> None:
    """Verify the matching release ZIP, its installed wheel and tamper rejection."""
    target = f"cp{sys.version_info.major}{sys.version_info.minor}"
    if (
        target not in {"cp312", "cp313"}
        or sys.implementation.name != "cpython"
        or sysconfig.get_platform() != "win-amd64"
        or sysconfig.get_config_var("Py_GIL_DISABLED")
    ):
        sys.exit("Use standard Windows x64 CPython 3.12 or 3.13.")

    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    package = ROOT / f"oracle_db_helper-{version}-{target}-win_amd64.zip"
    expected = package.with_suffix(".zip.sha256").read_text("ascii").split()[0]
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    if digest != expected:
        sys.exit("ZIP checksum mismatch")
    print(package.name, digest, sys.version, flush=True)

    with TemporaryDirectory(prefix="ODH QA ") as temp:
        work = Path(temp)
        kit = work / "offline bundle"
        env = work / "test venv"
        with ZipFile(package) as archive:
            archive.extractall(kit)
        subprocess.run([sys.executable, "-I", kit / "install.py", env], check=True)
        python = env / "Scripts" / "python.exe"
        pip = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check"]
        install = [
            *pip,
            "install",
            "--no-index",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--require-hashes",
            "--find-links",
        ]
        subprocess.run(
            [*install, ROOT / "wheelhouse", "-r", ROOT / "qa-requirements.txt"], check=True
        )
        subprocess.run([*pip, "check"], check=True)
        subprocess.run(
            [python, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests", "extras"],
            cwd=ROOT,
            env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTEST_ADDOPTS": ""},
            check=True,
        )

        # Only change the extracted copy. Force pip to check already-installed wheels.
        wheel = next((kit / "wheelhouse").glob("oracle_db_helper-*.whl"))
        with wheel.open("ab") as output:
            output.write(b"tamper")
        result = subprocess.run(
            [
                *install,
                kit / "wheelhouse",
                "--dry-run",
                "--ignore-installed",
                "-r",
                kit / "requirements.txt",
            ],
            capture_output=True,
        )
        if result.returncode == 0 or b"HASHES" not in result.stderr.upper():
            sys.exit("Expected pip to reject the modified wheel by hash")
    print("PASS", target, "offline installation, tests and modified wheel rejection")


if __name__ == "__main__":
    main()
