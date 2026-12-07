#include "ui.h"
#include "ui_catalogue.h"
#include "catalogue.h"

#include <stdio.h>
#include <string.h>
#include <stdlib.h>

static unsigned speciesFor(unsigned variant) {
    for (unsigned i = 0; i < UI_SPECIES_COUNT; i++) {
        for (unsigned color = 0; color < UI_SPECIES[i].count; color++)
            if (UI_VARIANTS[UI_SPECIES[i].first + color] == variant) return i;
    }
    return 0;
}

const char *uiSpeciesLabel(unsigned variant) {
    return UI_SPECIES[speciesFor(variant)].label;
}

const char *uiSpeciesGroup(unsigned variant) {
    return UI_SPECIES[speciesFor(variant)].group;
}

void uiColorLabel(unsigned variant, char *text, unsigned size) {
    static const struct { const char *key, *label; } colors[] = {
        {"black", "Black"}, {"brown", "Brown"}, {"gray", "Gray"}, {"white", "White"},
        {"orange", "Orange"}, {"blue", "Blue"}, {"green", "Green"}, {"yellow", "Yellow"},
        {"purple", "Purple"}, {"red", "Red"}, {"pink", "Pink"}, {"lightbrown", "Light brown"},
        {"gray_jimothy", "Gray Jimothy"}, {"solid_white", "Solid white"},
        {"brown_tabby", "Brown tabby"}, {"silver_tabby", "Silver tabby"},
        {"ginger_tabby", "Ginger tabby"}, {"cream_tabby", "Cream tabby"},
        {"gray_white", "Gray and white"}, {"ginger_white", "Ginger and white"},
        {"tabby_white", "Tabby and white"}, {"tortoiseshell", "Tortoiseshell"},
        {"dilute_tortie", "Dilute tortie"}, {"calico", "Calico"}, {"dilute_calico", "Dilute calico"},
        {"chocolate", "Chocolate"}, {"cream", "Cream"}, {"seal_point", "Seal point"},
        {"blue_point", "Blue point"}, {"akita", "Akita"}, {"whiteface", "Whiteface"},
        {"piedpearl", "Pied pearl"}, {"magical", "Magical"}, {"warrior", "Warrior"},
        {"socks_black", "Black socks"}, {"socks_beige", "Beige socks"},
        {"socks_brown", "Brown socks"}, {"paint_black", "Black paint"},
        {"paint_beige", "Beige paint"}, {"paint_brown", "Brown paint"},
        {"venus", "Venus / Flint"}, {"mars", "Mars / Forge"},
        {"jupiter", "Jupiter / Gust"}, {"mercury", "Mercury / Fizz"},
        {"classic", "Miku'n POP"}, {"retro", "Retro"}, {"shimeji", "Shimeji"},
        {"monika", "Monika"}, {"sayori", "Sayori"}, {"natsuki", "Natsuki"}, {"yuri", "Yuri"},
        {"mc", "MC"}, {"last", "The Last"}, {"transformed", "Transformed"}
    };
    const char *key = VARIANTS[variant].color;
    const char *label = key;
    for (unsigned i = 0; i < sizeof(colors) / sizeof(colors[0]); i++) {
        if (!strcmp(key, colors[i].key)) label = colors[i].label;
    }
    snprintf(text, size, "%s", label);
    for (char *p = text; *p; p++) if (*p == '_') *p = ' ';
}

