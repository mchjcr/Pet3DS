"""Build pinned Mbed TLS locally for the 3DS updater; no system installation."""
import hashlib
import io
from pathlib import Path
import os
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VERSION = "3.6.5"
SHA256 = "b7cbbfb717f0c38521192d7954a2eb6b7ada5a10a44f72dadbae6655e7300023"
CONFIG = """
#undef MBEDTLS_NET_C
#undef MBEDTLS_TIMING_C
#undef MBEDTLS_SELF_TEST
#define MBEDTLS_NO_PLATFORM_ENTROPY
#define MBEDTLS_ENTROPY_HARDWARE_ALT
#define MBEDTLS_PLATFORM_MS_TIME_ALT
"""

def main():
    output = ROOT / "build/tls"
    source = output / ("mbedtls-" + VERSION)
    stamp = output / "ready"
    if stamp.is_file() and stamp.read_text() == SHA256 + CONFIG:
        return
    output.mkdir(parents=True, exist_ok=True)
    url = f"https://codeload.github.com/Mbed-TLS/mbedtls/tar.gz/refs/tags/v{VERSION}"
    data = urllib.request.urlopen(url, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Mbed TLS source checksum mismatch")
    if source.exists():
        shutil.rmtree(source)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(output, filter="data")
    config = source / "include/mbedtls/mbedtls_config.h"
    config.write_text(config.read_text() + CONFIG)
    toolchain = Path(os.environ.get("DEVKITARM", "/opt/devkitpro/devkitARM")) / "bin"
    generated = ["error.c", "version_features.c", "ssl_debug_helpers_generated.c",
                 "psa_crypto_driver_wrappers.h", "psa_crypto_driver_wrappers_no_static.c"]
    subprocess.run(["make", "-C", str(source / "library"), "-j8",
        "CC=" + str(toolchain / "arm-none-eabi-gcc"),
        "AR=" + str(toolchain / "arm-none-eabi-ar"),
        "CFLAGS=-O2 -ffunction-sections -fdata-sections -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft",
        *[arg for file in generated for arg in ("-o", file)]], check=True)
    stamp.write_text(SHA256 + CONFIG)

if __name__ == "__main__":
    main()
