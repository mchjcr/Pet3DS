#include <3ds.h>
#include <stdio.h>
#include <string.h>

#include "home_install.h"
#include "home_profile.h"
#include "ui.h"
#include "ui_gpu.h"
#include "storage.h"
#include "app_version.h"
#include "update.h"
#include "startup.h"
#include "luma.h"

// libctru uses this independently of the CIA exheader's StackSize.
// Match its 256 KiB reservation for both CIA and Homebrew Launcher builds.
uint32_t __stacksize__ = 0x40000;

static UpdateRelease availableUpdate;
static const char *launcherArgument;

static bool updateProgress(void *context, const char *label, uint32_t done, uint32_t total) {
    UiState *ui = context;
    if (!aptMainLoop()) { ui->running = false; return false; }
    hidScanInput();
    if (hidKeysDown() & KEY_B) return false;
    if (total) snprintf(ui->message, sizeof(ui->message), "%s\n%lu%%  %.1f / %.1f MiB", label,
                        (unsigned long)((uint64_t)done * 100 / total), done / 1048576.0, total / 1048576.0);
    else snprintf(ui->message, sizeof(ui->message), "%s\nB to cancel", label);
    // Poll cancellation every worker tick, but redraw at most 20 times/second.
    static uint64_t lastDraw;
    uint64_t now = osGetTime();
    if (!lastDraw || now - lastDraw >= 50) { uiGpuDraw(ui); lastDraw = now; }
    return true;
}

static void checkUpdate(UiState *ui, bool automatic) {
    if (automatic && !updateNetworkAvailable()) {
        startupTrace("Automatic update check skipped: Wi-Fi unavailable");
        return;
    }
    startupTrace("Entering update check");
    UiMode previous = ui->mode;
    ui->busy = true;
    uiMessage(ui, "Checking updates", "Connecting securely. B to cancel.");
    uiGpuDraw(ui);
    UpdateRelease release;
    const char *error = updateCheckThreaded(&release, updateProgress, ui);
    startupTrace(error ? "Update check returned an error" : "Update check completed");
    ui->busy = false;
    ui->mode = previous;
    if (error) {
        // A Wi-Fi link does not guarantee internet access. Background failures
        // quietly return to the UI; an explicit manual check can explain them.
        if (!automatic) uiMessage(ui, "Update check", error);
        return;
    }
    availableUpdate = release;
    snprintf(ui->updateVersion, sizeof(ui->updateVersion), "%s", release.version);
    ui->updateAvailable = updateVersionCompare(release.version, PET3DS_VERSION) > 0;
    ui->mode = ui->updateAvailable ? UI_UPDATE_PROMPT : automatic ? previous : UI_UPDATES;
}

static void detectHome(UiState *ui) {
    u64 running = 0;
    if (R_SUCCEEDED(APT_GetAppletInfo(APPID_HOMEMENU, &running, NULL, NULL, NULL, NULL))) {
        ui->detectedRegion = homeRegionFromTitle(running);
    }
    if (R_FAILED(amInit())) return;
    if (ui->detectedRegion == HOME_UNKNOWN) {
        unsigned found = 0;
        HomeRegion candidate = HOME_UNKNOWN;
        for (HomeRegion region = HOME_USA; region < HOME_UNKNOWN; region++) {
            u64 title = homeRegionInfo(region)->titleId;
            AM_TitleEntry entry;
            if (R_SUCCEEDED(AM_GetTitleInfo(MEDIATYPE_NAND, 1, &title, &entry))) {
                candidate = region;
                found++;
            }
        }
        // Ambiguous/missing titles require manual selection; never assume USA.
        if (found == 1) ui->detectedRegion = candidate;
    }
    if (ui->detectedRegion != HOME_UNKNOWN) {
        u64 title = homeRegionInfo(ui->detectedRegion)->titleId;
        AM_TitleEntry entry;
        if (R_SUCCEEDED(AM_GetTitleInfo(MEDIATYPE_NAND, 1, &title, &entry))) ui->homeVersion = entry.version;
    }
    amExit();
}

