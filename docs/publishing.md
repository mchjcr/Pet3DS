# Preparing a release

Build and validate the app locally with the required original HOME files and
imported VS Code Pets resources. The source repository does not contain the
private build inputs. Both CIA and 3DSX are included in each release.

Set the final version in `include/app_version.h` before building; remove the
`-dev` suffix for a public release. The app, launcher descriptions and CIA
metadata all derive from this header. The example below assumes `1.0.5`.

```sh
.venv/bin/python tools/setup_cia_tools.py
make cia
.venv/bin/python tools/check_cia.py
.venv/bin/python tools/check_3dsx.py
.venv/bin/python tools/check_storage.py
.venv/bin/python tools/check_home_install.py
.venv/bin/python tools/check_home_native.py
.venv/bin/python tools/check_home_region.py
.venv/bin/python tools/check_battery_native.py
.venv/bin/python tools/check_home_native.py --package build/native-check-EUR --region EUR
.venv/bin/python tools/check_home_native.py --package build/native-check-JPN --region JPN
.venv/bin/python tools/check_ui.py
.venv/bin/python tools/check_ui_shutdown.py
.venv/bin/python -m pip install -r requirements-release.txt
.venv/bin/python tools/prepare_release.py --repository mchjcr/Pet3DS --version v1.0.5
```

Use a new version tag for each release and match it to `CIA_VERSION`. The
packaging tool requires a successful CIA validation report whose version and
hash match the package. Files are written to `build/releases/<version>/`; this
directory must not already exist.

The ZIP includes `cias/Pet3DS.cia`, the `.3dsx`, `.smdh`, credits, installation
instructions, and license notices. Both executable formats are also uploaded
individually. The `.elf` remains a local debugging artifact. `SHA256SUMS.txt`
lists hashes for all downloadable assets. `CIA-VALIDATION.json` contains the
package inspection results and hardware validation status. `3DSX-VALIDATION.json`
records that the 3DSX matches the same ELF and embedded resources.
`RECOVERY.md` is included in the ZIP and as a separate release asset so crash
recovery instructions are available even when the app cannot open.
`REGIONS.md` is included in the ZIP and as a separate asset, listing available
regional profiles, limitations and work in preparation.

The tool updates `distribution/Pet3DS.unistore` and generates two QR images:

- `docs/images/fbi-qr.png`: a direct URL to the latest `Pet3DS.cia` for FBI.
- `docs/images/download-qr.png`: the Pet3DS UniStore URL for Universal-Updater.

Both QR URLs remain stable across releases. The UniStore downloads versioned
3DSX assets. Keep `Pet3DS.cia` as the CIA asset name so FBI's latest-download URL
continues to work.

Commit the source, changelog, and generated UniStore before pushing the release
tag. Upload all files from the version's output directory to a draft GitHub
release, with notes describing both installation options and validation. Check
uploaded files and publish it as the latest release. Verify the public CIA
redirect and UniStore downloads after publishing.

The Pet3DS code license is GPL-3.0-only. Preserve third-party credits and asset
terms in every release; they are separate from the code license.
