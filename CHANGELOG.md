# Changelog

## v1.0.10 — December 7, 2026

- Add Doki Doki RPG with Monika, Sayori, Natsuki, Yuri and MC, each with twelve actions from Goldfang’s pixel-art sheets.
- Add Hinata (The Last) and transformed Sailor Moon (Usagi), with right-facing walking, running and front/back stepping poses.
- Expand the catalogue to 61 species, 139 variants and 940 animation choices; preserve previous saved selection keys.
- Show character names in the Doki Doki RPG selector and keep the collection together in the catalogue.
- Remove the green matte from Sailor Moon’s frontal poses, including background pockets enclosed by her hair, while preserving costume whites.
- Omit retired Miku 8-bit and Doki Doki Shimeji entries from saved configurations without losing remaining pets.
- Prune unused generated animation/profile files and accommodate the growing artist-credit file with a bounded installer limit.
- Bundle pinned image sources, attribution and the existing compressed/raw update formats for both CIA and 3DSX.

The user confirmed the local character candidate worked apart from the corrected Sailor Moon transparency issue. Host validation covers the corrected assets, saved selections, installer/recovery, USA/EUR/JPN ARM rendering and update paths. The final v1.0.10 binary has not been separately tested on hardware.

## v1.0.9 — December 6, 2026

- Prefer LZ4 HC compressed update downloads, retaining gzip and raw compatibility.
  Compression runs during release packaging; installed artwork and animations remain intact.
- Use 256 KiB read/decode/grouped-write buffers and preallocate the staged file.
  Draw update progress at 20 FPS while retaining frequent cancellation polling.
- Temporarily enable New 3DS CPU/L2 speedup and a core 2 worker, with default-core fallback.
- Verify compressed and original size/hash,
  and stream bounded decompression to SD before using the existing installer.
  Keep raw assets and the v1 manifest compatible with older update clients.
- Build pinned zlib 1.4 and LZ4 1.10.0 locally and retain their licenses in packages.
- Add a separate fixed gzip test feed and host corruption/cancellation/rollback checks.
- Keep only the latest HOME patch backup per region after successful Apply/Stock
  and completed activation/restoration recovery. Leave rollback backups untouched
  until recovery finishes, and never prune while an installation journal remains.
- Remove only recognized older backup directories and empty operation folders;
  preserve unrelated files and show a completion warning if cleanup cannot finish.

The isolated LZ4 3DSX update/install/reopen trial was confirmed by the user:
"Funcionó perfecto". Host checks cover both executable formats, integrity,
corruption, storage failures, cancellation and rollback. Exact console timings,
LZ4 CIA installation and interruption cases still need separate hardware tests.

## v1.0.8 — December 6, 2026


- Added CC0 fish-bowl, coral and kawaii food artwork with pinned sources and credits.
  The fish bowl retains nine original frames; coral/cupcake/sweet bun remain stationary.
- Added automatic stable-release checks, HOME → Updates, and explicit install confirmation.
- Added verified HTTPS downloads, bounded release metadata and size/SHA-256 checks.
- Added CIA title validation/SD replacement and 3DSX/metadata replacement with a launchable backup.
- Preserve pet/HOME settings and the active HOME patch across app updates.
- Release packaging generates the updater manifest and includes standalone SMDH metadata.
- Detect Luma game patching and ask before enabling it, preserving an original config backup.
- Offer returning to HOME with Anemone's reload notification after successful Apply/Stock on reviewed Luma versions.
- Store pet profiles in reloaded layouts so species, size and animation changes use new metadata with new textures.
- Ask to restart the console when HOME code changes; later pet-only edits can reload resources.
- Skip automatic checks without Wi-Fi and suppress automatic internet errors.
- Preserve download progress and use larger measured socket/SD/install buffers.

The 1.0.6 test artifacts' CIA and 3DSX self-updates are confirmed on the user's
console. The 1.0.8 development HOME reload test also passed on the user's console.
Disabled-setting Luma enablement and interruption cases have host checks;
additional hardware coverage remains pending.

## v1.0.5 — December 5, 2026

- Simplified release downloads to CIA, 3DSX, an SD ZIP, UniStore and the two unchanged QR images; validation reports remain local and notices are bundled.
- Expanded the development catalogue to 54 species, 127 variants and 865 animation choices, preserving all previous variant indices and saved selection keys.
- Added fourteen Pokemon, four Golden Sun Djinn elements, Kirby, Waddle Dee, Sonic, Tails, Knuckles, Yoshi, Mario, Luigi, Link, Agumon and Gabumon.
- Added three Hatsune Miku styles: Miku'n POP, Retro and Shimeji, with directional movement and their source sequences.
- Use directional overworld poses for Djinns, with quiet idle and adapted walking/running cycles; retain saved action IDs and support tilt-driven movement.
- Corrected Pokemon sprite orientation so walking and running face their movement in both app previews and HOME.
- Group the visible catalogue by original pets, Pokemon, Digimon and remaining themes; a display-to-variant mapping preserves saved indices and supports non-adjacent style entries.
- Show category labels on catalogue cards and generate thumbnail atlas dimensions for the renderer.
- Added pinned source downloads, character-specific animation labels, palette restoration, source credits and adaptation profiles for the existing HOME engine.
- Validate side-facing artwork for moving additions, mixed selections, both screens, tilt, config roundtrips and ARM rendering on USA/EUR/JPN.
- Redesigned the CIA's HOME banner with a pastel pixel-art garden, catalogue cat/fox/dog sprites, and a larger Pet3DS title.
- Made the banner an editable `assets/cia/banner.png` asset, with a reproducible authoring script and enlarged preview.
- Added a matching fox portrait icon shared by CIA, 3DSX, app thumbnails and future UniStore builds.
- Show the app version in the top-screen header, error screen and launcher descriptions; use `include/app_version.h` as the shared version source.
- Mark local development builds with `-dev` and reject CIA packaging when its requested version or executable differs from the shared version.

