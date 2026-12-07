# Pet3DS

[![Latest release](https://img.shields.io/github/v/release/mchjcr/Pet3DS)](https://github.com/mchjcr/Pet3DS/releases/latest)
[![License: GPL-3.0](https://img.shields.io/badge/code-GPL--3.0-blue.svg)](LICENSE)

Add animated pets and characters to the HOME Menu of USA, EUR and JPN Nintendo
3DS systems, including Old and New models in standard and XL sizes. Choose and
preview your selection in the graphical app, then tap **Apply** to install the
engine and HOME patch.

The current release is **v1.0.8**. CIA and 3DSX share the same engine, resources
and saved selection. The catalogue contains **58 species, 132 variants and
870 animation choices**:

- The original [VS Code Pets](https://github.com/tonybaloney/vscode-pets) collection.
- Four Golden Sun Djinn elements, fourteen Pokemon, Hatsune Miku in three styles,
  and characters from Kirby, Sonic, Mario, Zelda and Digimon.
- Aquarium and kawaii food decorations: a fish bowl with an in-place swimming
  animation, pink/gray coral, a cupcake and a sweet bun. Coral and food remain
  stationary.

Place up to three pets across both screens, choose a color/style and size, and
use automatic behavior or a fixed animation. Cats, squirrels and Totoro can
climb the left edge. Moving pets can respond to console tilt, and pets with a
swipe animation occasionally perform it during their natural sequence.
See [additional characters and artwork credits](docs/characters.md).

Version 1.0.8 also includes **in-app updates**, Luma game-patching detection and
**Return to HOME** for later pet-only changes on reviewed Luma versions.
Installing or changing HOME code requires **Restart console** first.
See [in-app updates](docs/updates.md) and [HOME reload](docs/luma-home-reload.md).

## Compatibility and requirements

- USA, EUR or JPN Nintendo 3DS with Luma3DS; target models are listed below.
- FBI for the CIA format, or Homebrew Launcher for the 3DSX format.
- A supported HOME title and version from the table below.
- **Enable game patching** enabled in Luma's configuration. On supported Luma
  SD configurations, Pet3DS asks before enabling it and keeps a backup.

The app detects the running HOME through APT, with an installed-title fallback,
and checks its version before applying. **HOME settings** also offers a manual
region choice; a choice that conflicts with the detected HOME is rejected.

| Region | HOME title | Version | Pets | Battery percentage | Combined |
| --- | --- | --- | --- | --- | --- |
| USA | `0004003000008F02` | 30720 | Yes | Yes | Yes |
| EUR | `0004003000009802` | 29696 | Yes | Yes | Choose one |
| JPN | `0004003000008202` | 31745 | Yes | Yes | Yes |

EUR has insufficient executable padding for both engines together. Applying
both is blocked before replacing the active patch. KOR, CHN and TWN titles are
recognized for region selection/restoration, but patch profiles are unavailable.
Regional builds pass desktop/ARM checks. The v1.0.8 development CIA test
confirmed USA pet rendering and pet-only resource reload with battery enabled
on Luma 13.5. Separate EUR/JPN hardware tests remain pending.

Luma **13.0–13.5** is reviewed for runtime detection and HOME reload. Other
versions retain the console-restart workflow; unsupported configuration formats
use manual instructions for enabling game patching.

KOR, CHN and TWN are in preparation: region recognition is implemented, while
their pet/battery profiles and hardware tests remain pending. EUR's combined
mode also remains pending. See [region availability and progress](docs/regions.md)
for every title, available features and remaining work. AUS uses the EUR HOME profile.

| Family | Target models |
| --- | --- |
| Old 3DS | Nintendo 3DS, Nintendo 3DS XL |
| New 3DS | New Nintendo 3DS, New Nintendo 3DS XL |

**Tested on New 3DS and Escorpion73849’s Old 3DS (o3DS).** The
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

## Updating an existing installation

In v1.0.8, Pet3DS checks for newer stable GitHub releases shortly after opening
when Wi-Fi is connected. You can also open **HOME → Updates** and choose
**Check updates**. Installation requires confirmation and verifies HTTPS
certificates, download sizes and SHA-256 hashes. Set the console date correctly
for certificate validation. Progress shows percentage and
transferred MiB; **B** cancels a check or download.

- **CIA:** choose **Restart Pet3DS** after installation to open the updated app.
- **3DSX:** choose **Close Pet3DS**, then reopen it from Homebrew Launcher.
  The updater replaces the executable and SMDH metadata and retains a launchable
  `*.previous.3dsx` backup beside the app.

Versions before v1.0.8 need one manual update through FBI, Universal-Updater or
the release files to obtain the updater. Keep `/3ds/Pet3DS/`: pet selections and
HOME settings are preserved. Updating the app keeps the active HOME patch;
**Apply** installs the engine/resources included in the new app when needed.
See [update instructions and recovery](docs/updates.md).

## Using the app

In **Catalog**, choose a species, configure its color, screen, behavior, and
size, then tap **Add**. In **My pets**, tap a card to edit it. **Done** confirms
changes; **Cancel** or B returns without keeping editor changes. **Delete**
removes the selected pet. Arrows and horizontal swipes change pages.

The app version is shown beside **Pet3DS** in the top-screen header and in
the launcher description. Local development builds include a `-dev` suffix.

Open **HOME** for **Battery percentage**, **Pets in HOME**, and **Region**.
Battery percentage replaces the date in the top-screen HUD, using
[R-YaTian's battery patch](https://github.com/R-YaTian/3ds-battery-patches).
It can be applied with an empty pet list or with **Pets in HOME: Off**. For EUR,
turn off either pets or battery. Battery changes take effect after **Apply** and
a console restart.
Turn battery off and Apply to return to the original HUD while keeping pets.

**Save** writes your selection and HOME settings to the SD card. **Apply** saves
them and generates the HOME patch and resources. **Stock** backs up the active
patch and restores the original HOME Menu. Follow **Restart console** for the
first engine installation/upgrade or other
HOME code changes. After that restart, pet-only changes can use **Return to HOME**
on reviewed Luma versions. Stock requires a console restart. Applying an empty list
restores stock when battery is off. Stock keeps your selection and settings so
you can apply them again later.
When exiting with unsaved changes, choose to save, discard, or return to editing.

The top screen shows an animated preview. **Top** and **Bottom** choose which
screen's pets are shown; while editing or browsing the catalog, the preview
shows the pet being configured. The interface uses the 3DS system font.

Use **START** to exit with the app's save/discard prompt. You can also press
**HOME → Close**; save your changes first, since system closure does not show
the app's exit prompt.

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
| Y in Catalog, My pets or HOME settings | Open updates |
| X in Updates | Check for updates |
| B during an update check/download | Cancel |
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
HOME settings are saved separately at `/3ds/Pet3DS/home.cfg`; older installs
default to automatic region detection, pets enabled, and battery disabled.

Apply backs up the active title directory to
`/luma/backups/Pet3DS/<operation-id>/<HOME-title>/`, generates and verifies
new files, then activates them by renaming the directory. The journal at
`/3ds/Pet3DS/home-operation.bin` allows interrupted operations to be recovered
when the app is opened again. Generated files are `code.ips`,
`romfs/launcher_LZ.bin`, `PET-CREDITS.txt`, and `PET3DS.id`.
Battery adds `exheader.bin`, `romfs/hud_LZ.bin`, `romfs/font/Hud_JP.bcfnt`, and
`BATTERY-LICENSE.txt`. Battery-only installs omit `launcher_LZ.bin`.
Recovery reads the target title from the journal, independently of current settings.

Updating the app does not replace the active HOME patch until you tap Apply.
To check Luma's game patching setting, hold SELECT at startup, enable it, and
press START to save.

### Disable pets after a crash

If the app opens, tap **Stock** and restart. If HOME crashes before you can open
the app, turn the console off, hold **SELECT** at startup, uncheck **Enable game
patching**, and press **START**. This disables loading the Pet3DS patch, along
with patches for other titles.

To remove only the active HOME patch, move `/luma/titles/<HOME-title>/` to a
backup outside `/luma/titles/`. Also move any pending
`/3ds/Pet3DS/home-operation.bin` before reopening Pet3DS, since automatic recovery
can restore an old patch. Keep your selection and existing backups. Uninstalling
the CIA does not remove the HOME patch. See the
[full recovery procedure](docs/troubleshooting.md), including when to re-enable
game patching.

## Building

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
The build also downloads and compiles pinned Mbed TLS 3.6.5 locally for the
updater. See [updater dependencies](assets/update/README.md).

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
SD access and the existing HOME version query. See [Building a CIA](docs/building-cia.md)
for tool overrides, title ID, and package validation details.

## Validation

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
.venv/bin/python tools/check_updates.py
.venv/bin/python tools/check_update_feed.py
.venv/bin/python tools/check_update_auto.py
.venv/bin/python tools/check_update_worker.py
.venv/bin/python tools/check_update_install.py
.venv/bin/python tools/check_update_https.py
.venv/bin/python tools/check_update_socket.py
.venv/bin/python tools/check_update_stack.py
.venv/bin/python tools/check_luma.py
.venv/bin/python tools/check_home_reload.py
```

Installer tests run production C code with AddressSanitizer and
UndefinedBehaviorSanitizer. They cover all 870 fixed animation selections,
132 variant profiles, older configurations, three pets across both screens,
stock panels, backups, restoration, and interrupted-operation recovery. ARM
tests run the generated package and check state transitions, climbing, texture
coordinates, drawing arguments, registers, the stack, and HOME touch independence.
UI checks cover editing, cancellation, limits, pagination, unsaved exits, and
matching drawn controls to touch regions. Desktop UI previews are generated in
`build/ui-preview/`.
The shutdown regression runs the production graphics cleanup with VBlank
disabled, checks GPU completion before resource release, and covers START,
partial initialization, and repeated cleanup.
CIA checks compare the embedded executable and all packaged RomFS resources with the
build inputs and inspect content hashes, SD permissions, services, and metadata.
Updater checks cover release metadata, allowed download paths, HTTPS, background
workers, cancellation, file replacement, CIA installation and rollback. Luma
checks cover configuration detection, confirmation, minimal edits and backups.
ARM resource-reload checks verify that new pet profiles, animation mappings and
textures behave like a fresh launch without changing the loaded executable.

Hardware testing has confirmed USA pets on Old and New 3DS, the CIA/FBI
installation workflow, and CIA/3DSX self-update and reopening using development
test artifacts. The v1.0.8 development CIA engine activation and subsequent
pet-only HOME reload were confirmed on Luma 13.5. Hardware records identify the
specific tested artifacts; these confirmations do not imply that every release
binary or regional combination has been separately tested. See the
[CIA hardware record](assets/cia/hardware-validation.json) and
[3DSX updater hardware record](assets/update/3dsx-hardware-validation.json).

Separate EUR/JPN console tests, 3DSX HOME reload, enabling a disabled Luma
patching setting, update interruption scenarios, ×2 size and tilt still need
dedicated hardware coverage. Detailed development results and crash analysis
are in [HOME integration](docs/home-integration.md) and
[updater development notes](docs/updater-development.md).

## Documentation

- [Installation and console QR download](docs/installation.md)
- [In-app updates](docs/updates.md)
- [Luma configuration and HOME reload](docs/luma-home-reload.md)
- [Additional characters and sources](docs/characters.md)
- [Available regions and progress](docs/regions.md)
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
