#pragma once

#include "behavior.h"

#define HOME_TITLE "0004003000008F02"
#define HOME_VERSION 30720
#define HOME_SETTINGS_ADDRESS 0x329600
#ifndef HOME_FIND_PANE_ADDRESS
#define HOME_FIND_PANE_ADDRESS 0x229314
#endif
#ifndef HOME_ENABLE_TILT_ADDRESS
#define HOME_ENABLE_TILT_ADDRESS 0x166ab0
#endif
#ifndef HOME_CALCULATE_ADDRESS
#define HOME_CALCULATE_ADDRESS 0x1a1ad4
#endif
#define HOME_RUNTIME_DATA_OFFSET 40
#define HOME_PROFILE_PETS 3

typedef struct {
    uint32_t magic;
    uint32_t count;
    PetProfile pets[HOME_PROFILE_PETS];
    uint8_t tiltEnabled[2];
    uint16_t reserved;
} HomeSettings;

typedef struct {
    uint32_t lastTick[2];
    PetMotion pets[HOME_PROFILE_PETS];
    // Low byte: duration in 10 ms units. High byte: shared atlas cell.
    uint16_t durations[HOME_PROFILE_PETS][PET_FRAMES];
    PetTilt tilt;
    PetBounds bounds[HOME_PROFILE_PETS][PET_FRAMES];
    HomeSettings settings;
} HomeData;

_Static_assert(sizeof(PetProfile) == 232, "Native profile layout");
_Static_assert(sizeof(HomeSettings) <= 2560, "HOME read-only padding");
_Static_assert(sizeof(HomeData) == 4280, "HOME runtime resource layout v2");
