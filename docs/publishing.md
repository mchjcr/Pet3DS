# Preparing a release

Build and validate the app locally with the required original HOME files and
imported VS Code Pets resources. The source repository does not contain the
private build inputs. Both CIA and 3DSX are included in each release.

Set the final version in `include/app_version.h` before building; remove the
`-dev` suffix for a public release. The app, launcher descriptions and CIA
metadata all derive from this header. The example below assumes the next stable version, `1.0.10`.

```sh
.venv/bin/python tools/setup_cia_tools.py
make cia
.venv/bin/python tools/check_cia.py
.venv/bin/python tools/check_3dsx.py
```

Run the full [validation suite](validation.md) before packaging. Its ARM/reload
checks depend on installer-generated fixtures. Then prepare and inspect the
release files:

```sh
.venv/bin/python -m pip install -r requirements-release.txt
.venv/bin/python tools/prepare_release.py --repository mchjcr/Pet3DS --version v1.0.10
.venv/bin/python tools/check_release.py --version v1.0.10
```

Use a new version tag for each release and match it to `include/app_version.h`. The
packaging tool requires a successful CIA validation report whose version and
hash match the package. Files are written to `build/releases/<version>/`; this
directory must not already exist.

Publish the twelve root files for a compressed stable release: `Pet3DS.cia`,
`Pet3DS-UI.3dsx`, `Pet3DS-UI.smdh`, `Pet3DS-update.txt`, `Pet3DS-v1.0.10.zip`,
`Pet3DS.unistore`, `fbi-qr.png`, `download-qr.png`, `Pet3DS.cia.gz` and
`Pet3DS-UI.3dsx.gz`, `Pet3DS.cia.lz4` and `Pet3DS-UI.3dsx.lz4`. Raw assets and the v1 manifest remain available to older
clients; new clients read both raw and compressed size/hash metadata from GitHub. The manifest and standalone
SMDH are required for the internal updater. The ZIP includes both formats, `.smdh` launcher metadata,
credits, installation/recovery/region instructions and license notices.
Validation reports and `SHA256SUMS.txt` remain under the local `validation/`
subdirectory and are not uploaded as release assets. The `.elf` remains local.

The tool updates `distribution/Pet3DS.unistore`, writes the launcher `.smdh`
and the UniStore icon `.t3x` into `distribution/`, and retains the original QR
images byte-for-byte for this repository:

- `docs/images/fbi-qr.png`: a direct URL to the latest `Pet3DS.cia` for FBI.
- `docs/images/download-qr.png`: the Pet3DS UniStore URL for Universal-Updater.

Both QR URLs remain stable across releases. The UniStore downloads the
versioned 3DSX release asset, plus metadata/icon files from immutable source-tag
URLs. These service files need no separate user-facing release downloads.
Keep `Pet3DS.cia` as the CIA asset name so FBI's latest-download URL works.

Commit source, changelog and generated distribution files, then push the new
tag before advancing `main`. This exposes the immutable metadata/icon URLs
while the old UniStore remains available on `main`. Upload the twelve root
files to a draft release. Include both QR images directly in its notes. Verify
uploaded hashes, publish as latest, then push `main` so the UniStore switches
to downloads that are already public. Verify the old CIA QR redirect and the
bare UniStore QR URL after publishing.

The Pet3DS code license is GPL-3.0-only. Preserve third-party credits and asset
terms in every release; they are separate from the code license.
