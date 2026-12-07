"""Exercise production HOME detection and compatibility checks with AM/APT fixtures."""

from pathlib import Path
import subprocess
import tempfile

from build_assets import ROOT

HEADER = r'''
#pragma once
#include <stdint.h>
#include <stdbool.h>
typedef uint64_t u64;
typedef int Result;
typedef struct { unsigned version; } AM_TitleEntry;
#define R_SUCCEEDED(x) ((x)>=0)
#define R_FAILED(x) ((x)<0)
#define APPID_HOMEMENU 0x101
#define MEDIATYPE_NAND 0
Result amInit(void);
void amExit(void);
Result AM_GetTitleInfo(int,unsigned,const u64*,AM_TitleEntry*);
Result APT_GetAppletInfo(int,u64*,void*,void*,void*,void*);
'''

HARNESS = r'''
#include <assert.h>
#include <string.h>
#include "production.c"
static u64 running;
static unsigned versions[HOME_UNKNOWN];
static bool amAvailable=true;
Result amInit(void) { return amAvailable ? 0 : -1; }
void amExit(void) {}
Result APT_GetAppletInfo(int id,u64 *title,void *a,void *b,void *c,void *d) {
    (void)a;(void)b;(void)c;(void)d;assert(id==APPID_HOMEMENU);
    *title=running;return running ? 0 : -1;
}
Result AM_GetTitleInfo(int media,unsigned count,const u64 *title,AM_TitleEntry *entry) {
    assert(media==MEDIATYPE_NAND && count==1);
    HomeRegion region=homeRegionFromTitle(*title);
    if(region==HOME_UNKNOWN || !versions[region]) return -1;
    entry->version=versions[region];return 0;
}
int main(void) {
    for(HomeRegion region=HOME_USA;region<=HOME_JPN;region++) {
        memset(versions,0,sizeof(versions));
        const HomeRegionInfo *info=homeRegionInfo(region);
        versions[region]=info->version;
        UiState ui={.detectedRegion=HOME_UNKNOWN,.home={HOME_AUTO,true,true}};
        running=info->titleId;
        detectHome(&ui);
        assert(ui.detectedRegion==region && ui.homeVersion==info->version);
        assert(!compatibility(&ui,true));
        ui.home.region=region==HOME_USA ? HOME_EUR : HOME_USA;
        assert(compatibility(&ui,true)); // Manual choices cannot target another running HOME.
        ui.home.region=HOME_AUTO;
        versions[region]--;
        assert(compatibility(&ui,true));
        assert(!compatibility(&ui,false)); // Stock recovery works on older versions.
        versions[region]=info->version;
        running=0; ui.detectedRegion=HOME_UNKNOWN;
        detectHome(&ui);
        assert(ui.detectedRegion==region); // Unique installed HOME fallback.
    }
    memset(versions,0,sizeof(versions));
    UiState ui={.detectedRegion=HOME_UNKNOWN,.home={HOME_AUTO,false,true}};
    running=0;detectHome(&ui);
    assert(ui.detectedRegion==HOME_UNKNOWN && compatibility(&ui,true));
    versions[HOME_USA]=30720;versions[HOME_EUR]=29696;
    detectHome(&ui);
    assert(ui.detectedRegion==HOME_UNKNOWN && compatibility(&ui,true));
    ui.home.region=HOME_EUR;
    assert(!compatibility(&ui,true)); // A manual installed/version-checked fallback.
    ui.home.region=HOME_JPN;
    assert(compatibility(&ui,true)); // Missing title.
    ui.home.region=HOME_USA;amAvailable=false;
    assert(compatibility(&ui,true));
    assert(homeRegionFromTitle(123)==HOME_UNKNOWN);
    assert(!homeRegionInfo((HomeRegion)-1)->titleId);
    puts("Running HOME detection, unique/ambiguous fallback, manual region and version validation passed");
}
'''


def main():
    source = (ROOT / "source/main.c").read_text().split("static bool saveSelection", 1)[0]
    start = source.index("static UpdateRelease availableUpdate")
    end = source.index("static void detectHome")
    source = source[:start] + source[end:]
    source = source.replace('#include "ui_gpu.h"', '')
    with tempfile.TemporaryDirectory(prefix="pet3ds-region-") as directory:
        temp = Path(directory)
        (temp / "3ds.h").write_text(HEADER)
        (temp / "production.c").write_text(source)
        (temp / "check.c").write_text(HARNESS)
        binary = temp / "check"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                        "-I", str(temp), "-I", str(ROOT / "include"), str(temp / "check.c"),
                        str(ROOT / "source/home_options.c"), str(ROOT / "source/storage.c"), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()
