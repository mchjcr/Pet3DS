# Disabling Pet3DS and recovering from crashes

These steps apply to both CIA and 3DSX. Pet3DS installs its HOME patch on the SD
card when you tap **Apply**. Uninstalling the CIA or deleting the `.3dsx` does
not remove that patch.

## Save failed in v1.0.3

v1.0.3 was withdrawn after a console report that Save and Apply both
failed to write the selection. These buttons share the HOME settings/pet
configuration save step; the old message did not identify which file failed.

v1.0.4 checks existing directories first, uses a temporary
file and backup for both configurations, and displays the failing operation,
path and filesystem error. Its desktop regression passes, and mchjcr confirmed
CIA saving on the affected console. The 3DSX uses the same corrected executable;
its console saving and the corrected build's Apply still need confirmation.
Keep existing configurations for diagnosis rather
than deleting them to work around the failure. The fallback files are
`/3ds/Pet3DS/home.cfg.bak` and `/3ds/Pet3DS/pets.cfg.bak`.

## Stuck on Closing software after HOME → Close

Earlier builds can wait indefinitely during graphics cleanup when closed from
HOME. Use **START** inside the app to exit on v1.0.1. Version v1.0.2 corrects
the shutdown wait in both CIA and 3DSX; update using FBI or Universal-Updater.
The corrected path passed a desktop regression, and console confirmation of
HOME → Close is still pending.

If the console is already stuck, turn it off by holding POWER, then restart.
If HOME starts normally, install the app update. If HOME itself fails to start,
use the patch-disabling procedure below.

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
