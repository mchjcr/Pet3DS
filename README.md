# Pet3DS

[![Latest release](https://img.shields.io/github/v/release/mchjcr/Pet3DS)](https://github.com/mchjcr/Pet3DS/releases/latest)
[![License: GPL-3.0](https://img.shields.io/badge/code-GPL--3.0-blue.svg)](LICENSE)

Animated pets and characters for the Nintendo 3DS HOME Menu. Choose and preview
up to three pets across both screens, then tap **Apply** to install them. 
CIA and 3DSX include the same engine and share your saved selection.

The current release, **v1.0.10**, includes **61 species, 139 variants and
940 animation choices**: VS Code Pets, Pokemon, Golden Sun Djinns, Hatsune Miku,
Kirby, Mario, Sonic, Zelda, Digimon, Doki Doki RPG, Hinata, Sailor Moon,
aquarium decorations and kawaii food. Doki Doki RPG offers Monika, Sayori,
Natsuki, Yuri and MC with twelve actions each. Hinata and transformed Sailor
Moon have five actions with directional walking. Miku retains Miku'n POP,
Retro and Shimeji styles.
Moving pets support automatic behavior, fixed animations and optional tilt
control. Cats, squirrels and Totoro can climb the left edge. The fish bowl
animates in place; coral and food stay stationary.

## Compatibility and requirements

- Old or New Nintendo 3DS, including XL models, with Luma3DS.
- FBI to install the CIA, or Homebrew Launcher to run the 3DSX.
- A supported HOME Menu version and Luma's **Enable game patching** setting.

| Region | HOME version | Pets | Battery percentage | Both together |
| --- | --- | --- | --- | --- |
| USA | 30720 | Yes | Yes | Yes |
| EUR / AUS | 29696 | Yes | Yes | No |
| JPN | 31745 | Yes | Yes | Yes |

KOR, CHN and TWN patches are not available. Pet3DS detects HOME's region and
checks its version before applying. See [regional title IDs and limitations](docs/regions.md).

Luma **13.0–13.5** is reviewed for configuration detection and HOME reload.
On supported SD configurations, Pet3DS can ask to enable game patching and keep
a backup; other configurations use manual instructions. Unsupported runtime
versions use console restarts. See [Luma and HOME reload](docs/luma-home-reload.md).

USA pet operation has been confirmed on Old and New 3DS. Development tests also
confirmed CIA/3DSX self-updates and v1.0.8 CIA pet-only reload on Luma 13.5.
EUR/JPN console tests and other remaining checks are listed in
[validation status](docs/validation.md#hardware-status).

## Download and install

Get the compiled files from [the latest release](https://github.com/mchjcr/Pet3DS/releases/latest).
Choose either format:

| CIA — open from HOME | 3DSX — open from Homebrew Launcher |
| --- | --- |
| In FBI, open **Remote Install → Scan QR Code** | In Universal-Updater, open **Settings → Select UniStore**, then press **Y** to add the store |
| ![FBI installation QR](docs/images/fbi-qr.png) | ![Universal-Updater store QR](docs/images/download-qr.png) |
| [Download Pet3DS.cia](https://github.com/mchjcr/Pet3DS/releases/latest/download/Pet3DS.cia) | [Pet3DS UniStore](distribution/Pet3DS.unistore) |

You can also extract the release ZIP to the SD root. Follow the
[installation guide](docs/installation.md) for SD paths and first-time setup.

## Use Pet3DS

1. In **Catalog**, choose a pet, configure its style, screen, size and behavior,
   then tap **Add**. In **My pets**, tap a card to edit or delete it.
2. Open **HOME** to configure pets, battery percentage and region.
3. Tap **Apply**. Use **Restart console** for the first engine installation or
   upgrade. Later pet-only changes offer **Return to HOME** on reviewed Luma versions.

**Save** keeps your selection without applying it. **Stock** restores the
original HOME Menu and requires a console restart; your selection is kept.
Battery-code changes also require a restart. **START** lets you save or discard
changes before exiting. Save first when using **HOME → Close**.

![Desktop preview of the Pet3DS interface](docs/images/ui-preview.png)

The preview above uses an approximate desktop font. The console uses its system
font. See [controls, behavior and configuration](docs/usage.md).

## Updates and recovery

Starting with v1.0.8, Pet3DS checks for stable updates when Wi-Fi is connected.
You can also use **HOME → Updates**. It asks before installing and verifies
HTTPS certificates, file sizes and SHA-256 hashes. Older versions need one
manual update to obtain this feature. Keep `/3ds/Pet3DS/` to preserve settings.
Starting with v1.0.9, updates prefer LZ4 HC compressed downloads and keep only
one HOME patch backup per region after completed operations. The installed
artwork remains unchanged. See [updating CIA and 3DSX](docs/updates.md).

If the app opens after a problem, use **Stock** and restart. If HOME cannot
start, hold **SELECT** at boot and disable **Enable game patching**. Follow the
[recovery guide](docs/troubleshooting.md) before removing the active patch or
re-enabling patching. Uninstalling the app does not remove its HOME patch.

## Development

- [Build from source](docs/building.md) · [CIA packaging](docs/building-cia.md)
- [Validation and hardware status](docs/validation.md) · [Prepare a release](docs/publishing.md)
- [HOME engine and installer](docs/home-integration.md) · [Updater architecture](docs/updater-development.md)
- [Character artwork and behavior](docs/characters.md) · [Animation coverage](docs/animation-coverage.md)
- [Changelog](CHANGELOG.md)

## License and credits

Copyright (c) 2026 mchjcr. Pet3DS source code is **GPL-3.0-only**; see [LICENSE](LICENSE).
Upstream VS Code Pets code remains MIT licensed. Third-party artwork and Nintendo
resources retain their owners' terms. See [third-party notices](THIRD_PARTY_NOTICES.md),
[VS Code Pets artist credits](assets/vscode-pets/CREDITS.md) and
[additional character credits](assets/characters/CREDITS.md).
Releases include `PET-CREDITS.txt`.
