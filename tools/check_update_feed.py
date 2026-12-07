"""Verify the test feed is compile-time only and ordinary builds stay stable."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r'''
#include "update_feed.h"
#include <assert.h>
#include <string.h>
int main(void) {
    UpdateRelease release = {.version = "1.0.6"};
    char url[256];
    assert(updateDownloadUrl(url, sizeof(url), &release, "Pet3DS.cia"));
#ifdef PET3DS_UPDATE_LZ4_TEST
    assert(!strcmp(UPDATE_CHECK_URL,"https://github.com/mchjcr/Pet3DS/releases/download/test-lz4-20261207-v1/Pet3DS-update-test.txt"));
    assert(!strcmp(url,"https://github.com/mchjcr/Pet3DS/releases/download/test-lz4-20261207-v1/Pet3DS-install-target.cia"));
    assert(UPDATE_PARSE_RELEASE==updateParse);
#elif defined(PET3DS_UPDATE_GZIP_TEST)
    assert(!strcmp(UPDATE_CHECK_URL,"https://github.com/mchjcr/Pet3DS/releases/download/test-gzip-20261207-5967b01/Pet3DS-update-test.txt"));
    assert(!strcmp(url,"https://github.com/mchjcr/Pet3DS/releases/download/test-gzip-20261207-5967b01/Pet3DS-install-target.cia"));
    assert(UPDATE_PARSE_RELEASE==updateParse);
#elif defined(PET3DS_UPDATE_INSTALL_TEST)
    assert(!strcmp(UPDATE_CHECK_URL, "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/Pet3DS-update-test.txt"));
    assert(!strcmp(url, "https://github.com/mchjcr/Pet3DS/releases/download/test-cia-20261206-247efe88/Pet3DS-install-target.cia"));
    assert(UPDATE_PARSE_RELEASE == updateParse);
#else
    assert(!strcmp(UPDATE_CHECK_URL, "https://api.github.com/repos/mchjcr/Pet3DS/releases/latest"));
    assert(!strcmp(url, "https://github.com/mchjcr/Pet3DS/releases/download/v1.0.6/Pet3DS.cia"));
    assert(UPDATE_PARSE_RELEASE == updateParseGitHub);
#endif
    assert(!updateDownloadUrl(url, 8, &release, "Pet3DS.cia"));
    assert(!updateDownloadUrl(url,sizeof(url),&release,"../other.cia"));
    assert(updateDownloadUrl(url,sizeof(url),&release,"Pet3DS-UI.3dsx.gz"));
    assert(updateDownloadUrl(url,sizeof(url),&release,"Pet3DS-UI.3dsx.lz4"));
    assert(updateVersionCompare("1.0.6", "1.0.6-dev") > 0);
    puts("Feed isolation and test-version comparison passed");
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix="pet3ds-feed-check-") as directory:
        path = Path(directory)
        (path / "check.c").write_text(HARNESS)
        for flags in ([], ["-DPET3DS_UPDATE_INSTALL_TEST"], ["-DPET3DS_UPDATE_GZIP_TEST"], ["-DPET3DS_UPDATE_LZ4_TEST"]):
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                            *flags, "-I", str(ROOT / "include"), str(path / "check.c"),
                            str(ROOT / "source/update.c"), "-o", str(path / "check")], check=True)
            subprocess.run([str(path / "check")], check=True)


if __name__ == "__main__":
    main()
