# In-app updates (v1.0.6 development)

Pet3DS checks for a newer stable release when opened. It asks before installing;
**Back** postpones the update. Offline checks do not stop pet selection or HOME
installation. Retry from **HOME → Updates**, or press **Y** in the pet/catalogue
list. On the updates page, **X** checks and **A** opens the install confirmation.

After confirming, Pet3DS saves the selection, downloads the correct format over
HTTPS, checks certificate/hostname validity, size and SHA-256, then installs:

- **CIA:** validates the CIA title ID and installs only Pet3DS to SD through AM.
  It never deletes the old title before starting the replacement transaction.
- **3DSX:** identifies the running launcher path under `/3ds/`, downloads both
  `.3dsx` and `.smdh`, verifies their hashes and format headers, and replaces
  them. The previous executable remains beside it as `*.previous.3dsx`, which
  can be launched from Homebrew Launcher for recovery.

Press **B** to cancel a check or download. Keep power on during installation.
The successful-update dialog closes Pet3DS so the updated app can be reopened.
The existing HOME patch and `/3ds/Pet3DS/` settings remain in place. After choosing
new pets, use **Apply** and restart as usual.

Users of v1.0.5 or older need one manual installation to get this updater.
Thereafter, compatible future releases can be installed inside the app.

## Release contract

Publish the following assets under each stable version tag:
`Pet3DS.cia`, `Pet3DS-UI.3dsx`, `Pet3DS-UI.smdh`, `Pet3DS-update.txt`.
The existing ZIP, UniStore and two QR assets remain supported.
`tools/prepare_release.py` generates the manifest from the verified builds;
`tools/check_release.py` checks every size/hash before publication.

Checks use the authenticated HTTPS GitHub release API at
`https://api.github.com/repos/mchjcr/Pet3DS/releases/latest`, as in 3dsDL.
Draft/prerelease versions are rejected. The bounded JSON parser reads the version,
asset sizes and GitHub-provided SHA-256 digests. Existing v1.0.5 releases can be
checked even without a standalone SMDH; replacing a 3DSX requires SMDH metadata.
The extra `Pet3DS-update.txt` manifest remains available for compatible clients.

Download URLs are constructed from the validated numeric version and fixed
repository. HTTPS certificate/hostname verification stays enabled; the console
date must be correct. Content-Length, HTTP chunk framing and bounded connection-close
responses are supported. GitHub rate limits are reported without stopping the app.

A worker thread has a 128 KiB stack and publishes progress under a lock; drawing
and input stay on the main thread. The app explicitly sets libctru's runtime stack
to 256 KiB for both CIA and 3DSX, matching the CIA exheader. Large download/install
buffers are allocated dynamically. Cancelling or closing joins the worker before
freeing interface resources.

## Validation and remaining console checks

Desktop checks cover malformed manifests, semantic versions, forbidden launcher
paths, failed file activation/rollback, UI confirmation/cancellation and saved
selections. `tools/check_update_https.py` additionally runs the production C
transport against GitHub on the desktop, including corrupted hash, incorrect
size, cancellation and an untrusted certificate bundle. This uses desktop sockets
and RNG; 3DS networking still needs console confirmation.
ARM checks cover the new stationary and animated decorations on
USA/EUR/JPN HOME. Both packages build with the required AM, network and RNG services.

The development updater still needs real-console tests for Wi-Fi/TLS, CIA
self-replacement, 3DSX replacement while embedded RomFS is open, cancellation,
low SD space, and sleep/HOME transitions. Do not treat build validation as a
hardware installation confirmation. A power loss between 3DSX rename operations
can leave the previous launcher as the recovery entry; the app retains that
backup rather than claiming a multi-file atomic update on FAT.

## Startup crash diagnostic build

The initial v1.0.6-dev CIA was reported to crash before the UI appeared.
The stack overflow was subsequently confirmed by the ARM11 dump (see below).
`make cia EXTRA_CFLAGS=-DPET3DS_STARTUP_TEST`
builds a diagnostic version with the automatic network check paused and startup
stages saved to `/3ds/Pet3DS/startup.log`. It accepts Citro2D's NULL shared-font handle, checks atlas initialization,
and rejects unavailable GPU frames before drawing. The regular build schedules
its automatic update check after the UI has begun rendering.

Console tests must first establish that the diagnostic app opens. Keep the
crash screen or ARM11 dump if it fails; the last startup log line identifies
which initialization stage was reached.

The test-2 diagnostic incorrectly rejected Citro2D's normal NULL shared-font
handle. Test 3 removes that rejection and reports individual initialization
failures. The regression check now exercises successful NULL/shared-font startup.