const char *uiAnimationLabel(const Pet *pet) {
    const AnimationInfo *animation = &ANIMATIONS[VARIANTS[pet->variant].firstAnimation + pet->action];
    if (animation->label) return animation->label;
    static const struct { const char *key, *label; } labels[] = {
        {"idle", "Idle"}, {"walk", "Walk"}, {"walk_fast", "Run"}, {"run", "Chase"},
        {"lie", "Lie down"}, {"swipe", "Swipe"}, {"stand", "Stand"}, {"with_ball", "With ball"},
        {"wallclimb", "Climb"}, {"wallgrab", "Wall hang"}, {"walldig", "Wall dig"},
        {"wallnap", "Wall nap"}, {"fall_from_grab", "Drop down"}, {"land", "Land"}, {"jump", "Jump"}
    };
    const char *name = ANIMATIONS[VARIANTS[pet->variant].firstAnimation + pet->action].name;
    for (unsigned i = 0; i < sizeof(labels) / sizeof(labels[0]); i++) if (!strcmp(labels[i].key, name)) return labels[i].label;
    return name;
}

void uiStatus(UiState *ui, const char *message) {
    snprintf(ui->status, sizeof(ui->status), "%s", message);
    ui->statusTime = 4;
}

void uiMessage(UiState *ui, const char *title, const char *message) {
    if (ui->mode != UI_MESSAGE) ui->returnMode = ui->mode;
    ui->mode = UI_MESSAGE;
    snprintf(ui->messageTitle, sizeof(ui->messageTitle), "%s", title);
    snprintf(ui->message, sizeof(ui->message), "%s", message);
}

static bool loadDraft(UiState *ui, unsigned variant, const Pet *existing) {
    Pet next = {.variant = variant, .scale = 1, .automatic = 1, .screen = ui->previewScreen, .tilt = 1,
                .motion = {.x = 100, .random = ++ui->seed}};
    for (unsigned i = 0; i < VARIANTS[variant].animationCount; i++) {
        if (!strcmp(ANIMATIONS[VARIANTS[variant].firstAnimation + i].name, "idle")) next.action = i;
    }
    if (existing) {
        next.action = existing->action;
        next.scale = existing->scale;
        next.automatic = existing->automatic;
        next.screen = existing->screen;
        next.tilt = existing->tilt;
    }
    if (!petLoad(&next)) {
        uiMessage(ui, "Resource error", "Could not load this pet.");
        return false;
    }
    animationFree(&ui->draft.animation);
    ui->draft = next;
    return true;
}

bool uiInit(UiState *ui) {
    memset(ui, 0, sizeof(*ui));
    ui->running = true;
    ui->seed = 1;
    ui->detectedRegion = HOME_UNKNOWN;
    if (!homeOptionsLoad(&ui->home)) {
        uiMessage(ui, "HOME settings", "Could not read home.cfg. Default HOME settings loaded.");
    }
    if (!configLoad(ui->pets, &ui->count)) {
        uiMessage(ui, "Configuration", "Could not read pets.cfg. You can choose your pets again.");
        return false;
    }
    if (ui->count) ui->previewScreen = ui->pets[0].screen;
    return true;
}

void uiFree(UiState *ui) {
    for (unsigned i = 0; i < ui->count; i++) animationFree(&ui->pets[i].animation);
    animationFree(&ui->draft.animation);
}

unsigned uiItemCount(const UiState *ui) { return ui->tab == UI_PETS ? ui->count : UI_SPECIES_COUNT; }
unsigned uiFocus(const UiState *ui) { return ui->tab == UI_PETS ? ui->selected : ui->species; }

void uiFocusMove(UiState *ui, int amount) {
    unsigned count = uiItemCount(ui);
    if (!count) return;
    int next = ((int)uiFocus(ui) + amount) % (int)count;
    if (next < 0) next += count;
    if (ui->tab == UI_PETS) {
        ui->selected = next;
        ui->previewScreen = ui->pets[next].screen;
    } else {
        ui->species = next;
        loadDraft(ui, UI_VARIANTS[UI_SPECIES[next].first], NULL);
    }
}

