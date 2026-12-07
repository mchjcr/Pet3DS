"""Build an installable Pet3DS CIA from the same ELF and RomFS as the 3DSX."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import wave

from PIL import Image
from app_version import app_version, numeric_version
from stage_romfs import staged_romfs

ROOT = Path(__file__).resolve().parents[1]
TITLE_ID = 0x000400000F37D300


def hardware_validation(cia_hash, version):
    records = ROOT / "assets/cia/hardware-validation.json"
    if records.is_file():
        for record in json.loads(records.read_text())["records"]:
            if record["cia_sha256"] == cia_hash and record["version"] == version:
                return {"status": "confirmed", **record}
    return {"status": "not_recorded", "note": "No console test recorded for this exact CIA file."}


def find_tool(name):
    configured = os.environ.get(name.upper())
    local = ROOT / "build/cia-tools" / name
    result = configured or shutil.which(name) or (str(local) if local.is_file() else None)
    if not result:
        raise SystemExit("Missing " + name + ". Run tools/setup_cia_tools.py or set " + name.upper() + ".")
    return result


def version_parts(value):
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise argparse.ArgumentTypeError("Version must be major.minor.micro")
    parts = tuple(map(int, value.split(".")))
    if any(part > limit for part, limit in zip(parts, (63, 63, 15))):
        raise argparse.ArgumentTypeError("CIA version limits are major <= 63, minor <= 63, micro <= 15")
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=version_parts, default=version_parts(numeric_version()))
    args = parser.parse_args()
    makerom, bannertool = find_tool("makerom"), find_tool("bannertool")
    elf = ROOT / "Pet3DS-UI.elf"
    romfs = staged_romfs()
    if not elf.is_file() or not (romfs / "home/native.ips").is_file():
        parser.error("Missing build inputs; run make first")
    label = app_version()
    if args.version != version_parts(numeric_version()):
        parser.error("CIA version must match include/app_version.h; update that file and rebuild")
    if ("Pet3DS v" + label + "\n\n").encode() not in elf.read_bytes():
        parser.error("Executable version is stale; rebuild the app before packaging")
    output = ROOT / "build/cia"
    output.mkdir(parents=True, exist_ok=True)

    banner_path = ROOT / "assets/cia/banner.png"
    if not banner_path.is_file():
        parser.error("Missing HOME banner; run tools/build_cia_banner.py")
    with Image.open(banner_path) as banner:
        if banner.size != (256, 128):
            parser.error("HOME banner must be 256x128 pixels")
        banner.convert("RGBA").save(output / "banner.png")
    with wave.open(str(output / "banner.wav"), "wb") as audio:
        audio.setparams((1, 2, 32000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(32000 * 2))
    subprocess.run([bannertool, "makebanner", "-i", str(output / "banner.png"),
                    "-a", str(output / "banner.wav"), "-o", str(output / "banner.bnr")], check=True)
    subprocess.run([bannertool, "makesmdh", "-i", str(ROOT / "icon.png"),
                    "-s", "Pet3DS", "-l", "HOME Menu pets - v" + label,
                    "-p", "mchjcr", "--flags", "visible", "-o", str(output / "icon.smdh")], check=True)
    major, minor, micro = args.version
    cia = ROOT / "Pet3DS.cia"
    temporary = output / "Pet3DS.cia"
    subprocess.run([makerom, "-f", "cia", "-target", "t", "-exefslogo", "-o", str(temporary),
                    "-elf", str(elf), "-rsf", str(ROOT / "assets/cia/Pet3DS.rsf"),
                    "-banner", str(output / "banner.bnr"), "-icon", str(output / "icon.smdh"),
                    "-DAPP_ROMFS=" + str(romfs), "-DAPP_VERSION_MAJOR=" + str(major),
                    "-major", str(major), "-minor", str(minor), "-micro", str(micro)], check=True)
    manifest = {"title_id": f"{TITLE_ID:016X}", "version": f"{major}.{minor}.{micro}",
                "display_version": label,
                "elf_sha256": sha256(elf.read_bytes()).hexdigest(),
                "cia_sha256": sha256(temporary.read_bytes()).hexdigest(),
                "romfs_stage": str(romfs),
                "romfs": {str(path.relative_to(romfs)): sha256(path.read_bytes()).hexdigest()
                          for path in sorted(romfs.rglob("*")) if path.is_file()},
                "hardware_validation": hardware_validation(
                    sha256(temporary.read_bytes()).hexdigest(), f"{major}.{minor}.{micro}")}
    shutil.copy2(temporary, cia)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("CIA built:", cia)
    print("Title ID:", manifest["title_id"])
    print("Hardware validation:", manifest["hardware_validation"]["status"])


if __name__ == "__main__":
    main()
