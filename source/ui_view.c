#include "ui_view.h"
#include "ui_catalogue.h"
#include "catalogue.h"
#include "app_version.h"

#include <stdio.h>
#include <string.h>

#define RGB(r, g, b) ((uint32_t)(r) | (uint32_t)(g) << 8 | (uint32_t)(b) << 16 | 0xFF000000u)
static const uint32_t INK = RGB(23, 42, 57), MUTED = RGB(94, 113, 125);
static const uint32_t SURFACE = RGB(242, 247, 247), WHITE = RGB(255, 255, 255);
static const uint32_t BORDER = RGB(216, 229, 230), ACCENT = RGB(19, 131, 123);
static const uint32_t SELECTED = RGB(218, 242, 233), PRESSED = RGB(184, 224, 211);
static const uint32_t DANGER = RGB(178, 66, 72), DARK = RGB(16, 32, 46);
static const uint32_t DEEP_ACCENT = RGB(12, 103, 97);

static bool pressed(const UiState *ui, UiHit hit) {
    return ui->touching && ui->pressed.action == hit.action && ui->pressed.index == hit.index &&
           ui->pressed.rect.x == hit.rect.x && ui->pressed.rect.y == hit.rect.y &&
           ui->touchX >= hit.rect.x && ui->touchX < hit.rect.x + hit.rect.width &&
           ui->touchY >= hit.rect.y && ui->touchY < hit.rect.y + hit.rect.height;
}

static void text(const UiCanvas *c, UiRect rect, float scale, uint32_t color, const char *label, UiTextAlign align) {
    c->text(c->context, rect, scale, color, label, align);
}

static const char *buttonLabel(const UiState *ui, UiAction action) {
    switch (action) {
        case UI_TAB_PETS: return "My pets";
        case UI_TAB_CATALOGUE: return ui->count ? "Catalog" : "Choose a pet";
        case UI_PAGE_PREVIOUS: case UI_COLOR_PREVIOUS: case UI_ANIMATION_PREVIOUS: return "‹";
        case UI_BACK: return ui->mode == UI_EDITOR ? "‹" : "Back";
        case UI_PAGE_NEXT: case UI_COLOR_NEXT: case UI_ANIMATION_NEXT: return "›";
        case UI_PREVIEW_TOP: case UI_SCREEN_TOP: return "Top";
        case UI_PREVIEW_BOTTOM: case UI_SCREEN_BOTTOM: return "Bottom";
        case UI_MODE_AUTO: return "Automatic";
        case UI_MODE_FIXED: return "Fixed animation";
        case UI_TILT: return ui->draft.profile.speed <= 0 ? "Does not move" : ui->draft.tilt ? "Tilt: On" : "Tilt: Off";
        case UI_SIZE_SMALL: return "Normal";
        case UI_SIZE_LARGE: return "Large";
        case UI_COMMIT: return ui->newPet ? "Add" : "Done";
        case UI_DELETE: return "Delete";
        case UI_SAVE: return "Save";
        case UI_APPLY: return "Apply";
        case UI_RESTORE: return "Stock";
        case UI_PICK_CARD: return "Choose";
        case UI_EXIT_SAVE: return "Save and exit";
        case UI_EXIT_DISCARD: return "Exit without saving";
        case UI_DISMISS: return ui->consoleRestart ? "Restart console" : ui->homeReload ? "Return to HOME" : ui->updateRestart ? "Restart Pet3DS" : ui->updateInstalled || ui->exitAfterMessage ? "Close Pet3DS" : "OK";
        case UI_LUMA_ENABLE: return "Enable and apply";
        case UI_HOME_SETTINGS: return "HOME";
        case UI_UPDATES_OPEN: return "Updates";
        case UI_UPDATE_CHECK: return "Check for updates";
        case UI_UPDATE_OFFER: return "Update Pet3DS";
        case UI_UPDATE_INSTALL: return "Install update";
        case UI_BATTERY: return ui->home.battery ? "Battery percentage: On" : "Battery percentage: Off";
        case UI_HOME_PETS: {
            HomeRegion region = ui->home.region == HOME_AUTO ? ui->detectedRegion : ui->home.region;
            return !homeRegionInfo(region)->pets ? "Pets unavailable" : ui->home.pets ? "Pets in HOME: On" : "Pets in HOME: Off";
        }
        default: return "";
    }
}

