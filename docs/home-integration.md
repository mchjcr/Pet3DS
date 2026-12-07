# HOME engine and installation

Pet3DS prepares a regional `code.ips` engine and HOME layout resources, then
writes them to the SD card when the user chooses **Apply**. Luma loads the code
and resource overrides when HOME starts. The original menu panels remain in
place; Pet3DS adds three pet panels to each of the two supported layouts.

## Profiles and engine

`assets/home-profiles.json` pins the supported title IDs, versions, original
SHA-256 hashes and native function addresses. The build checks those originals;
the app detects HOME through APT, with an AM installed-title fallback, and
validates the selected region/version before applying. See [regions](regions.md).

`tools/build_home_support.py` compiles `home_multi_hook.s`, `home_native.c` and
`behavior.c` into verified executable padding. The draw hook preserves native
drawing arguments, registers and stack alignment. Constants occupy checked
rodata padding. Nintendo's BSS remains untouched.

The v2 engine reads selection settings and pet profiles from each layout's
invisible `N_PetRuntime` panel. Its `usd1` extension contains a 4,280-byte
`HomeData` structure, following a 40-byte resource header. The engine validates
that size before accessing the data. Position, state, timers, direction,
durations, alpha bounds and tilt state belong to the layout, rather than HOME's
BSS or a code-patched selection table. See `include/home_profile.h` for the ABI.

Pet-only changes replace profiles, frame mappings and textures together while
leaving `code.ips` unchanged. This allows resource reload after the initial
engine restart. Engine upgrades, battery-code changes and Stock restoration
require a console restart. See [Luma configuration and reload](luma-home-reload.md).

## Behavior and textures

The preview and HOME engine share `behavior.c`. Variant profiles preserve source
state transitions, including repeated destinations and climbing probabilities.
Spontaneous swipes are added only where they fit without changing climbing
choices. Fixed mode repeats the selected source animation. Ball throwing,
physics and interactions between pets are not implemented.

Visible alpha bounds align pets with screen edges despite transparent frame
padding. Tilt uses filtered accelerometer samples, a neutral calibration and a
dead zone. It steers moving automatic pets, preserves climbing/falling states,
and yields to natural transitions at walls. Fixed animations and stationary
decorations do not move under tilt. See [usage](usage.md) and
[animation coverage](animation-coverage.md).

HOME atlases use RGBA5551 BCLIM with Morton tiles and vertically inverted
storage. Identical frames share cells while retaining logical frame counts and
timings. Duration entries encode 10 ms units in their low byte and the atlas
cell in the high byte. Each screen references only its selected textures;
repeated variants share an atlas and empty panels use small transparent images.
The installer rebuilds DARC offsets and streams LZ11 compression.

## Installation and recovery

Apply saves settings, stages and verifies the new title directory, journals the
operation, backs up the active directory and activates the staged files by
rename. Startup recovery uses the title recorded in the journal independently
of the current region setting. Stock moves the patch out of Luma's loading path
and retains the saved selection. Paths are listed in [configuration](usage.md#configuration-and-recovery).
For manual cleanup, follow [recovery](troubleshooting.md).

Starting with **1.0.9-dev**, completed Apply/Stock and activation/restoration
recovery retain one latest backup per region. The current operation's backup
takes priority for its region. Pruning follows successful journal removal;
rollback recovery does not prune. Only canonical numeric operation folders and
known HOME-title directories are eligible. A cleanup failure leaves the active
patch and latest backup intact and is reported without treating Apply as failed.
The stable v1.0.8 release retains its previous cumulative-backup behavior.

The optional battery patch uses pinned R-YaTian r9 resources and grants MCU
service access through a regional exheader. IPS hooks/padding are validated
before merging. USA/JPN support pets and battery together; EUR lacks enough
executable padding. A nonpositive syscall result falls back to the cached
percentage. Battery-only installations omit the pet launcher override.

## Regression checks

Current tests protect against the earlier BSS overwrite, null native panel
lookups, excessive atlas duplication and mismatched profiles after HOME reload.
They execute the generated ARM package with Nintendo's BSS initialization,
both layouts, original drawing arguments, UV mapping and HID fixtures.
Installer checks cover backups, failed activation and interrupted-operation
recovery. See [validation and hardware status](validation.md).
