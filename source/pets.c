#include "pets.h"
#include "catalogue.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <math.h>

static const char *ACTION_NAMES[PET_ACTIONS] = {
    "fall_from_grab", "wallclimb", "wallgrab", "walk_fast", "with_ball",
    "walldig", "wallnap", "jump", "idle", "land", "run", "swipe", "walk", "lie", "stand"
};

void animationFree(Animation *animation) {
    free(animation->durations);
    free(animation->pixels);
    memset(animation, 0, sizeof(*animation));
}

bool animationLoad(Animation *animation, const char *path) {
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    char magic[4];
    uint16_t header[4];
    bool valid = fread(magic, 1, 4, file) == 4 &&
                 fread(header, sizeof(uint16_t), 4, file) == 4 &&
                 memcmp(magic, "P3DP", 4) == 0 && header[0] == 1 &&
                 header[1] > 0 && header[1] <= 48 &&
                 header[2] > 0 && header[2] <= 48 &&
                 header[3] > 0 && header[3] <= 512;
    Animation loaded = {0};
    if (valid) {
        loaded.width = header[1];
        loaded.height = header[2];
        loaded.frameCount = header[3];
        size_t bytes = (size_t)loaded.width * loaded.height * loaded.frameCount * 4;
        loaded.durations = malloc(loaded.frameCount * sizeof(uint16_t));
        loaded.pixels = malloc(bytes);
        valid = loaded.durations && loaded.pixels &&
                fread(loaded.durations, sizeof(uint16_t), loaded.frameCount, file) == loaded.frameCount &&
                fread(loaded.pixels, 1, bytes, file) == bytes && fgetc(file) == EOF;
        for (unsigned i = 0; valid && i < loaded.frameCount; i++) {
            valid = loaded.durations[i] >= 10;
        }
    }
    fclose(file);
    if (!valid) {
        animationFree(&loaded);
        return false;
    }
    animationFree(animation);
    *animation = loaded;
    return true;
}

static void petReset(Pet *pet) {
    const char *selected = ANIMATIONS[VARIANTS[pet->variant].firstAnimation + pet->action].name;
    unsigned action = 0;
    for (unsigned i = 0; i < PET_ACTIONS; i++) {
        if (strcmp(selected, ACTION_NAMES[i]) == 0) action = i;
    }
    pet->profile.scale = pet->scale;
    pet->profile.flags &= ~(PET_AUTO | PET_TOP | PET_TILT);
    if (pet->automatic) pet->profile.flags |= PET_AUTO;
    if (pet->screen) pet->profile.flags |= PET_TOP;
    if (pet->tilt) pet->profile.flags |= PET_TILT;
    if (!pet->automatic) {
        pet->profile.sprite[PET_IDLE] = action;
        pet->profile.initialState = PET_IDLE;
    }
    pet->motion.initialized = 0;
    pet->motion.tiltDriven = 0;
    pet->motion.blockedTilt = 0;
    pet->motion.y = 0;
}