static bool chosen(const UiState *ui, UiAction action) {
    switch (action) {
        case UI_TAB_PETS: return ui->tab == UI_PETS;
        case UI_TAB_CATALOGUE: return ui->tab == UI_CATALOGUE;
        case UI_PREVIEW_TOP: return ui->previewScreen == 1;
        case UI_PREVIEW_BOTTOM: return ui->previewScreen == 0;
        case UI_SCREEN_TOP: return ui->draft.screen == 1;
        case UI_SCREEN_BOTTOM: return ui->draft.screen == 0;
        case UI_MODE_AUTO: return ui->draft.automatic != 0;
        case UI_MODE_FIXED: return ui->draft.automatic == 0;
        case UI_TILT: return ui->draft.tilt != 0;
        case UI_SIZE_SMALL: return ui->draft.scale == 1;
        case UI_SIZE_LARGE: return ui->draft.scale == 2;
        case UI_BATTERY: return ui->home.battery;
        case UI_HOME_PETS: return ui->home.pets;
        default: return false;
    }
}

static void button(const UiState *ui, const UiCanvas *c, UiHit hit) {
    bool primary = hit.action == UI_APPLY || hit.action == UI_COMMIT || hit.action == UI_DISMISS || hit.action == UI_UPDATE_INSTALL ||
                   hit.action == UI_EXIT_SAVE || (hit.action == UI_PICK_CARD && hit.rect.y > 200) ||
                   (hit.action == UI_TAB_CATALOGUE && hit.rect.y > 40);
    bool active = chosen(ui, hit.action);
    bool down = pressed(ui, hit);
    uint32_t fill = active ? SELECTED : WHITE;
    uint32_t color = INK;
    if (primary) { fill = ACCENT; color = WHITE; }
    if (hit.action == UI_DELETE || hit.action == UI_EXIT_DISCARD) color = DANGER;
    if (!hit.enabled) { fill = BORDER; color = MUTED; }
    if (down && hit.enabled) fill = primary ? RGB(12, 103, 97) : PRESSED;
    c->rect(c->context, hit.rect, 7, active ? ACCENT : BORDER);
    UiRect inner = {hit.rect.x + 1, hit.rect.y + 1, hit.rect.width - 2, hit.rect.height - 2};
    c->rect(c->context, inner, 6, fill);
    const char *label = buttonLabel(ui, hit.action);
    char count[48];
    if (hit.action == UI_HOME_REGION) {
        const char *name = homeRegionInfo(ui->home.region)->name;
        snprintf(count, sizeof(count), ui->home.region == HOME_AUTO ? "Region: Auto (%s)" : "Region: %s",
                 ui->home.region == HOME_AUTO ? homeRegionInfo(ui->detectedRegion)->name : name);
        label = count;
    }
    if (hit.action == UI_TAB_PETS) {
        snprintf(count, sizeof(count), "My pets %u/%u", ui->count, MAX_PETS);
        label = count;
    }
    if (hit.action == UI_TAB_CATALOGUE && hit.rect.y < 40) label = "Catalog";
    if (hit.action == UI_BACK && hit.rect.y > 100) label = ui->mode == UI_EDITOR ? "Cancel" : "Back";
    if (hit.action == UI_COMMIT && !hit.enabled) label = "Pet limit reached";
    float scale = hit.rect.width < 60 ? 0.38f : 0.46f;
    if (hit.action == UI_PAGE_PREVIOUS || hit.action == UI_PAGE_NEXT ||
        hit.action == UI_COLOR_PREVIOUS || hit.action == UI_COLOR_NEXT ||
        hit.action == UI_ANIMATION_PREVIOUS || hit.action == UI_ANIMATION_NEXT ||
        (hit.action == UI_BACK && hit.rect.y < 40)) scale = 0.75f;
    text(c, inner, scale, color, label, UI_TEXT_CENTER);
}

