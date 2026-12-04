#include "behavior.h"

static const uint8_t HOLD_FRAMES[PET_STATES] = {
    50, 60, 60, 130, 130, 50, 50, 60, 50, 0, 0, 10, 15, 30, 0, 60, 60
};
static const int8_t DIRECTIONS[PET_STATES] = {
    1, 1, -1, 1, -1, 1, -1, -1, 1, -1, 1, -1, 0, -1, 0, 1, -1
};

int tiltRead(PetTilt *tilt, volatile const uint32_t *hid, uint32_t tick, float elapsed) {
    unsigned sample = hid[0x118 / 4];
    uint32_t timestamp = hid[0x108 / 4];
    if (sample > 7 || !timestamp || tick - timestamp > 268123480u) {
        tilt->calibrated = 0;
        tilt->filtered = 0;
        tilt->direction = 0;
        return 0;
    }
    float x = *(volatile const int16_t *)((volatile const uint8_t *)hid + 0x128 + sample * 6);
    if (!tilt->calibrated) {
        tilt->neutral = x;
        tilt->calibrated = 1;
    }
    float smoothing = elapsed * 6;
    if (smoothing > 1) smoothing = 1;
    tilt->filtered += (x - tilt->neutral - tilt->filtered) * smoothing;
    // Positive sensor X means the console is tilted left, as in the original project.
    if (tilt->filtered > 50) tilt->direction = -1;
    else if (tilt->filtered < -50) tilt->direction = 1;
    else if (tilt->filtered > -35 && tilt->filtered < 35) tilt->direction = 0;
    return tilt->direction;
}

int tiltEnableDue(PetTilt *tilt, uint32_t tick) {
    if (tilt->calibrated || (tilt->started && tick - tilt->lastAttempt < 536246960u)) return 0;
    tilt->started = 1;
    tilt->lastAttempt = tick;
    return 1;
}

void motionEnter(PetMotion *motion, unsigned state) {
    motion->state = state;
    motion->stateTime = 0;
    motion->frameTime = 0;
    motion->frame = 0;
    if (DIRECTIONS[state]) motion->direction = DIRECTIONS[state];
}

PetPosition motionPosition(const PetProfile *profile, const PetMotion *motion,
                           const PetBounds *bounds, float width) {
    float scale = profile->scale;
    float left = motion->direction < 0 ? profile->width - bounds->right : bounds->left;
    float visibleWidth = (bounds->right - bounds->left) * scale;
    float visibleHeight = (bounds->bottom - bounds->top) * scale;
    return (PetPosition){
        motion->x * (width - visibleWidth) / (width - profile->width * scale) - left * scale,
        PET_SCREEN_HEIGHT - bounds->bottom * scale -
            motion->y * (PET_SCREEN_HEIGHT - visibleHeight) / (PET_SCREEN_HEIGHT - profile->height * scale)
    };
}

void motionStep(const PetProfile *profile, const uint16_t *durations,
                PetMotion *motion, float elapsed, float width, int tiltDirection) {
    if (!motion->initialized) {
        motionEnter(motion, profile->initialState);
        motion->initialized = 1;
    }
    if (tiltDirection != motion->blockedTilt) motion->blockedTilt = 0;
    int steer = (profile->flags & (PET_AUTO | PET_TILT)) == (PET_AUTO | PET_TILT) &&
                profile->speed > 0 && motion->y == 0 &&
                !(motion->state >= PET_HANG && motion->state <= PET_LAND) &&
                tiltDirection && tiltDirection != motion->blockedTilt;
    if (steer) {
        unsigned next = tiltDirection > 0 ? PET_RUN_RIGHT : PET_RUN_LEFT;
        if (motion->state != next) motionEnter(motion, next);
        motion->tiltDriven = 1;
    } else if (motion->tiltDriven) {
        motion->tiltDriven = 0;
        motionEnter(motion, PET_IDLE);
    }
    unsigned state = motion->state;
    motion->stateTime += elapsed;
    float limit = width - profile->width * profile->scale;
    int complete = 0;
    if (profile->flags & PET_AUTO) {
        if (state >= PET_WALK_RIGHT && state <= PET_RUN_LEFT) {
            float speed = profile->speed;
            if (state >= PET_RUN_RIGHT) speed *= 1.6f;
            motion->x += motion->direction * speed * elapsed;
            complete = speed > 0 && (motion->x <= 0 || motion->x >= limit);
        } else if (state == PET_CLIMB) {
            motion->x = 0;
            float ceiling = PET_SCREEN_HEIGHT - profile->height * profile->scale;
            motion->y += profile->climbSpeed * elapsed;
            if (motion->y >= ceiling) {
                motion->y = ceiling;
                complete = 1;
            }
        } else if (state == PET_FALL) {
            motion->y -= profile->fallSpeed * elapsed;
            if (motion->y <= 0) {
                motion->y = 0;
                complete = 1;
            }
        }
        if (HOLD_FRAMES[state] &&
            !(state >= PET_WALK_RIGHT && state <= PET_RUN_LEFT && profile->speed > 0)) {
            complete = motion->stateTime >= HOLD_FRAMES[state] * 0.1f;
        }
        if (complete) {
            if (steer) {
                motion->blockedTilt = tiltDirection;
                motion->tiltDriven = 0;
            }
            unsigned count = profile->nextCount[state];
            unsigned next = PET_IDLE;
            if (count) {
                motion->random = motion->random * 1664525u + 1013904223u;
                unsigned choice = ((motion->random >> 16) * count) >> 16;
                next = profile->next[state][choice];
            }
            if (next >= PET_WALK_RIGHT && next <= PET_RUN_LEFT && (motion->x <= 0 || motion->x >= limit)) {
                next = (motion->x <= 0 ? PET_WALK_RIGHT : PET_WALK_LEFT) + (next >= PET_RUN_RIGHT ? 2 : 0);
            }
            motionEnter(motion, next);
        }
    }
    if (motion->x < 0) motion->x = 0;
    if (motion->x > limit) motion->x = limit;
    unsigned action = profile->sprite[motion->state];
    unsigned first = profile->first[action];
    unsigned frames = profile->frames[action];
    motion->frameTime += elapsed * 100;
    while (motion->frameTime >= ((const uint8_t *)durations)[(first + motion->frame) * 2]) {
        motion->frameTime -= ((const uint8_t *)durations)[(first + motion->frame) * 2];
        motion->frame++;
        if (motion->frame >= frames) motion->frame = 0;
    }
}
