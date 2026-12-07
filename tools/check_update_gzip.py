"""Exercise production streaming gzip verification, limits, cancellation and I/O failures."""
import gzip
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
from setup_update_gzip import ROOT, setup
from setup_update_lz4 import setup as setup_lz4

HARNESS = r'''
#include "update.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int fault;
size_t testWrite(const void *data,size_t size,size_t count,FILE *file) {
    if(fault==2 && count>1) return fwrite(data,size,count-1,file);
    return fwrite(data,size,count,file);
}
int testAllocate(int fd, off_t length) {
    if(fault==4){errno=ENOSPC;return -1;}return ftruncate(fd,length);
}
int testBuffer(FILE *file,char *buffer,int mode,size_t size) {
    if(fault==5 && mode==_IOFBF)return -1;return setvbuf(file,buffer,mode,size);
}
int testClose(FILE *file) {
    int result=fclose(file);
    if(fault==3){errno=EIO;return EOF;}return result;
}
static bool progress(void *context,const char *label,uint32_t done,uint32_t total) {
    (void)context;assert(strstr(label,"Decompressing") && done<=total);
    return !(fault==1 && done>0);
}
int main(int argc,char **argv) {
    assert(argc==9);
    UpdateAsset packed={.size=(uint32_t)strtoul(argv[3],NULL,10)};
    UpdateAsset raw={.size=(uint32_t)strtoul(argv[5],NULL,10)};
    snprintf(packed.sha256,sizeof(packed.sha256),"%s",argv[4]);
    snprintf(raw.sha256,sizeof(raw.sha256),"%s",argv[6]);
    fault=atoi(argv[8]);bool expected=atoi(argv[7]);
    assert(updateUnpackGzip(argv[1],argv[2],&packed,&raw,progress,NULL)==expected);
    assert((access(argv[2],F_OK)==0)==expected);
    assert(access("installed.3dsx",F_OK)==0);
    FILE *f=fopen("installed.3dsx","rb");char text[16]={0};assert(f);
    assert(fread(text,1,9,f)==9 && !memcmp(text,"installed",9));fclose(f);
    return 0;
}
'''

def main(lz4=False):
    zlib_source, library = setup(host=True)
    lz4_source, lz4_library = setup_lz4(host=True)
    tls = Path(tempfile.gettempdir()) / 'pet3ds-tls-host/mbedtls-3.6.5'
    assert (tls / 'library/libmbedcrypto.a').is_file(), 'Run check_update_https.py to prepare pinned host TLS first'
    with tempfile.TemporaryDirectory(prefix='pet3ds-gzip-check-') as folder:
        path = Path(folder)
        (path / 'check.c').write_text(HARNESS.replace('updateUnpackGzip','updateUnpackLz4') if lz4 else HARNESS)
        (path / 'installed.3dsx').write_bytes(b'installed')
        flags = ['-std=c11', '-D_POSIX_C_SOURCE=200809L', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined',
                 '-I', str(ROOT / 'include'), '-I', str(lz4_source), '-I', str(zlib_source), '-I', str(tls / 'include')]
        obj = path / 'gzip.o'
        subprocess.run(['cc', *flags, '-Dfwrite=testWrite', '-Dfclose=testClose', '-Dftruncate=testAllocate', '-Dsetvbuf=testBuffer', '-c',
                        str(ROOT / 'source/update_gzip.c'), '-o', str(obj)], check=True)
        binary = path / 'check'
        subprocess.run(['cc', *flags, str(path / 'check.c'), str(obj), str(library),str(lz4_library),
                        '-L', str(tls / 'library'), '-lmbedcrypto', '-o', str(binary)], check=True)
        raw = b'3DSX' + bytes(range(256))*4096 + b'tail'
        def encode(data):
            if not lz4: return gzip.compress(data, compresslevel=6, mtime=0)
            from update_lz4_pack import pack
            source=path/'pack-input';source.write_bytes(data)
            return pack(source,path/'pack-output')
        packed = encode(raw)
        count = 0
        def case(name, data=packed, output=raw, expected=False, fault=0, raw_hash=None, packed_hash=None, declared=None):
            nonlocal count
            compressed = path / (name + '.gz'); destination = path / (name + '.new')
            compressed.write_bytes(data)
            subprocess.run([str(binary),str(compressed),str(destination),str(len(data)),
                packed_hash or sha256(data).hexdigest(),str(len(output) if declared is None else declared),
                raw_hash or sha256(output).hexdigest(),str(int(expected)),str(fault)],cwd=path,check=True)
            if expected: assert destination.read_bytes()==output
            count += 1
        case('valid', expected=True)
        case('bad-packed-hash', packed_hash='0'*64)
        case('bad-raw-hash', raw_hash='0'*64)
        corrupt=bytearray(packed);corrupt[-4 if lz4 else -8]^=1
        case('bad-crc',data=bytes(corrupt))
        for length in (1,8,10,len(packed)//2,len(packed)-1):case('truncated-'+str(length),data=packed[:length])
        case('trailing',data=packed+b'junk')
        case('concatenated',data=packed+packed)
        case('output-limit',declared=len(raw)-1)
        case('incorrect-output-size',declared=len(raw)+1)
        case('cancelled',fault=1)
        case('short-write',fault=2)
        case('close-failure',fault=3)
        case('no-storage',fault=4)
        case('buffer-failure',fault=5)
        case('not-gzip',data=b'not gzip')
        if lz4:
            # Valid frames with unsupported memory requirements/dictionaries must fail.
            code=(ROOT/'tools/update_lz4_pack.c').read_text()
            for name, altered in (
                ('large-block',code.replace('LZ4F_max64KB','LZ4F_max256KB')),
                ('dictionary',code.replace('prefs.compressionLevel = 9;', 'prefs.compressionLevel = 9; prefs.frameInfo.dictID = 123;'))):
                c=path/'custom.c';c.write_text(altered)
                tool=path/'custom-pack'
                subprocess.run(['cc','-O2','-I',str(lz4_source),str(c),str(lz4_library),'-o',str(tool)],check=True)
                source=path/'custom-input';source.write_bytes(raw)
                target=path/'custom-output'
                subprocess.run([str(tool),str(source),str(target)],check=True)
                case(name,data=target.read_bytes())
            case('skippable',data=bytes.fromhex('502a4d1804000000')+b'junk')
            damaged=bytearray(packed);damaged[6]^=1
            case('header-checksum',data=bytes(damaged))
            damaged=bytearray(packed);damaged[30]^=1
            case('block-checksum',data=bytes(damaged))

        if (ROOT / 'Pet3DS-UI.3dsx').is_file():
            actual=(ROOT / 'Pet3DS-UI.3dsx').read_bytes()
            case('actual-app',data=encode(actual),output=actual,expected=True)
        print(f'Production {"LZ4" if lz4 else "gzip"}: {count} cases passed; exact bytes/hashes, CRC, single-member framing, output bounds, cancellation and I/O cleanup')

if __name__=='__main__':main()
