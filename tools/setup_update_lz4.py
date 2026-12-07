"""Build a pinned LZ4 frame archive locally for compressed updates."""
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
VERSION = '1.10.0'
SHA256 = '537512904744b35e232912055ccf8ec66d768639ff3abe5788d90d792ec5f48b'
SOURCES = ('lz4.c', 'lz4hc.c', 'lz4frame.c', 'xxhash.c')

def setup(host=False):
    base = ROOT / 'build/lz4'
    source = base / ('lz4-' + VERSION)
    provenance = base / 'source-sha256'
    if not provenance.is_file() or provenance.read_text().strip() != SHA256 or not (source / 'lib/lz4frame.h').is_file():
        data = urllib.request.urlopen('https://codeload.github.com/lz4/lz4/tar.gz/refs/tags/v' + VERSION, timeout=30).read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError('LZ4 source checksum mismatch')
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
    library = output / 'liblz4.a'
    if not (output / 'ready').is_file() or (output / 'ready').read_text() != stamp or not library.is_file():
        objects = []
        for name in SOURCES:
            obj = output / (Path(name).stem + '.o')
            subprocess.run([compiler, *flags, '-I', str(source / 'lib'), '-c', str(source / 'lib' / name), '-o', str(obj)], check=True)
            objects.append(str(obj))
        if library.exists():
            library.unlink()
        subprocess.run([archiver, 'rcs', str(library), *objects], check=True)
        (output / 'ready').write_text(stamp)
    return source / 'lib', library

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', action='store_true')
    args = parser.parse_args()
    source, library = setup(args.host)
    print('Pinned LZ4', VERSION, 'frame library:', library)
