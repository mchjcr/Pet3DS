# Updater architecture and diagnostics

For the user workflow, see [in-app updates](updates.md). This page describes the
current implementation; artifact-specific console confirmations are kept in the
[CIA hardware record](../assets/cia/hardware-validation.json) and
[3DSX record](../assets/update/3dsx-hardware-validation.json).

## Release and transport contract

Normal builds query GitHub's latest stable release API and reject drafts and
prereleases. Bounded parsing reads the version, asset sizes and GitHub SHA-256
digests. Download URLs use the fixed repository and validated numeric version.
CIA updates require the expected Pet3DS title ID; 3DSX updates require matching
standalone SMDH metadata. The size/hash manifest remains available for clients
using `Pet3DS-update.txt`. See [release packaging](publishing.md).

`update_net.c` uses Mbed TLS with certificate and hostname verification. The
console date must be correct. HTTP Content-Length, chunked framing and bounded
connection-close responses are supported. Network failures remain visible for
manual checks; automatic failures return quietly to the app. Automatic checks
first read AC connection status and skip unavailable Wi-Fi without enabling it.

On 3DS, socket completion avoids the unreliable SOC `SO_ERROR` query, following
devkitPro's libcurl platform adaptation. Desktop builds retain that check.
Nonblocking I/O, TLS validation, deadlines and cancellation still detect transfer
failures. The socket regression exercises both platform branches, including
the native `-26` result that broke the earlier prototype.

## Worker, progress and installation

An update worker uses a 256 KiB stack and publishes progress under a lock.
Input/drawing stay on the main thread. New 3DS temporarily enables CPU/L2
speedup and attempts core 2, with the default core as fallback; Old 3DS uses
the default core. Speedup is disabled after joining, including error paths.
Progress draws at most 20 FPS while cancellation is polled every 10 ms. Both formats explicitly reserve a
256 KiB libctru runtime stack; the CIA exheader alone does not set that value.
Large transport/install buffers are allocated dynamically. Cancellation or
closure joins the worker before releasing UI, GPU and RomFS resources.

The transport uses one HTTP connection, requests 48 KiB socket buffers, writes
files in 256 KiB batches and installs CIA data in 512 KiB chunks. It preserves
progress while waiting on sockets. No numerical console throughput comparison
or parallel-range implementation is claimed.

CIA replacement uses AM's SD transaction without deleting the installed title
first. 3DSX replacement verifies executable and metadata headers/hashes and
retains a launchable `*.previous.3dsx` recovery entry. FAT multi-file replacement
is not atomic across power loss. Saved pets/HOME settings and the active HOME
patch are retained. Successful CIA updates offer **Restart Pet3DS**; 3DSX users
close and reopen from Homebrew Launcher.

## Optional diagnostic builds

`make cia EXTRA_CFLAGS=-DPET3DS_STARTUP_TEST` writes startup stages to
`/3ds/Pet3DS/startup.log` and pauses automatic update checks. Diagnostics are
file-only, preserving the normal framebuffer format. The regular build checks
for updates after the UI starts rendering. This flag remains useful for startup
failures; normal builds compile tracing to a no-op.

`PET3DS_UPDATE_INSTALL_TEST` selects a controlled installation-test feed in
`include/update_feed.h`. It intentionally points to the fixed development
prerelease `test-cia-20261206-247efe88` and `Pet3DS-install-target.*` assets.
It is retained for diagnostics and is not a normal release build option.
Download size/hash, title ID and format checks remain enabled.

`PET3DS_UPDATE_TEST_FEED=1 .venv/bin/python tools/check_update_https.py` exercises
that feed on the desktop. `check_update_feed.py` checks both diagnostic and
stable branches. These URLs/artifacts must be reviewed before reusing the test
for a future release; its historical target version is 1.0.6.

The original startup stack overflow and socket errors are covered by
`check_update_stack.py`, `check_update_worker.py` and `check_update_socket.py`.
The HTTPS check runs production transport against GitHub with incorrect sizes,
corrupt hashes, cancellation and an untrusted CA bundle. Desktop success does
not establish console networking or interruption behavior. See
[validation](validation.md) for the full suite and remaining console coverage.

