#include "ui_texture.h"

#include <string.h>

bool uiTexturePack(uint8_t *destination, const Animation *animation) {
    if (!destination || !animation->pixels || !animation->width || !animation->height ||
        animation->width > UI_TEXTURE_SIZE || animation->height > UI_TEXTURE_SIZE ||
        animation->frame >= animation->frameCount) return false;
    memset(destination, 0, UI_TEXTURE_SIZE * UI_TEXTURE_SIZE * 4);
    const uint8_t *frame = animation->pixels +
        (size_t)animation->frame * animation->width * animation->height * 4;
    for (unsigned y = 0; y < animation->height; y++) {
        for (unsigned x = 0; x < animation->width; x++) {
            unsigned morton = 0;
            for (unsigned bit = 0; bit < 3; bit++) {
                morton |= ((x >> bit) & 1) << (2 * bit) | ((y >> bit) & 1) << (2 * bit + 1);
            }
            unsigned offset = ((y / 8 * (UI_TEXTURE_SIZE / 8) + x / 8) * 64 + morton) * 4;
            const uint8_t *pixel = frame + (y * animation->width + x) * 4;
            destination[offset] = pixel[3];
            destination[offset + 1] = pixel[2];
            destination[offset + 2] = pixel[1];
            destination[offset + 3] = pixel[0];
        }
    }
    return true;
}
