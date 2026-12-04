# Changelog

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
