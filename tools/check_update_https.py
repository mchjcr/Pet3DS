"""Run the production TLS/download functions against GitHub on the desktop."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import io
import tarfile
import urllib.request
import os
from setup_update_tls import ROOT, SHA256
from setup_update_gzip import setup as setup_gzip
from setup_update_lz4 import setup as setup_lz4

def main():
    source = Path(tempfile.gettempdir()) / "pet3ds-tls-host/mbedtls-3.6.5"
    if not (source / "library/libmbedtls.a").is_file():
        data = urllib.request.urlopen("https://codeload.github.com/Mbed-TLS/mbedtls/tar.gz/refs/tags/v3.6.5", timeout=60).read()
        assert sha256(data).hexdigest() == SHA256
        source.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(source.parent, filter="data")
        generated = ["error.c", "version_features.c", "ssl_debug_helpers_generated.c",
                     "psa_crypto_driver_wrappers.h", "psa_crypto_driver_wrappers_no_static.c"]
        with (ROOT / "build/tls-host-build.log").open("w") as log:
            subprocess.run(["make", "-C", str(source / "library"), "-j8", "CC=cc", "AR=ar",
                "CFLAGS=-O2", *[arg for file in generated for arg in ("-o", file)]],
                stdout=log, stderr=subprocess.STDOUT, check=True)
    production = (ROOT / "source/update_net.c").read_text()
    # Compile the actual production functions, not a Python reimplementation.
    transport = production[production.index("static char transportError"):production.index("static const char *networkStart")]
    if __import__("os").environ.get("PET3DS_TLS_DEBUG"):
        transport = transport.replace("goto cleanup;", '{ fprintf(stderr,"TLS transport failure at line %d\\n",__LINE__); goto cleanup; }')
        transport = transport.replace("if (mbedtls_ssl_handshake(&ssl) || mbedtls_ssl_get_verify_result(&ssl))",
            'int handshake = mbedtls_ssl_handshake(&ssl); fprintf(stderr,"Handshake %d verify %u\\n",handshake,mbedtls_ssl_get_verify_result(&ssl)); if(handshake || mbedtls_ssl_get_verify_result(&ssl))')
    progress = production[production.index("static char progressLabel"):production.index("static const char *fail")]
    download = production[production.index("static bool download"):production.index("static bool fileMagic")]
    digest = sha256((ROOT / "docs/images/download-qr.png").read_bytes()).hexdigest()
    size = (ROOT / "docs/images/download-qr.png").stat().st_size
    headers = '''
#define _DARWIN_C_SOURCE
#include "update.h"
#include "update_feed.h"
#include "startup.h"
#include <ctype.h>
#include <mbedtls/ssl.h>
#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/x509_crt.h>
#include <mbedtls/sha256.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/socket.h>
#include <sys/select.h>
#include <poll.h>
#include <time.h>
#include <netdb.h>
#include <assert.h>
#include <psa/crypto.h>
static UpdateProgress callback;
static void *callbackContext;
static bool cancelled;
static unsigned responseStatus;
static bool cancel(void *c,const char *label,uint32_t done,uint32_t total) {
    (void)c;(void)label;(void)done;(void)total;return false;
}
'''
    tests = f'''
int main(void) {{
    assert(psa_crypto_init()==PSA_SUCCESS);
    const char *url="https://github.com/mchjcr/Pet3DS/releases/latest/download/download-qr.png";
    UpdateAsset a={{{size},"{digest}"}};
    assert(download(url,"valid.png",&a));
    char *json=malloc(65537);assert(json);
    assert(transfer("https://api.github.com/repos/mchjcr/Pet3DS/releases/latest",NULL,65536,NULL,json,NULL));
    UpdateRelease release;assert(updateParseGitHub(json,&release));
    assert(release.cia.size>0 && release.launcher.size>0);
    free(json);
    a.sha256[0]=a.sha256[0]=='0'?'1':'0';
    assert(!download(url,"corrupt.png",&a) && access("corrupt.png",F_OK)!=0);
    strcpy(a.sha256,"{digest}");a.size++;
    assert(!download(url,"wrong-size.png",&a) && access("wrong-size.png",F_OK)!=0);a.size--;
    assert(!download("http://github.com/mchjcr/Pet3DS","http.png",&a));
    assert(!download("https://example.com/file","other-host.png",&a));
    callback=cancel;
    assert(!download(url,"cancelled.png",&a) && access("cancelled.png",F_OK)!=0);
    callback=NULL;cancelled=false;
    assert(!rename("romfs:/update/cacert.pem","romfs:/update/trusted.pem"));
    assert(!rename("untrusted.pem","romfs:/update/cacert.pem"));
    assert(!download(url,"untrusted.png",&a) && access("untrusted.png",F_OK)!=0);
    puts("Production HTTPS: verified GitHub redirects/download, bad hash/size, cancellation and certificate rejection passed");
}}
'''
    lz4_test = bool(os.environ.get("PET3DS_LZ4_TEST_FEED"))
    gzip_test = lz4_test or bool(os.environ.get("PET3DS_GZIP_TEST_FEED"))
    install_test = bool(os.environ.get("PET3DS_UPDATE_TEST_FEED"))
    if install_test:
        cases = '''
    char *testText=malloc(65537);assert(testText);
    assert(transfer(UPDATE_CHECK_URL,NULL,65536,NULL,testText,NULL));
    UpdateRelease target;assert(UPDATE_PARSE_RELEASE(testText,&target));free(testText);
    assert(updateVersionCompare(target.version,"1.0.6-dev")>0);
    char targetUrl[256];
    assert(updateDownloadUrl(targetUrl,sizeof(targetUrl),&target,"Pet3DS.cia"));
    assert(download(targetUrl,"target.cia",&target.cia));
    assert(updateDownloadUrl(targetUrl,sizeof(targetUrl),&target,"Pet3DS-UI.3dsx"));
    assert(download(targetUrl,"target.3dsx",&target.launcher));
    assert(updateDownloadUrl(targetUrl,sizeof(targetUrl),&target,"Pet3DS-UI.smdh"));
    assert(download(targetUrl,"target.smdh",&target.metadata));
    puts("Live installation test feed: manifest and all target downloads passed SHA-256/size verification");
'''
        tests = tests.replace('    free(json);', '    free(json);\n' + cases)
    if gzip_test:
        cases = '''
    char *testText=malloc(65537);assert(testText);
    assert(transfer(UPDATE_CHECK_URL,NULL,65536,NULL,testText,NULL));
    UpdateRelease target;assert(UPDATE_PARSE_RELEASE(testText,&target));free(testText);
    assert(updateVersionCompare(target.version,"1.0.9-dev")>0);
    assert(target.launcherGzip.size>0 && target.ciaGzip.size>0);
    assert(fetchExecutable(&target,true,"target.3dsx"));
    assert(fileMagic("target.3dsx","3DSX") && access("target.3dsx.gz",F_OK)!=0);
    assert(fetchExecutable(&target,false,"target.cia"));
    assert(access("target.cia.gz",F_OK)!=0);
    char metadataUrl[256];assert(updateDownloadUrl(metadataUrl,sizeof(metadataUrl),&target,"Pet3DS-UI.smdh"));
    assert(download(metadataUrl,"target.smdh",&target.metadata) && fileMagic("target.smdh","SMDH"));
    puts("Live gzip feed: production HTTPS download + decompression verified both compressed/original hashes for CIA and 3DSX");
'''
        if lz4_test: cases=cases.replace('launcherGzip','launcherLz4').replace('ciaGzip','ciaLz4').replace('.gz','.lz4').replace('Live gzip','Live LZ4')
        tests=tests.replace('    free(json);','    free(json);\n'+cases)
        download += production[production.index("static bool fileMagic"):production.index("const char *updateCheck")]
    with tempfile.TemporaryDirectory(prefix="pet3ds-https-check-") as directory:
        path = Path(directory)
        roots = path / "romfs:/update"
        roots.mkdir(parents=True)
        shutil.copy2(ROOT / "assets/update/cacert.pem", roots / "cacert.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=Pet3DS-test-untrusted", "-keyout", str(path/"test.key"),
                        "-out", str(path/"untrusted.pem")], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, check=True)
        (path / "check.c").write_text(headers + progress + transport + download + tests)
        extra=[]
        if gzip_test:
            zlib_source,zlib_library=setup_gzip(host=True)
            lz4_source,lz4_library=setup_lz4(host=True)
            extra=["-I",str(zlib_source),"-I",str(lz4_source),str(ROOT/"source/update_gzip.c"),str(zlib_library),str(lz4_library)]
        subprocess.run(["cc", "-std=c11", "-D_POSIX_C_SOURCE=200809L", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
            *(["-DPET3DS_UPDATE_LZ4_TEST"] if lz4_test else ["-DPET3DS_UPDATE_GZIP_TEST"] if gzip_test else ["-DPET3DS_UPDATE_INSTALL_TEST"] if install_test else []),
            "-I", str(ROOT/"include"), "-I", str(source/"include"), str(path/"check.c"),
            str(ROOT/"source/update.c"),
            *extra,
            "-L", str(source/"library"), "-lmbedtls", "-lmbedx509", "-lmbedcrypto", "-o", str(path/"check")], check=True)
        subprocess.run([str(path/"check")], cwd=path, check=True)

if __name__ == "__main__":
    main()
