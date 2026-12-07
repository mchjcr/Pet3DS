# Installation

Starting with v1.0.8, Pet3DS can check for and install
future stable updates from inside CIA or 3DSX after user confirmation.
Older installations need one manual update to obtain this feature.
See [in-app updates](updates.md).

Pet3DS targets USA, EUR and JPN Nintendo 3DS, Nintendo 3DS XL, New Nintendo 3DS, and
New Nintendo 3DS XL systems with Luma3DS and the
[supported HOME versions](../README.md#compatibility-and-requirements).
See [region availability and progress](regions.md) for KOR/CHN/TWN preparation,
EUR's combined-mode limitation and hardware validation status.
Enable **Enable game patching** in Luma's
configuration: hold SELECT while turning on the console, enable the setting,
and press START to save. Supported Luma SD configurations can also be enabled
from Pet3DS after explicit confirmation, with a retained backup. Luma 13.0–13.5
is reviewed for automatic configuration detection and HOME reload. If the option
cannot be verified, update Luma before applying patches.

Hardware operation has been confirmed on New 3DS and Escorpion73849’s Old 3DS
(o3DS). Standard and XL models use the same pixel
coordinates, so pet placement is unaffected by the physical screen size. See
the [compatibility details](../README.md#compatibility-and-requirements).

Choose either format. Both contain the same pet engine and resources, use the
same saved selection, and provide Apply and Stock restoration.

| Format | How to install | How to open |
| --- | --- | --- |
| `.cia` | FBI, from a direct QR or an SD card file | Pet3DS icon in HOME |
| `.3dsx` | Universal-Updater or copy files to the SD card | Homebrew Launcher |

**CIA v1.0.1 was confirmed on hardware by mchjcr on December 4, 2026.** After
removing the earlier app and HOME patch, the user installed the CIA with FBI,
opened it from HOME, completed Apply, and confirmed that the pets appeared
after restarting the console.

## Option 1: CIA with FBI

Open **FBI → Remote Install → Scan QR Code**, scan this code, and confirm the
installation. Exit FBI and open **Pet3DS** from the HOME Menu. Homebrew Launcher
is not required to launch the installed app.

![Install Pet3DS directly with FBI](images/fbi-qr.png)

The QR points directly to the latest CIA:
<https://github.com/mchjcr/Pet3DS/releases/latest/download/Pet3DS.cia>.
It downloads an installable CIA, not a web page or UniStore. The same QR can be
used to install future updates of this title.

For installation from an SD card, download `Pet3DS.cia` from
[Releases](https://github.com/mchjcr/Pet3DS/releases/latest), put it in `/cias/`,
and select it in **FBI → SD → cias → Pet3DS.cia → Install and delete CIA**.
The title ID is `000400000F37D300` and remains the same for updates.

FBI installs the Pet3DS app. It does not apply the HOME pet patch; use Apply
inside Pet3DS afterward.

## Option 2: 3DSX with Homebrew Launcher

Install [Universal-Updater](https://universal-team.net/projects/universal-updater)
if it is not already available. Open **Universal-Updater → Settings → Select
UniStore**, then press **Y** or tap the QR/add button. Scan this code, add the
Pet3DS store, select Pet3DS, and choose **Install Pet3DS (.3dsx)**.

![Download the 3DSX with Universal-Updater](images/download-qr.png)

This QR points to the project's UniStore:
<https://raw.githubusercontent.com/mchjcr/Pet3DS/main/distribution/Pet3DS.unistore>.
It downloads the `.3dsx`, Homebrew Launcher metadata, and credits. Open Pet3DS in
Homebrew Launcher. Update the Pet3DS store to discover future releases.

Alternatively, download the ZIP from [Releases](https://github.com/mchjcr/Pet3DS/releases/latest)
and extract it to the SD card root, or copy `Pet3DS-UI.3dsx` and
`Pet3DS-UI.smdh` into `/3ds/Pet3DS-UI/`. The ZIP contains both formats:

```text
/cias/Pet3DS.cia
/3ds/Pet3DS-UI/Pet3DS-UI.3dsx
/3ds/Pet3DS-UI/Pet3DS-UI.smdh
/3ds/Pet3DS/PET-CREDITS.txt
```

You only need to install or open the format you prefer. GitHub provides asset
SHA-256 digests, and `Pet3DS-update.txt` lists the executable and SMDH hashes.
Technical build-validation reports remain with the local release preparation.

## Apply pets to HOME

Open **HOME** in the app to select automatic/manual region detection, toggle
battery percentage, and enable/disable pets. Battery replaces the date in the
HUD. USA/JPN support both options together; EUR requires one option at a time.
Save keeps these settings. Apply offers **Restart console** when HOME code
changes and **Return to HOME** for later pet-only changes. Battery-code changes
and Stock require a console restart. USA pet/resource reload with battery enabled
was confirmed in the 1.0.8 development test; EUR/JPN hardware checks remain pending.

Open **Pet3DS** from HOME for the CIA version or from Homebrew Launcher for the
3DSX version. Choose pets in **Catalog**, configure them, and tap **Add**. Tap
**Apply**, wait for the completion message, and use **Restart console** once to
activate new HOME code. On later pet-only changes, use **Return to HOME**. The app
installs the engine, patch, and resources automatically when you apply your
selection. Opening the app alone does not change HOME.

To restore the original HOME Menu, tap **Stock** and restart. Your selection is
kept so you can apply it again later. Configuration and recovery files are in
`/3ds/Pet3DS/`; keep that directory when updating or switching formats. Updating
the app does not replace the active HOME patch until you tap **Apply** again.

## Closing the app

**START** opens the app's exit flow and lets you save or discard pending changes.
**HOME → Close** uses the system's close flow; save first because the app cannot
show its save/discard prompt during that closure.

Version v1.0.2 corrects a graphics shutdown wait that could leave earlier builds
stuck on **Closing software**. Install the updated CIA or 3DSX using your chosen
method above. The fix passed desktop regression checks; HOME → Close still
needs confirmation on hardware. On v1.0.1, use START to avoid the reported hang.

## Crashes or a HOME boot loop

If Pet3DS still opens, tap **Stock** and restart. If HOME cannot load, turn the
console off, hold **SELECT** at startup, uncheck **Enable game patching**, and
press **START**. This stops the HOME patch from loading and temporarily disables
patching for other titles too.

For permanent removal, move `/luma/titles/0004003000008F02/` out of the active
titles directory. Before opening Pet3DS again, also move any pending
`/3ds/Pet3DS/home-operation.bin` journal so automatic recovery cannot restore an
older patch. Keep your selection and backups. Follow the full
[manual cleanup and recovery instructions](troubleshooting.md) before
re-enabling game patching. Uninstalling the CIA or deleting the 3DSX alone does
not remove the active HOME patch.
