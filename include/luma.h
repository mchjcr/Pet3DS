#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { bool enabled; size_t valueOffset; unsigned formatMajor, formatMinor; } LumaIni;
typedef enum { LUMA_UNKNOWN, LUMA_DISABLED, LUMA_ENABLED } LumaPatching;
bool lumaIniParse(const char *text, size_t size, LumaIni *info);
LumaPatching lumaStoredPatching(void);
const char *lumaEnablePatching(void);
LumaPatching lumaRuntimePatching(void);
bool lumaConfigWritable(void);
bool lumaHomeReloadSupported(void);
bool lumaRequestHomeReload(void);
