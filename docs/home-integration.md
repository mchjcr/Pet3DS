# HOME engine and installation

Pet3DS generates `code.ips` and `launcher_LZ.bin` from the app. Luma loads the
code and resources when Nintendo HOME starts. The app writes the files to the
SD card; code changes require a console restart. The v2 engine loads pet profiles
from layout resources, so later pet-only changes can use Anemone's HOME reload.
See [reload behavior and first engine activation](luma-home-reload.md).
The menu keeps its original
panels and gains additional pet panels.
[Luma3DS features](https://github.com/LumaTeam/Luma3DS/wiki/Optional-features)

The released CIA v1.0.1 was confirmed on hardware by mchjcr on December 4, 2026.
After removing the earlier app, configuration and HOME patch over FTP, the user
installed the CIA through FBI, launched it from HOME, completed Apply, and
confirmed that the pets appeared after restarting. The tested artifact's hash
and confirmation are recorded in `assets/cia/hardware-validation.json`.

The supported profiles are USA `0004003000008F02` / `30720`, EUR
`0004003000009802` / `29696`, and JPN `0004003000008202` / `31745`.
Their hashes and addresses are pinned in `assets/home-profiles.json`. The generator
checks the original code, and the app queries the installed version through AM
before applying the patch. Internal addresses for other regions or versions
require their own profiles. The USA code's SHA-256 hash is
`51fb5219d50e088679a0186e6f7abf43d55492954014af8e19331493c013a399`.

All three launchers have the same verified hash and use the shared stock
template. Regional code uses separate draw, panel lookup and calculation
addresses. APT identifies the running HOME; an AM fallback accepts a unique
installed regional title. Ambiguous results require manual selection, followed
by installed-title and version validation. Restoration and journal recovery
always target the selected/journaled title, respectively.

The optional battery patch replaces the date with percentage and adds MCU
service access through a regional exheader. Pinned R-YaTian r9 IPS records are
checked against original hooks/padding and merged only when disjoint. USA/JPN
can combine both engines. EUR's 2,548 padding bytes fit the 2,544-byte pet
engine but cannot also fit the 484-byte battery payload; this combination is
blocked. Pet3DS changes the payload's `moveq` cache fallback to `movle` so a
negative syscall result also uses the cached reading. ARM tests cover values,
service errors, stack/register preservation, regional drawing and tilt.

`tools/fetch_home_originals.py` uses the CDN from 3DNUS to fetch just HOME,
verifies content against its TMD, extracts with ctrtool, and checks the pinned
code/launcher hashes. It does not install a CIA or modify a console. These new
profiles and battery combinations require hardware tests before claiming
console validation.

The hook intercepts the layout drawing function at `0x266bfc`. It updates the
bottom action panel and top UI layout, then executes the original instruction
and resumes native drawing at `0x266c00`. It preserves drawing arguments and
VFP registers. Compiled code occupies verified space starting at `0x305600`,
after the area reserved for LayeredFS.

Selected profiles are stored at `0x329600`, inside rodata padding. Engine
constants begin at `0x329d80`. Mutable state belongs to each layout resource,
in a `usd1` section of the invisible `N_PetRuntime` panel. The engine finds its
address through native panel lookup. The generator checks code and rodata
padding and structure bounds. Each pet has independent position, state, timers,
frame, direction, and random generator.

`behavior.c` is compiled for both the preview and the engine inserted into
HOME. Species sequences are extracted from VS Code Pets references. Repeated
transition destinations are retained to preserve their probabilities.

The generator adds a swipe transition to ground states for variants that have
`swipe`, respecting the six-destination capacity per state and original repeated
destinations. The swipe lasts 1.5 seconds and returns to idle. Transitions that
offer `climbWallLeft` are excluded to preserve their original options and
probabilities. The audit compares these lists with source sequences and checks
their profile representation. Swipes previously added to those lists reduced
the cat's climbing probability from 1/4 to 1/5. In a comparison across 64 seeds,
the mean number of climbs in five minutes increased from 2.08 to 2.91 after
correcting that change while retaining swipes. These are simulated engine
results with neutral tilt, not a guarantee of hardware frequency. Reports are
at `build/animation-audit/climb-frequency.json` and `climb-corrected.json`.

Wall, climbing, dropping, and landing states retain their transitions. The
existing random selection runs these swipes in HOME and the preview. Atlases
already contained those frames; this feature adds no textures and does not
change mutable state size.

The 17 states cover idle, walking, running, lying down, hanging on a wall,
digging, napping, climbing, dropping, landing, swiping, and standing in each
direction. The format preserves original animation indices for catalog
compatibility. The engine uses original GIF frame timings. Speeds are adapted
to the screens' dimensions while preserving the speed ranking across species.

Movement uses the full 240-pixel height. The ground and the top of a climb align
with the physical edges. Each frame retains a bounding rectangle for its visible
alpha pixels, calculated during asset preparation. The shared `motionPosition`
function transforms logical position into the image's visible coordinate space,
including horizontal mirroring. Feet therefore reach the ground, and side or top
pixels reach the corresponding edge, even when a GIF has transparent padding.
Full frames, dimensions, and timings are retained; this adjustment does not crop
the images.

Alpha bounds are stored in native profile version 3 and copied into the layout
resource when applying the selection. The full state now occupies 3,572 bytes
per layout. Tests check these rectangles against original pixels, all four
edges, both sizes, and both screens for every animation, as well as native
positions drawn during ARM checks.

Cats, squirrels, and Totoro include `climbWallLeft` in their sequences. When
that transition is selected, the pet climbs the left edge to a limit calculated
from screen height and pet size. It then follows its species' wall states and
return to the ground. Squirrels retain `wallDigLeft` and `wallNap`. Species
without that transition follow their own states.

Atlases use RGBA5551 BCLIM (format 7), with Morton 8×8 tiles and vertically
inverted storage. Images use nearest-neighbor scaling and ground alignment in
a common cell per variant, up to 32×32 pixels. Each atlas contains every distinct
frame for that variant. Sequences retain all original frames and timings,
referencing a shared cell when RGBA images are identical. Profiles store logical
frame counts and atlas cell counts separately. Each 16-bit duration entry stores
time in 10 ms units in the low byte and the atlas cell in the high byte. Current
GIF timings are multiples of 10 ms and at most 2,000 ms, so they are represented
exactly. The engine uses that index when updating UV coordinates; the app plays
the complete original sequences. Atlas data is compressed with zero runs and
literal packets in Pet3DS RomFS and reconstructed when applying the selection.

The HOME DARC template contains three panels in each of the two supported
layouts. The installer enables the panels for the selected screen and adjusts
their dimensions and scale. It replaces reserved textures with the selected
atlases. Each screen references only its pets' textures. Empty panels use small
transparent textures, and repeated variants share an atlas. The installer
rewrites DARC offsets and sizes and generates LZ11 with backreferences through
streaming compression. Original code and DARC data are used during local build
preparation. The app contains the prepared template.

Tilt control uses HOME's native accelerometer, enabled through
`HIDUSER_EnableAccelerometer` at `0x166ab0`. It reuses the HID section verified
in the earlier project: index at `0x118`, tick at `0x108`, and six-byte XYZ
samples starting at `0x128`. The first recent sample calibrates neutral. X is
filtered using elapsed time, with thresholds of 50 to engage control and 35 to
release it. Positive X moves left, following the direction confirmed in the
earlier project.

Each layout stores its filter and retries in its `usd1` resource. A sample older
than one second or an invalid index releases control and discards calibration.
Reactivation is limited to once every two seconds per layout, using unsigned
tick differences to preserve behavior when the counter wraps. Layouts without
moving automatic pets with tilt enabled do not query or activate the sensor.

Tilt interrupts ground states and starts running toward the tilt direction.
Climbing, wall, dropping, and landing states are preserved. At an edge, the
natural transition takes priority: the pet may turn, climb, or rest. If that
transition chooses walking or running, its direction points inward. Each pet
remembers the tilt direction that brought it to that wall and ignores it until
the user levels the console or tilts the other way. This state reuses a movement
byte, preserving the 28-byte movement structure. The installer records which
screens have moving pets with tilt enabled so the hook only queries the sensor
for those screens. Tilt can be disabled for each pet; the option is saved in
version 3 of `pets.cfg`. The app uses the same filter and engine for its preview.
Fixed animations retain their playback.

Touch input keeps its normal HOME function. The engine does not generate balls,
and the app offers original animations without throwing controls or object
physics. Layouts contain pet panels and their state alongside original panels.
ARM tests check calibration, both directions, release on leveling or missing
samples, wall states, the per-pet option, retries, and clock wraparound. Pet3DS
tilt control requires hardware confirmation.

The dumps `crash_dump_00000004.dmp` and `crash_dump_00000005.dmp`, captured after
three-pet testing, indicate another failure while opening homebrew. The failing
process is `menu`: its LZ11 decompressor at `0x2201b8` attempts to write to a null
destination. The caller at `0x26c230` received a null allocation for a
58,944-byte resource and continued decompression. The dump demonstrates the
failed allocation; by itself, it cannot distinguish memory exhaustion,
fragmentation, or another allocator problem.

`crash_dump_00000006.dmp` repeated the null allocation in the same function after
adding a third pet and opening homebrew. The selection was a black cat on the
bottom screen and a white dog and brown tabby cat on the top screen. The
decompressed resource occupied 1,265,832 bytes. Sharing identical cat frames
reduced it to 1,003,688 bytes, a reduction of 262,144 bytes. The backed-up two-pet
selection occupied 1,003,944 bytes. The new three-pet selection thus has a
decompressed resource 256 bytes smaller than the two-pet selection that preceded
the failure. The user confirmed that this three-pet selection works on the
console without the earlier crash. The ×2 size is being tested. Atlas checks
verify all 5,988 logical frames and their timings, and ARM checks verify compacted
cell indices. The three-pet test was confirmed on hardware. Dumps, the two-pet
backup, and the comparison are at
`build/crash-diagnostics/third-pet-20261204T051112Z/`.

The version prepared after those dumps limits the app and engine to three pets,
generates three panels per screen, and retains tilt control without ball
throwing. Its per-layout state occupies 1,268 bytes. A test was prepared with
the then-current single black cat selection, retaining the dumps and previous
patch to compare the result when opening homebrew on hardware.

The installer first builds `Pet3DS-stage`, verifies its contents, records the
operation, and moves the active patch to a backup. It activates the prepared
directory and closes the journal. If activation fails, it attempts to recover
the previous patch. When Pet3DS opens with a pending operation, recovery
distinguishes completed activation, interrupted activation, and stock
restoration. Restoring stock moves the patch out of Luma's loading path and
keeps the pet selection.

For manual crash recovery, disable Luma's game patching and move the active
title folder out of `/luma/titles/`. Move the pending journal before reopening
Pet3DS: `homeRecover` can restore a backup when the active folder is absent
and an interrupted Apply operation is recorded. The
[user recovery instructions](troubleshooting.md) cover the exact paths and
cleanup order.

The app and earlier single-dog patch were confirmed on hardware on December 3,
2026. The new installer was verified with sanitizers through its C functions,
including migration, writing, reconfiguration, errors, and recovery. The package
generated by those functions ran in ARM with three independent pets, both
screens, natural climbing, independence from touch input, UV coordinates,
drawing arguments, and register preservation.

The version before the UI redesign failed to load HOME with one cat below and
another cat and a crab above. Dumps locate the failure in the native layout
parser, with a null panel pointer. Review identified a patch error: `0x341100`
is inside the original BSS (`0x3410d4` to `0x3827f0`), which Nintendo initializes
and uses. That write was removed. Resource usage was also reduced, and the
compressed file for that selection shrank from 2,084,881 to 214,433 bytes. The
dump alone does not establish which factor triggered the parser failure.

Corrected tests run Nintendo's BSS initialization and native hidden-panel
lookup. They check that the engine preserves BSS and uses each layout's own
state. They passed with the three pets from the failing selection and with
three pets on both screens. Results for that selection are at
`build/crash-diagnostics/fixed-selection/arm-report.json`. Hardware confirmation
of that specific correction was still pending at this stage.

Console testing of the new app should cover applying and restoring, pet and
menu overlap, returning from games, sleep mode, themes, and loading multiple
textures. Desktop reports are at `build/native-check/report.json` and
`build/native-check/arm-report.json`.