## v1.0.4 — December 5, 2026

- Check existing SD directories before attempting mkdir, accepting confirmed directories when the 3DS filesystem returns a native error value.
- Save HOME settings through a temporary file and backup, then rename into an absent destination.
- Share the same replacement/rollback routine with pets.cfg and load home.cfg.bak if the primary file is missing.
- Show the failing file, operation and POSIX/native FS error on Save/Apply failures.
- Added regression fixtures for FAT destination collisions, native directory errors, repeated saves, disk-full/write failures and rollback.

CIA saving was confirmed by mchjcr on December 5, 2026 for the FTP-uploaded
candidate, with its hash recorded in `assets/cia/hardware-validation.json`.
The 3DSX was reproduced byte-for-byte from the same ELF/resources and includes
the same storage corrections. Apply and 3DSX saving still need console confirmation.
v1.0.3 is superseded by this corrected release. Existing QR destinations remain unchanged.

## v1.0.3 — December 5, 2026

- Added persistent HOME settings for battery percentage, pets, and automatic/manual region selection.
- Integrated pinned R-YaTian r9 battery HUD patches for USA/EUR/JPN; percentage replaces the date.
- Corrected the battery payload's negative syscall error fallback to preserve cached readings.
- Added verified HOME pet engines for EUR 29696 and JPN 31745, alongside USA 30720.
- Supported combined pets/battery for USA and JPN; EUR requires choosing one because executable padding is insufficient.
- Detect the running HOME via APT and validate installed title/version before applying manual choices.
- Made backups, Stock, rollback and interrupted-operation recovery target the correct regional title.
- Added a HOME-only downloader/extractor using the same public CDN as 3DNUS.
- Added regional installer, detection, battery IPC and ARM execution checks.
- Documented available regions, pending profiles, and the EUR combined-mode limitation.
- Preserved the existing FBI and Universal-Updater QR destinations.

The new battery and regional combinations still require console validation.

## v1.0.2 — December 4, 2026

- Fixed app shutdown waiting for VBlank after HOME → Close suspends the renderer.
- Drain the GPU queue before freeing textures, render targets, and Citro2D buffers.
- Made graphics cleanup safe to call repeatedly and after partial initialization.
- Added a regression check for HOME Close without VBlank, START exit, and cleanup ordering.

The regression reproduces the old hang and passes with the updated cleanup.
The HOME → Close fix still needs confirmation on a console, for CIA and 3DSX.
The existing v1.0.1 hardware record covers installation, launch, Apply, and pets in HOME.

## v1.0.1 — December 4, 2026

- Added an installable `Pet3DS.cia` alongside the Homebrew Launcher format.
- Added `make cia`, versioned HOME metadata, SD access, and AM title-query permissions.
- Added pinned tool setup and CIA inspection of code, all 927 resources, hashes, and permissions.
- Added a direct FBI QR pointing to the latest CIA download.
- Documented CIA/FBI and 3DSX/Universal-Updater installation separately.
- Included both formats and the CIA validation report in release packaging.
- Documented Stock restoration and manual crash recovery, including Luma settings and pending journals.

CIA v1.0.1 was confirmed on hardware by mchjcr on December 4, 2026: fresh FBI
installation, launch from HOME, Apply, and pets visible after restarting.
The pet engine and app code are shared with the existing 3DSX build.

## v1.0.0 — December 4, 2026

- First public release with an English graphical interface and documentation.
- 27 species, 95 variants, and 732 animations from VS Code Pets 1.37.0.
- Up to three pets across the top and bottom HOME screens, in two sizes.
- Automatic species behavior, fixed animations, spontaneous swipes, and tilt control.
- Animated preview, pet editor, saving, automatic HOME installation, and stock restoration.
- Per-layout engine state and compacted atlases to reduce HOME memory usage.
- Backups and recovery for interrupted installation operations.
- Universal-Updater store and QR download, SD card ZIP, and SHA-256 checksums.

Requires New Nintendo 3DS with Luma3DS and HOME USA version 30720.
Desktop and ARM checks pass. A three-pet selection has been confirmed on hardware;
At this release, ×2 size, tilt, and the English interface still needed dedicated
hardware testing. The later CIA workflow confirmation is recorded under v1.0.1.
