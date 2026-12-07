"""Run the real updater activation path with gzip, raw fallback and transport faults."""
import gzip
from pathlib import Path
import shutil
import subprocess
import tempfile
from setup_update_gzip import ROOT, setup
from setup_update_lz4 import setup as setup_lz4

HARNESS = r'''
#define _DARWIN_C_SOURCE
#include "update.h"
#include "update_feed.h"
#include "storage.h"
#include "startup.h"
#include <mbedtls/sha256.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define STAGE "sdmc:/3ds/Pet3DS/update/"
static int scenario, stopped, ciaCalls, detached, restored;
static bool romfsDetached, cancelled;
static bool progress(const char *label,uint32_t done,uint32_t total) {
    assert(!total || done<=total);
    if(scenario==5 && strstr(label,"Decompressing") && done){cancelled=true;return false;}
    return true;
}
static const char *networkStart(UpdateProgress fn,void *context) {(void)fn;(void)context;return NULL;}
static void networkStop(void) {stopped++;}
static const char *fail(const char *message) {(void)cancelled;return message;}
static bool envIsHomebrew(void) {return scenario<8;}
static void romfsExit(void) {detached++;}
static int romfsInit(void) {restored++;return 0;}
#define R_SUCCEEDED(x) ((x)>=0)
static UpdateAsset fileAsset(const char *path) {
    FILE *file=fopen(path,"rb");assert(file);
    UpdateAsset asset={0};unsigned char buffer[4096],digest[32];size_t count;
    mbedtls_sha256_context hash;mbedtls_sha256_init(&hash);assert(!mbedtls_sha256_starts(&hash,0));
    while((count=fread(buffer,1,sizeof(buffer),file))){asset.size+=count;assert(!mbedtls_sha256_update(&hash,buffer,count));}
    assert(!ferror(file) && !fclose(file));assert(!mbedtls_sha256_finish(&hash,digest));mbedtls_sha256_free(&hash);
    for(unsigned i=0;i<32;i++)snprintf(asset.sha256+i*2,3,"%02x",digest[i]);return asset;
}
static bool download(const char *url,const char *target,const UpdateAsset *asset) {
    const char *name=strrchr(url,'/');assert(name);name++;
    if(scenario==6 && strstr(name,".smdh"))return false;
    char path[128];snprintf(path,sizeof(path),"fixtures/%s",name);
    UpdateAsset actual=fileAsset(path);
    FILE *in=fopen(path,"rb"),*out=fopen(target,"wb");assert(in && out);
    unsigned char buffer[4096];size_t count;
    while((count=fread(buffer,1,sizeof(buffer),in)))assert(fwrite(buffer,1,count,out)==count);
    assert(!fclose(in) && !fclose(out));
    bool ok=actual.size==asset->size && !strcmp(actual.sha256,asset->sha256);
    if(!ok)remove(target);return ok;
}
static bool fileMagic(const char *path,const char *magic) {
    FILE *file=fopen(path,"rb");assert(file);char bytes[4];
    bool ok=fread(bytes,1,4,file)==4 && !memcmp(bytes,magic,4);fclose(file);return ok;
}
static bool ciaInstall(const char *path) {
    ciaCalls++;UpdateAsset actual=fileAsset(path),expected=fileAsset("fixtures/Pet3DS.cia");
    assert(actual.size==expected.size && !strcmp(actual.sha256,expected.sha256));return true;
}
int testRename(const char *from,const char *to) {
    if(scenario==7 && strstr(from,"app.3dsx.new")){return -1;}return rename(from,to);
}
'''
CASES = r'''
int main(int argc,char **argv) {
    assert(argc==2);scenario=atoi(argv[1]);
    UpdateRelease release={.version="1.0.9"};
    release.cia=fileAsset("fixtures/Pet3DS.cia");release.launcher=fileAsset("fixtures/Pet3DS-UI.3dsx");
    release.metadata=fileAsset("fixtures/Pet3DS-UI.smdh");
    if(scenario){release.ciaGzip=fileAsset("fixtures/Pet3DS.cia.gz");release.launcherGzip=fileAsset("fixtures/Pet3DS-UI.3dsx.gz");}
    if(scenario==2 || scenario==9){release.ciaGzip.sha256[0]='x';release.launcherGzip.sha256[0]='x';}
    if(scenario==4)release.launcher.size--;
    const char *error=updateInstall(&release,"/3ds/test/app.3dsx",NULL,NULL);
    bool success=scenario==0 || scenario==1 || scenario==8;
    assert((error==NULL)==success && stopped==1);
    UpdateAsset active=fileAsset("sdmc:/3ds/test/app.3dsx");
    if(scenario<8 && success){
        assert(!strcmp(active.sha256,release.launcher.sha256));
        assert(access("sdmc:/3ds/test/app.previous.3dsx",F_OK)==0);
        assert(detached==1 && romfsDetached);
    }else{
        assert(active.size==9);assert(!detached || (scenario==7 && restored==1 && !romfsDetached));
    }
    assert(ciaCalls==(scenario==8));
    assert(access("sdmc:/3ds/test/app.3dsx.new.gz",F_OK)!=0);
    assert(access("sdmc:/3ds/test/app.3dsx.new",F_OK)!=0);
    assert(access("sdmc:/3ds/test/app.smdh.new",F_OK)!=0);
    assert(access("sdmc:/3ds/Pet3DS/update/Pet3DS.cia.new.gz",F_OK)!=0);
    assert(access("sdmc:/3ds/Pet3DS/update/Pet3DS.cia.new",F_OK)!=0);
    return 0;
}
'''

