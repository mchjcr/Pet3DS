"""Run production CIA transaction code with short I/O and cancellation faults."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = (ROOT / "source/update_net.c").read_text()
    install = source[source.index("static bool ciaInstall"):source.index("const char *updateInstall")]
    harness = r'''
#include "update.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
typedef uint32_t u32, Handle;
typedef uint64_t u64;
typedef const char *FS_Path;
typedef struct { uint64_t titleID; } AM_TitleInfo;
#define R_FAILED(x) ((x) < 0)
#define MEDIATYPE_SD 1
#define ARCHIVE_SDMC 1
#define PATH_EMPTY 0
#define PATH_ASCII 1
#define FS_OPEN_READ 1
static int scenario, started, finished, aborted, closed, exited, writes;
static u64 written;
static const u64 size = 2 * UPDATE_INSTALL_BUFFER + 17;
static FS_Path fsMakePath(int kind, const char *path) { (void)kind;return path; }
static int amInit(void) { return 0; }
static void amExit(void) { exited++; }
static int FSUSER_OpenFileDirectly(Handle *file,int archive,FS_Path folder,FS_Path path,int mode,int flags) {
    (void)archive;(void)folder;(void)path;(void)mode;(void)flags;*file=1;return 0;
}
static int AM_GetCiaFileInfo(int medium,AM_TitleInfo *info,Handle file) {
    (void)medium;assert(file==1);info->titleID=scenario==1?UPDATE_TITLE_ID+1:UPDATE_TITLE_ID;return 0;
}
static int AM_StartCiaInstall(int medium,Handle *target) {
    (void)medium;started++;if(scenario==2)return -1;*target=2;return 0;
}
static int FSFILE_GetSize(Handle file,u64 *bytes) { assert(file==1);*bytes=size;return scenario==7?-1:0; }
static int FSFILE_Read(Handle file,u32 *count,u64 offset,void *data,u32 wanted) {
    assert(file==1 && wanted<=UPDATE_INSTALL_BUFFER && offset+wanted<=size);
    if(scenario==6)return -1;memset(data,0x42,wanted);*count=wanted;return 0;
}
static int FSFILE_Write(Handle target,u32 *count,u64 offset,const void *data,u32 bytes,int flags) {
    assert(target==2 && offset==written && offset+bytes<=size && flags==0);
    assert(((const unsigned char *)data)[bytes-1]==0x42);
    writes++;*count=scenario==3?bytes-1:bytes;written+=*count;return 0;
}
static int AM_FinishCiaInstall(Handle target) { assert(target==2 && written==size);finished++;return scenario==4?-1:0; }
static void AM_CancelCIAInstall(Handle target) { assert(target==2);aborted++; }
static void FSFILE_Close(Handle file) { assert(file==1);closed++; }
static bool progress(const char *label,uint32_t done,uint32_t total) {
    (void)label;assert(done<=total && total==size);return !(scenario==5 && done>0);
}
'''
    cases = r'''
int main(void) {
    for(scenario=0;scenario<=7;scenario++) {
        started=finished=aborted=closed=exited=writes=0;written=0;
        bool ok=ciaInstall("sdmc:/3ds/Pet3DS/update/Pet3DS.cia.new");
        assert(ok==(scenario==0) && closed==1 && exited==1);
        if(scenario==0)assert(finished==1 && aborted==0 && written==size && writes==3);
        if(scenario==1)assert(started==0 && finished==0 && aborted==0);
        if(scenario==2)assert(started==1 && finished==0 && aborted==0);
        if(scenario>=3)assert(aborted==1);
        if(scenario==5)assert(written==UPDATE_INSTALL_BUFFER && finished==0);
    }
    puts("CIA transaction: full/tail writes, title guard, short I/O, cancellation and failed commit cleanup passed");
}
'''
    with tempfile.TemporaryDirectory(prefix="pet3ds-install-check-") as directory:
        path = Path(directory)
        (path / "check.c").write_text(harness + install + cases)
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                        "-I", str(ROOT / "include"), str(path / "check.c"), "-o", str(path / "check")], check=True)
        subprocess.run([str(path / "check")], check=True)


if __name__ == "__main__":
    main()
