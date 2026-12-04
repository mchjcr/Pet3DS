#pragma once

#include <stdint.h>

#define PET_STATES 17
#define PET_ACTIONS 15
#define PET_TRANSITIONS 6
#define PET_FRAMES 192
#define PET_AUTO 1
#define PET_TOP 2
#define PET_TILT 4
#define PET_SCREEN_HEIGHT 240

typedef struct { uint8_t left, top, right, bottom; } PetBounds;
typedef struct { float x, y; } PetPosition;

enum PetState {
    PET_IDLE, PET_WALK_RIGHT, PET_WALK_LEFT, PET_RUN_RIGHT, PET_RUN_LEFT,
    PET_LIE, PET_HANG, PET_DIG, PET_NAP, PET_CLIMB, PET_FALL, PET_LAND,
    PET_GESTURE, PET_WITH_BALL, PET_CHASING, PET_STAND_RIGHT, PET_STAND_LEFT
};

typedef struct {
    uint8_t flags;
    uint8_t scale;
    uint8_t initialState;
    uint8_t columnShift;
    uint16_t width;
    uint16_t height;
    uint16_t cellWidth;
    uint16_t cellHeight;
    uint16_t frameCount;
    uint16_t atlasFrameCount;
    float inverseWidth;
    float inverseHeight;
    float speed;
    float climbSpeed;
    float fallSpeed;
    uint8_t sprite[PET_STATES];
    uint8_t nextCount[PET_STATES];
    uint8_t next[PET_STATES][PET_TRANSITIONS];
    uint16_t first[PET_ACTIONS];
    uint16_t frames[PET_ACTIONS];
} PetProfile;

typedef struct {
    float x;
    float y;
    float stateTime;
    float frameTime;
    uint32_t random;
    uint16_t state;
    uint16_t frame;
    int8_t direction;
    uint8_t initialized;
    int8_t blockedTilt;
    uint8_t tiltDriven;
} PetMotion;

typedef struct {
    float neutral;
    float filtered;
    uint32_t lastAttempt;
    uint32_t calibrated;
    uint32_t started;
    int32_t direction;
} PetTilt;

int tiltRead(PetTilt *tilt, volatile const uint32_t *hid, uint32_t tick, float elapsed);
int tiltEnableDue(PetTilt *tilt, uint32_t tick);
PetPosition motionPosition(const PetProfile *profile, const PetMotion *motion,
                           const PetBounds *bounds, float width);
void motionEnter(PetMotion *motion, unsigned state);
void motionStep(const PetProfile *profile, const uint16_t *durations,
                PetMotion *motion, float elapsed, float width, int tiltDirection);
