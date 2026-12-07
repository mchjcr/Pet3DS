#include <3ds.h>
#include "luma.h"

static bool supportedRuntime(void) {
    s64 version = 0;
    if (R_FAILED(svcGetSystemInfo(&version, 0x10000, 0))) return false;
    // Internal config selectors are explicitly unstable in Luma. Limit them
    // to the reviewed 13.x family and fall back to boot-menu instructions.
    return GET_VERSION_MAJOR((u32)version) == 13 && GET_VERSION_MINOR((u32)version) <= 5;
}
LumaPatching lumaRuntimePatching(void) {
    if (!supportedRuntime()) return LUMA_UNKNOWN;
    s64 config = 0;
    if (R_FAILED(svcGetSystemInfo(&config, 0x10000, 3))) return LUMA_UNKNOWN;
    return config & (1u << 2) ? LUMA_ENABLED : LUMA_DISABLED;
}
bool lumaHomeReloadSupported(void) {
    return supportedRuntime();
}
bool lumaConfigWritable(void) {
    if (!supportedRuntime()) return false;
    s64 sdMode = 0;
    return R_SUCCEEDED(svcGetSystemInfo(&sdMode, 0x10000, 0x203)) && sdMode == 1;
}
bool lumaRequestHomeReload(void) {
    if (!lumaHomeReloadSupported()) return false;
    // Anemone3DS publishes this after freeing UI/files, including with
    // modern Luma's 3DSX loader. Do not terminate or patch HOME in memory.
    return R_SUCCEEDED(srvPublishToSubscriber(0x202, 0));
}