static HomeRegion selectedRegion(const UiState *ui) {
    return ui->home.region == HOME_AUTO ? ui->detectedRegion : ui->home.region;
}

static const char *compatibility(const UiState *ui, bool patch) {
    HomeRegion region = selectedRegion(ui);
    const HomeRegionInfo *profile = homeRegionInfo(region);
    if (!profile->titleId) return "Could not detect HOME. Select its region in HOME settings.";
    if (ui->detectedRegion != HOME_UNKNOWN && region != ui->detectedRegion) {
        return "The selected region does not match the detected HOME Menu.";
    }
    if (patch && !profile->battery && !profile->pets) return "No patch profile is available for this HOME region.";
    if (patch && ui->home.battery && !profile->battery) return "Battery percentage is supported for USA, EUR and JPN.";
    if (R_FAILED(amInit())) return "Could not verify the HOME version.";
    u64 title = profile->titleId;
    AM_TitleEntry entry;
    Result result = AM_GetTitleInfo(MEDIATYPE_NAND, 1, &title, &entry);
    amExit();
    if (R_FAILED(result)) return "The selected HOME title is not installed on this console.";
    return !patch || entry.version == profile->version ? NULL : "This HOME version is not supported by the selected patch profile.";
}

static bool saveSelection(UiState *ui) {
    return homeOptionsSave(&ui->home) && configSave(ui->pets, ui->count);
}

static void homeApplied(UiState *ui, const char *title) {
    ui->consoleRestart = homeRestartRequired() || (lumaRuntimePatching() == LUMA_DISABLED && lumaStoredPatching() == LUMA_ENABLED);
    ui->homeReload = !ui->consoleRestart && lumaHomeReloadSupported() && lumaRuntimePatching() == LUMA_ENABLED;
    if (homeBackupCleanupPending()) {
        uiMessage(ui, title, ui->homeReload ?
            "HOME updated. Some old backups could not be deleted; the latest was kept. Return to HOME to load your changes." :
            "HOME updated. Some old backups could not be deleted; the latest was kept. Restart the console to load your changes.");
        return;
    }
    if (ui->consoleRestart) {
        uiMessage(ui, title, "Updated HOME code needs one console restart. After loading this engine, pet changes can reload HOME. Your selection is kept.");
        return;
    }
    uiMessage(ui, title, ui->homeReload ?
        "Your HOME changes are saved. Return to HOME to reload the menu and apply them. Your selection is kept." :
        "Your HOME changes are saved. Restart the console to load them. Your selection is kept.");
}

