# Preparing a release

Build and validate the app locally with the required original HOME files and
imported VS Code Pets resources. The source repository does not contain the
private build inputs.

```sh
make
.venv/bin/python tools/check_home_install.py
.venv/bin/python tools/check_home_native.py
.venv/bin/python tools/check_ui.py
.venv/bin/python -m pip install -r requirements-release.txt
.venv/bin/python tools/prepare_release.py --repository mchjcr/Pet3DS --version v1.0.0
```

Use a new version tag for each release. The packaging tool writes files to
`build/releases/<version>/`, generates `distribution/Pet3DS.unistore`, and updates
`docs/images/download-qr.png`. The output directory must not already exist.

The ZIP contains the `.3dsx`, `.smdh`, credits, installation instructions, and
license notices. The `.elf` is a local debugging artifact and is not distributed.
`SHA256SUMS.txt` lists the hashes of all downloadable assets. The UniStore points
to versioned release assets; its QR URL remains the same for future releases.

Commit the source, changelog, and generated UniStore before pushing the release
tag. Upload the files from the version's output directory to the GitHub release,
with release notes describing the final behavior and validation. Publish it as
the latest release after checking downloads. When publishing later versions,
update the store in the same release so Universal-Updater can discover them.

The Pet3DS code license is GPL-3.0-only. Preserve third-party credits and asset
terms in each release; they are separate from the code license.
