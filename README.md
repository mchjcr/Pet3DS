# Pet3DS

[![Latest release](https://img.shields.io/github/v/release/mchjcr/Pet3DS)](https://github.com/mchjcr/Pet3DS/releases/latest)
[![License: GPL-3.0](https://img.shields.io/badge/code-GPL--3.0-blue.svg)](LICENSE)

Add animated [VS Code Pets](https://github.com/tonybaloney/vscode-pets) to the
HOME Menu of USA-region Nintendo 3DS systems, including Old and New models in
standard and XL sizes. Choose and preview your pets in the graphical
app, then tap **Apply** to install the engine and HOME patch automatically.
Restart the console to see your selection.

Pet3DS includes 27 species, 95 variants, and 732 animations from VS Code Pets
1.37.0. Place up to three pets across both screens, choose a color and size, and
use automatic behavior or a fixed animation. Cats, squirrels, and Totoro can
climb the left edge. Moving pets can respond to console tilt, and pets with a
swipe animation occasionally perform it during their natural sequence.

## Compatibility and requirements

- USA-region Nintendo 3DS with Luma3DS; target models are listed below.
- FBI for the CIA format, or Homebrew Launcher for the 3DSX format.
- HOME USA title `0004003000008F02`, version `30720`.
- **Enable game patching** enabled in Luma's configuration.

The app checks the HOME version before applying the patch. Other regions and
versions require their own profiles.

| Family | Target models |
| --- | --- |
| Old 3DS | Nintendo 3DS, Nintendo 3DS XL |
| New 3DS | New Nintendo 3DS, New Nintendo 3DS XL |

**New 3DS hardware has been tested. Old 3DS compatibility is expected from the
matching HOME code and resources, and still needs a console test.** The
[Old 3DS update report](https://yls8.mtheall.com/ninupdates/titlelist.php?date=2023-05-23_00-00-33&sys=ctr&reg=E&tid=0004003000008F02)
and [New 3DS update report](https://yls8.mtheall.com/ninupdates/titlelist.php?date=2023-05-23_00-00-41&sys=ktr&reg=E&tid=0004003000008F02)
list the same USA HOME title and version; their ExeFS and RomFS hashes also
match. The app uses the 268 MHz CPU setting and Legacy memory mode.

Standard and XL screens use the same pixel coordinates: 400×240 for the upper
screen per eye and 320×240 for the lower screen. XL changes the physical screen
size, so pet positions and edge alignment stay the same.

## Download

Get both compiled formats from [Releases](https://github.com/mchjcr/Pet3DS/releases/latest).
Both include the same engine and resources and use the same saved selection.

| Format | Installation | Launch |
| --- | --- | --- |
| **CIA** | FBI: direct QR or install `Pet3DS.cia` from the SD card | Pet3DS icon in HOME |
| **3DSX** | Universal-Updater or copy `.3dsx` and `.smdh` files to the SD card | Homebrew Launcher |

### CIA: install directly with FBI

Open **FBI → Remote Install → Scan QR Code**, scan this code, and confirm.
Exit FBI and open **Pet3DS** from HOME. Homebrew Launcher is not required for
this format.

![Install Pet3DS CIA directly with FBI](docs/images/fbi-qr.png)

[Direct CIA download](https://github.com/mchjcr/Pet3DS/releases/latest/download/Pet3DS.cia)

**CIA hardware confirmed:** on December 4, 2026, mchjcr installed v1.0.1 through
FBI after removing the previous app and patch, launched it from HOME, completed
Apply, and confirmed that the pets appeared after restarting the console.

### 3DSX: Homebrew Launcher

Open **Universal-Updater → Settings → Select UniStore**, press **Y** or tap the
QR/add button, and scan this code. Select the Pet3DS store and choose
**Install Pet3DS (.3dsx)**. Open Pet3DS in Homebrew Launcher.

![Download Pet3DS using Universal-Updater](docs/images/download-qr.png)

[Installation instructions](docs/installation.md) ·
[Universal-Updater](https://universal-team.net/projects/universal-updater) ·
[Pet3DS UniStore](distribution/Pet3DS.unistore)

Alternatively, extract the release ZIP to the SD card root. It contains the CIA
under `/cias/` and the Homebrew Launcher files under `/3ds/Pet3DS-UI/`. Choose
the format you prefer; you do not need to install both. FBI installs the app;
**Apply** inside Pet3DS installs the HOME pet engine and patch.

## Using the app

In **Catalog**, choose a species, configure its color, screen, behavior, and
size, then tap **Add**. In **My pets**, tap a card to edit it. **Done** confirms
changes; **Cancel** or B returns without keeping editor changes. **Delete**
removes the selected pet. Arrows and horizontal swipes change pages.

**Save** writes your selection to the SD card. **Apply** saves it and generates
the HOME patch and resources. **Stock** backs up the active patch and restores
the original HOME Menu. Restart after Apply or Stock. Applying an empty list
also restores stock. Stock keeps your selection so you can apply it again later.
When exiting with unsaved changes, choose to save, discard, or return to editing.

The top screen shows an animated preview. **Top** and **Bottom** choose which
screen's pets are shown; while editing or browsing the catalog, the preview
shows the pet being configured. The interface uses the 3DS system font.

Use **START** to exit with the app's save/discard prompt. You can also press
**HOME → Close**; save your changes first, since system closure does not show
the app's exit prompt. Version v1.0.2 corrects the shutdown wait that could leave
v1.0.1 stuck on **Closing software**. The new close path passed the desktop
regression and still needs console confirmation.

The following image is a desktop rendering of the production UI with an
approximate font:

![Pet3DS interface preview](docs/images/ui-preview.png)

| Control | Action |
| --- | --- |
| D-pad, A | Navigate cards and select a pet |
| L, R | Change page; change color in the editor |
| Left, Right in the editor | Change color in automatic mode; change animation in fixed mode |
| Up, Down in the editor | Choose top or bottom screen |
| X in the editor | Toggle tilt |
| Y in the editor | Change size |
| SELECT | Save |
| B | Back or cancel |
| START | Exit |
| ZR in My pets | Apply |
| ZL in My pets | Restore stock |
| A, X, B in the exit prompt | Save and exit, discard and exit, or return |

In automatic mode, **Tilt** lets moving pets run toward the side you tilt the
console toward. It is enabled by default. Level the console or turn Tilt off to
see the natural sequence. Climbing, wall states, dropping, and landing retain
their behavior. At an edge, natural transitions take priority, and continued
tilt toward that wall is ignored until you level the console or change sides.
Fixed animations play without tilt control.

Hold the console comfortably when opening the app or starting HOME to calibrate
neutral. Filtering and a dead zone prevent small vibrations from triggering
movement. If recent sensor samples are unavailable, pets continue their natural
movement while the sensor is reactivated. HOME touch input works normally.
Pets align to visible frame pixels so transparent padding does not leave gaps
at the screen edges.

## Configuration and recovery

Configuration is stored at `/3ds/Pet3DS/pets.cfg`. Version 3 includes species,
variant, fixed animation, size, mode, screen, and tilt. Versions 1 and 2 are
loaded with tilt enabled by default. Version 1 pets load in automatic mode on
the bottom screen. Keep `/3ds/Pet3DS/` when updating the app.

Apply backs up the active title directory to
`/luma/backups/Pet3DS/<operation-id>/0004003000008F02/`, generates and verifies
new files, then activates them by renaming the directory. The journal at
`/3ds/Pet3DS/home-operation.bin` allows interrupted operations to be recovered
when the app is opened again. Generated files are `code.ips`,
`romfs/launcher_LZ.bin`, `PET-CREDITS.txt`, and `PET3DS.id`.

Updating the app does not replace the active HOME patch until you tap Apply.
To check Luma's game patching setting, hold SELECT at startup, enable it, and
press START to save.

### Disable pets after a crash

If the app opens, tap **Stock** and restart. If HOME crashes before you can open
the app, turn the console off, hold **SELECT** at startup, uncheck **Enable game
patching**, and press **START**. This disables loading the Pet3DS patch, along
with patches for other titles.

To remove only the active HOME patch, move `/luma/titles/0004003000008F02/` to a
backup outside `/luma/titles/`. Also move any pending
`/3ds/Pet3DS/home-operation.bin` before reopening Pet3DS, since automatic recovery
can restore an old patch. Keep your selection and existing backups. Uninstalling
the CIA does not remove the HOME patch. See the
[full recovery procedure](docs/troubleshooting.md), including when to re-enable
game patching.

## Building

Install devkitARM, libctru, citro2d, citro3d, and tex3ds through devkitPro. Supply
compatible original HOME resources at `assets/home-original/code.bin` and
`assets/home-original/launcher_LZ.bin`. The generator checks their SHA-256 hashes.
These original files are not included in the source repository.

Import assets from a local installation of VS Code Pets 1.37.0, then build:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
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
make cia CIA_VERSION=1.0.2
.venv/bin/python tools/check_cia.py
```

The CIA packages the same ELF and RomFS with HOME metadata and permissions for
SD access and the existing HOME version query. See [Building a CIA](docs/building-cia.md)
for tool overrides, title ID, and package validation details.

## Validation

```sh
.venv/bin/python tools/check_home_install.py
.venv/bin/python tools/check_home_native.py
.venv/bin/python tools/check_ui.py
.venv/bin/python tools/check_ui_shutdown.py
.venv/bin/python tools/check_ui_texture.py
.venv/bin/python tools/check_native_atlas.py
.venv/bin/python tools/audit_animations.py
.venv/bin/python tools/check_cia.py
```

Installer tests run production C code with AddressSanitizer and
UndefinedBehaviorSanitizer. They cover all 732 fixed animation selections,
95 variant profiles, older configurations, three pets across both screens,
stock panels, backups, restoration, and interrupted-operation recovery. ARM
tests run the generated package and check state transitions, climbing, texture
coordinates, drawing arguments, registers, the stack, and HOME touch independence.
UI checks cover editing, cancellation, limits, pagination, unsaved exits, and
matching drawn controls to touch regions. Desktop UI previews are generated in
`build/ui-preview/`.
The shutdown regression runs the production graphics cleanup with VBlank
disabled, checks GPU completion before resource release, and covers START,
partial initialization, and repeated cleanup.
CIA checks compare the embedded executable and all 927 RomFS resources with the
build inputs and inspect content hashes, SD permissions, services, and metadata.
The released v1.0.1 CIA also passed a user-confirmed console test: FBI
installation, launch from HOME, Apply, and pets visible after restart. The
[hardware record](assets/cia/hardware-validation.json) is tied to the tested
file's SHA-256 so different builds do not inherit that confirmation.

The initial single-dog patch was confirmed on hardware on December 3, 2026.
A later three-pet selection was confirmed working after atlas compaction.
The CIA workflow and English interface were confirmed on December 4, 2026.
The ×2 size and tilt control still need dedicated hardware testing.
Detailed development results and crash analysis are in
[HOME integration](docs/home-integration.md).

## Documentation

- [Installation and console QR download](docs/installation.md)
- [Disabling pets and recovering from crashes](docs/troubleshooting.md)
- [HOME engine and installer](docs/home-integration.md)
- [Animation coverage](docs/animation-coverage.md)
- [Recording a console demonstration](docs/video-demo.md)
- [Preparing a release](docs/publishing.md)
- [Building and inspecting the CIA](docs/building-cia.md)
- [Changelog](CHANGELOG.md)

## License and credits

Copyright (c) 2026 mchjcr. Pet3DS's own source code is licensed under
**GPL-3.0-only**; see [LICENSE](LICENSE).
Upstream VS Code Pets code remains MIT licensed. Third-party sprites and
Nintendo resources retain their owners' terms and are not covered by Pet3DS's
code license. See [third-party notices](THIRD_PARTY_NOTICES.md),
[artist credits](assets/vscode-pets/CREDITS.md), and individual asset licenses.
Releases include `PET-CREDITS.txt`.
