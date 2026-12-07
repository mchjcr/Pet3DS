# Luma configuration and HOME reload

Pet3DS checks Luma's game patching before Apply. If it is disabled and the
reviewed SD configuration is writable, **Enable and apply** asks for explicit
confirmation. It explains that other Luma patches will also load and one console
restart is needed. **Back** leaves both Luma configuration and HOME untouched.
Save alone never changes Luma.

The bounded editor supports INI format 3.0–3.16, rejects missing/duplicate or
invalid fields, changes only the `enable_game_patching` value byte, preserves
comments/other settings, and keeps `/luma/config.ini.pet3ds-backup`. It stages
the new file and checks for concurrent edits before activation. A failed rename
attempts rollback. A leftover `config.ini.pet3ds-old` blocks another edit and
must be inspected for recovery; do not reboot without a valid `config.ini`.
Missing, legacy binary, future-format, NAND-mode and unreviewed runtime
configurations use manual boot-menu instructions instead of being rewritten.

The active setting is separate from the saved INI. Enabling the saved option
cannot update Luma's already-running loader; one reboot is necessary then.
When patching is already active, successful Apply/Stock offers **Return to HOME**.
Closing the dialog frees GPU/UI/RomFS resources, then sends `0x202` to subscribers.
An unsuccessful notification shows instructions to restart the console.

This is the mechanism used in [Anemone's exit function](https://github.com/astronautlevel2/Anemone3DS/blob/a0118a0dd09617f963e168555c3e9615375207c7/source/main.c#L167).
Anemone's `homebrew` flag only selects hardware reset on legacy homebrew without
Luma's extension; modern Luma-hosted 3DSX uses the same notification as CIA.
Pet3DS does not terminate HOME directly or write into its running memory.
The first console test established that this strategy reloads resources while
pet profiles stored in the executable can remain cached (see the correction below).

The first 1.0.7 test confirmed a coral color change but showed corrupted sprites
after changing another pet. The saved selection and active patch were correct.
The original engine read pet profiles from code-patched rodata, while the reload
updated textures. A texture from a new species could therefore be indexed with
the old size, atlas geometry and animation graph.

In 1.0.8, each layout's `N_PetRuntime` resource also contains `HomeSettings` and
all pet profiles. Its runtime grows from 3,572 to 4,280 bytes; the engine checks
the USD1 section size before accessing the extension. The old settings address
is unused. Pet selection changes now leave `code.ips` identical while replacing
the profiles, frame mappings and textures together. ARM tests swap these
resources in a running engine without changing its executable or old settings;
new motion, geometry and UVs match a fresh launch, including with battery enabled.

The engine upgrade itself needs one full console restart. Apply records
`/3ds/Pet3DS/home-restart-pending.bin` when the executable patch changes, and
offers **Restart console** instead of **Return to HOME**. Accepting requests
`APT_HardwareResetAsync` after cleanup, then clears the pending marker. Back
cancels the restart request and retains the marker. Reopening Pet3DS reminds the
user if that restart remains pending. After activating the new engine, pet-only
changes use **Return to HOME**. Battery-code changes and restoring stock still
require a console restart. The user confirmed the 1.0.8 development CIA activation and subsequent pet-only
reload workflow on Luma 13.5. Separate 3DSX HOME-reload and interruption checks
remain pending.

Luma's internal config selectors are explicitly unstable. Runtime config/SD-mode
queries and notification support are limited to reviewed Luma 13.0–13.5;
unsupported versions retain the console-restart workflow. References:
[runtime selectors](https://github.com/LumaTeam/Luma3DS/blob/v13.5/k11_extension/source/svc/GetSystemInfo.c),
[configuration schema](https://github.com/LumaTeam/Luma3DS/blob/v13.5/arm9/source/config.h).

The user's FTP-read INI reports Luma 13.5, format 3.16, and patching enabled.
No live configuration was edited during development. Host tests cover minimal
edits, retained backups, malformed/duplicate inputs, rollback, SD/version guards,
notification failures, and UI confirmation/cancellation/closing. The 1.0.8 development CIA pet-only reload passed on the console. Stock requires
a full restart; disabled-setting enablement has host tests and still needs a
separate console test.
