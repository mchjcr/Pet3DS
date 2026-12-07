#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define UPDATE_MAX_BYTES (64u * 1024u * 1024u)
#define UPDATE_SOCKET_BUFFER (48 * 1024)
#define UPDATE_FILE_BUFFER (256 * 1024)
#define UPDATE_INSTALL_BUFFER (512 * 1024)
#define UPDATE_TITLE_ID UINT64_C(0x000400000F37D300)
typedef struct { uint32_t size; char sha256[65]; } UpdateAsset;
typedef struct {
    char version[32];
    UpdateAsset cia, launcher, metadata;
    UpdateAsset ciaGzip, launcherGzip;
    UpdateAsset ciaLz4, launcherLz4;
} UpdateRelease;
typedef bool (*UpdateProgress)(void *context, const char *label, uint32_t done, uint32_t total);

bool updateParse(const char *text, UpdateRelease *release);
bool updateParseGitHub(const char *text, UpdateRelease *release);
int updateVersionCompare(const char *left, const char *right);
bool updateNetworkAvailable(void);
bool updateLauncherPath(const char *argument, char *path, size_t capacity);
bool updateReplace(const char *staged, const char *target, const char *backup);
bool updateUnpackGzip(const char *source, const char *destination,
                      const UpdateAsset *compressed, const UpdateAsset *original,
                      UpdateProgress progress, void *context);
bool updateUnpackLz4(const char *source, const char *destination,
                     const UpdateAsset *compressed, const UpdateAsset *original,
                     UpdateProgress progress, void *context);
// Platform implementation. Returns an explanation on failure, NULL on success.
const char *updateCheck(UpdateRelease *release, UpdateProgress progress, void *context);
const char *updateInstall(const UpdateRelease *release, const char *launcherPath,
                          UpdateProgress progress, void *context);
const char *updateCheckThreaded(UpdateRelease *release, UpdateProgress progress, void *context);
const char *updateInstallThreaded(const UpdateRelease *release, const char *launcherPath,
                                  UpdateProgress progress, void *context);
bool updateRomfsDetached(void);
