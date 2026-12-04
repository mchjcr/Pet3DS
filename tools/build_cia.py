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

from PIL import Image, ImageDraw, ImageFont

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
    parser.add_argument("--version", type=version_parts, required=True)
    args = parser.parse_args()
    makerom, bannertool = find_tool("makerom"), find_tool("bannertool")
    elf = ROOT / "Pet3DS-UI.elf"
    if not elf.is_file() or not (ROOT / "romfs/home/native.ips").is_file():
        parser.error("Missing build inputs; run make first")
    output = ROOT / "build/cia"
    output.mkdir(parents=True, exist_ok=True)

    banner = Image.new("RGBA", (256, 128), (16, 32, 46, 255))
    icon = Image.open(ROOT / "icon.png").convert("RGBA")
    icon = icon.resize((72, 72), Image.Resampling.NEAREST)
    banner.alpha_composite(icon, (16, 28))
    draw = ImageDraw.Draw(banner)
    draw.text((100, 35), "Pet3DS", font=ImageFont.load_default(size=30), fill=(231, 248, 242))
    draw.text((102, 75), "HOME Menu pets", font=ImageFont.load_default(size=14), fill=(145, 190, 188))
    banner.save(output / "banner.png")
    with wave.open(str(output / "banner.wav"), "wb") as audio:
        audio.setparams((1, 2, 32000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(32000 * 2))
    subprocess.run([bannertool, "makebanner", "-i", str(output / "banner.png"),
                    "-a", str(output / "banner.wav"), "-o", str(output / "banner.bnr")], check=True)
    subprocess.run([bannertool, "makesmdh", "-i", str(ROOT / "icon.png"),
                    "-s", "Pet3DS", "-l", "Configure your pets for Nintendo 3DS",
                    "-p", "mchjcr", "--flags", "visible", "-o", str(output / "icon.smdh")], check=True)
    major, minor, micro = args.version
    cia = ROOT / "Pet3DS.cia"
    temporary = output / "Pet3DS.cia"
    subprocess.run([makerom, "-f", "cia", "-target", "t", "-exefslogo", "-o", str(temporary),
                    "-elf", str(elf), "-rsf", str(ROOT / "assets/cia/Pet3DS.rsf"),
                    "-banner", str(output / "banner.bnr"), "-icon", str(output / "icon.smdh"),
                    "-DAPP_ROMFS=" + str(ROOT / "romfs"), "-DAPP_VERSION_MAJOR=" + str(major),
                    "-major", str(major), "-minor", str(minor), "-micro", str(micro)], check=True)
    manifest = {"title_id": f"{TITLE_ID:016X}", "version": f"{major}.{minor}.{micro}",
                "elf_sha256": sha256(elf.read_bytes()).hexdigest(),
                "cia_sha256": sha256(temporary.read_bytes()).hexdigest(),
                "romfs": {str(path.relative_to(ROOT / "romfs")): sha256(path.read_bytes()).hexdigest()
                          for path in sorted((ROOT / "romfs").rglob("*")) if path.is_file()},
                "hardware_validation": hardware_validation(
                    sha256(temporary.read_bytes()).hexdigest(), f"{major}.{minor}.{micro}")}
    shutil.copy2(temporary, cia)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("CIA built:", cia)
    print("Title ID:", manifest["title_id"])
    print("Hardware validation:", manifest["hardware_validation"]["status"])


if __name__ == "__main__":
    main()