static bool changeDraft(UiState *ui, UiAction action) {
    Pet previous = ui->draft;
    UiSpecies species = UI_SPECIES[speciesFor(previous.variant)];
    unsigned color = 0;
    while (color < species.count && UI_VARIANTS[species.first + color] != previous.variant) color++;
    const char *oldAction = ANIMATIONS[VARIANTS[previous.variant].firstAnimation + previous.action].name;
    unsigned actions = VARIANTS[previous.variant].animationCount;
    switch (action) {
        case UI_COLOR_PREVIOUS: ui->draft.variant = UI_VARIANTS[species.first + (color + species.count - 1) % species.count]; break;
        case UI_COLOR_NEXT: ui->draft.variant = UI_VARIANTS[species.first + (color + 1) % species.count]; break;
        case UI_SCREEN_BOTTOM: ui->draft.screen = 0; break;
        case UI_SCREEN_TOP: ui->draft.screen = 1; break;
        case UI_MODE_AUTO: ui->draft.automatic = 1; break;
        case UI_MODE_FIXED: ui->draft.automatic = 0; break;
        case UI_TILT:
            if (!previous.automatic || previous.profile.speed <= 0) return false;
            ui->draft.tilt = !previous.tilt;
            break;
        case UI_SIZE_SMALL: ui->draft.scale = 1; break;
        case UI_SIZE_LARGE: ui->draft.scale = 2; break;
        case UI_ANIMATION_PREVIOUS: ui->draft.action = (previous.action + actions - 1) % actions; break;
        case UI_ANIMATION_NEXT: ui->draft.action = (previous.action + 1) % actions; break;
        default: return false;
    }
    if (ui->draft.variant != previous.variant) {
        ui->draft.action = 0;
        const Variant *variant = &VARIANTS[ui->draft.variant];
        for (unsigned i = 0; i < variant->animationCount; i++) {
            if (!strcmp(ANIMATIONS[variant->firstAnimation + i].name, oldAction)) ui->draft.action = i;
        }
    }
    if (!petLoad(&ui->draft)) {
        ui->draft = previous;
        uiMessage(ui, "Resource error", "Could not update this pet.");
        return false;
    }
    ui->previewScreen = ui->draft.screen;
    return true;
}

static bool commitDraft(UiState *ui) {
    if (ui->newPet && ui->count == MAX_PETS) {
        uiMessage(ui, "Pet limit reached", "You can have up to three pets. Delete one to add another.");
        return false;
    }
    const Pet *previous = ui->pets + ui->selected;
    bool changed = ui->newPet || previous->variant != ui->draft.variant || previous->action != ui->draft.action ||
                   previous->scale != ui->draft.scale || previous->automatic != ui->draft.automatic || previous->screen != ui->draft.screen || previous->tilt != ui->draft.tilt;
    if (changed) {
        if (ui->newPet) ui->selected = ui->count++;
        else animationFree(&ui->pets[ui->selected].animation);
        ui->pets[ui->selected] = ui->draft;
    } else animationFree(&ui->draft.animation);
    memset(&ui->draft, 0, sizeof(ui->draft));
    ui->dirty = ui->dirty || changed;
    ui->tab = UI_PETS;
    ui->mode = UI_LIST;
    ui->previewScreen = ui->pets[ui->selected].screen;
    if (changed) uiStatus(ui, "Selection updated");
    return true;
}

