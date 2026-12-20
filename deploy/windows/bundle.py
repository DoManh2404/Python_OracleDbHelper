"""Assemble one Windows offline ZIP using pip and the project's built wheel."""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile

HERE = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["cp312", "cp313"])
    parser.add_argument("release", type=Path, help="Directory containing the 0.2.0 wheel")
    parser.add_argument("--offline", type=Path, help="Existing Windows wheelhouse")
    args = parser.parse_args()
    release = args.release.resolve()
    wheel = release / "oracle_db_helper-0.2.0-py3-none-any.whl"
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    lock = HERE / f"{args.target}.txt"
    output = release / "windows"
    output.mkdir(exist_ok=True)
    name = f"oracle_db_helper-0.2.0-{args.target}-win_amd64.zip"
    with TemporaryDirectory(dir=output) as staging:
        root = Path(staging)
        shutil.copy(lock, root)
        shutil.copy(HERE / "install.py", root)
        shutil.copy(HERE / "README.md", root)
        requirements = root / "requirements.txt"
        requirements.write_text(
            f"-r {lock.name}\noracle-db-helper==0.2.0 --hash=sha256:{digest}\n",
            encoding="ascii",
        )
        source = ["--no-index", "--find-links", str(args.offline)] if args.offline else []
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "--platform",
                "win_amd64",
                "--implementation",
                "cp",
                "--python-version",
                f"3.{args.target[3:]}",
                "--abi",
                args.target,
                "--dest",
                str(root / "wheelhouse"),
                "--require-hashes",
                "--no-cache-dir",
                *source,
                "-r",
                str(lock),
            ],
            check=True,
        )
        shutil.copy(wheel, root / "wheelhouse")
        with ZipFile(root / name, "w", ZIP_STORED) as archive:
            for file in sorted(root.rglob("*")):
                if file.is_file() and file.name != name:
                    archive.write(file, file.relative_to(root))
        (root / name).replace(output / name)
    checksum = hashlib.sha256((output / name).read_bytes()).hexdigest()
    (output / f"{name}.sha256").write_text(f"{checksum}  {name}\n", encoding="ascii")
    print(output / name, checksum)


if __name__ == "__main__":
    main()
