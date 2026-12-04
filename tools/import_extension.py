"""Import packaged GIFs for local use from an installed VS Code Pets 1.37.0."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extension", type=Path, help="Folder containing the extension package.json")
    args = parser.parse_args()
    package = json.loads((args.extension / "package.json").read_text())
    if package["name"] != "vscode-pets" or package["version"] != "1.37.0":
        raise ValueError("This catalogue uses VS Code Pets 1.37.0")
    destination = ROOT / "assets/local-media"
    hashes = {}
    for source in sorted((args.extension / "media").glob("*/*.gif")):
        relative = source.relative_to(args.extension / "media")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        hashes[str(relative)] = hashlib.sha256(target.read_bytes()).hexdigest()
    if not hashes:
        raise ValueError("No packaged animations found")
    record = {"source": str(args.extension.resolve()), "version": package["version"],
              "purpose": "Local prototype. Preserve individual artwork terms.", "sha256": hashes}
    (ROOT / "assets/local-import.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"Imported {len(hashes)} GIFs for local use")


if __name__ == "__main__":
    main()