static void card(const UiState *ui, const UiCanvas *c, UiHit hit) {
    unsigned variant;
    if (ui->tab == UI_PETS) variant = ui->pets[hit.index].variant;
    else variant = UI_VARIANTS[UI_SPECIES[hit.index].first];
    bool active = hit.index == uiFocus(ui);
    bool down = pressed(ui, hit);
    c->rect(c->context, (UiRect){hit.rect.x, hit.rect.y + 2, hit.rect.width, hit.rect.height}, 9, BORDER);
    c->rect(c->context, hit.rect, 9, active ? ACCENT : BORDER);
    c->rect(c->context, (UiRect){hit.rect.x + 1, hit.rect.y + 1, hit.rect.width - 2, hit.rect.height - 2}, 8, down ? PRESSED : active ? SELECTED : WHITE);
    c->thumbnail(c->context, variant, (UiRect){hit.rect.x + 5, hit.rect.y + 7, 42, 40});
    text(c, (UiRect){hit.rect.x + 52, hit.rect.y + 5, 86, 18}, 0.48f, INK, uiSpeciesLabel(variant), UI_TEXT_LEFT);
    char label[80];
    if (ui->tab == UI_PETS) {
        uiColorLabel(variant, label, sizeof(label));
        text(c, (UiRect){hit.rect.x + 52, hit.rect.y + 24, 86, 13}, 0.36f, MUTED, label, UI_TEXT_LEFT);
        const Pet *pet = ui->pets + hit.index;
        snprintf(label, sizeof(label), "%s · %s · %u×", pet->screen ? "Top" : "Btm", pet->automatic ? "Auto" : "Fixed", pet->scale);
        text(c, (UiRect){hit.rect.x + 52, hit.rect.y + 38, 86, 12}, 0.32f, DEEP_ACCENT, label, UI_TEXT_LEFT);
    } else {
        unsigned colors = UI_SPECIES[hit.index].count;
        snprintf(label, sizeof(label), colors > 1 ? "%u colors" : "%u color", colors);
        text(c, (UiRect){hit.rect.x + 52, hit.rect.y + 24, 86, 13}, 0.34f, MUTED, uiSpeciesGroup(variant), UI_TEXT_LEFT);
        if (colors > 1) {
            snprintf(label, sizeof(label), !strcmp(uiSpeciesGroup(variant), "Doki Doki") ? "%u characters" : "%u styles", colors);
            text(c, (UiRect){hit.rect.x + 52, hit.rect.y + 38, 86, 12}, 0.32f, DEEP_ACCENT, label, UI_TEXT_LEFT);
        }
    }
}

static void editor(const UiState *ui, const UiCanvas *c) {
    text(c, (UiRect){54, 9, 254, 27}, 0.64f, INK, uiSpeciesLabel(ui->draft.variant), UI_TEXT_LEFT);
    c->rect(c->context, (UiRect){12, 44, 64, 40}, 8, WHITE);
    c->thumbnail(c->context, ui->draft.variant, (UiRect){20, 48, 48, 32});
    char color[80];
    uiColorLabel(ui->draft.variant, color, sizeof(color));
    text(c, (UiRect){120, 36, 152, 11}, 0.34f, MUTED,
         !strcmp(uiSpeciesGroup(ui->draft.variant), "Doki Doki") ? "Character" : "Color", UI_TEXT_CENTER);
    text(c, (UiRect){120, 49, 152, 32}, 0.49f, INK, color, UI_TEXT_CENTER);
    text(c, (UiRect){12, 86, 296, 12}, 0.35f, MUTED, "Screen", UI_TEXT_LEFT);
    text(c, (UiRect){12, 130, 296, 11}, 0.34f, MUTED, "Behavior", UI_TEXT_LEFT);
    if (ui->draft.automatic) {
        bool climbs = ui->draft.profile.nextCount[PET_CLIMB] > 0;
        if (climbs) text(c, (UiRect){164, 86, 144, 12}, 0.35f, DEEP_ACCENT, "Can climb", UI_TEXT_CENTER);
    } else text(c, (UiRect){196, 176, 84, 28}, 0.37f, INK, uiAnimationLabel(&ui->draft), UI_TEXT_CENTER);
}

