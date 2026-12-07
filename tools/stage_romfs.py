"""Snapshot generated resources outside synced folders for both package formats."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def staged_romfs():
    key = sha256(str(ROOT).encode()).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / ("pet3ds-romfs-" + key) / "current"

def resource_files(source):
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        relative = path.relative_to(source)
        duplicate = False
        for i, part in enumerate(relative.parts):
            clean = re.sub(r" \d+(?=\.[^.]+$|$)", "", part)
            if clean != part and source.joinpath(*relative.parts[:i], clean).exists():
                duplicate = True
                break
        if not duplicate:
            yield path, relative

def snapshot(source, destination):
    base = destination.parent
    base.mkdir(parents=True, exist_ok=True)
    hashes = {}
    with tempfile.TemporaryDirectory(prefix="staging-", dir=base) as directory:
        temp = Path(directory) / "romfs"
        temp.mkdir()
        for path, relative in resource_files(source):
            data = path.read_bytes()
            target = temp / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            hashes[str(relative)] = sha256(data).hexdigest()
        if not hashes:
            raise ValueError("No generated resources to snapshot")
        previous = base / "previous"
        if previous.exists():
            shutil.rmtree(previous)
        if destination.exists():
            destination.rename(previous)
        temp.rename(destination)
        if previous.exists():
            shutil.rmtree(previous)
    return hashes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", action="store_true")
    args = parser.parse_args()
    destination = staged_romfs()
    if args.path:
        print(destination)
        return
    hashes = snapshot(ROOT / "romfs", destination)
    (ROOT / "build/romfs-stage.json").write_text(json.dumps({"path": str(destination), "files": hashes}, indent=2) + "\n")
    print(f"Shared CIA/3DSX resource snapshot: {len(hashes)} files")

if __name__ == "__main__":
    main()
