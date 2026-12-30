"""Package both Windows installers with a shared offline pytest suite."""

import argparse
import hashlib
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main() -> None:
    """Build an offline QA archive from the two verified distribution ZIPs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--offline", type=Path, help="Directory of pinned QA wheels")
    args = parser.parse_args()
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    output = args.release.resolve() / "windows"
    name = f"oracle_db_helper-{version}-QA-win_amd64.zip"
    lock = HERE / "qa-requirements.txt"
    source = ["--no-index", "--find-links", str(args.offline)] if args.offline else []
    with TemporaryDirectory(dir=output) as temp:
        work = Path(temp)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "--require-hashes",
                "--no-cache-dir",
                "--dest",
                str(work),
                *source,
                "-r",
                str(lock),
            ],
            check=True,
        )
        with ZipFile(work / name, "w") as archive:
            for target in ("cp312", "cp313"):
                kit = output / f"oracle_db_helper-{version}-{target}-win_amd64.zip"
                sha = kit.with_suffix(".zip.sha256")
                if (
                    hashlib.sha256(kit.read_bytes()).hexdigest()
                    != sha.read_text("ascii").split()[0]
                ):
                    raise ValueError(f"Checksum mismatch for {kit.name}")
                archive.write(kit, kit.name)
                archive.write(sha, sha.name)
            for file in (lock, HERE / "verify.py", HERE / "STATION_GUIDE.md"):
                archive.write(file, file.name)
            for file in (
                ROOT / "pyproject.toml",
                ROOT / "extras" / "__init__.py",
                ROOT / "extras" / "mes" / "__init__.py",
                *sorted((ROOT / "extras" / "mes" / "examples").glob("*.py")),
                *sorted((ROOT / "extras" / "mes" / "tests").glob("test_*.py")),
                *sorted((HERE / "tests").glob("test_*.py")),
                HERE / "bundle.py",
                *sorted((ROOT / "tests").glob("test_*.py")),
            ):
                archive.write(file, file.relative_to(ROOT))
            for wheel in sorted(work.glob("*.whl")):
                archive.write(wheel, "wheelhouse/" + wheel.name)
        (work / name).replace(output / name)
    digest = hashlib.sha256((output / name).read_bytes()).hexdigest()
    (output / f"{name}.sha256").write_text(f"{digest}  {name}\n", encoding="ascii")
    print(output / name, digest)


if __name__ == "__main__":
    main()