static void preview(const UiState *ui, const UiCanvas *c) {
    bool draft = ui->mode == UI_EDITOR || ui->tab == UI_CATALOGUE ||
                 (ui->mode == UI_MESSAGE && ui->returnMode == UI_EDITOR);
    unsigned screen = draft ? ui->draft.screen : ui->previewScreen;
    float width = screen ? 400 : 320;
    float scale = 0.8f;
    int origin = (int)((400 - width * scale) * 0.5f);
    c->screen(c->context, 0);
    c->rect(c->context, (UiRect){0, 0, 400, 240}, 0, DARK);
    c->thumbnail(c->context, UI_ICON_INDEX, (UiRect){12, 4, 24, 24});
    text(c, (UiRect){44, 5, 110, 24}, 0.63f, RGB(231, 248, 242), "Pet3DS", UI_TEXT_LEFT);
    c->rect(c->context, (UiRect){158, 8, 94, 17}, 5, RGB(27, 63, 71));
    text(c, (UiRect){160, 8, 90, 17}, 0.34f, RGB(169, 220, 201), "v" PET3DS_VERSION, UI_TEXT_CENTER);
    text(c, (UiRect){262, 8, 126, 17}, 0.38f, RGB(145, 190, 188), screen ? "Top screen" : "Bottom screen", UI_TEXT_CENTER);
    c->rect(c->context, (UiRect){origin, 32, (int)(width * scale), 192}, 9, RGB(25, 50, 65));
    c->rect(c->context, (UiRect){origin, 223, (int)(width * scale), 1}, 0, RGB(77, 122, 120));
    if (draft && ui->draft.animation.frameCount) {
        const Pet *pet = &ui->draft;
        unsigned cell = pet->profile.first[pet->profile.sprite[pet->motion.state]] + pet->motion.frame;
        PetPosition position = motionPosition(&pet->profile, &pet->motion, &pet->bounds[cell], width);
        c->pet(c->context, pet, origin + position.x * scale, 32 + position.y * scale, pet->scale * scale);
    } else if (!draft) {
        unsigned shown = 0;
        for (unsigned i = 0; i < ui->count; i++) {
            const Pet *pet = ui->pets + i;
            if (pet->screen != screen) continue;
            shown++;
            unsigned cell = pet->profile.first[pet->profile.sprite[pet->motion.state]] + pet->motion.frame;
            PetPosition position = motionPosition(&pet->profile, &pet->motion, &pet->bounds[cell], width);
            c->pet(c->context, pet, origin + position.x * scale, 32 + position.y * scale, pet->scale * scale);
        }
        if (!ui->count) c->thumbnail(c->context, UI_ICON_INDEX, (UiRect){164, 92, 72, 72});
        else if (!shown) text(c, (UiRect){origin + 8, 112, (int)(width * scale) - 16, 24}, 0.45f, RGB(145, 190, 188), "This screen is empty", UI_TEXT_CENTER);
    }
    if (ui->statusTime > 0) text(c, (UiRect){12, 226, 376, 13}, 0.37f, RGB(160, 215, 198), ui->status, UI_TEXT_CENTER);
    else if (ui->dirty) text(c, (UiRect){12, 226, 376, 13}, 0.37f, RGB(250, 208, 132), "Unsaved changes", UI_TEXT_CENTER);
}

