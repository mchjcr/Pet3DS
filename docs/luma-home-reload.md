# Luma configuration and HOME reload

## Enable game patching

Before Apply, Pet3DS checks Luma's active game-patching setting. If it is disabled
and a reviewed SD configuration is writable, **Enable and apply** asks for
confirmation, explains that other Luma patches will also load, and requires one
console restart. **Back** leaves the configuration and HOME untouched.
Save alone does not change Luma.

The INI editor supports formats 3.0–3.16. It changes only the
`enable_game_patching` value, preserves other settings/comments and retains
`/luma/config.ini.pet3ds-backup`. It stages the edit, checks for concurrent
changes and attempts rollback if activation fails. Missing, legacy binary,
future-format, NAND-mode and unreviewed runtime configurations use manual
boot-menu instructions instead.

A leftover `config.ini.pet3ds-old` blocks another edit and needs recovery
inspection. Do not reboot without a valid `config.ini`. The saved INI and active
loader setting are separate: changing the saved option takes effect on reboot.

## Restart or return to HOME

The first engine installation/upgrade, battery-code changes and restoring Stock
require **Restart console**. Apply records
`/3ds/Pet3DS/home-restart-pending.bin` when code changes. Accepting the restart
requests `APT_HardwareResetAsync` after cleanup and clears the marker; cancelling
retains it, and the next app launch reminds the user.

After activating the v2 engine, pet-only changes leave its executable unchanged
and replace profiles, animation mappings and textures together. **Return to HOME**
releases UI/GPU/RomFS resources and publishes notification `0x202` to reload
HOME resources. A failed notification falls back to restart instructions.

This follows [Anemone's exit notification](https://github.com/astronautlevel2/Anemone3DS/blob/a0118a0dd09617f963e168555c3e9615375207c7/source/main.c#L167).
Pet3DS does not terminate HOME or write into its running memory. Modern
Luma-hosted CIA and 3DSX use the same notification; the 3DSX path still needs a
separate console reload test.

## Compatibility and validation

Runtime selectors/SD-mode queries are reviewed for Luma **13.0–13.5**;
unsupported versions use console restarts. Internal selectors are unstable, so
support must be reviewed before extending that range. References:
[runtime selectors](https://github.com/LumaTeam/Luma3DS/blob/v13.5/k11_extension/source/svc/GetSystemInfo.c),
[configuration schema](https://github.com/LumaTeam/Luma3DS/blob/v13.5/arm9/source/config.h).

Host checks cover bounded INI edits, backups, malformed/duplicate inputs,
rollback, configuration/version guards and notification failures. ARM reload
checks compare new profiles/geometry/UVs with a fresh launch and reject the
legacy resource ABI. The v1.0.8 development CIA activation and subsequent
pet-only reload were confirmed on Luma 13.5. Enabling a disabled patching setting
and additional interruption cases still need separate console coverage. See
[hardware status](https://github.com/mchjcr/Pet3DS/blob/main/docs/validation.md#hardware-status).