bool petLoad(Pet *pet) {
    if (pet->variant >= VARIANT_COUNT || pet->action >= VARIANTS[pet->variant].animationCount ||
        pet->scale < 1 || pet->scale > 2 || pet->automatic > 1 || pet->screen > 1 || pet->tilt > 1) return false;
    const Variant *variant = &VARIANTS[pet->variant];
    Pet loaded = *pet;
    loaded.animation = (Animation){0};
    char path[128];
    snprintf(path, sizeof(path), "romfs:/native/%s_%s.p3p", variant->species, variant->color);
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    char magic[4];
    uint32_t version;
    bool valid = fread(magic, 1, 4, file) == 4 && fread(&version, 4, 1, file) == 1 &&
                 memcmp(magic, "P3NP", 4) == 0 && version == 3 &&
                 fread(&loaded.profile, sizeof(PetProfile), 1, file) == 1 &&
                 fread(loaded.durations, sizeof(uint16_t), PET_FRAMES, file) == PET_FRAMES &&
                 fread(loaded.bounds, sizeof(PetBounds), PET_FRAMES, file) == PET_FRAMES && fgetc(file) == EOF;
    fclose(file);
    PetProfile *profile = &loaded.profile;
    valid = valid && profile->width > 0 && profile->width <= 32 && profile->height > 0 &&
            profile->height <= 32 && profile->frameCount > 0 && profile->frameCount <= PET_FRAMES &&
            profile->atlasFrameCount > 0 && profile->atlasFrameCount <= profile->frameCount &&
            profile->initialState < PET_STATES && profile->columnShift >= 3 && profile->columnShift <= 4 &&
            isfinite(profile->speed) && isfinite(profile->climbSpeed) && isfinite(profile->fallSpeed) &&
            profile->speed >= 0 && profile->climbSpeed > 0 && profile->fallSpeed > 0;
    for (unsigned i = 0; valid && i < PET_ACTIONS; i++) {
        valid = profile->first[i] + profile->frames[i] <= profile->frameCount;
    }
    for (unsigned i = 0; valid && i < profile->frameCount; i++) {
        PetBounds b = loaded.bounds[i];
        valid = (loaded.durations[i] & 255) > 0 && (loaded.durations[i] >> 8) < profile->atlasFrameCount &&
                b.left < b.right && b.top < b.bottom &&
                b.right <= profile->width && b.bottom <= profile->height;
    }
    for (unsigned i = 0; valid && i < PET_STATES; i++) {
        valid = profile->sprite[i] < PET_ACTIONS && profile->frames[profile->sprite[i]] > 0 &&
                profile->nextCount[i] <= PET_TRANSITIONS;
        for (unsigned n = 0; valid && n < profile->nextCount[i]; n++) valid = profile->next[i][n] < PET_STATES;
    }
    if (!valid) return false;
    petReset(&loaded);
    loaded.currentAnimation = loaded.action;
    if (!animationLoad(&loaded.animation, ANIMATIONS[variant->firstAnimation + loaded.action].path)) return false;
    animationFree(&pet->animation);
    *pet = loaded;
    return true;
}

bool petUpdate(Pet *pet, float elapsed, float width, int tiltDirection) {
    motionStep(&pet->profile, pet->durations, &pet->motion, elapsed, width, tiltDirection);
    unsigned sprite = pet->profile.sprite[pet->motion.state];
    const Variant *variant = &VARIANTS[pet->variant];
    unsigned action = 0;
    for (unsigned i = 0; i < variant->animationCount; i++) {
        if (strcmp(ANIMATIONS[variant->firstAnimation + i].name, ACTION_NAMES[sprite]) == 0) action = i;
    }
    if (action != pet->currentAnimation) {
        if (!animationLoad(&pet->animation, ANIMATIONS[variant->firstAnimation + action].path)) return false;
        pet->currentAnimation = action;
    }
    pet->animation.frame = pet->motion.frame;
    return true;
}

void petDraw(const Pet *pet, uint8_t *framebuffer, int baseline, int xOffset) {
    const Animation *animation = &pet->animation;
    if (!animation->pixels) return;
    const uint8_t *frame = animation->pixels +
        (size_t)animation->frame * animation->width * animation->height * 4;
    int height = animation->height * pet->scale;
    int width = animation->width * pet->scale;
    for (int y = 0; y < height; y++) {
        int screenY = baseline - (int)pet->motion.y - height + y;
        if (screenY < 0 || screenY >= 240) continue;
        for (int x = 0; x < width; x++) {
            int screenX = xOffset + (int)pet->motion.x + x;
            if (screenX < 0 || screenX >= 400) continue;
            int sourceX = x / pet->scale;
            if (pet->motion.direction < 0) sourceX = animation->width - 1 - sourceX;
            const uint8_t *pixel = frame + ((y / pet->scale) * animation->width + sourceX) * 4;
            uint8_t *target = framebuffer + (screenX * 240 + 239 - screenY) * 3;
            unsigned alpha = pixel[3];
            target[0] = (pixel[2] * alpha + target[0] * (255 - alpha)) / 255;
            target[1] = (pixel[1] * alpha + target[1] * (255 - alpha)) / 255;
            target[2] = (pixel[0] * alpha + target[2] * (255 - alpha)) / 255;
        }
    }
}

static bool ensureDirectory(const char *path) {
    if (mkdir(path, 0777) == 0) return true;
    if (errno != EEXIST) return false;
    struct stat info;
    return stat(path, &info) == 0 && S_ISDIR(info.st_mode);
}

