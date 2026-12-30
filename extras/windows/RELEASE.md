# Windows release builds

## Windows x64 offline kits

The packaging group supplies pip to the build scripts. Station installations still use the bundled wheels through pip without uv. Build one wheel for both targets. The QA step requires both ZIP files and their SHA-256 sidecars.

```sh
uv build --out-dir dist/0.2.2
uv run --locked --group packaging python extras/windows/bundle.py cp312 dist/0.2.2
uv run --locked --group packaging python extras/windows/bundle.py cp313 dist/0.2.2
uv run --locked --group packaging python extras/windows/build_qa.py dist/0.2.2
```

For disconnected assembly, see the [Windows build guide](README.md). Verify the [recorded hashes](PROGRESS.md#windows-kits) only against the corresponding build. New builds require new manifests. Follow the [station checklist](STATION_GUIDE.md) and record installation, the previous environment, Oracle connectivity and station operation separately.