bool uiCommand(UiState *ui, UiAction action, unsigned index) {
    if (action == UI_NONE || ui->busy) return false;
    if (ui->mode == UI_LUMA_PROMPT) {
        if (action == UI_BACK || action == UI_EXIT) {
            ui->mode = ui->returnMode; ui->lumaApplyPending = false;
        }
        if (action == UI_LUMA_ENABLE && ui->lumaApplyPending) {
            ui->mode = ui->returnMode; ui->lumaApplyPending = false;
            return true;
        }
        return false;
    }
    if (ui->mode == UI_UPDATE_PROMPT) {
        if (action == UI_BACK || action == UI_EXIT) ui->mode = UI_UPDATES;
        return action == UI_UPDATE_INSTALL && ui->updateAvailable && !ui->updateInstalled;
    }
    if (ui->mode == UI_UPDATES) {
        if (action == UI_BACK) ui->mode = UI_LIST;
        if (action == UI_UPDATE_OFFER && ui->updateAvailable && !ui->updateInstalled) ui->mode = UI_UPDATE_PROMPT;
        if (action == UI_EXIT) { ui->mode = UI_LIST; return uiCommand(ui, action, index); }
        return action == UI_UPDATE_CHECK && !ui->updateInstalled;
    }
    if (ui->mode == UI_MESSAGE) {
        if (ui->consoleRestart) {
            if (action == UI_DISMISS) ui->running = false;
            else if (action == UI_BACK || action == UI_EXIT) { ui->consoleRestart = false; ui->mode = ui->returnMode; }
            return false;
        }
        if ((ui->updateInstalled || ui->exitAfterMessage || ui->homeReload) && (action == UI_DISMISS || action == UI_BACK || action == UI_EXIT)) {
            ui->running = false;
            return false;
        }
        if (action == UI_DISMISS || action == UI_BACK) ui->mode = ui->returnMode;
        if (action == UI_EXIT) {
            ui->mode = ui->returnMode;
            return uiCommand(ui, action, index);
        }
        return false;
    }
    if (ui->mode == UI_EXIT_PROMPT) {
        if (action == UI_EXIT_DISCARD) ui->running = false;
        if (action == UI_BACK || action == UI_EXIT) ui->mode = UI_LIST;
        return action == UI_EXIT_SAVE;
    }
    if (action == UI_SAVE) {
        return ui->mode != UI_EDITOR || commitDraft(ui);
    }
    if (ui->mode == UI_HOME_OPTIONS) {
        HomeRegion region = ui->home.region == HOME_AUTO ? ui->detectedRegion : ui->home.region;
        const HomeRegionInfo *profile = homeRegionInfo(region);
        if (action == UI_UPDATES_OPEN) ui->mode = UI_UPDATES;
        else if (action == UI_BACK) ui->mode = UI_LIST;
        else if (action == UI_EXIT) {
            ui->mode = UI_LIST;
            return uiCommand(ui, action, index);
        } else if (action == UI_BATTERY && (profile->battery || ui->home.battery)) {
            ui->home.battery = !ui->home.battery;
            ui->dirty = true;
        } else if (action == UI_HOME_PETS && profile->pets) {
            ui->home.pets = !ui->home.pets;
            ui->dirty = true;
        } else if (action == UI_HOME_REGION) {
            ui->home.region = (ui->home.region + 1) % HOME_UNKNOWN;
            ui->dirty = true;
        }
        return action == UI_APPLY;
    }
    if (action == UI_EXIT || action == UI_BACK) {
        if (ui->mode == UI_EDITOR) {
            animationFree(&ui->draft.animation);
            ui->mode = UI_LIST;
            if (ui->tab == UI_CATALOGUE) loadDraft(ui, UI_VARIANTS[UI_SPECIES[ui->species].first], NULL);
            else ui->previewScreen = ui->count ? ui->pets[ui->selected].screen : 0;
        } else if (action == UI_BACK && ui->tab == UI_CATALOGUE) {
            ui->tab = UI_PETS;
        } else if (ui->dirty) ui->mode = UI_EXIT_PROMPT;
        else ui->running = false;
        return false;
    }
    if (ui->mode == UI_EDITOR) {
        if (action == UI_COMMIT) {
            commitDraft(ui);
            return false;
        }
        if (action == UI_DELETE && !ui->newPet) {
            animationFree(&ui->pets[ui->selected].animation);
            memmove(ui->pets + ui->selected, ui->pets + ui->selected + 1, (ui->count - ui->selected - 1) * sizeof(Pet));
            ui->count--;
            memset(ui->pets + ui->count, 0, sizeof(Pet));
            if (ui->selected >= ui->count) ui->selected = 0;
            animationFree(&ui->draft.animation);
            ui->mode = UI_LIST;
            ui->tab = UI_PETS;
            ui->previewScreen = ui->count ? ui->pets[ui->selected].screen : 0;
            ui->dirty = true;
            uiStatus(ui, "Pet deleted");
        } else changeDraft(ui, action);
        return false;
    }
    switch (action) {
        case UI_UPDATES_OPEN: ui->mode = UI_UPDATES; break;
        case UI_HOME_SETTINGS: ui->mode = UI_HOME_OPTIONS; break;
        case UI_TAB_PETS: ui->tab = UI_PETS; break;
        case UI_TAB_CATALOGUE:
            ui->tab = UI_CATALOGUE;
            loadDraft(ui, UI_VARIANTS[UI_SPECIES[ui->species].first], NULL);
            break;
        case UI_PAGE_PREVIOUS:
            if (uiFocus(ui) / 4) uiFocusMove(ui, -4);
            break;
        case UI_PAGE_NEXT:
            if (uiFocus(ui) / 4 * 4 + 4 < uiItemCount(ui)) {
                unsigned next = uiFocus(ui) + 4;
                if (next >= uiItemCount(ui)) next = uiItemCount(ui) - 1;
                uiFocusMove(ui, (int)next - (int)uiFocus(ui));
            }
            break;
        case UI_PICK_CARD:
            if (index >= uiItemCount(ui)) break;
            ui->newPet = ui->tab == UI_CATALOGUE;
            if (ui->newPet) {
                ui->species = index;
                if (loadDraft(ui, UI_VARIANTS[UI_SPECIES[index].first], NULL)) ui->mode = UI_EDITOR;
            } else {
                ui->selected = index;
                if (loadDraft(ui, ui->pets[index].variant, &ui->pets[index])) ui->mode = UI_EDITOR;
            }
            break;
        case UI_PREVIEW_BOTTOM: ui->previewScreen = 0; break;
        case UI_PREVIEW_TOP: ui->previewScreen = 1; break;
        default: break;
    }
    return action == UI_APPLY || action == UI_RESTORE;
}

