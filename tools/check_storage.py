"""Run production configuration saves with FAT/3DS-style failures and rollback."""

from pathlib import Path
import subprocess
import tempfile

from build_assets import ROOT

HARNESS = r'''
#include "home_options.h"
#include "pets.h"
#include "storage.h"
#include <assert.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define HOME "sdmc:/3ds/Pet3DS/home.cfg"
static unsigned mkdirCalls, destinationCollisions;
static bool raceDirectory, failWrite, failClose, failActivation, failRollback;
static int openError;

int testMkdir(const char *path, mode_t mode) {
    mkdirCalls++;
    int result=mkdir(path,mode);
    if (raceDirectory && result==0) {
        errno=(int)0xC82044BEu;return -1; // FS Result rather than POSIX EEXIST.
    }
    return result;
}
int testRename(const char *source,const char *destination) {
    struct stat info;
    if(stat(destination,&info)==0) {
        destinationCollisions++;errno=EEXIST;return -1; // FAT rename cannot replace.
    }
    if(failActivation && strstr(source,".tmp")) { errno=EIO;return -1; }
    if(failRollback && strstr(source,".bak")) { errno=EACCES;return -1; }
    return rename(source,destination);
}
FILE *testFopen(const char *path,const char *mode) {
    if(openError && strstr(path,".tmp") && strchr(mode,'w')) {errno=openError;return NULL;}
    return fopen(path,mode);
}
int testFprintf(FILE *file,const char *format,...) {
    if(failWrite) { errno=ENOSPC;return -1; }
    va_list args;va_start(args,format);int result=vfprintf(file,format,args);va_end(args);return result;
}
int testFclose(FILE *file) {
    int result=fclose(file);
    if(failClose) { errno=EIO;return EOF; }
    return result;
}
static void saved(HomeOptions expected) {
    HomeOptions actual;
    assert(homeOptionsLoad(&actual));
    assert(actual.region==expected.region && actual.battery==expected.battery && actual.pets==expected.pets);
}
static bool exists(const char *path) { struct stat info;return stat(path,&info)==0; }
int main(void) {
    assert(mkdir("sdmc:",0777)==0);
    HomeOptions before={HOME_USA,false,true}, after={HOME_JPN,true,false};
    raceDirectory=true;
    assert(homeOptionsSave(&before)); // Missing dirs created despite native status.
    raceDirectory=false;
    assert(mkdirCalls==2);
    saved(before);
    assert(homeOptionsSave(&after)); // Replace existing HOME settings on FAT.
    assert(mkdirCalls==2 && destinationCollisions==0);
    saved(after);
    assert(!exists(HOME ".bak"));
    assert(configSave(NULL,0));
    assert(configSave(NULL,0)); // Same safe replacement for pets.cfg.
    assert(destinationCollisions==0);

    openError=EACCES;
    assert(!homeOptionsSave(&before));
    assert(strstr(storageError(),"home.cfg.tmp") && strstr(storageError(),"errno"));
    saved(after); // Original survives open failure.
    openError=(int)0xC8A044BEu;
    assert(!homeOptionsSave(&before));
    assert(strstr(storageError(),"0xC8A044BE"));
    openError=0;
    failWrite=true;
    assert(!homeOptionsSave(&before));
    assert(strstr(storageError(),"Could not write settings"));
    assert(strstr(storageError(),"No space"));
    failWrite=false;saved(after);
    failClose=true;
    assert(!homeOptionsSave(&before));
    failClose=false;saved(after);

    failActivation=true;
    assert(!homeOptionsSave(&before));
    assert(strstr(storageError(),"activate"));
    saved(after); // Rollback restored the old configuration.
    assert(!exists(HOME ".bak"));
    failRollback=true;
    assert(!homeOptionsSave(&before));
    assert(!exists(HOME) && exists(HOME ".bak"));
    assert(strstr(storageError(),"home.cfg.bak"));
    saved(after); // Load recovers a backup left by an interrupted/failed save.
    failActivation=failRollback=false;
    assert(homeOptionsSave(&before));saved(before);
    assert(homeOptionsSave(&after));saved(after); // Stale backup also handled.
    assert(destinationCollisions==0 && !exists(HOME ".bak"));

    assert(remove(HOME)==0 && mkdir(HOME,0777)==0);
    assert(!homeOptionsSave(&before));
    assert(strstr(storageError(),"Not a regular file"));
    assert(rmdir(HOME)==0);
    assert(homeOptionsSave(&before));saved(before);
    openError=ENOSPC;
    assert(!configSave(NULL,0));
    assert(strstr(storageError(),"pets.cfg.tmp"));
    openError=0;
    assert(configSave(NULL,0));
    assert(mkdir("not-directory",0777)==0);
    assert(!storageReplace(HOME, "not-directory", "unused-backup"));
    assert(exists(HOME));
    FILE *file=fopen("file-instead-of-folder","w");assert(file);fclose(file);
    assert(!storageDirectory("file-instead-of-folder"));
    assert(strstr(storageError(),"Not a directory"));
    puts("FAT replacement, native directory errors, repeated saves, write/close failures, rollback and backup loading passed");
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-storage-") as directory:
        temp = Path(directory)
        harness = temp / "check.c"
        harness.write_text(HARNESS)
        flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-g", "-fsanitize=address,undefined",
                 "-I", str(ROOT / "include")]
        objects = []
        for name in ("storage", "home_options", "pets"):
            obj = temp / f"{name}.o"
            substitutions = ["-Drename=testRename", "-Dmkdir=testMkdir"] if name == "storage" else \
                ["-Dfopen=testFopen", "-Dfprintf=testFprintf", "-Dfclose=testFclose"]
            subprocess.run(["cc", *flags, *substitutions, "-c", str(ROOT / f"source/{name}.c"), "-o", str(obj)], check=True)
            objects.append(str(obj))
        binary = temp / "check"
        subprocess.run(["cc", *flags, str(harness), *objects, str(ROOT / "source/behavior.c"), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], cwd=temp, check=True)


if __name__ == "__main__":
    main()
