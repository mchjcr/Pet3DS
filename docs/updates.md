# In-app updates

Pet3DS v1.0.8 and later check for newer stable GitHub releases shortly after opening the
interface when Wi-Fi is connected. Without Wi-Fi it skips the automatic check;
automatic internet failures return quietly to the app. Retry manually from
**HOME → Updates**, or press **Y** in the catalogue/pet list and **X** to check.

An available update asks for confirmation. **Back** postpones it; **Install
update** saves your pet/HOME settings, downloads the correct format over HTTPS,
and verifies the certificate, file size and SHA-256 before activation. Progress
shows percentage and transferred MiB. Press **B** to cancel a check or download.
Keep the console powered during installation.

- **CIA:** installs only the verified Pet3DS title to SD. Choose **Restart
  Pet3DS** after success to open the updated app.
- **3DSX:** updates the running executable and its SMDH metadata under `/3ds/`.
  Choose **Close Pet3DS**, then reopen it from Homebrew Launcher. A
  `*.previous.3dsx` entry is retained beside it for recovery.

Older installations need one manual installation of the latest release to obtain the
updater. Existing pet selections and HOME settings are preserved. Updating the
app does not automatically replace your active HOME patch. Use **Apply** after
changing pets; new HOME code requires one console restart, while later pet-only
changes can use **Return to HOME**. See [HOME reload](luma-home-reload.md).

## Releases and verification

Starting with **v1.0.9**, the updater prefers optional LZ4 HC compressed assets
(`Pet3DS.cia.lz4` or `Pet3DS-UI.3dsx.lz4`), then gzip, then original files when
compressed assets are absent. The download and reconstructed executable must
both match their expected size and SHA-256. It writes bounded blocks to a
preallocated temporary SD file before activation; installed artwork and HOME
behavior stay intact. New 3DS temporarily enables CPU/L2 speedup during updates.
Cancellation or failed verification keeps the installed app. Allow SD space for
the expanded file, compressed temporary file and previous launcher.

Releases continue to provide raw CIA/3DSX assets and the v1 manifest for FBI,
Universal-Updater and older clients. The v1.0.8 updater downloads the first
upgrade to v1.0.9 uncompressed; subsequent compatible updates can use LZ4.

Checks use GitHub's latest stable release API. Drafts and prereleases are
excluded. Each release provides `Pet3DS.cia`, `Pet3DS-UI.3dsx`, standalone
`Pet3DS-UI.smdh`, and a size/hash manifest `Pet3DS-update.txt`. Downloads are
restricted to this repository's validated release files and expected title ID.
A correct console date is required for TLS certificate validation.

The development CIA and 3DSX update/install/reopen paths were confirmed on the
user's console, together with the 1.0.8 CIA HOME resource reload. Cancellation,
offline and interrupted-update behavior also have host tests; separate hardware
coverage of every interruption case remains pending. Build and diagnostic
history is kept in [updater development notes](updater-development.md).

The isolated v1.0.9 LZ4 3DSX update/install/reopen test was confirmed on the
user's console. Exact console timings and a separate LZ4 CIA installation test
remain pending. The regular release uses the same code with standard branding.
