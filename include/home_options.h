#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    HOME_AUTO, HOME_USA, HOME_EUR, HOME_JPN, HOME_KOR, HOME_CHN, HOME_TWN,
    HOME_UNKNOWN
} HomeRegion;

typedef struct {
    const char *name;
    const char *title;
    uint64_t titleId;
    unsigned version;
    bool pets;
    bool battery;
    bool combined;
} HomeRegionInfo;

typedef struct {
    HomeRegion region;
    bool battery;
    bool pets;
} HomeOptions;

const HomeRegionInfo *homeRegionInfo(HomeRegion region);
HomeRegion homeRegionFromTitle(uint64_t title);
bool homeOptionsLoad(HomeOptions *options);
bool homeOptionsSave(const HomeOptions *options);
