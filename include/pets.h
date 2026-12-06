#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "behavior.h"

#define MAX_PETS 3
#define CONFIG_PATH "sdmc:/3ds/Pet3DS/pets.cfg"

typedef struct {
    const char *name;
    const char *path;
    const char *label;
} AnimationInfo;

typedef struct {
    const char *species;
    const char *color;
    unsigned firstAnimation;
    unsigned animationCount;
} Variant;

typedef struct {
    uint16_t width;
    uint16_t height;
    uint16_t frameCount;
    uint16_t *durations;
    uint8_t *pixels;
    unsigned frame;
} Animation;

typedef struct {
    unsigned variant;
    unsigned action;
    unsigned scale;
    unsigned automatic;
    unsigned screen;
    unsigned tilt;
    unsigned currentAnimation;
    PetProfile profile;
    // Low byte: duration in 10 ms units. High byte: shared atlas cell.
    uint16_t durations[PET_FRAMES];
    PetBounds bounds[PET_FRAMES];
    PetMotion motion;
    Animation animation;
} Pet;

void animationFree(Animation *animation);
bool animationLoad(Animation *animation, const char *path);
bool petLoad(Pet *pet);
bool petUpdate(Pet *pet, float elapsed, float width, int tiltDirection);
void petDraw(const Pet *pet, uint8_t *framebuffer, int baseline, int xOffset);
bool configSave(const Pet *pets, unsigned count);
bool configLoad(Pet *pets, unsigned *count);