static void command(UiState *ui, UiAction action, unsigned index) {
    if (!uiCommand(ui, action, index)) return;
    if (action == UI_LUMA_ENABLE) {
        if (!lumaConfigWritable()) { uiMessage(ui, "Luma configuration", "Enable game patching manually in Luma's boot menu. This configuration cannot be edited safely here."); return; }
        const char *error = lumaEnablePatching();
        if (error) { uiMessage(ui, "Luma configuration", error); return; }
        command(ui, UI_APPLY, 0);
    } else if (action == UI_UPDATE_CHECK) {
        checkUpdate(ui, false);
    } else if (action == UI_UPDATE_INSTALL) {
        if (!saveSelection(ui)) { uiMessage(ui, "Save failed", storageError()); return; }
        ui->dirty = false;
        ui->busy = true;
        uiMessage(ui, "Updating Pet3DS", "Downloading and verifying the new version. B to cancel.");
        uiGpuDraw(ui);
        aptSetSleepAllowed(false);
        const char *error = updateInstallThreaded(&availableUpdate, launcherArgument, updateProgress, ui);
        aptSetSleepAllowed(true);
        ui->busy = false;
        ui->mode = UI_UPDATES;
        if (error) {
            ui->exitAfterMessage = updateRomfsDetached();
            uiMessage(ui, "Update failed", error);
        }
        else {
            ui->updateInstalled = true;
            ui->updateAvailable = false;
            ui->updateRestart = !envIsHomebrew();
            uiMessage(ui, "Update installed", ui->updateRestart ?
                "Restart Pet3DS to open the updated version. Your selection is kept." :
                "Close and reopen Pet3DS from Homebrew Launcher. Your selection is kept.");
        }
    } else if (action == UI_SAVE || action == UI_EXIT_SAVE) {
        if (saveSelection(ui)) {
            ui->dirty = false;
            uiStatus(ui, "Selection saved");
            if (action == UI_EXIT_SAVE) ui->running = false;
        } else uiMessage(ui, "Save failed", storageError());
    } else if (action == UI_APPLY) {
        HomeRegion region = selectedRegion(ui);
        unsigned count = ui->home.pets && homeRegionInfo(region)->pets ? ui->count : 0;
        const char *error = compatibility(ui, count != 0 || ui->home.battery);
        if (!error && count && ui->home.battery && !homeRegionInfo(region)->combined) {
            error = "EUR currently supports pets or battery separately. Turn off one option in HOME settings.";
        }
        if (error) {
            uiMessage(ui, "Compatibility", error);
            return;
        }
        if (count || ui->home.battery) {
            LumaPatching stored = lumaStoredPatching();
            if (stored == LUMA_DISABLED && lumaRuntimePatching() != LUMA_ENABLED) {
                if (!lumaConfigWritable()) {
                    uiMessage(ui, "Luma game patching", "Enable game patching in Luma's boot menu, then reopen Pet3DS. Your Luma config was not changed."); return;
                }
                ui->returnMode = ui->mode; ui->mode = UI_LUMA_PROMPT; ui->lumaApplyPending = true;
                return;
            }
            if (stored == LUMA_UNKNOWN && lumaRuntimePatching() != LUMA_ENABLED) {
                uiMessage(ui, "Luma game patching", "Could not verify game patching. Enable it in Luma's boot menu, then reopen Pet3DS."); return;
            }
        }
        if (!saveSelection(ui)) {
            uiMessage(ui, "Save failed", storageError());
            return;
        }
        ui->dirty = false;
        ui->busy = true;
        uiMessage(ui, "Applying HOME", "Preparing the selected patches and a HOME backup.");
        uiGpuDraw(ui);
        error = homeApplyOptions(ui->pets, count, osGetTime(), region, ui->home.battery);
        ui->busy = false;
        if (error) uiMessage(ui, "Apply failed", error);
        else homeApplied(ui, ui->home.battery ? "HOME patches applied" : count ? "Pets applied" : "Stock HOME ready");
    } else if (action == UI_RESTORE) {
        const char *error = compatibility(ui, false);
        if (error) { uiMessage(ui, "Compatibility", error); return; }
        ui->busy = true;
        uiMessage(ui, "Restoring HOME", "Backing up the active patch.");
        uiGpuDraw(ui);
        error = homeRestoreRegion(osGetTime(), selectedRegion(ui));
        ui->busy = false;
        if (error) uiMessage(ui, "Restore failed", error);
        else homeApplied(ui, "Stock HOME ready");
    }
}