## Gzip transport and controlled test

Starting with 1.0.9, GitHub metadata can include optional `Pet3DS.cia.gz`
and `Pet3DS-UI.3dsx.gz` assets alongside the required original executables.
Absent compressed assets use the existing raw download path. Present assets
must be smaller than their originals and have valid size/hash metadata.

The compressed file is downloaded and verified first. `update_gzip.c` then uses
pinned zlib 1.4 to reconstruct one gzip member into the executable's staged SD
path, using 256 KiB input/output buffers and an explicit 256 KiB stdio write buffer. It verifies the gzip CRC,
both file sizes and SHA-256 hashes, and rejects trailing/concatenated data and
output beyond the expected size. It never loads the complete executable into
RAM. The destination is preallocated to the expected size before decoding,
avoiding repeated FAT chain growth. Decoder writes are grouped by the explicit
stdio buffer, flushed/closed before activation; read buffering is disabled to
avoid a redundant copy. Failed decompression/cancellation removes staged files; CIA validation or
3DSX/SMDH activation begins only after success. Compressed temporaries are removed.

The normal v1 manifest/raw release contract remains compatible. The separate
`PET3DS_UPDATE_GZIP_TEST` flag selects the fixed prerelease
`test-gzip-20261207-5967b01`, its v2 test manifest with raw and compressed hashes,
and `Pet3DS-install-target.*` files. It does not alter normal stable discovery
or the retained legacy installation-test feed. Diagnostic starters also use
`PET3DS_STARTUP_TEST` to pause automatic checks and log download/unpack timings.

Host tests cover the production decoder and installer path, including raw
fallback, 3DSX/CIA gzip success, checksum/CRC/size failures, cancellation, metadata
failure and activation rollback. Console timings and installation confirmation
must be recorded for the actual test artifacts; desktop timing is not console
performance evidence.

## LZ4 HC transport and performance trial

Optional `Pet3DS.cia.lz4` and `Pet3DS-UI.3dsx.lz4` assets take priority over gzip
for each executable; releases without them retain gzip/raw compatibility.
`tools/update_lz4_pack.py` builds the pinned host packer and independently
roundtrips every frame. HC level 9 improves download size on the host while
using the same fast decoder on the console. Frames use 64 KiB linked blocks,
content size, block and content checksums; dictionaries, skippable frames,
unsupported block sizes, concatenation, trailing data and size/hash mismatches
are rejected. LZ4 shares the bounded buffers, preallocation, integrity checks,
cleanup and activation paths with gzip. Working buffers total 768 KiB plus
codec/hash state; installed assets remain uncompressed.

`PET3DS_UPDATE_LZ4_TEST` selects the immutable prerelease
`test-lz4-20261207-v1` and a v3 test manifest containing raw and LZ4 hashes.
`tools/prepare_lz4_test.py` prepares a separate **Pet3DS LZ4 Test** starter
and **Pet3DS LZ4 Target** with normal stable discovery after installation.
The earlier gzip and legacy test feeds remain unchanged.

`PET3DS_LZ4_TEST_FEED=1 .venv/bin/python tools/check_update_https.py` exercises
the production HTTPS/download/decode path for both executable formats.
`check_update_lz4.py` and `check_update_lz4_install.py` cover decoder/storage
failures and activation/rollback. Diagnostic builds record preparation, read,
decode, SHA-256, write/close and total milliseconds even on cancellation;
write timings include stdio's grouped writes, not every physical filesystem
operation. Console measurements remain necessary to assess the speed gain.

The user confirmed the isolated LZ4 3DSX update/install/reopen trial succeeded
("Funcionó perfecto"). Artifact hashes and remaining coverage are recorded in
the [3DSX updater hardware record](../assets/update/3dsx-hardware-validation.json).
No numerical console speedup is claimed without elapsed measurements.