Test 3 reached the graphical UI on the user's console. Its diagnostic
`consoleInit` changed the bottom framebuffer to RGB565 while Citro2D transfers
RGB8, producing corrupt colors. Test 4 keeps diagnostics file-only and preserves
the default framebuffer format. Both formats now package the same staged RomFS
snapshot outside synced directories, excluding generated conflict copies.

## Confirmed network crash and test 5

The user-authorized FTP download of `crash_dump_00000009.dmp` identified a data
abort at `0x0010c0e4`, the initial stack write in `transfer`. Its prologue reserved
39,476 bytes, but libctru's weak runtime `__stacksize__` was still 32,768 bytes;
setting only the CIA exheader had not changed that runtime value. The reported
fault address was `0x07ffc720`, below the mapped heap/stack.

Test 5 explicitly reserves 256 KiB in libctru, moves large buffers to dynamic
memory, and uses a 128 KiB update worker. The compiled transfer frame is 2,160 bytes.
`check_update_stack.py` verifies the actual ELF symbol and compiler stack reports.
`check_update_worker.py` exercises UI-thread callbacks, cancellation and thread
creation failures. The architecture was reviewed against
[3dsDL](https://github.com/ankushKun/3dsDL/tree/2dd1f19626807474fcd9277b4200ba18d918de6f/source/app).
The test build keeps the automatic check paused until the manual console check passes.

## TCP connection diagnostic and test 6

Test 5 opens and returns an update-check error without crashing on the user's
console. An NTR capture shows the normal interface and error dialog; the FTP
startup log reaches TCP connection setup but never starts the TLS handshake.
It does not yet distinguish DNS resolution, socket configuration, or connection
completion, so it does not establish the cause of this network error.

Test 6 adopts 3dsDL's zero-timeout polling with sleeps outside the shared SOC
service, leaves sockets nonblocking, and handles cancellation during socket
waits. Only a negative `getsockopt` return is treated as a failed call; the
returned `SO_ERROR` is checked separately. It logs each DNS/TCP stage and reports
specific connection or TLS failure codes in the dialog. Certificate date failures
include verification flags and console time in the log. Certificate verification
remains required. The test still needs console confirmation.

`tools/check_update_socket.py` covers connection completion, DNS/socket errors,
refused connections, polling errors, timeouts, cancellation, and descriptor
cleanup. Production HTTPS tests still verify downloads and certificate rejection.

## SOC `SO_ERROR` compatibility and test 7

The user's test-6 FTP log confirms successful DNS resolution and socket setup,
then rejection of the native `SO_ERROR` value `-26` after polling reports
readiness. devkitPro's [3DS libcurl patch](https://github.com/devkitPro/pacman-packages/blob/master/3ds/curl/curl-8.4.0.patch)
explicitly excludes `verifyconnect`'s `SO_ERROR` query on 3DS. This is the libcurl
platform adaptation used by 3dsDL, distinct from its application-level updater.

Test 7 follows that adaptation: only the 3DS build omits this unreliable query.
Nonblocking socket I/O detects actual transfer failures, and TLS certificate and
hostname verification remain required. Desktop builds retain the `SO_ERROR`
check. The connection regression test runs both platform branches and simulates
the console's native `-26` response; 3DS must proceed without querying it, while
desktop builds must still reject connection errors. Console TLS and installation
tests remain pending.

The user subsequently confirmed that test 7 completes **Check updates** and
reports that the installed version is current. Manual update checking is now
confirmed on the console for CIA SHA-256
`ffa522d2c2dbe4ee15e2423134211c4963b563ff3507f73db6dd3c28410103ab`.
Automatic startup checks, actual CIA self-installation/restart, and 3DSX
replacement still need hardware validation. The diagnostic test continues to
pause automatic checks; a current-version result does not validate installation.

## Controlled installation test

`PET3DS_UPDATE_INSTALL_TEST` is an explicit build flag for the test starter only.
It uses a fixed HTTPS manifest (`Pet3DS-update-test.txt`) in the temporary
`test-cia-20261206-247efe88` prerelease and fixed `Pet3DS-install-target.*` assets.
The bounded manifest parser and all download size/SHA-256, title ID and format
checks are unchanged. Normal builds still reject prereleases and use GitHub's
latest stable API. `check_update_feed.py` verifies that separation.

The target was built as **1.0.6**, without diagnostic or test-feed flags, and
enables automatic startup checks. It is a test artifact in a prerelease, not a
published stable version. The starter shows **1.0.6-dev**, so normal version
comparison offers the target as newer. Exact artifacts and validation receipts
are saved in `build/crash-diagnostics/install-test/{starter,target}/`.

Install `Pet3DS-install-starter.cia` using FBI, open **Check updates**, confirm
**1.0.6**, then choose **Restart** after installation succeeds. Confirm that the
reopened app displays **1.0.6** without `-dev` and preserves pets/settings. For
3DSX, put the starter `.3dsx` and `.smdh` together under `/3ds/`, perform the same
check/confirmation, close, and reopen from Homebrew Launcher. Previous 3DSX files
remain as recovery entries. Neither installation path is hardware-confirmed yet.

`PET3DS_UPDATE_TEST_FEED=1 .venv/bin/python tools/check_update_https.py` runs the
production HTTPS transport against the hosted manifest and all three target
assets, checking each actual download's size and SHA-256 before console testing.

During the first installation attempt, the user reported a flashing connection
label with no visible percentage. The socket-wait cancellation callback was
overwriting the download's label and byte counts. It now republishes the last
stage and counts without changing them. The socket regression check exercises
repeated waits at a known byte count in both platform branches; live HTTPS and
checksum checks still pass. This fix is for the next build. The already-hosted
starter, target, and manifest stay unchanged while the console test is running.
The reported flashing label alone does not confirm download or installation
success.

## Download-speed review against 3dsDL

The pinned 3dsDL `software_update.cpp` passes its configured connection count to
`download_engine.cpp`. The engine uses libcurl multi, splits sufficiently large
files when the server supports byte ranges and has a validator, verifies later
responses, and falls back to one connection when ranges are mishandled. These
are concurrent HTTP connections rather than one application thread per range.

Its other measured settings are a 48 KiB socket receive/send buffer before
connecting, 256 KiB file-write batches, and 512 KiB CIA-install chunks. Pet3DS's
next starter adopts those settings. It retains default socket buffers if the
requests fail, allocates file/install buffers on the heap, and relies on
`AM_FinishCiaInstall` for commit rather than flushing every 16 KiB write. The
interface preserves percentage and adds transferred/total MiB; diagnostic logs
record each MiB of download progress. Connection and CIA fault tests cover
buffer-option rejection, tail chunks, short I/O, cancellation, and failed commit.

The `Pet3DS-install-fast-starter.*` candidate still uses one HTTP connection.
Parallel ranges remain an implementation/validation task; no console throughput
gain is claimed before measurement. It downloads the same immutable target and
manifest as the earlier starter, so an already-running installation attempt is
not affected by this new artifact. The target's normal updater does not yet
include these latest performance changes; future release builds will use the
current sources.

The user subsequently confirmed that the fast starter's CIA download, internal
installation, and **Restart Pet3DS** all succeeded, and the reopened target
displays **1.0.6** without `-dev`. Both source and target artifact hashes are
recorded in `assets/cia/hardware-validation.json`. The target already enables
automatic startup checks; their behavior still needs explicit observation.
The user described the download as visibly faster but no numerical throughput
comparison was recorded.

The next console test places the fast starter and matching SMDH at
`/3ds/Pet3DS-UpdateTest/Pet3DS-UpdateTest.{3dsx,smdh}`. Open this entry from
Homebrew Launcher, check/confirm the 1.0.6 update, choose **Close Pet3DS**, then
reopen the same entry. The expected new version is 1.0.6 without `-dev` and a
`Pet3DS-UpdateTest.previous.3dsx` recovery file beside it. Do not use the older
`temporary-3dsx.unistore`, which points to the initial prototype.

The uploaded 3DSX's external and embedded SMDH now show **Pet3DS Update Test**,
as requested by the user. It uses the validated fast-starter ELF and identical
RomFS; only launcher metadata changed. FTP re-download hashes verified both files
before activation. Receipts are in `build/crash-diagnostics/install-test/3dsx-console/`.

## Offline automatic checks

Following the user's request, the next normal build reads the existing AC
connection status before an automatic check. Without a connected Wi-Fi link,
or if AC status cannot be read, it skips the check without opening a dialog or
attempting to connect. It does not wait for or enable Wi-Fi. If a connected
Wi-Fi network has no internet access and the request fails, it quietly restores
the previous interface. Explicit manual checks retain their explanatory errors.
`check_update_auto.py` covers those conditions and the available-update prompt.

This requires read access to `ac:u` in the next CIA and is not retroactively in
the already-installed 1.0.6 target or the uploaded diagnostic 3DSX. The diagnostic
starter's automatic check remains paused for the installation test.

The user subsequently confirmed that the full **Pet3DS Update Test** 3DSX
update/reopen workflow succeeded after reporting visible download progress.
This confirms both CIA and 3DSX update installation paths on this console.
The 3DSX source/target hashes are recorded in
`assets/update/3dsx-hardware-validation.json`. Explicit offline automatic-check,
cancellation, and sleep/HOME interruption tests remain separate pending checks.
