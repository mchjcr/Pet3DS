#pragma once

#include "ui.h"

typedef enum { UI_TEXT_LEFT, UI_TEXT_CENTER, UI_TEXT_WRAP } UiTextAlign;

typedef struct {
    void *context;
    void (*screen)(void *context, unsigned screen);
    void (*rect)(void *context, UiRect rect, float radius, uint32_t color);
    void (*text)(void *context, UiRect rect, float scale, uint32_t color, const char *text, UiTextAlign align);
    void (*thumbnail)(void *context, unsigned variant, UiRect rect);
    void (*pet)(void *context, const Pet *pet, float x, float y, float scale);
} UiCanvas;

void uiRender(const UiState *ui, const UiCanvas *canvas);
