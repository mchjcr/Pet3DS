"""Pack updates with pinned LZ4 HC level 9, 64 KiB linked blocks and both checksums."""
from pathlib import Path
import subprocess
from setup_update_lz4 import ROOT, setup

def pack(source, destination):
    include, library = setup(host=True)
    tool = library.parent / 'pack'
    code = ROOT / 'tools/update_lz4_pack.c'
    if not tool.exists() or tool.stat().st_mtime < max(code.stat().st_mtime, library.stat().st_mtime):
        subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-Werror', '-I', str(include),
                        str(code), str(library), '-o', str(tool)], check=True)
    subprocess.run([str(tool), str(source), str(destination)], check=True)
    return Path(destination).read_bytes()