void uiStep(UiState *ui, float elapsed) {
    if (ui->statusTime > 0) ui->statusTime -= elapsed;
    bool preview = ui->mode == UI_EDITOR || ui->tab == UI_CATALOGUE ||
                   (ui->mode == UI_MESSAGE && ui->returnMode == UI_EDITOR);
    if (preview && ui->draft.animation.frameCount) {
        if (!petUpdate(&ui->draft, elapsed, ui->draft.screen ? 400 : 320, ui->tiltDirection)) uiStatus(ui, "Preview error");
    } else if (!preview) {
        for (unsigned i = 0; i < ui->count; i++) {
            Pet *pet = ui->pets + i;
            if (!petUpdate(pet, elapsed, pet->screen ? 400 : 320, ui->tiltDirection)) uiStatus(ui, "Could not animate a pet");
        }
    }
}

static void addHit(UiHit *hits, unsigned capacity, unsigned *count, UiAction action, unsigned index, UiRect rect, bool enabled) {
    if (*count < capacity) hits[*count] = (UiHit){action, index, rect, enabled};
    (*count)++;
}

unsigned uiHits(const UiState *ui, UiHit *hits, unsigned capacity) {
    unsigned count = 0;
    if (ui->mode == UI_LUMA_PROMPT) {
        addHit(hits, capacity, &count, UI_LUMA_ENABLE, 0, (UiRect){32, 144, 256, 32}, ui->lumaApplyPending);
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){32, 184, 256, 32}, true);
    } else if (ui->mode == UI_UPDATE_PROMPT) {
        addHit(hits, capacity, &count, UI_UPDATE_INSTALL, 0, (UiRect){32, 144, 256, 32}, ui->updateAvailable && !ui->updateInstalled);
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){32, 184, 256, 32}, true);
    } else if (ui->mode == UI_UPDATES) {
        addHit(hits, capacity, &count, UI_UPDATE_CHECK, 0, (UiRect){12, 116, 296, 32}, !ui->updateInstalled);
        addHit(hits, capacity, &count, UI_UPDATE_OFFER, 0, (UiRect){12, 158, 296, 32}, ui->updateAvailable && !ui->updateInstalled);
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){12, 210, 296, 28}, true);
    } else if (ui->mode == UI_MESSAGE) {
        if (!ui->busy) addHit(hits, capacity, &count, UI_DISMISS, 0, (UiRect){32, 180, 256, 32}, true);
    } else if (ui->mode == UI_EXIT_PROMPT) {
        addHit(hits, capacity, &count, UI_EXIT_SAVE, 0, (UiRect){32, 108, 256, 32}, true);
        addHit(hits, capacity, &count, UI_EXIT_DISCARD, 0, (UiRect){32, 146, 256, 32}, true);
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){32, 184, 256, 32}, true);
    } else if (ui->mode == UI_HOME_OPTIONS) {
        HomeRegion region = ui->home.region == HOME_AUTO ? ui->detectedRegion : ui->home.region;
        const HomeRegionInfo *profile = homeRegionInfo(region);
        addHit(hits, capacity, &count, UI_UPDATES_OPEN, 0, (UiRect){216, 8, 92, 28}, true);
        addHit(hits, capacity, &count, UI_HOME_REGION, 0, (UiRect){12, 44, 296, 30}, true);
        addHit(hits, capacity, &count, UI_BATTERY, 0, (UiRect){12, 106, 296, 30}, profile->battery || ui->home.battery);
        addHit(hits, capacity, &count, UI_HOME_PETS, 0, (UiRect){12, 168, 296, 30}, profile->pets);
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){12, 210, 96, 28}, true);
        addHit(hits, capacity, &count, UI_SAVE, 0, (UiRect){116, 210, 80, 28}, true);
        addHit(hits, capacity, &count, UI_APPLY, 0, (UiRect){204, 210, 104, 28}, true);
    } else if (ui->mode == UI_EDITOR) {
        addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){12, 8, 32, 28}, true);
        addHit(hits, capacity, &count, UI_COLOR_PREVIOUS, 0, (UiRect){84, 48, 28, 34}, true);
        addHit(hits, capacity, &count, UI_COLOR_NEXT, 0, (UiRect){280, 48, 28, 34}, true);
        addHit(hits, capacity, &count, UI_SCREEN_TOP, 0, (UiRect){12, 100, 144, 30}, true);
        addHit(hits, capacity, &count, UI_SCREEN_BOTTOM, 0, (UiRect){164, 100, 144, 30}, true);
        addHit(hits, capacity, &count, UI_MODE_AUTO, 0, (UiRect){12, 142, 144, 30}, true);
        addHit(hits, capacity, &count, UI_MODE_FIXED, 0, (UiRect){164, 142, 144, 30}, true);
        addHit(hits, capacity, &count, UI_SIZE_SMALL, 0, (UiRect){12, 176, 70, 28}, true);
        addHit(hits, capacity, &count, UI_SIZE_LARGE, 0, (UiRect){88, 176, 70, 28}, true);
        if (!ui->draft.automatic) {
            addHit(hits, capacity, &count, UI_ANIMATION_PREVIOUS, 0, (UiRect){168, 176, 26, 28}, true);
            addHit(hits, capacity, &count, UI_ANIMATION_NEXT, 0, (UiRect){282, 176, 26, 28}, true);
        } else addHit(hits, capacity, &count, UI_TILT, 0, (UiRect){168, 176, 140, 28}, ui->draft.profile.speed > 0);
        addHit(hits, capacity, &count, ui->newPet ? UI_BACK : UI_DELETE, 0, (UiRect){12, 210, 144, 28}, true);
        addHit(hits, capacity, &count, UI_COMMIT, 0, (UiRect){164, 210, 144, 28}, !ui->newPet || ui->count < MAX_PETS);
    } else {
        addHit(hits, capacity, &count, UI_TAB_PETS, 0, (UiRect){12, 8, 120, 30}, true);
        addHit(hits, capacity, &count, UI_TAB_CATALOGUE, 0, (UiRect){140, 8, 96, 30}, true);
        addHit(hits, capacity, &count, UI_HOME_SETTINGS, 0, (UiRect){244, 8, 64, 30}, true);
        unsigned items = uiItemCount(ui), first = uiFocus(ui) / 4 * 4;
        for (unsigned i = 0; i < 4 && first + i < items; i++) {
            addHit(hits, capacity, &count, UI_PICK_CARD, first + i, (UiRect){12 + (int)(i % 2) * 152, 52 + (int)(i / 2) * 62, 144, 54}, true);
        }
        if (ui->tab == UI_PETS && !items) addHit(hits, capacity, &count, UI_TAB_CATALOGUE, 0, (UiRect){44, 92, 232, 40}, true);
        addHit(hits, capacity, &count, UI_PAGE_PREVIOUS, 0, (UiRect){12, 176, 28, 26}, first > 0);
        addHit(hits, capacity, &count, UI_PAGE_NEXT, 0, (UiRect){100, 176, 28, 26}, first + 4 < items);
        addHit(hits, capacity, &count, UI_PREVIEW_TOP, 0, (UiRect){144, 176, 78, 26}, true);
        addHit(hits, capacity, &count, UI_PREVIEW_BOTTOM, 0, (UiRect){230, 176, 78, 26}, true);
        if (ui->tab == UI_PETS) {
            addHit(hits, capacity, &count, UI_RESTORE, 0, (UiRect){12, 210, 64, 28}, true);
            addHit(hits, capacity, &count, UI_SAVE, 0, (UiRect){84, 210, 88, 28}, true);
            addHit(hits, capacity, &count, UI_APPLY, 0, (UiRect){180, 210, 128, 28}, true);
        } else {
            addHit(hits, capacity, &count, UI_BACK, 0, (UiRect){12, 210, 144, 28}, true);
            addHit(hits, capacity, &count, UI_PICK_CARD, ui->species, (UiRect){164, 210, 144, 28}, true);
        }
    }
    return count < capacity ? count : capacity;
}