def main(lz4=False):
    zlib_source, library = setup(host=True)
    lz4_source, lz4_library = setup_lz4(host=True)
    tls=Path(tempfile.gettempdir())/'pet3ds-tls-host/mbedtls-3.6.5'
    production=(ROOT/'source/update_net.c').read_text()
    fetch=production[production.index('static bool unpackProgress'):production.index('const char *updateCheck')]
    install=production[production.index('const char *updateInstall'):]
    with tempfile.TemporaryDirectory(prefix='pet3ds-gzip-install-') as directory:
        path=Path(directory);fixtures=path/'fixtures';fixtures.mkdir()
        for name,data in [('Pet3DS.cia',b'CIA!'+bytes(600000)),('Pet3DS-UI.3dsx',b'3DSX'+bytes(600000)),('Pet3DS-UI.smdh',b'SMDH'+bytes(14012))]:
            (fixtures/name).write_bytes(data)
            if not name.endswith('.smdh'):
                if lz4:
                    from update_lz4_pack import pack
                    pack(fixtures/name,fixtures/(name+'.lz4'))
                else: (fixtures/(name+'.gz')).write_bytes(gzip.compress(data,mtime=0))
        extension='.lz4' if lz4 else '.gz'
        original=(fixtures/('Pet3DS-UI.3dsx'+extension)).read_bytes()
        cases=CASES.replace('ciaGzip','ciaLz4').replace('launcherGzip','launcherLz4').replace('.gz','.lz4') if lz4 else CASES
        if lz4:
            cases=cases.replace('    if(scenario==2', '    if(scenario){release.ciaGzip.size=1;release.launcherGzip.size=1;}\n    if(scenario==2',1)
        (path/'check.c').write_text(HARNESS+fetch+install+cases)
        flags=['-std=c11','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(ROOT/'include'),'-I',str(lz4_source),'-I',str(zlib_source),'-I',str(tls/'include')]
        obj=path/'update.o'
        subprocess.run(['cc',*flags,'-Drename=testRename','-c',str(ROOT/'source/update.c'),'-o',str(obj)],check=True)
        binary=path/'check'
        subprocess.run(['cc',*flags,str(path/'check.c'),str(obj),str(ROOT/'source/storage.c'),str(ROOT/'source/update_gzip.c'),str(library),str(lz4_library),'-L',str(tls/'library'),'-lmbedcrypto','-o',str(binary)],check=True)
        for scenario in range(10):
            sd=path/'sdmc:'
            if sd.exists():shutil.rmtree(sd)
            app=sd/'3ds/test';app.mkdir(parents=True)
            (app/'app.3dsx').write_bytes(b'installed');(app/'app.smdh').write_bytes(b'old metadata')
            (sd/'home-current.bin').write_bytes(b'keep HOME')
            damaged=bytearray(original);damaged[-4 if lz4 else -8]^=1
            (fixtures/('Pet3DS-UI.3dsx'+extension)).write_bytes(bytes(damaged) if scenario==3 else original)
            subprocess.run([str(binary),str(scenario)],cwd=path,check=True)
            assert (sd/'home-current.bin').read_bytes()==b'keep HOME'
            if scenario==7:assert (app/'app.smdh').read_bytes()==b'old metadata'
        print(f'Updater pipeline: raw fallback, {"LZ4" if lz4 else "gzip"} 3DSX/CIA, bad hash/CRC/size, cancellation, metadata failure and activation rollback passed')

if __name__=='__main__':main()
