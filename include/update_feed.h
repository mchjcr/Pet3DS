#pragma once

#include "update.h"
#include <stdio.h>
#include <string.h>

// Only explicitly built installation-test starters use this pinned prerelease.
// The installed target and ordinary builds always return to stable GitHub API.
#ifdef PET3DS_UPDATE_INSTALL_TEST
#define UPDATE_CHECK_URL "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/Pet3DS-update-test.txt"
#define UPDATE_PARSE_RELEASE updateParse
#else
#define UPDATE_CHECK_URL "https://api.github.com/repos/mchjcr/Pet3DS/releases/latest"
#define UPDATE_PARSE_RELEASE updateParseGitHub
#endif

static inline bool updateDownloadUrl(char *url, size_t capacity, const UpdateRelease *release, const char *name) {
#ifdef PET3DS_UPDATE_INSTALL_TEST
    (void)release;
    const char *asset = !strcmp(name, "Pet3DS.cia") ? "Pet3DS-install-target.cia" :
        !strcmp(name, "Pet3DS-UI.3dsx") ? "Pet3DS-install-target.3dsx" :
        !strcmp(name, "Pet3DS-UI.smdh") ? "Pet3DS-install-target.smdh" : NULL;
    if (!asset) return false;
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/%s", asset);
#else
    int size = snprintf(url, capacity,
        "https://github.com/mchjcr/Pet3DS/releases/download/v%s/%s", release->version, name);
#endif
    return size >= 0 && (size_t)size < capacity;
}
