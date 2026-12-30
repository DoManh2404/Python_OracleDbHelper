# Windows distribution evidence

## Windows kits

### TASK-33 rebuild · 2026-12-27

Use `dist/0.2.2/task33-7c3e42f/windows` for the next station check. This local
build uses the code at `7c3e42f` with updated station instructions. It includes
the DEV-015 rollback fix. Earlier kits have identical filenames and different
contents. Keep each archive with its own sidecar and manifest. The helper
wheel SHA-256 is `9c9b5e2f7c7d3dac2819848bd137f4ac3cd251b4a49840e9b28aa9c4c4d092d1`.

| Windows ZIP target | SHA-256 |
|---|---|
| QA | `8c1f3cf5374f2a55c3717c5eb7382f6055fabe76d3ed1f7ebe1398aedc55a27e` |
| cp312 | `8ed0f83f6bf67c5feb9a9a67cebc7de2e45306e52d3adb865cb31485b41b2b1f` |
| cp313 | `97a0fdd9210c054b19689ac0628053bd32f6419336da8ea12b83184f023cf52b` |

- Verified the earlier ZIPs before reusing pinned wheelhouses. Used `uv build --offline` in a fresh output directory and the [release builders](RELEASE.md#windows-x64-offline-kits) with `--offline` for both targets and QA. Original archives were preserved.
- macOS arm64 verified all three SHA-256 sidecars, ZIP CRCs, identical nested installers, the same typed helper wheel in both kits and six AMD64 PE binaries per target. Both Windows pip dry runs with `--no-index --require-hashes --ignore-installed` resolved all six wheels. Both modified copies were rejected by hash.
- In separate macOS environments with spaces in their paths, installed the helper from each kit with native macOS dependencies and the bundled QA wheels. Python 3.12.16 and 3.13.18 each passed `pip check`, Thin import, installed type checks and all 285 extracted tests. The 3.13 uv cache lacked the native driver. Used the checksum-verified 0.2.1 macOS wheelhouse for driver 26.2.0 and its dependencies only.
- Both interpreters passed locked uv sync, dependency checks, 285 offline tests (30 deselected), 96.73% branch-aware coverage, Ruff and strict mypy (44 files). Default Python 3.13 pytest passed 285 and skipped 30 opt-in tests.
- Windows execution is deferred by request. Follow the [station guide](STATION_GUIDE.md) for both interpreters. Native DLL loading, persistent installation, previous MES startup, Oracle connectivity, station operation and any required Thick checks remain pending. No database was accessed for this rebuild.

### Historical kits before the DEV-015 fix

- Built the wheel and sdist with `uv build --offline`. Preserved the earlier 0.2.2 archives and manifest in dist/0.2.2/pre-task33. Both Windows kits use helper wheel SHA-256 `f7720b522bbfa7c037ff1bdc1d4b75ce85c0e2a0f2921623f6e619cdb8c5c136`. Reused only pinned driver dependencies from the verified 0.2.1 Windows archives through `bundle.py --offline`.
- dist/0.2.2/windows contains the two runtime ZIPs, a combined QA ZIP, SHA256SUMS, individual sidecars and [station instructions](STATION_GUIDE.md). The QA kit includes the exact runtime ZIPs, six pinned test wheels and 228 offline cases. Use `verify.py` in the extracted QA folder on standard Windows x64 CPython 3.12 and 3.13.
- On macOS ARM64, all three archives passed SHA-256 and CRC checks. Each runtime kit contained six wheels and six AMD64 PE binaries. Both target-specific pip offline dry runs passed and both modified wheel copies failed hash validation. The packaged suite passed 228/228 on Python 3.12.16 and 3.13.18 using the rebuilt wheel, bundled pytest dependencies and native macOS driver dependencies. Development pytest passed 228 with eight opt-in Oracle skips. Ruff and strict mypy passed on both versions (30 files checked by mypy).
- No Windows station was available. Native execution of these exact ZIPs, previous-environment startup, Oracle connectivity, station operation and Thick mode remain unverified. No database was accessed for this task.

The checksums below identify the English station kits. The original ZIPs and their sidecars are retained under `dist/0.2.2/pre-english/windows`.

| Windows ZIP target | SHA-256 |
|---|---|
| cp312 | `ad69274b4afd72f37747a5f5088500bb6eac6fb0dc99a7488dad970806ba3079` |
| cp313 | `11f1176e9ab8bf95aa4cba8a7d8cf63a8da2d4674a55f0b18d0f20bcbfecfad3` |
| QA | `a4caae9253463da4b1dc6e0494b2bb20029f24ad093dfb83e5c8e25469f7f99c` |