void uiRender(const UiState *ui, const UiCanvas *c) {
    preview(ui, c);
    c->screen(c->context, 1);
    c->rect(c->context, (UiRect){0, 0, 320, 240}, 0, SURFACE);
    if (ui->mode == UI_LUMA_PROMPT) {
        c->rect(c->context, (UiRect){16, 24, 288, 200}, 13, WHITE);
        text(c, (UiRect){32, 34, 256, 28}, 0.55f, INK, "Enable Luma game patching?", UI_TEXT_LEFT);
        text(c, (UiRect){32, 68, 256, 70}, 0.42f, MUTED,
             "Pet3DS needs this option. Other Luma patches will also load. A backup is kept. Restart the console once after enabling it.", UI_TEXT_WRAP);
    } else if (ui->mode == UI_UPDATE_PROMPT) {
        c->rect(c->context, (UiRect){16, 24, 288, 200}, 13, WHITE);
        char title[64];
        snprintf(title, sizeof(title), "Install v%s?", ui->updateVersion);
        text(c, (UiRect){32, 42, 256, 28}, 0.6f, INK, title, UI_TEXT_LEFT);
        text(c, (UiRect){32, 78, 256, 60}, 0.44f, MUTED,
             "Your selection will be saved. Keep power on. Reopen Pet3DS after installation.", UI_TEXT_WRAP);
    } else if (ui->mode == UI_UPDATES) {
        text(c, (UiRect){12, 8, 296, 28}, 0.64f, INK, "Pet3DS updates", UI_TEXT_LEFT);
        char version[96];
        snprintf(version, sizeof(version), "Installed: v%s", PET3DS_VERSION);
        text(c, (UiRect){12, 44, 296, 24}, 0.46f, INK, version, UI_TEXT_LEFT);
        snprintf(version, sizeof(version), ui->updateInstalled ? "Update installed. Reopen Pet3DS." : ui->updateAvailable ?
                 "Available: v%s" : ui->updateVersion[0] ? "You have the latest version." : "Checks automatically when opened.", ui->updateVersion);
        text(c, (UiRect){12, 76, 296, 32}, 0.43f, MUTED, version, UI_TEXT_WRAP);
    } else if (ui->mode == UI_MESSAGE || ui->mode == UI_EXIT_PROMPT) {
        c->rect(c->context, (UiRect){0, 0, 320, 240}, 0, RGB(199, 214, 217));
        c->rect(c->context, (UiRect){16, 24, 288, 200}, 13, WHITE);
        const char *title = ui->mode == UI_MESSAGE ? ui->messageTitle : "Save changes";
        const char *body = ui->mode == UI_MESSAGE ? ui->message : "Your selection has unsaved changes.";
        text(c, (UiRect){32, 42, 256, 28}, 0.64f, INK, title, UI_TEXT_LEFT);
        text(c, (UiRect){32, 78, 256, ui->mode == UI_MESSAGE ? 90 : 28}, 0.46f, MUTED, body, UI_TEXT_WRAP);
    } else if (ui->mode == UI_HOME_OPTIONS) {
        text(c, (UiRect){12, 8, 198, 28}, 0.64f, INK, "HOME settings", UI_TEXT_LEFT);
        char version[96];
        snprintf(version, sizeof(version), "Detected: %s · HOME v%u", homeRegionInfo(ui->detectedRegion)->name, ui->homeVersion);
        text(c, (UiRect){12, 78, 296, 18}, 0.39f, MUTED, version, UI_TEXT_LEFT);
        text(c, (UiRect){12, 138, 296, 26}, 0.38f, MUTED, "Replaces the HUD date. Apply and restart.", UI_TEXT_WRAP);
        HomeRegion region = ui->home.region == HOME_AUTO ? ui->detectedRegion : ui->home.region;
        text(c, (UiRect){12, 200, 296, 10}, 0.32f, MUTED, region == HOME_EUR ?
             "EUR: choose pets or battery separately" : "Pets and battery: USA / EUR / JPN", UI_TEXT_CENTER);
    } else if (ui->mode == UI_EDITOR) editor(ui, c);
    else {
        c->rect(c->context, (UiRect){0, 0, 320, 44}, 0, WHITE);
        c->rect(c->context, (UiRect){0, 204, 320, 36}, 0, WHITE);
        if (!uiItemCount(ui)) text(c, (UiRect){24, 52, 272, 26}, 0.48f, MUTED, "Add your first pet", UI_TEXT_CENTER);
        if (uiItemCount(ui)) {
            char page[32];
            snprintf(page, sizeof(page), "%u / %u", uiFocus(ui) / 4 + 1, (uiItemCount(ui) + 3) / 4);
            text(c, (UiRect){44, 176, 52, 26}, 0.38f, MUTED, page, UI_TEXT_CENTER);
        }
    }
    UiHit hits[24];
    unsigned count = uiHits(ui, hits, 24);
    for (unsigned i = 0; i < count; i++) {
        if (hits[i].action == UI_PICK_CARD && hits[i].rect.y < 170) card(ui, c, hits[i]);
        else button(ui, c, hits[i]);
    }
}
