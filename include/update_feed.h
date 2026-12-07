#pragma once

#include "update.h"
#include <stdio.h>
#include <string.h>

// Only explicitly built installation-test starters use this pinned prerelease.
// The installed target and ordinary builds always return to stable GitHub API.
#if defined(PET3DS_UPDATE_LZ4_TEST)
#define UPDATE_CHECK_URL "https://github.com/mchjcr/Pet3DS/releases/download/test-lz4-20261207-v1/Pet3DS-update-test.txt"
#define UPDATE_PARSE_RELEASE updateParse
#elif defined(PET3DS_UPDATE_GZIP_TEST)
#define UPDATE_CHECK_URL "https://github.com/mchjcr/Pet3DS/releases/download/test-gzip-20261207-5967b01/Pet3DS-update-test.txt"
#define UPDATE_PARSE_RELEASE updateParse
#elif defined(PET3DS_UPDATE_INSTALL_TEST)
#define UPDATE_CHECK_URL "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/Pet3DS-update-test.txt"
#define UPDATE_PARSE_RELEASE updateParse
#else
#define UPDATE_CHECK_URL "https://api.github.com/repos/mchjcr/Pet3DS/releases/latest"
#define UPDATE_PARSE_RELEASE updateParseGitHub
#endif

static inline bool updateDownloadUrl(char *url, size_t capacity, const UpdateRelease *release, const char *name) {
    if (strcmp(name, "Pet3DS.cia") && strcmp(name, "Pet3DS-UI.3dsx") &&
        strcmp(name, "Pet3DS-UI.smdh") && strcmp(name, "Pet3DS.cia.gz") &&
        strcmp(name, "Pet3DS-UI.3dsx.gz") && strcmp(name, "Pet3DS.cia.lz4") &&
        strcmp(name, "Pet3DS-UI.3dsx.lz4")) return false;
#if defined(PET3DS_UPDATE_LZ4_TEST) || defined(PET3DS_UPDATE_GZIP_TEST) || defined(PET3DS_UPDATE_INSTALL_TEST)
    (void)release;
    const char *asset = !strcmp(name, "Pet3DS.cia") ? "Pet3DS-install-target.cia" :
        !strcmp(name, "Pet3DS-UI.3dsx") ? "Pet3DS-install-target.3dsx" :
        !strcmp(name, "Pet3DS-UI.smdh") ? "Pet3DS-install-target.smdh" :
        !strcmp(name, "Pet3DS.cia.gz") ? "Pet3DS-install-target.cia.gz" :
        !strcmp(name, "Pet3DS-UI.3dsx.gz") ? "Pet3DS-install-target.3dsx.gz" :
        !strcmp(name, "Pet3DS.cia.lz4") ? "Pet3DS-install-target.cia.lz4" :
        !strcmp(name, "Pet3DS-UI.3dsx.lz4") ? "Pet3DS-install-target.3dsx.lz4" : NULL;
    if (!asset) return false;
#ifdef PET3DS_UPDATE_LZ4_TEST
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/test-lz4-20261207-v1/%s", asset);
#elif defined(PET3DS_UPDATE_GZIP_TEST)
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/test-gzip-20261207-5967b01/%s", asset);
#else
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/%s", asset);
#endif
#else
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/v%s/%s", release->version, name);
#endif
    return size >= 0 && (size_t)size < capacity;
}
