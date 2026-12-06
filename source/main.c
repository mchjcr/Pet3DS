#include <3ds.h>
#include <stdio.h>

#include "home_install.h"
#include "home_profile.h"
#include "ui.h"
#include "ui_gpu.h"
#include "storage.h"
#include "app_version.h"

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

static void command(UiState *ui, UiAction action, unsigned index) {
    if (!uiCommand(ui, action, index)) return;
    if (action == UI_SAVE || action == UI_EXIT_SAVE) {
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
        else if (ui->home.battery) uiMessage(ui, "HOME patches applied", count ?
            "Restart to see your pets and battery percentage. The percentage replaces the HUD date." :
            "Restart to see the battery percentage in place of the HUD date. No pet patch was installed.");
        else if (count) uiMessage(ui, "Pets applied", "Restart the console to see your selection in the HOME Menu.");
        else uiMessage(ui, "Stock HOME ready", "Restart the console to load stock HOME. Your selection is kept.");
    } else if (action == UI_RESTORE) {
        const char *error = compatibility(ui, false);
        if (error) { uiMessage(ui, "Compatibility", error); return; }
        ui->busy = true;
        uiMessage(ui, "Restoring HOME", "Backing up the active patch.");
        uiGpuDraw(ui);
        error = homeRestoreRegion(osGetTime(), selectedRegion(ui));
        ui->busy = false;
        if (error) uiMessage(ui, "Restore failed", error);
        else uiMessage(ui, "Stock HOME ready", "Restart the console to load stock HOME. Your pet selection is kept.");
    }
}

static void keys(UiState *ui, u32 down) {
    if (down & KEY_START) { command(ui, UI_EXIT, 0); return; }
    if (down & KEY_B) { command(ui, UI_BACK, 0); return; }
    if (ui->mode == UI_MESSAGE) {
        if (down & KEY_A) command(ui, UI_DISMISS, 0);
        return;
    }
    if (ui->mode == UI_EXIT_PROMPT) {
        if (down & KEY_A) command(ui, UI_EXIT_SAVE, 0);
        if (down & KEY_X) command(ui, UI_EXIT_DISCARD, 0);
        return;
    }
    if (down & KEY_SELECT) { command(ui, UI_SAVE, 0); return; }
    if (ui->mode == UI_HOME_OPTIONS) {
        if (down & KEY_A) command(ui, UI_APPLY, 0);
        if (down & KEY_LEFT || down & KEY_RIGHT) command(ui, UI_HOME_REGION, 0);
        if (down & KEY_X) command(ui, UI_BATTERY, 0);
        if (down & KEY_Y) command(ui, UI_HOME_PETS, 0);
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
    (void)argc;
    (void)argv;
    gfxInitDefault();
    if (R_FAILED(romfsInit())) {
        errorScreen("Could not open the resources.");
        gfxExit();
        return 1;
    }
    UiState ui;
    uiInit(&ui);
    detectHome(&ui);
    ui.seed = (uint32_t)osGetTime();
    const char *recovery = homeRecover();
    if (recovery) uiMessage(&ui, "Pending installation", recovery);
    if (!uiGpuInit(&ui)) {
        uiGpuFree();
        errorScreen("Could not initialize the graphical interface.");
        uiFree(&ui);
        romfsExit();
        gfxExit();
        return 1;
    }
    uint64_t previous = osGetTime();
    hidSetRepeatParameters(24, 7);
    bool sensorEnabled = false;
    while (aptMainLoop() && ui.running) {
        hidScanInput();
        touchPosition touch;
        hidTouchRead(&touch);
        UiHit hit = uiTouch(&ui, (hidKeysHeld() & KEY_TOUCH) != 0, touch.px, touch.py);
        if (hit.action != UI_NONE) command(&ui, hit.action, hit.index);
        u32 down = hidKeysDown() & ~KEY_TOUCH;
        down |= hidKeysDownRepeat() & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT);
        keys(&ui, down);
        uint64_t now = osGetTime();
        float elapsed = (now - previous) / 1000.0f;
        if (elapsed > 0.1f) elapsed = 0.1f;
        previous = now;
        uint32_t tick = (uint32_t)svcGetSystemTick();
        ui.tiltDirection = tiltRead(&ui.tilt, hidSharedMem, tick, elapsed);
        if (tiltEnableDue(&ui.tilt, tick) && R_SUCCEEDED(HIDUSER_EnableAccelerometer())) sensorEnabled = true;
        uiStep(&ui, elapsed);
        uiGpuDraw(&ui);
    }
    if (sensorEnabled) HIDUSER_DisableAccelerometer();
    uiGpuFree();
    uiFree(&ui);
    romfsExit();
    gfxExit();
    return 0;
}