bool configSave(const Pet *pets, unsigned count) {
    if (count > MAX_PETS) return false;
    for (unsigned i = 0; i < count; i++) {
        if (pets[i].variant >= VARIANT_COUNT ||
            pets[i].action >= VARIANTS[pets[i].variant].animationCount ||
            pets[i].scale < 1 || pets[i].scale > 2 || pets[i].automatic > 1 || pets[i].screen > 1 || pets[i].tilt > 1) return false;
    }
    if (!ensureDirectory("sdmc:/3ds") || !ensureDirectory("sdmc:/3ds/Pet3DS")) return false;
    FILE *file = fopen(CONFIG_PATH ".tmp", "w");
    if (!file) return false;
    bool valid = fprintf(file, "PET3DS 3\n") > 0;
    for (unsigned i = 0; i < count; i++) {
        const Variant *variant = &VARIANTS[pets[i].variant];
        const char *action = ANIMATIONS[variant->firstAnimation + pets[i].action].name;
        if (fprintf(file, "%s %s %s %u %u %u %u\n", variant->species, variant->color, action,
                    pets[i].scale, pets[i].automatic, pets[i].screen, pets[i].tilt) < 0) {
            valid = false;
        }
    }
    if (fclose(file) != 0) valid = false;
    if (!valid) {
        remove(CONFIG_PATH ".tmp");
        return false;
    }
    struct stat info;
    bool previousExists = stat(CONFIG_PATH, &info) == 0;
    if (!previousExists && errno != ENOENT) return false;
    // libctru replaces a rename destination by deleting it first. Keep the
    // previous configuration under a different name until the save completes.
    if (previousExists && rename(CONFIG_PATH, CONFIG_PATH ".bak") != 0) return false;
    if (rename(CONFIG_PATH ".tmp", CONFIG_PATH) == 0) {
        remove(CONFIG_PATH ".bak");
        return true;
    }
    if (previousExists) rename(CONFIG_PATH ".bak", CONFIG_PATH);
    remove(CONFIG_PATH ".tmp");
    return false;
}

bool configLoad(Pet *pets, unsigned *count) {
    if (*count > MAX_PETS) return false;
    FILE *file = fopen(CONFIG_PATH, "r");
    if (!file && errno == ENOENT) file = fopen(CONFIG_PATH ".bak", "r");
    if (!file) return errno == ENOENT;
    char line[160];
    bool valid = fgets(line, sizeof(line), file) != NULL;
    bool legacy = valid && strcmp(line, "PET3DS 1\n") == 0;
    bool version3 = valid && strcmp(line, "PET3DS 3\n") == 0;
    valid = valid && (legacy || version3 || strcmp(line, "PET3DS 2\n") == 0);
    Pet loaded[MAX_PETS] = {0};
    unsigned loadedCount = 0;
    while (valid && fgets(line, sizeof(line), file)) {
        char species[40], color[40], action[40], extra;
        unsigned scale, automatic = 1, screen = 0, tilt = 1;
        int fields = legacy ? sscanf(line, "%39s %39s %39s %u %c", species, color, action, &scale, &extra) :
            (version3 ? sscanf(line, "%39s %39s %39s %u %u %u %u %c", species, color, action, &scale, &automatic, &screen, &tilt, &extra) :
            sscanf(line, "%39s %39s %39s %u %u %u %c", species, color, action, &scale, &automatic, &screen, &extra));
        valid = loadedCount < MAX_PETS &&
                fields == (legacy ? 4 : version3 ? 7 : 6) && scale >= 1 && scale <= 2 && automatic <= 1 && screen <= 1 && tilt <= 1;
        if (!valid) break;
        bool found = false;
        for (unsigned v = 0; v < VARIANT_COUNT && !found; v++) {
            const Variant *variant = &VARIANTS[v];
            if (strcmp(species, variant->species) || strcmp(color, variant->color)) continue;
            for (unsigned a = 0; a < variant->animationCount; a++) {
                const AnimationInfo *info = &ANIMATIONS[variant->firstAnimation + a];
                if (strcmp(action, info->name)) continue;
                Pet *pet = &loaded[loadedCount];
                *pet = (Pet){.variant = v, .action = a, .scale = scale,
                             .automatic = automatic, .screen = screen, .tilt = tilt,
                             .motion = {.x = loadedCount * 35, .random = loadedCount * 937 + 1}};
                found = petLoad(pet);
                break;
            }
        }
        valid = found;
        if (found) loadedCount++;
    }
    if (ferror(file)) valid = false;
    fclose(file);
    if (!valid) {
        for (unsigned i = 0; i < loadedCount; i++) animationFree(&loaded[i].animation);
        return false;
    }
    for (unsigned i = 0; i < *count; i++) animationFree(&pets[i].animation);
    memset(pets, 0, MAX_PETS * sizeof(Pet));
    memcpy(pets, loaded, loadedCount * sizeof(Pet));
    *count = loadedCount;
    return true;
}