UiHit uiHitTest(const UiState *ui, int x, int y) {
    UiHit hits[24];
    unsigned count = uiHits(ui, hits, 24);
    for (unsigned i = 0; i < count; i++) {
        UiRect r = hits[i].rect;
        if (hits[i].enabled && x >= r.x && x < r.x + r.width && y >= r.y && y < r.y + r.height) return hits[i];
    }
    return (UiHit){0};
}

UiHit uiTouch(UiState *ui, bool held, int x, int y) {
    if (held) {
        if (!ui->touching) {
            ui->startX = x;
            ui->startY = y;
            ui->pressed = uiHitTest(ui, x, y);
        }
        ui->touching = true;
        ui->touchX = x;
        ui->touchY = y;
        return (UiHit){0};
    }
    if (!ui->touching) return (UiHit){0};
    ui->touching = false;
    UiHit hit = uiHitTest(ui, ui->touchX, ui->touchY);
    int distance = ui->touchX - ui->startX;
    if (ui->mode == UI_LIST && ui->startY >= 48 && ui->startY < 168 && abs(distance) >= 36) {
        ui->pressed = (UiHit){0};
        return (UiHit){distance < 0 ? UI_PAGE_NEXT : UI_PAGE_PREVIOUS, 0, {0}, true};
    }
    bool same = hit.action == ui->pressed.action && hit.index == ui->pressed.index &&
                abs(distance) < 16 && abs(ui->touchY - ui->startY) < 16;
    ui->pressed = (UiHit){0};
    return same ? hit : (UiHit){0};
}
