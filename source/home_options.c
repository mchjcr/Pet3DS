#include "home_options.h"

#include <errno.h>
#include <stdio.h>
#include <sys/stat.h>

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

static bool directory(const char *path) {
    if (mkdir(path, 0777) == 0) return true;
    struct stat info;
    return errno == EEXIST && stat(path, &info) == 0 && S_ISDIR(info.st_mode);
}

bool homeOptionsSave(const HomeOptions *options) {
    if ((unsigned)options->region >= HOME_UNKNOWN ||
        !directory("sdmc:/3ds") || !directory("sdmc:/3ds/Pet3DS")) return false;
    FILE *file = fopen(OPTIONS_PATH ".tmp", "w");
    if (!file) return false;
    bool valid = fprintf(file, "PET3DS_HOME 1 %u %u %u\n", options->region,
                         options->battery, options->pets) > 0;
    if (fclose(file) != 0) valid = false;
    return valid && rename(OPTIONS_PATH ".tmp", OPTIONS_PATH) == 0;
}
