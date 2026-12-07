#pragma once

#include "pets.h"
#include "home_options.h"

typedef struct {
    const char *key;
    const char *label;
    unsigned first;  /* Offset into UI_VARIANTS, independent of stored variant indices. */
    unsigned count;
    const char *group;
} UiSpecies;

typedef enum { UI_PETS, UI_CATALOGUE } UiTab;
typedef enum { UI_LIST, UI_EDITOR, UI_MESSAGE, UI_EXIT_PROMPT, UI_HOME_OPTIONS, UI_UPDATES, UI_UPDATE_PROMPT, UI_LUMA_PROMPT } UiMode;
typedef enum {
    UI_NONE, UI_TAB_PETS, UI_TAB_CATALOGUE, UI_PICK_CARD, UI_PAGE_PREVIOUS, UI_PAGE_NEXT,
    UI_PREVIEW_BOTTOM, UI_PREVIEW_TOP, UI_BACK, UI_COLOR_PREVIOUS, UI_COLOR_NEXT,
    UI_SCREEN_BOTTOM, UI_SCREEN_TOP, UI_MODE_AUTO, UI_MODE_FIXED, UI_SIZE_SMALL,
    UI_SIZE_LARGE, UI_ANIMATION_PREVIOUS, UI_ANIMATION_NEXT, UI_COMMIT, UI_DELETE,
    UI_SAVE, UI_APPLY, UI_RESTORE, UI_EXIT, UI_EXIT_SAVE, UI_EXIT_DISCARD,
    UI_DISMISS, UI_TILT, UI_HOME_SETTINGS, UI_BATTERY, UI_HOME_REGION, UI_HOME_PETS,
    UI_UPDATES_OPEN, UI_UPDATE_CHECK, UI_UPDATE_OFFER, UI_UPDATE_INSTALL, UI_LUMA_ENABLE
} UiAction;

typedef struct { int x, y, width, height; } UiRect;
typedef struct { UiAction action; unsigned index; UiRect rect; bool enabled; } UiHit;

typedef struct {
    Pet pets[MAX_PETS];
    unsigned count;
    unsigned selected;
    unsigned species;
    unsigned previewScreen;
    UiTab tab;
    UiMode mode;
    Pet draft;
    bool newPet;
    bool dirty;
    bool busy;
    bool running;
    uint32_t seed;
    PetTilt tilt;
    HomeOptions home;
    HomeRegion detectedRegion;
    unsigned homeVersion;
    int tiltDirection;
    char status[128];
    float statusTime;
    char message[192];
    char messageTitle[48];
    UiMode returnMode;
    char updateVersion[32];
    bool updateAvailable;
    bool updateInstalled;
    bool updateRestart;
    bool exitAfterMessage;
    bool homeReload;
    bool consoleRestart;
    bool lumaApplyPending;
    UiHit pressed;
    bool touching;
    int touchX, touchY, startX, startY;
} UiState;

bool uiInit(UiState *ui);
void uiFree(UiState *ui);
void uiStatus(UiState *ui, const char *message);
void uiMessage(UiState *ui, const char *title, const char *message);
const char *uiSpeciesLabel(unsigned variant);
const char *uiSpeciesGroup(unsigned variant);
void uiColorLabel(unsigned variant, char *text, unsigned size);
const char *uiAnimationLabel(const Pet *pet);
unsigned uiItemCount(const UiState *ui);
unsigned uiFocus(const UiState *ui);
UiHit uiHitTest(const UiState *ui, int x, int y);
unsigned uiHits(const UiState *ui, UiHit *hits, unsigned capacity);
void uiFocusMove(UiState *ui, int amount);
// A true result delegates saving or HOME installation to the caller.
bool uiCommand(UiState *ui, UiAction action, unsigned index);
void uiStep(UiState *ui, float elapsed);
UiHit uiTouch(UiState *ui, bool held, int x, int y);
