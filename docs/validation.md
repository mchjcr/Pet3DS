# Validation

Run after [building the app](building.md). `check_home_install.py` generates
the package fixtures used by the subsequent ARM and reload checks.

```sh
.venv/bin/python tools/check_home_install.py
.venv/bin/python tools/check_storage.py
.venv/bin/python tools/check_home_native.py
.venv/bin/python tools/check_home_region.py
.venv/bin/python tools/check_battery_native.py
.venv/bin/python tools/check_home_native.py --package build/native-check-EUR --region EUR
.venv/bin/python tools/check_home_native.py --package build/native-check-JPN --region JPN
.venv/bin/python tools/check_home_native.py --package build/native-battery-check
.venv/bin/python tools/check_home_native.py --package build/native-battery-check-JPN --region JPN
.venv/bin/python tools/check_ui.py
.venv/bin/python tools/check_ui_shutdown.py
.venv/bin/python tools/check_ui_texture.py
.venv/bin/python tools/check_native_atlas.py
.venv/bin/python tools/check_characters.py
.venv/bin/python tools/audit_animations.py
.venv/bin/python tools/check_cia.py
.venv/bin/python tools/check_3dsx.py
.venv/bin/python tools/check_romfs_stage.py
.venv/bin/python tools/check_updates.py
.venv/bin/python tools/check_update_feed.py
.venv/bin/python tools/check_update_auto.py
.venv/bin/python tools/check_update_worker.py
.venv/bin/python tools/check_update_install.py
.venv/bin/python tools/check_update_https.py
.venv/bin/python tools/check_update_gzip.py
.venv/bin/python tools/check_update_gzip_install.py
.venv/bin/python tools/check_update_lz4.py
.venv/bin/python tools/check_update_lz4_install.py
.venv/bin/python tools/check_update_socket.py
.venv/bin/python tools/check_update_stack.py
.venv/bin/python tools/check_luma.py
.venv/bin/python tools/check_home_reload.py
.venv/bin/python tools/check_home_reload.py --package build/native-battery-check
```

Installer tests run production C code with AddressSanitizer and
UndefinedBehaviorSanitizer. They cover all 940 fixed animation selections,
139 variant profiles, older configurations, three pets across both screens,
stock panels, backups, restoration, and interrupted-operation recovery.
Backup-retention regressions cover per-region limits, failed activation,
journal-close failures, completed recovery, failed deletion/retry and preserving
unknown files and symlink targets.
ARM tests run the generated package and check state transitions, climbing, texture
coordinates, drawing arguments, registers, the stack, and HOME touch independence.
UI checks cover editing, cancellation, limits, pagination, unsaved exits, and
matching drawn controls to touch regions. Desktop UI previews are generated in
`build/ui-preview/`.
The shutdown regression runs the production graphics cleanup with VBlank
disabled, checks GPU completion before resource release, and covers START,
partial initialization, and repeated cleanup.
CIA checks compare the embedded executable and all packaged RomFS resources with the
build inputs and inspect content hashes, SD permissions, services, and metadata.
Updater checks cover raw/gzip/LZ4 release metadata, allowed download paths, HTTPS, background
workers, cancellation, file replacement, CIA installation and rollback.
Gzip checks exercise exact decompressed bytes, both hashes, CRC/truncated streams,
trailing/concatenated members, output bounds, cancellation, I/O failures and the
actual installer path with raw fallback and failed activation.
Luma checks cover configuration detection, confirmation, minimal edits and backups.
ARM resource-reload checks verify that new pet profiles, animation mappings and
textures behave like a fresh launch without changing the loaded executable.

## Hardware status

Hardware testing has confirmed USA pets on Old and New 3DS, the CIA/FBI
installation workflow, and CIA/3DSX self-update and reopening using development
test artifacts. The v1.0.8 development CIA engine activation and subsequent
pet-only HOME reload were confirmed on Luma 13.5. Hardware records identify the
specific tested artifacts; these confirmations do not imply that every release
binary or regional combination has been separately tested. See the
[CIA hardware record](../assets/cia/hardware-validation.json) and
[3DSX updater hardware record](../assets/update/3dsx-hardware-validation.json).

The user also confirmed that **Pet3DS Cleanup Test**, built from cleanup commit
`5fae697`, works on the console. Its executable and RomFS match the normal
v1.0.8 3DSX; only launcher metadata differs. This is a general smoke-test report,
with hashes and the exact confirmation in the
[3DSX cleanup hardware record](../assets/3dsx/hardware-validation.json).

Separate EUR/JPN console tests, 3DSX HOME reload, enabling a disabled Luma
patching setting, update interruption scenarios, ×2 size and tilt still need
dedicated hardware coverage. Detailed development results and crash analysis
are in [HOME integration](home-integration.md) and
[updater development notes](updater-development.md).

The new backup-retention policy in **1.0.9** has host regression coverage;
its console behavior still needs confirmation with that build.


LZ4/performance changes: run `check_update_lz4.py`,
`check_update_lz4_install.py`, gzip counterparts, `check_updates.py`,
`check_update_worker.py`, `check_update_feed.py` and `check_update_stack.py`.
For the isolated live prerelease use `PET3DS_LZ4_TEST_FEED=1` with
`check_update_https.py`. Record successful installation and elapsed console
times before treating the performance trial as hardware-validated.

The user confirmed the isolated **Pet3DS LZ4 Test** → **Pet3DS LZ4 Target**
v1.0.9 3DSX update/install/reopen trial succeeded. This confirms that transport
and activation path, with qualitative performance feedback. Exact timings, a
separate compressed CIA installation, and exhaustive interruption coverage
remain pending; the standard release branding has different artifact hashes.

The local character candidate (versioned 1.0.9 during development) was reviewed
on the user’s console: MC, Hinata and transformed Sailor Moon worked, with a
green-matte transparency issue in frontal Sailor Moon poses. The exact candidate
hash and report are recorded in the CIA hardware file. v1.0.10 corrects all exact
matte-green pixels, including enclosed pockets, and verifies costume whites.
That final release binary has host validation; a separate final-binary console
test is not claimed.
