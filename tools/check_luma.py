"""Check narrow INI edits, backup/rollback, runtime gating and HOME notification."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#define _DARWIN_C_SOURCE
#include "luma.h"
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
static bool failRename;
int testRename(const char *from,const char *to) {
    if(failRename && strstr(from,"pet3ds-new")){errno=EIO;return -1;}
    return renameat(AT_FDCWD,from,AT_FDCWD,to);
}
static const char *original="; Luma test\r\n[meta]\r\nconfig_version_major = 3\r\nconfig_version_minor = 16\r\n[boot]\r\nenable_game_patching = 0 ; keep comment\r\nother_setting = keep this\r\n[misc]\r\nvalue = untouched\r\n";
static void writeFixture(const char *path,const char *data) {FILE *f=fopen(path,"wb");assert(f);assert(fwrite(data,1,strlen(data),f)==strlen(data));assert(!fclose(f));}
static void equals(const char *path,const char *data) {FILE *f=fopen(path,"rb");assert(f);char b[2048]={0};fread(b,1,sizeof(b)-1,f);fclose(f);assert(!strcmp(b,data));}
int main(void) {
    LumaIni info;assert(lumaIniParse(original,strlen(original),&info) && !info.enabled && info.formatMinor==16);
    char expected[2048];strcpy(expected,original);expected[info.valueOffset]='1';
    assert(!lumaIniParse("[boot]\nenable_game_patching=0\n",29,&info));
    char invalid[2048];strcpy(invalid,original);strcat(invalid,"[boot]\nenable_game_patching=0\n");assert(!lumaIniParse(invalid,strlen(invalid),&info));
    strcpy(invalid,original);strstr(invalid,"= 0 ;")[2]='2';assert(!lumaIniParse(invalid,strlen(invalid),&info));
    strcpy(invalid,original);strstr(invalid,"= 3\r")[2]='4';assert(!lumaIniParse(invalid,strlen(invalid),&info));
    strcpy(invalid,original);strstr(invalid,"= 16")[3]='7';assert(!lumaIniParse(invalid,strlen(invalid),&info));
    assert(!lumaIniParse(original,32769,&info));
    mkdir("sdmc:",0700);mkdir("sdmc:/luma",0700);
    assert(lumaStoredPatching()==LUMA_UNKNOWN);
    writeFixture("sdmc:/luma/config.ini",original);assert(lumaStoredPatching()==LUMA_DISABLED);
    failRename=true;assert(lumaEnablePatching());equals("sdmc:/luma/config.ini",original);equals("sdmc:/luma/config.ini.pet3ds-backup",original);
    failRename=false;assert(!lumaEnablePatching());equals("sdmc:/luma/config.ini",expected);equals("sdmc:/luma/config.ini.pet3ds-backup",original);
    assert(lumaStoredPatching()==LUMA_ENABLED && !lumaEnablePatching());equals("sdmc:/luma/config.ini.pet3ds-backup",original);
    writeFixture("sdmc:/luma/config.ini",original);writeFixture("sdmc:/luma/config.ini.pet3ds-old","recovery");
    assert(lumaEnablePatching());equals("sdmc:/luma/config.ini",original);equals("sdmc:/luma/config.ini.pet3ds-old","recovery");remove("sdmc:/luma/config.ini.pet3ds-old");
    mkdir("sdmc:/luma/config.ini.pet3ds-new",0700);assert(lumaEnablePatching());equals("sdmc:/luma/config.ini",original);
    puts("Luma INI: only flag byte edited, backup retained, unsupported/duplicate inputs and failed activation preserved");
}
'''
HEADER = r'''
#include <stdint.h>
#include <stdbool.h>
typedef int64_t s64;
typedef uint32_t u32;
#define R_FAILED(x) ((x)<0)
#define R_SUCCEEDED(x) ((x)>=0)
#define GET_VERSION_MAJOR(x) ((x)>>24)
#define GET_VERSION_MINOR(x) (((x)>>16)&255)
int svcGetSystemInfo(s64*,int,int);
int srvPublishToSubscriber(u32,u32);
'''
RUNTIME = r'''
#include <3ds.h>
#include "luma.h"
#include <assert.h>
#include <stdio.h>
static s64 version=(13u<<24)|(5u<<16),config=4,sd=1;
static int published,publishError,queryError;
int svcGetSystemInfo(s64 *out,int type,int param) {
    assert(type==0x10000);if(queryError)return -1;
    *out=param==0?version:param==3?config:sd;return 0;
}
int srvPublishToSubscriber(u32 id,u32 flags) {assert(id==0x202 && !flags);published++;return publishError;}
int main(void) {
    assert(lumaRuntimePatching()==LUMA_ENABLED && lumaConfigWritable() && lumaHomeReloadSupported());
    assert(lumaRequestHomeReload() && published==1);publishError=-1;assert(!lumaRequestHomeReload());
    config=0;assert(lumaRuntimePatching()==LUMA_DISABLED);sd=0;assert(!lumaConfigWritable());
    version=(14u<<24);assert(lumaRuntimePatching()==LUMA_UNKNOWN && !lumaConfigWritable() && !lumaHomeReloadSupported());
    int before=published;assert(!lumaRequestHomeReload() && published==before);
    version=(13u<<24)|(6u<<16);assert(!lumaHomeReloadSupported());
    queryError=-1;assert(lumaRuntimePatching()==LUMA_UNKNOWN && !lumaConfigWritable());
    puts("Luma runtime: reviewed version/SD gating, patching status and Anemone notification/failure checks passed");
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-luma-check-") as directory:
        path = Path(directory)
        (path / "check.c").write_text(HARNESS)
        command = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-I", str(ROOT / "include")]
        subprocess.run(command + ["-Drename=testRename", str(path / "check.c"), str(ROOT / "source/luma.c"), "-o", str(path / "check")], check=True)
        subprocess.run([str(path / "check")], cwd=path, check=True)
        (path / "3ds.h").write_text(HEADER)
        (path / "runtime.c").write_text(RUNTIME)
        subprocess.run(command + ["-I", str(path), str(path / "runtime.c"), str(ROOT / "source/luma_runtime.c"), "-o", str(path / "runtime")], check=True)
        subprocess.run([str(path / "runtime")], check=True)


if __name__ == "__main__":
    main()
