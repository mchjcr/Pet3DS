"""Prepare pinned R-YaTian r9 battery patches and verify the USA pet combination.

Nintendo-derived HUD/font/exheader resources remain in ignored build/RomFS
directories, like the existing HOME template. Requires bsdtar (macOS) or 7z.
"""

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import urllib.request

from build_assets import ROOT

RELEASE = "https://github.com/R-YaTian/3ds-battery-patches/releases/download/r9"
PROFILES = {
    "USA": ("U", "0004003000008F02", "211d74f3864053e3218acf253616b81abb361bdbf89bcce31e344c7b4041775a"),
    "EUR": ("E", "0004003000009802", "8af50ac90e20a9a278c05d3c48dea0d9a17bcdd5bc69e530bb7bfd744fbd8880"),
    "JPN": ("J", "0004003000008202", "4b066b0ce883d20ee64681c0727f88a083e52acb775e425e04fb9981bcbe5ad7"),
}


def ips_records(patch):
    if not patch.startswith(b"PATCH") or not patch.endswith(b"EOF"):
        raise ValueError("Invalid IPS framing")
    records, cursor = [], 5
    while cursor < len(patch) - 3:
        if cursor + 5 > len(patch) - 3:
            raise ValueError("Truncated IPS header")
        offset = int.from_bytes(patch[cursor:cursor + 3], "big")
        size = int.from_bytes(patch[cursor + 3:cursor + 5], "big")
        cursor += 5
        if not size or cursor + size > len(patch) - 3:
            raise ValueError("Unsupported or truncated IPS record")
        records.append((offset, patch[cursor:cursor + size]))
        cursor += size
    if cursor != len(patch) - 3:
        raise ValueError("Invalid IPS length")
    for index, (offset, data) in enumerate(records):
        for previous, content in records[:index]:
            if offset < previous + len(content) and previous < offset + len(data):
                raise ValueError("Overlapping IPS records")
    return records


def merge_ips(first, second):
    combined = first[:-3] + second[5:]
    ips_records(combined)  # Reject shared hooks/padding before packaging.
    return combined


def main():
    cache = ROOT / "build/battery-upstream"
    cache.mkdir(parents=True, exist_ok=True)
    extractor = shutil.which("bsdtar") or shutil.which("7zz") or shutil.which("7z")
    if not extractor:
        raise RuntimeError("Install bsdtar or 7z to prepare battery resources")
    output = ROOT / "romfs/home/battery"
    profiles = json.loads((ROOT / "assets/home-profiles.json").read_text())
    for region, (letter, title, digest) in PROFILES.items():
        archive = cache / f"11.17.0-50{letter}.7z"
        if not archive.is_file():
            with urllib.request.urlopen(f"{RELEASE}/{archive.name}", timeout=60) as response:
                content = response.read()
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError(f"Unexpected upstream archive for {region}")
            archive.write_bytes(content)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Invalid cached archive for {region}")
        with tempfile.TemporaryDirectory(prefix="pet3ds-battery-") as temp:
            if Path(extractor).name == "bsdtar":
                command = [extractor, "-xf", str(archive), "-C", temp]
            else:
                command = [extractor, "x", "-y", f"-o{temp}", str(archive)]
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
            source = Path(temp) / "statusbatpercent/luma/titles" / title
            patch = (source / "code.ips").read_bytes()
            records = ips_records(patch)
            # Upstream's fallback handles zero but not a negative svc error.
            # Preserve the cached level for both, instead of formatting "/%".
            offset, body = records[1]
            marker = struct.pack("<II", 0xE3500000, 0x01A00002)
            if body.count(marker) != 1:
                raise ValueError("Unexpected upstream battery error handler")
            body = body.replace(marker, struct.pack("<II", 0xE3500000, 0xD1A00002))
            records[1] = (offset, body)
            patch = b"PATCH" + b"".join(offset.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data
                                         for offset, data in records) + b"EOF"
            exheader = (source / "exheader.bin").read_bytes()
            if len(exheader) != 2048 or struct.unpack_from("<Q", exheader, 0x200)[0] != int(title, 16):
                raise ValueError(f"Unexpected exheader for {region}")
            if b"mcu::HWC" not in exheader[0x250:0x350]:
                raise ValueError("Battery service permission missing")
            destination = output / region
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, destination, dirs_exist_ok=True)
            (destination / "code.ips").write_bytes(patch)
            original = ROOT / "assets/home-original"
            code = ((original if region == "USA" else original / region) / "code.bin").read_bytes()
            hook, body = records
            if code[hook[0]:hook[0] + 4] != struct.pack("<I", 0xE1A03007):
                raise ValueError(f"{region} battery hook does not match the original HOME")
            if code[body[0]:body[0] + len(body[1])] != bytes(len(body[1])):
                raise ValueError(f"{region} battery body overwrites original code")
            if profiles[region]["battery_combination"]:
                combined = merge_ips((ROOT / f"romfs/home/{region}/native.ips").read_bytes(), patch)
                (destination / "pets.ips").write_bytes(combined)
    shutil.copy2(ROOT / "assets/battery/LICENSE.md", output / "LICENSE.md")
    print("Battery percentage resources prepared for USA, EUR and JPN (r9)")


if __name__ == "__main__":
    main()
