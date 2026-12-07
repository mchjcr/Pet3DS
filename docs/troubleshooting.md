# Disabling Pet3DS and recovering from crashes

These steps apply to both CIA and 3DSX. Pet3DS installs its HOME patch on the SD
card when you tap **Apply**. Uninstalling the CIA or deleting the `.3dsx` does
not remove that patch.

## Save or Apply fails

Use the current release if you are still running v1.0.3, which had a saving bug
fixed in v1.0.4. Current builds show the failing operation, file and filesystem
error. Check SD free space and record the message before changing files.
Keep `pets.cfg`, `home.cfg` and their `.bak` copies for diagnosis and recovery.
Deleting the selection is not required to update the app.

## Stuck on Closing software

Use **START** to exit inside the app. If already frozen, hold POWER to turn the
console off, then restart. Early versions had a graphics cleanup wait corrected
in v1.0.2; install the current release if using one of those builds. If the
problem occurs on the current version, preserve a crash dump and report it.
If HOME itself cannot start, follow the patch-disabling procedure below.

## If you can still open the app

Open Pet3DS, tap **Stock**, wait for the completion message, and restart the
console. This moves the active HOME patch to a backup and keeps your saved pet
selection. If the app cannot open or Stock fails, use the manual procedure.

## If HOME crashes or the console cannot reach HOME

1. Turn the console off. If it is frozen, hold POWER until it turns off.
2. Hold **SELECT** while turning it on to open Luma3DS configuration.
3. Uncheck **Enable game patching** and press **START** to save and restart.
   Luma will stop loading Pet3DS's HOME patch. This also temporarily disables
   game patching for other titles.
4. Once HOME is accessible, turn the console off before removing the SD card.
   Keep game patching disabled while carrying out the cleanup below.

Disabling game patching is enough to stop the patch from loading. To remove
Pet3DS's active patch while allowing other game patches to work again, continue
with manual cleanup.

## Remove the active patch from the SD card

All paths below are relative to the SD card root. The examples use USA HOME
**`0004003000008F02`**. For EUR substitute **`0004003000009802`**; for JPN
substitute **`0004003000008202`** throughout. Move the complete title folder to
also remove battery HUD, font and exheader overrides.

1. On a computer, create a new backup directory such as
   `/luma/backups/Pet3DS/manual-recovery-01/`. Use a different name if it already
   exists so you do not overwrite an earlier backup.
2. Move **`/luma/titles/0004003000008F02/`** into that backup directory. Its new
   path should be
   `/luma/backups/Pet3DS/manual-recovery-01/0004003000008F02/`.
   This takes `code.ips` and `romfs/launcher_LZ.bin` out of Luma's loading path.
   Pet3DS's generated folder normally also contains `PET3DS.id` and
   `PET-CREDITS.txt`. Move the whole title folder, including any HOME-specific
   modifications it contains.
3. Before opening Pet3DS again, move the following files into the same backup
   directory **if they exist**:
   - `/3ds/Pet3DS/home-operation.bin`
   - `/3ds/Pet3DS/home-operation.bin.tmp`

   The first file is the interrupted-installation journal. If it remains,
   opening Pet3DS can recover a previous patch from a backup and place it back
   in the active title directory. Moving the journal prevents that automatic
   recovery from undoing your manual removal.
4. If `/luma/titles/Pet3DS-stage/` exists, move it into the manual backup directory
   as well. It contains temporary installation files.
5. Keep `/3ds/Pet3DS/pets.cfg` and existing `/luma/backups/Pet3DS/` backups.
   The configuration alone does not activate pets.
6. Safely eject and reinsert the SD card. Hold **SELECT** at startup, re-enable
   **Enable game patching** if you need patches for other titles, and press
   **START**. With the active HOME title folder removed, Pet3DS's patch will not
   load. Do not tap Apply or restore an old HOME patch backup until you are ready
   to test it again.

Deleting `/luma/titles/0004003000008F02/` also removes the active HOME patch, but
moving it first preserves files for diagnosis and recovery. **Do not delete the
whole `/luma/titles/` directory**, `boot.firm`, or `config.ini`; other software
uses them. Removing `/3ds/Pet3DS/` or uninstalling the app is not a substitute for
removing the active HOME patch.

## If crashes continue

If HOME still crashes with **Enable game patching** disabled, the Pet3DS patch
may not be the cause. Keep it disabled while investigating. Save any Luma crash
dump from `/luma/dumps/arm11/` before changing more files.

When [reporting an issue](https://github.com/mchjcr/Pet3DS/issues), include the
Pet3DS version, CIA or 3DSX format, console model, Luma version, HOME region and
version, pet selection and sizes, the action that triggered the crash, and
whether disabling game patching stopped it. Attach the relevant crash dump
when available.
