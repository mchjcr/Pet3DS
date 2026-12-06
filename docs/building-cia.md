# Building an installable CIA

The CIA uses the same `Pet3DS-UI.elf` and RomFS as the `.3dsx`. Its HOME icon,
banner, service permissions, and SD installation metadata are added by the
packaging tool. The pet engine and installer remain the shared production code.

## Tools

In addition to the standard devkitPro and Python dependencies, install
[makerom](https://github.com/3DSGuy/Project_CTR),
[bannertool](https://github.com/diasurgical/bannertool), and
[ctrtool](https://github.com/3DSGuy/Project_CTR) for package inspection.

On macOS ARM64, macOS x86_64, and Linux x86_64:

```sh
.venv/bin/python tools/setup_cia_tools.py
```

This installs makerom 0.19.0 and ctrtool 1.3.0 from official release archives,
and builds bannertool 1.2.0 from pinned commit
`16d8c5a0ce02a5e06e64ab42275132fca57c04a2` with the host C/C++ compiler. The
portable source build also works on Apple Silicon, which the original
bannertool build system predates. Downloads, sources, and tool binaries stay
in the ignored `build/cia-tools/` directory. A provenance manifest records
archive URLs, hashes, and the bannertool source revision.

Other platforms can install the tools manually. Put them on PATH or set
`MAKEROM`, `BANNERTOOL`, and `CTRTOOL` to their executable paths. These environment
variables also override the local tools. The setup helper requires Git and
native `cc` and `c++` compilers.

## Build and inspect

Supply the original HOME and extension resources as described in the README.
Then run:

```sh
make cia
.venv/bin/python tools/check_cia.py
```

`make` builds the `.3dsx`; `make cia` builds it and creates `Pet3DS.cia`.
The version is read from `include/app_version.h`. Development builds currently
show `1.0.5-dev` in the app and launcher descriptions, with numeric CIA metadata
`1.0.5`. Before a public release, set the final label in that header and rebuild
both formats. Packaging rejects a stale executable or a mismatched `--version`.
For packaging an already current build:

```sh
.venv/bin/python tools/build_cia.py
```

CIA versions support major and minor values from 0 to 63 and micro values from
0 to 15. Each release must use a matching version in its CIA metadata. Temporary
banner, icon, and package files are generated under `build/cia/`. The HOME banner
is loaded from `assets/cia/banner.png`, a 256×128 pixel garden scene using the
catalogue's cat, fox and dog sprites. It retains silent audio.

The image is a regular editable asset; packaging does not redraw it. To
regenerate the pixel-art composition from prepared catalogue resources, run:

```sh
.venv/bin/python tools/build_cia_banner.py
```

This updates `assets/cia/banner.png` and an enlarged preview at
`build/cia-banner-preview.png`. The generator uses the existing pet artwork
without filtering its pixels. The title and backgrounds are drawn at the
banner's native resolution. A CIA rebuild embeds the updated image; the
application's screens use their existing resources.

The shared application icon is `icon.png` (48×48). CIA packaging, Homebrew
Launcher metadata, app thumbnails and UniStore artwork all use this same image.
The optional authoring command regenerates its fox portrait on a native pixel grid:

```sh
.venv/bin/python tools/build_app_icon.py
```

Its enlarged preview is saved to `build/app-icon-preview.png`. After editing
the icon, run `make cia` to update the CIA and 3DSX metadata together.

The application title ID is `000400000F37D300`, configured through UniqueId
`0xF37D3` in `assets/cia/Pet3DS.rsf`. Keep it stable for updates. The CIA installs
to the SD card and uses the existing `/3ds/Pet3DS/` configuration directory.

The RSF grants direct SD read/write access and the services needed by the
current app: APT, graphics, HID, configuration, power management, filesystem,
and `am:u` for the HOME version query. It requests a 256 KiB stack and the
normal application memory layout. It does not request access to NAND archives;
HOME version information is obtained through AM.

The checker verifies CIA/NCCH content hashes, the RomFS integrity tree, every
embedded resource against its build input, the decompressed executable against
all ELF load segments, the title ID, SD permissions, service list, icon, banner,
main thread priority, and stack size. Its report is `build/cia/validation.json`.
Homebrew uses test signatures, so installation and execution require Luma3DS.
Content integrity checks are separate from Nintendo signature validation.

The released v1.0.1 CIA was confirmed on hardware by mchjcr on December 4, 2026:
fresh FBI installation, launch from HOME, Apply, and pets visible after restart.
The evidence is recorded in `assets/cia/hardware-validation.json` with the tested
file's SHA-256. Build and inspection reports mark hardware validation as
`confirmed` only when the version and hash match that record. Other builds use
`not_recorded` until their own console test is recorded. Package inspection and
user-confirmed console testing are reported separately.
