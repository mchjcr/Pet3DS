"""Build a pinned inflate-only zlib archive locally for compressed updates."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.4'
SHA256 = '02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584'
SOURCES = ('adler32.c', 'crc32.c', 'inflate.c', 'inffast.c', 'inftrees.c', 'zutil.c')

def setup(host=False):
    base = ROOT / 'build/gzip'
    source = base / ('zlib-' + VERSION)
    provenance = base / 'source-sha256'
    if not provenance.is_file() or provenance.read_text().strip() != SHA256 or not (source / 'zlib.h').is_file():
        data = urllib.request.urlopen('https://github.com/madler/zlib/releases/download/v' + VERSION + '/zlib-' + VERSION + '.tar.gz', timeout=30).read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError('zlib source checksum mismatch')
        base.mkdir(parents=True, exist_ok=True)
        if source.exists():
            shutil.rmtree(source)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(base, filter='data')
        provenance.write_text(SHA256 + '\n')
    output = base / ('host' if host else 'arm')
    output.mkdir(exist_ok=True)
    toolchain = Path(os.environ.get('DEVKITARM', '/opt/devkitpro/devkitARM')) / 'bin'
    compiler = 'cc' if host else str(toolchain / 'arm-none-eabi-gcc')
    archiver = 'ar' if host else str(toolchain / 'arm-none-eabi-ar')
    flags = ['-O2', '-ffunction-sections', '-fdata-sections', '-fstack-usage']
    if not host:
        flags += ['-march=armv6k', '-mtune=mpcore', '-mfloat-abi=hard', '-mword-relocations']
    stamp = json.dumps({'sha256': SHA256, 'compiler': compiler, 'flags': flags, 'sources': SOURCES}, sort_keys=True)
    library = output / 'libz.a'
    if not (output / 'ready').is_file() or (output / 'ready').read_text() != stamp or not library.is_file():
        objects = []
        for name in SOURCES:
            obj = output / (Path(name).stem + '.o')
            subprocess.run([compiler, *flags, '-I', str(source), '-c', str(source / name), '-o', str(obj)], check=True)
            objects.append(str(obj))
        if library.exists():
            library.unlink()
        subprocess.run([archiver, 'rcs', str(library), *objects], check=True)
        (output / 'ready').write_text(stamp)
    return source, library

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', action='store_true')
    args = parser.parse_args()
    source, library = setup(args.host)
    print('Pinned zlib', VERSION, 'inflate library:', library)
