#include "home_options.h"
#include "storage.h"

#include <errno.h>
#include <stdio.h>

#define OPTIONS_PATH "sdmc:/3ds/Pet3DS/home.cfg"

static const HomeRegionInfo regions[] = {
    {"Auto", "", 0, 0, false, false, false},
    {"USA", "0004003000008F02", 0x0004003000008F02ULL, 30720, true, true, true},
    {"EUR", "0004003000009802", 0x0004003000009802ULL, 29696, true, true, false},
    {"JPN", "0004003000008202", 0x0004003000008202ULL, 31745, true, true, true},
    {"KOR", "000400300000A902", 0x000400300000A902ULL, 0, false, false, false},
    {"CHN", "000400300000B102", 0x000400300000B102ULL, 0, false, false, false},
    {"TWN", "000400300000B202", 0x000400300000B202ULL, 0, false, false, false},
    {"Unknown", "", 0, 0, false, false, false}
};

const HomeRegionInfo *homeRegionInfo(HomeRegion region) {
    return &regions[(unsigned)region <= HOME_UNKNOWN ? region : HOME_UNKNOWN];
}

HomeRegion homeRegionFromTitle(uint64_t title) {
    for (HomeRegion region = HOME_USA; region < HOME_UNKNOWN; region++) {
        if (regions[region].titleId == title) return region;
    }
    return HOME_UNKNOWN;
}

bool homeOptionsLoad(HomeOptions *options) {
    *options = (HomeOptions){HOME_AUTO, false, true};
    FILE *file = fopen(OPTIONS_PATH, "r");
    if (!file && errno == ENOENT) file = fopen(OPTIONS_PATH ".bak", "r");
    if (!file) return errno == ENOENT;
    unsigned version, region, battery, pets;
    bool valid = fscanf(file, "PET3DS_HOME %u %u %u %u", &version, &region, &battery, &pets) == 4 &&
                 version == 1 && region < HOME_UNKNOWN && battery <= 1 && pets <= 1;
    int tail;
    do { tail = fgetc(file); } while (tail == ' ' || tail == '\r' || tail == '\n' || tail == '\t');
    valid = valid && tail == EOF && !ferror(file);
    fclose(file);
    if (valid) *options = (HomeOptions){(HomeRegion)region, battery != 0, pets != 0};
    return valid;
}

bool homeOptionsSave(const HomeOptions *options) {
    storageClearError();
    if ((unsigned)options->region >= HOME_UNKNOWN) return storageFail("Invalid HOME region", OPTIONS_PATH, EINVAL);
    if (!storageDirectory("sdmc:/3ds") || !storageDirectory("sdmc:/3ds/Pet3DS")) return false;
    FILE *file = fopen(OPTIONS_PATH ".tmp", "w");
    if (!file) return storageFail("Could not open settings for writing", OPTIONS_PATH ".tmp", errno);
    bool valid = fprintf(file, "PET3DS_HOME 1 %u %u %u\n", options->region,
                         options->battery, options->pets) > 0;
    int error = valid ? 0 : errno;
    if (fclose(file) != 0 && valid) { error = errno; valid = false; }
    if (!valid) return storageFail("Could not write settings", OPTIONS_PATH ".tmp", error);
    return storageReplace(OPTIONS_PATH ".tmp", OPTIONS_PATH, OPTIONS_PATH ".bak");
}
