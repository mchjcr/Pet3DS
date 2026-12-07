# Building Pet3DS

Install devkitARM, libctru, citro2d, citro3d, and tex3ds through devkitPro. Supply
compatible original USA HOME resources at `assets/home-original/code.bin` and
`assets/home-original/launcher_LZ.bin`, with EUR/JPN equivalents in the `EUR/`
and `JPN/` subfolders. The generator checks their SHA-256 hashes against
`assets/home-profiles.json`.
These original files are not included in the source repository.

Create the Python environment before running the setup tools:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

To fetch and extract the exact originals from the public Nintendo CDN used by
[3DNUS](https://github.com/wyatt8740/3DNUS), run:

```sh
.venv/bin/python tools/setup_cia_tools.py
.venv/bin/python tools/fetch_home_originals.py --regions USA EUR JPN
```

This downloads only HOME and verifies decrypted content and extracted hashes.
It writes no console/NAND data. Battery resources are fetched from pinned r9
archives during the build, with SHA-256 verification; `bsdtar` or `7z` is required.
The build also downloads and compiles pinned Mbed TLS 3.6.5, zlib 1.4 and LZ4 1.10.0 locally
for the updater. See [updater dependencies](../assets/update/README.md).

Import assets from a local installation of VS Code Pets 1.37.0, then build:

```sh
.venv/bin/python tools/import_extension.py /path/to/tonybaloney.vscode-pets-1.37.0
make
```

The default output is `Pet3DS-UI.3dsx` with its `.smdh` metadata. The build embeds
the prepared HOME template, native engine, and pet resources. Public upstream
assets and behavior references in `assets/vscode-pets/` are pinned to commit
`c9ed4f736bda011f361e052e252b947928501d68`. Locally imported sprites, Nintendo
originals, build outputs, and generated RomFS files are excluded from Git.

To also generate `Pet3DS.cia`, install the CIA tools and build:

```sh
.venv/bin/python tools/setup_cia_tools.py
make cia
.venv/bin/python tools/check_cia.py
```

The CIA packages the same ELF and RomFS with HOME metadata and permissions for
SD access and the existing HOME version query. See [Building a CIA](building-cia.md)
for tool overrides, title ID, and package validation details.

For checks and release packaging, see [validation](validation.md) and
[preparing a release](publishing.md).
