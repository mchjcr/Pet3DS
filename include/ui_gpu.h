#pragma once

#include "ui.h"

bool uiGpuInit(UiState *ui);
const char *uiGpuError(void);
void uiGpuDraw(const UiState *ui);
void uiGpuFree(void);
