"""Verify the 3DSX is exactly generated from the CIA's shared ELF and resources."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_cia import ROOT


def main():
    manifest = json.loads((ROOT / "build/cia/manifest.json").read_text())
    elf = ROOT / "Pet3DS-UI.elf"
    app = ROOT / "Pet3DS-UI.3dsx"
    resources = Path(manifest.get("romfs_stage", ROOT / "romfs"))
    assert {str(p.relative_to(resources)): sha256(p.read_bytes()).hexdigest()
            for p in resources.rglob("*") if p.is_file()} == manifest["romfs"]
    assert sha256(elf.read_bytes()).hexdigest() == manifest["elf_sha256"]
    assert sha256((ROOT / "Pet3DS.cia").read_bytes()).hexdigest() == manifest["cia_sha256"]
    tool = shutil.which("3dsxtool") or str(Path(os.environ.get("DEVKITPRO", "/opt/devkitpro")) / "tools/bin/3dsxtool")
    with tempfile.TemporaryDirectory(prefix="pet3ds-3dsx-check-") as directory:
        output = Path(directory) / "Pet3DS-UI.3dsx"
        subprocess.run([tool, str(elf), str(output), "--smdh=" + str(ROOT / "Pet3DS-UI.smdh"),
                        "--romfs=" + str(resources)], capture_output=True, check=True)
        assert output.read_bytes() == app.read_bytes(), "3DSX differs from the shared executable/resources"
    report = {"status": "passed", "version": manifest["version"],
              "display_version": manifest["display_version"],
              "3dsx_sha256": sha256(app.read_bytes()).hexdigest(),
              "shared_elf_sha256": manifest["elf_sha256"], "cia_sha256": manifest["cia_sha256"],
              "checks": ["3DSX reproduced byte-for-byte from shared ELF and current resources",
                         "ELF and CIA hashes match the CIA build manifest"],
              "console_3dsx_saving": "pending"}
    (ROOT / "build/3dsx-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print("3DSX executable and embedded resources match the CIA's shared ELF")


if __name__ == "__main__":
    main()