static void keys(UiState *ui, u32 down) {
    if (down & KEY_START) { command(ui, UI_EXIT, 0); return; }
    if (down & KEY_B) { command(ui, UI_BACK, 0); return; }
    if (ui->mode == UI_MESSAGE) {
        if (down & KEY_A) command(ui, UI_DISMISS, 0);
        return;
    }
    if (ui->mode == UI_LUMA_PROMPT) {
        if (down & KEY_A) command(ui, UI_LUMA_ENABLE, 0);
        return;
    }
    if (ui->mode == UI_EXIT_PROMPT) {
        if (down & KEY_A) command(ui, UI_EXIT_SAVE, 0);
        if (down & KEY_X) command(ui, UI_EXIT_DISCARD, 0);
        return;
    }
    if (ui->mode == UI_UPDATE_PROMPT) {
        if (down & KEY_A) command(ui, UI_UPDATE_INSTALL, 0);
        return;
    }
    if (ui->mode == UI_UPDATES) {
        if (down & KEY_X) command(ui, UI_UPDATE_CHECK, 0);
        if (down & KEY_A) command(ui, UI_UPDATE_OFFER, 0);
        return;
    }
    if (down & KEY_SELECT) { command(ui, UI_SAVE, 0); return; }
    if (ui->mode == UI_HOME_OPTIONS) {
        if (down & KEY_Y) { command(ui, UI_UPDATES_OPEN, 0); return; }
        if (down & KEY_A) command(ui, UI_APPLY, 0);
        if (down & KEY_LEFT || down & KEY_RIGHT) command(ui, UI_HOME_REGION, 0);
        if (down & KEY_X) command(ui, UI_BATTERY, 0);
        if (down & KEY_L) command(ui, UI_HOME_PETS, 0);
        return;
    }
    if (ui->mode == UI_EDITOR) {
        if (down & KEY_A) { command(ui, UI_COMMIT, 0); return; }
        if (down & KEY_L) command(ui, UI_COLOR_PREVIOUS, 0);
        if (down & KEY_R) command(ui, UI_COLOR_NEXT, 0);
        if (down & KEY_LEFT) command(ui, ui->draft.automatic ? UI_COLOR_PREVIOUS : UI_ANIMATION_PREVIOUS, 0);
        if (down & KEY_RIGHT) command(ui, ui->draft.automatic ? UI_COLOR_NEXT : UI_ANIMATION_NEXT, 0);
        if (down & KEY_UP) command(ui, UI_SCREEN_TOP, 0);
        if (down & KEY_DOWN) command(ui, UI_SCREEN_BOTTOM, 0);
        if (down & KEY_X) command(ui, UI_TILT, 0);
        if (down & KEY_Y) command(ui, ui->draft.scale == 1 ? UI_SIZE_LARGE : UI_SIZE_SMALL, 0);
    } else {
        if (down & KEY_Y) { command(ui, UI_UPDATES_OPEN, 0); return; }
        if (down & KEY_LEFT) uiFocusMove(ui, -1);
        if (down & KEY_RIGHT) uiFocusMove(ui, 1);
        if (down & KEY_UP) uiFocusMove(ui, -2);
        if (down & KEY_DOWN) uiFocusMove(ui, 2);
        if (down & KEY_L) command(ui, UI_PAGE_PREVIOUS, 0);
        if (down & KEY_R) command(ui, UI_PAGE_NEXT, 0);
        if (down & KEY_A) command(ui, uiItemCount(ui) ? UI_PICK_CARD : UI_TAB_CATALOGUE, uiFocus(ui));
        if (ui->tab == UI_PETS && (down & KEY_ZR)) command(ui, UI_APPLY, 0);
        if (ui->tab == UI_PETS && (down & KEY_ZL)) command(ui, UI_RESTORE, 0);
    }
}

static void errorScreen(const char *message) {
    consoleInit(GFX_BOTTOM, NULL);
    printf("Pet3DS v" PET3DS_VERSION "\n\n%s\n\nSTART to exit", message);
    while (aptMainLoop()) {
        hidScanInput();
        if (hidKeysDown() & KEY_START) break;
        gfxFlushBuffers();
        gspWaitForVBlank();
    }
}

