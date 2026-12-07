"""Exercise update metadata, versions, paths and failed file activation."""
from pathlib import Path
import subprocess
import tempfile
from hashlib import sha256
from prepare_release import write_update_manifest, write_update_gzip, write_update_lz4

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#define _DARWIN_C_SOURCE
#include "update.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static bool failActivation;
int testRename(const char *from, const char *to) {
    if(failActivation && !strcmp(from,"app.new")) { errno=EIO; return -1; }
    return renameat(AT_FDCWD,from,AT_FDCWD,to);
}
static void writeFile(const char *path,const char *text) {
    FILE *f=fopen(path,"wb");assert(f);assert(fputs(text,f)>=0);assert(!fclose(f));
}
static void fileEquals(const char *path,const char *text) {
    FILE *f=fopen(path,"rb");assert(f);char buffer[64]={0};fread(buffer,1,63,f);fclose(f);assert(!strcmp(buffer,text));
}
int main(void) {
    char text[1024], hash[65];memset(hash,'a',64);hash[64]=0;
    snprintf(text,sizeof(text),"PET3DS-UPDATE 1\nversion 1.0.6\ncia 12345 %s\n3dsx 23456 %s\nsmdh 14016 %s\n",hash,hash,hash);
    UpdateRelease r={0};assert(updateParse(text,&r));assert(!strcmp(r.version,"1.0.6") && r.launcher.size==23456);
    assert(updateVersionCompare(r.version,"1.0.5")>0);
    assert(updateVersionCompare("1.0.5","1.0.6")<0);
    assert(updateVersionCompare("1.0.6","1.0.6")==0);
    assert(updateVersionCompare("1.0.10","1.0.9")>0);
    assert(updateVersionCompare("1.0.6","1.0.6-dev")>0);
    assert(updateVersionCompare("garbage","1.0.6")==0);
    char github[2048];
    snprintf(github,sizeof(github),"{\"tag_name\":\"v1.0.6\",\"draft\":false,\"prerelease\":false,\"assets\":[{\"name\":\"Pet3DS.cia\",\"size\":123,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS-UI.3dsx\",\"size\":456,\"digest\":\"sha256:%s\"}]}",hash,hash);
    assert(updateParseGitHub(github,&r));assert(r.cia.size==123 && r.launcher.size==456 && r.metadata.size==0);
    assert(!r.ciaGzip.size && !r.launcherGzip.size);
    char compressed[2048];
    snprintf(compressed,sizeof(compressed),"PET3DS-UPDATE 2\nversion 1.0.9\ncia 12345 %s\n3dsx 23456 %s\nsmdh 14016 %s\ncia-gzip 345 %s\n3dsx-gzip 456 %s\n",hash,hash,hash,hash,hash);
    assert(updateParse(compressed,&r) && r.ciaGzip.size==345 && r.launcherGzip.size==456);
    for(unsigned n=0;n<strlen(compressed)-1;n++) {
        char truncated[2048];memcpy(truncated,compressed,n);truncated[n]=0;assert(!updateParse(truncated,&r));
    }
    snprintf(compressed,sizeof(compressed),"PET3DS-UPDATE 2\nversion 1.0.9\ncia 12345 %s\n3dsx 23456 %s\nsmdh 14016 %s\ncia-gzip 12345 %s\n3dsx-gzip 456 %s\n",hash,hash,hash,hash,hash);
    assert(!updateParse(compressed,&r));
    snprintf(compressed,sizeof(compressed),"{\"tag_name\":\"v1.0.9\",\"draft\":false,\"prerelease\":false,\"assets\":[{\"name\":\"Pet3DS.cia\",\"size\":123,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS-UI.3dsx\",\"size\":456,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS.cia.gz\",\"size\":50,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS-UI.3dsx.gz\",\"size\":100,\"digest\":\"sha256:%s\"}]}",hash,hash,hash,hash);
    assert(updateParseGitHub(compressed,&r) && r.ciaGzip.size==50 && r.launcherGzip.size==100);
    char lz4[2048];
    snprintf(lz4,sizeof(lz4),"{\"tag_name\":\"v1.0.9\",\"draft\":false,\"prerelease\":false,\"assets\":[{\"name\":\"Pet3DS.cia\",\"size\":123,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS-UI.3dsx\",\"size\":456,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS.cia.lz4\",\"size\":50,\"digest\":\"sha256:%s\"},{\"name\":\"Pet3DS-UI.3dsx.lz4\",\"size\":100,\"digest\":\"sha256:%s\"}]}",hash,hash,hash,hash);
    assert(updateParseGitHub(lz4,&r) && r.ciaLz4.size==50 && r.launcherLz4.size==100 && !r.ciaGzip.size);
    strstr(strstr(lz4,"Pet3DS.cia.lz4"),"sha256:")[7]='g';assert(!updateParseGitHub(lz4,&r));
    snprintf(lz4,sizeof(lz4),"PET3DS-UPDATE 3\nversion 1.0.9\ncia 12345 %s\n3dsx 23456 %s\nsmdh 14016 %s\ncia-lz4 345 %s\n3dsx-lz4 456 %s\n",hash,hash,hash,hash,hash);
    assert(updateParse(lz4,&r) && r.ciaLz4.size==345 && r.launcherLz4.size==456 && !r.ciaGzip.size);
    for(unsigned n=0;n<strlen(lz4)-1;n++){char cut[2048];memcpy(cut,lz4,n);cut[n]=0;assert(!updateParse(cut,&r));}
    strcat(lz4,"extra");assert(!updateParse(lz4,&r));
    char *gzipHash=strstr(compressed,"Pet3DS.cia.gz");strstr(gzipHash,"sha256:")[7]='g';
    assert(!updateParseGitHub(compressed,&r));
    char invalidGithub[2048];strcpy(invalidGithub,github);
    strstr(invalidGithub,"sha256:")[7]='g';assert(!updateParseGitHub(invalidGithub,&r));
    strcpy(invalidGithub,github);strstr(invalidGithub,"v1.0.6")[1]='x';assert(!updateParseGitHub(invalidGithub,&r));
    assert(!updateParseGitHub("{}",&r));
    assert(!updateParseGitHub("{\"draft\":true,\"prerelease\":false,\"tag_name\":\"v1.0.6\",\"assets\":[]}",&r));
    strcat(github,"{}");assert(!updateParseGitHub(github,&r));
    char broken[1024];strcpy(broken,text);strcat(broken,"extra\n");assert(!updateParse(broken,&r));
    strcpy(broken,text);strstr(broken,"aaaa")[0]='g';assert(!updateParse(broken,&r));
    strcpy(broken,text);strstr(broken,"aaaa")[0]='A';assert(!updateParse(broken,&r));
    for(unsigned n=0;n<strlen(text)-1;n++) { memcpy(broken,text,n);broken[n]=0;assert(!updateParse(broken,&r)); }
    const char *sizes[]={"0","67108865","-1","-4294967295","123abc","999999999999999"};
    for(unsigned i=0;i<6;i++) {
        snprintf(broken,sizeof(broken),"PET3DS-UPDATE 1\nversion 1.0.6\ncia %s %s\n3dsx 23 %s\nsmdh 14016 %s\n",sizes[i],hash,hash,hash);
        assert(!updateParse(broken,&r));
    }
    snprintf(broken,sizeof(broken),"PET3DS-UPDATE 1\nversion 1.0.6-dev\ncia 23 %s\n3dsx 23 %s\nsmdh 14016 %s\n",hash,hash,hash);
    assert(!updateParse(broken,&r));
    char path[512];assert(updateLauncherPath("/3ds/Pet3DS-UI/Pet3DS-UI.3dsx",path,sizeof(path)));
    assert(!strcmp(path,"sdmc:/3ds/Pet3DS-UI/Pet3DS-UI.3dsx"));
    assert(updateLauncherPath("sdmc:/3ds/Pet3DS.3dsx",path,sizeof(path)));
    const char *bad[]={NULL,"","Pet3DS.3dsx","sdmc:/boot.3dsx","/3ds/../boot.3dsx","/3ds/./app.3dsx","/3ds//app.3dsx","/3ds/app.cia","romfs:/3ds/app.3dsx","/3ds/a\n.3dsx"};
    for(unsigned i=0;i<10;i++)assert(!updateLauncherPath(bad[i],path,sizeof(path)));
    assert(!updateLauncherPath("/3ds/app.3dsx",path,8));
    writeFile("app.3dsx","old");writeFile("app.new","new");
    assert(updateReplace("app.new","app.3dsx","app.previous.3dsx"));
    fileEquals("app.3dsx","new");fileEquals("app.previous.3dsx","old");
    writeFile("app.new","next");failActivation=true;
    assert(!updateReplace("app.new","app.3dsx","app.previous.3dsx"));
    fileEquals("app.3dsx","new");fileEquals("app.new","next");failActivation=false;
    assert(!updateReplace("missing","app.3dsx","app.previous.3dsx"));fileEquals("app.3dsx","new");
    mkdir("directory",0700);assert(!updateReplace("app.new","directory","directory.backup"));
    fileEquals("app.3dsx","new");
    puts("Update metadata, numeric versions, unsafe paths, backup and failed-activation rollback passed");
}
'''
def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-update-check-") as directory:
        path=Path(directory)
        (path/"check.c").write_text(HARNESS)
        subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-fsanitize=address,undefined",
            "-Drename=testRename","-I",str(ROOT/"include"),str(path/"check.c"),
            str(ROOT/"source/update.c"),"-o",str(path/"check")],check=True)
        subprocess.run([str(path/"check")],cwd=path,check=True)
        for name, data in (("Pet3DS.cia", b"test-cia"), ("Pet3DS-UI.3dsx", b"3DSX-test"),
                           ("Pet3DS-UI.smdh", b"SMDH" + bytes(14012))):
            (path/name).write_bytes(data)
        assert not write_update_manifest(path, "v1.0.6-dev")
        assert not (path/"Pet3DS-update.txt").exists()
        assert write_update_manifest(path, "v1.0.6")
        lines=(path/"Pet3DS-update.txt").read_text().splitlines()
        assert lines[:2]==["PET3DS-UPDATE 1","version 1.0.6"]
        for row,name in zip(lines[2:],("Pet3DS.cia","Pet3DS-UI.3dsx","Pet3DS-UI.smdh"),strict=True):
            _,size,digest=row.split();data=(path/name).read_bytes()
            assert int(size)==len(data) and digest==sha256(data).hexdigest()
        for name in ("Pet3DS.cia", "Pet3DS-UI.3dsx"):
            (path/name).write_bytes(name.encode()+bytes(100000))
        write_update_gzip(path)
        before={name:(path/name).read_bytes() for name in ("Pet3DS.cia.gz", "Pet3DS-UI.3dsx.gz")}
        write_update_gzip(path)
        assert all((path/name).read_bytes()==data for name,data in before.items())
        assert write_update_manifest(path,"v1.0.9",compressed=True)
        lines=(path/"Pet3DS-update.txt").read_text().splitlines()
        assert lines[:2]==["PET3DS-UPDATE 2","version 1.0.9"]
        for row,name in zip(lines[2:],("Pet3DS.cia","Pet3DS-UI.3dsx","Pet3DS-UI.smdh","Pet3DS.cia.gz","Pet3DS-UI.3dsx.gz"),strict=True):
            _,size,digest=row.split();data=(path/name).read_bytes()
            assert int(size)==len(data) and digest==sha256(data).hexdigest()
        write_update_lz4(path)
        before={name:(path/name).read_bytes() for name in ("Pet3DS.cia.lz4", "Pet3DS-UI.3dsx.lz4")}
        write_update_lz4(path)
        assert all((path/name).read_bytes()==data for name,data in before.items())
        assert write_update_manifest(path,"v1.0.9",compressed="lz4")
        lines=(path/"Pet3DS-update.txt").read_text().splitlines()
        assert lines[:2]==["PET3DS-UPDATE 3","version 1.0.9"]
        for row,name in zip(lines[2:],("Pet3DS.cia","Pet3DS-UI.3dsx","Pet3DS-UI.smdh","Pet3DS.cia.lz4","Pet3DS-UI.3dsx.lz4"),strict=True):
            _,size,digest=row.split();data=(path/name).read_bytes()
            assert int(size)==len(data) and digest==sha256(data).hexdigest()
        print("Stable release manifest hashes verified; development builds are excluded")
if __name__=="__main__":main()
