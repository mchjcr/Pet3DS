# Controls and configuration

In **Catalog**, choose a species, configure its color, screen, behavior, and
size, then tap **Add**. In **My pets**, tap a card to edit it. **Done** confirms
changes; **Cancel** or B returns without keeping editor changes. **Delete**
removes the selected pet. Arrows and horizontal swipes change pages.

The app version is shown beside **Pet3DS** in the top-screen header and in
the launcher description. Local development builds include a `-dev` suffix.

Open **HOME** for **Battery percentage**, **Pets in HOME**, and **Region**.
Battery percentage replaces the date in the top-screen HUD, using
[R-YaTian's battery patch](https://github.com/R-YaTian/3ds-battery-patches).
It can be applied with an empty pet list or with **Pets in HOME: Off**. For EUR,
turn off either pets or battery. Battery changes take effect after **Apply** and
a console restart.
Turn battery off and Apply to return to the original HUD while keeping pets.

**Save** writes your selection and HOME settings to the SD card. **Apply** saves
them and generates the HOME patch and resources. **Stock** backs up the active
patch and restores the original HOME Menu. Follow **Restart console** for the
first engine installation/upgrade or other HOME code changes. After that restart,
pet-only changes can use **Return to HOME** on reviewed Luma versions. Stock
requires a console restart. Applying an empty list
restores stock when battery is off. Stock keeps your selection and settings so
you can apply them again later.
When exiting with unsaved changes, choose to save, discard, or return to editing.

The top screen shows an animated preview. **Top** and **Bottom** choose which
screen's pets are shown; while editing or browsing the catalog, the preview
shows the pet being configured. The interface uses the 3DS system font.

Use **START** to exit with the app's save/discard prompt. You can also press
**HOME → Close**; save your changes first, since system closure does not show
the app's exit prompt.

| Control | Action |
| --- | --- |
| D-pad, A | Navigate cards and select a pet |
| L, R | Change page; change color in the editor |
| Left, Right in the editor | Change color in automatic mode; change animation in fixed mode |
| Up, Down in the editor | Choose top or bottom screen |
| X in the editor | Toggle tilt |
| Y in the editor | Change size |
| Y in Catalog, My pets or HOME settings | Open updates |
| X in Updates | Check for updates |
| B during an update check/download | Cancel |
| SELECT | Save |
| B | Back or cancel |
| START | Exit |
| ZR in My pets | Apply |
| ZL in My pets | Restore stock |
| A, X, B in the exit prompt | Save and exit, discard and exit, or return |

In automatic mode, **Tilt** lets moving pets run toward the side you tilt the
console toward. It is enabled by default. Level the console or turn Tilt off to
see the natural sequence. Climbing, wall states, dropping, and landing retain
their behavior. At an edge, natural transitions take priority, and continued
tilt toward that wall is ignored until you level the console or change sides.
Fixed animations play without tilt control.

Hold the console comfortably when opening the app or starting HOME to calibrate
neutral. Filtering and a dead zone prevent small vibrations from triggering
movement. If recent sensor samples are unavailable, pets continue their natural
movement while the sensor is reactivated. HOME touch input works normally.
Pets align to visible frame pixels so transparent padding does not leave gaps
at the screen edges.

## Configuration and recovery

Configuration is stored at `/3ds/Pet3DS/pets.cfg`. Version 3 includes species,
variant, fixed animation, size, mode, screen, and tilt. Versions 1 and 2 are
loaded with tilt enabled by default. Version 1 pets load in automatic mode on
the bottom screen. Keep `/3ds/Pet3DS/` when updating the app.
HOME settings are saved separately at `/3ds/Pet3DS/home.cfg`; older installs
default to automatic region detection, pets enabled, and battery disabled.

Apply backs up the active title directory to
`/luma/backups/Pet3DS/<operation-id>/<HOME-title>/`, generates and verifies
new files, then activates them by renaming the directory. The journal at
`/3ds/Pet3DS/home-operation.bin` allows interrupted operations to be recovered
when the app is opened again. Generated files are `code.ips`,
`romfs/launcher_LZ.bin`, `PET-CREDITS.txt`, and `PET3DS.id`.
Battery adds `exheader.bin`, `romfs/hud_LZ.bin`, `romfs/font/Hud_JP.bcfnt`, and
`BATTERY-LICENSE.txt`. Battery-only installs omit `launcher_LZ.bin`.
Recovery reads the target title from the journal, independently of current settings.

Development builds starting with **1.0.9-dev** keep the latest HOME patch backup
per region after a successful Apply/Stock, or completed activation/restoration
recovery. Older recognized copies and empty operation folders are removed only
after closing the journal. Failed installation/rollback keeps the backups needed
for recovery. If cleanup fails, the new patch remains applied and a warning is
shown; the next successful operation retries cleanup. Unrecognized folders/files
are preserved. The published **v1.0.8** still accumulates HOME patch backups.

Updating the app does not replace the active HOME patch until you tap Apply.
To check Luma's game patching setting, hold SELECT at startup, enable it, and
press START to save.

For patch installation/recovery internals, see [HOME integration](home-integration.md).
For boot failures and manual cleanup, follow [recovery](troubleshooting.md).