int main(int argc, char **argv) {
    startupTrace("Pet3DS startup test 8: entered main");
    launcherArgument = argc > 0 ? argv[0] : NULL;
    gfxInitDefault();
    startupTrace("Graphics initialized");
    startupTrace("Opening RomFS");
    if (R_FAILED(romfsInit())) {
        errorScreen("Could not open the resources.");
        gfxExit();
        return 1;
    }
    startupTrace("RomFS opened; loading selection");
    UiState ui;
    uiInit(&ui);
    startupTrace("Selection loaded; detecting HOME");
    detectHome(&ui);
    startupTrace("HOME detected; checking pending operations");
    ui.seed = (uint32_t)osGetTime();
    const char *recovery = homeRecover();
    if (recovery) uiMessage(&ui, "Pending installation", recovery);
    else if (homeRestartRequired()) homeApplied(&ui, "HOME restart pending");
    else if (homeBackupCleanupPending()) homeApplied(&ui, "HOME recovery completed");
    startupTrace("Pending operations checked; initializing GPU");
    if (!uiGpuInit(&ui)) {
        startupTrace("GPU initialization returned failure");
        uiGpuFree();
        errorScreen(uiGpuError());
        uiFree(&ui);
        romfsExit();
        gfxExit();
        return 1;
    }
    startupTrace("GPU ready; entering first frame");
    bool firstFrame = true;
#ifdef PET3DS_STARTUP_TEST
    bool automaticCheckPending = false;
    uiStatus(&ui, "Diagnostic: automatic update check paused");
#else
    bool automaticCheckPending = ui.mode == UI_LIST;
#endif
    float startupElapsed = 0;
    uint64_t previous = osGetTime();
    hidSetRepeatParameters(24, 7);
    bool sensorEnabled = false;
    while (aptMainLoop() && ui.running) {
        hidScanInput();
        touchPosition touch;
        hidTouchRead(&touch);
        UiHit hit = uiTouch(&ui, (hidKeysHeld() & KEY_TOUCH) != 0, touch.px, touch.py);
        if (hit.action != UI_NONE) command(&ui, hit.action, hit.index);
        if (!ui.running) break;
        u32 down = hidKeysDown() & ~KEY_TOUCH;
        down |= hidKeysDownRepeat() & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT);
        keys(&ui, down);
        if (!ui.running) break;
        uint64_t now = osGetTime();
        float elapsed = (now - previous) / 1000.0f;
        if (elapsed > 0.1f) elapsed = 0.1f;
        previous = now;
        uint32_t tick = (uint32_t)svcGetSystemTick();
        ui.tiltDirection = tiltRead(&ui.tilt, hidSharedMem, tick, elapsed);
        if (tiltEnableDue(&ui.tilt, tick) && R_SUCCEEDED(HIDUSER_EnableAccelerometer())) sensorEnabled = true;
        uiStep(&ui, elapsed);
        uiGpuDraw(&ui);
        if (firstFrame) { startupTrace("First frame call returned"); firstFrame = false; }
        startupElapsed += elapsed;
        if (automaticCheckPending && startupElapsed >= 1 && ui.mode == UI_LIST && !ui.touching) {
            automaticCheckPending = false;
            checkUpdate(&ui, true);
            previous = osGetTime();
        }
    }
    if (sensorEnabled) HIDUSER_DisableAccelerometer();
    uiGpuFree();
    bool restart = ui.updateRestart;
    bool reloadHome = ui.homeReload;
    bool restartConsole = ui.consoleRestart;
    uiFree(&ui);
    if (!updateRomfsDetached()) romfsExit();
    gfxExit();
    if (restartConsole) {
        if (R_SUCCEEDED(APT_HardwareResetAsync())) homeRestartCompleted();
        else {
            gfxInitDefault();
            errorScreen("Could not request the console restart. Restart it manually to load the updated HOME engine.");
            gfxExit();
        }
    } else if (restart) aptSetChainloaderToSelf();
    else if (reloadHome && !lumaRequestHomeReload()) {
        gfxInitDefault();
        errorScreen("Could not reload HOME Menu. Your patches are saved. Restart the console to load them.");
        gfxExit();
    }
    return 0;
}
