#include "home_profile.h"

typedef unsigned char Byte;

static void *findPane(void *layout, const char *name) {
    return ((void *(*)(void *, const char *))HOME_FIND_PANE_ADDRESS)(layout, name);
}

void native_tick(void *layout, unsigned screen) {
    Byte *wrapper = layout;
    if (!wrapper[0x60]) return;
    Byte *runtime = findPane(layout, "N_PetRuntime");
    if (!runtime) return;
    Byte *userData = *(Byte **)(runtime + 0xb0);
    if (!userData) return;
    if (*(uint32_t *)(userData + 4) != HOME_RUNTIME_DATA_OFFSET + sizeof(HomeData)) return;
    HomeData *data = (HomeData *)(userData + HOME_RUNTIME_DATA_OFFSET);
    const HomeSettings *settings = &data->settings;
    register uint32_t tick asm("r0");
    register uint32_t high asm("r1");
    asm volatile("svc #0x28" : "=r"(tick), "=r"(high) : : "cc", "memory");
    uint32_t delta = tick - data->lastTick[screen];
    data->lastTick[screen] = tick;
    if (delta > 26812348) delta = 26812348;
    float elapsed = delta * (1.0f / 268123480.0f);
    float width = screen ? 400 : 320;
    int tiltDirection = 0;
    if (settings->tiltEnabled[screen]) {
        tiltDirection = tiltRead(&data->tilt, (volatile const uint32_t *)0x10000000, tick, elapsed);
        if (tiltEnableDue(&data->tilt, tick)) ((int (*)(void))HOME_ENABLE_TILT_ADDRESS)();
    }
    for (unsigned i = 0; i < settings->count; i++) {
        const PetProfile *profile = &settings->pets[i];
        if (((profile->flags & PET_TOP) != 0) != (screen != 0)) continue;
        char name[] = "N_Pet0";
        name[5] += i;
        Byte *root = findPane(layout, name);
        if (!root) continue;
        Byte *picture = *(Byte **)(root + 0x14) - 4;
        float *uv = *(float **)(picture + 0x150);
        if (!uv) continue;
        PetMotion *motion = &data->pets[i];
        if (!motion->initialized) {
            motion->random = tick + i * 937;
            motion->x = i * 35;
        }
        const uint16_t *durations = data->durations[i];
        motionStep(profile, durations, motion, elapsed, width, tiltDirection);
        float scale = profile->scale;
        unsigned cell = profile->first[profile->sprite[motion->state]] + motion->frame;
        PetPosition position = motionPosition(profile, motion, &data->bounds[i][cell], width);
        *(float *)(root + 0x28) = position.x + (profile->width * scale - width) * 0.5f;
        *(float *)(root + 0x2c) = PET_SCREEN_HEIGHT * 0.5f - position.y - profile->height * scale * 0.5f;
        *(float *)(root + 0x40) = motion->direction * scale;
        *(float *)(root + 0x44) = scale;
        cell = ((const Byte *)durations)[cell * 2 + 1];
        unsigned column = cell & ((1u << profile->columnShift) - 1);
        unsigned row = cell >> profile->columnShift;
        float left = column * profile->cellWidth * profile->inverseWidth;
        float right = left + profile->width * profile->inverseWidth;
        float top = 1 - row * profile->cellHeight * profile->inverseHeight;
        float bottom = top - profile->height * profile->inverseHeight;
        uv[0] = left;
        uv[1] = top;
        uv[2] = right;
        uv[3] = top;
        uv[4] = left;
        uv[5] = bottom;
        uv[6] = right;
        uv[7] = bottom;
        picture[0xd2] = 0;
        root[0xb7] &= ~0x30;
    }
    ((void (*)(void *, void *))HOME_CALCULATE_ADDRESS)(*(void **)(wrapper + 0x38), *(void **)(wrapper + 0x48));
}
