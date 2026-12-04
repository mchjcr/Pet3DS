"""Build a stock HOME + one dog proof for the verified USA HOME 30720 dump."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from native_formats import (
    TEXTURE, archive_with_extra_files, clyt_panes, compress_lz11,
    darc_entries, decompress_lz11, footer_pet, layout_sections, pane_section,
)

ROOT = Path(__file__).resolve().parents[1]
CODE_HASH = "51fb5219d50e088679a0186e6f7abf43d55492954014af8e19331493c013a399"
LAUNCHER_HASH = "826e92ec59b98aaf20fab4014a5dccc1dbaa634aaa4f95498bcf3d7944795834"
CODE_BASE = 0x100000
DRAW = 0x266BFC
HOOK = 0x305600
PET = 0x305A00


def assemble(source, address, entry, output, devkitarm):
    prefix = devkitarm / "bin/arm-none-eabi-"
    stem = source.stem
    obj, elf, binary = [output / f"{stem}.{suffix}" for suffix in ("o", "elf", "bin")]
    subprocess.run([f"{prefix}as", "-o", str(obj), str(source)], check=True)
    subprocess.run([f"{prefix}ld", f"-Ttext={address:#x}", "-e", entry,
                    "-o", str(elf), str(obj)], check=True)
    subprocess.run([f"{prefix}objcopy", "-O", "binary", "-j", ".text", str(elf), str(binary)], check=True)
    return binary.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True, help="Dump folder with code.bin and romfs/launcher_LZ.bin")
    parser.add_argument("--devkitarm", type=Path, default=Path("/opt/devkitpro/devkitARM"))
    args = parser.parse_args()
    code = (args.home / "code.bin").read_bytes()
    launcher = (args.home / "romfs/launcher_LZ.bin").read_bytes()
    if hashlib.sha256(code).hexdigest() != CODE_HASH or hashlib.sha256(launcher).hexdigest() != LAUNCHER_HASH:
        raise ValueError("Expected the verified original USA HOME Menu 30720 dump")
    output = ROOT / "build/stock-poc"
    output.mkdir(parents=True, exist_ok=True)
    hook = assemble(ROOT / "source/home_hook.s", HOOK, "home_hook", output, args.devkitarm)
    pet = assemble(ROOT / "source/home_pet.s", PET, "pet_tick", output, args.devkitarm)
    if HOOK + len(hook) > PET or PET + len(pet) > 0x306000:
        raise ValueError("Hooks exceed the verified executable padding")
    if code[DRAW - CODE_BASE:DRAW - CODE_BASE + 4] != struct.pack("<I", 0xE92D4070):
        raise ValueError("Unexpected draw entry instruction")
    branch = struct.pack("<I", 0xEA000000 | ((HOOK - DRAW - 8) >> 2 & 0xFFFFFF))
    records = [(DRAW - CODE_BASE, branch)]
    for address, data in ((HOOK, hook), (PET, pet)):
        offset = address - CODE_BASE
        if code[offset:offset + len(data)] != bytes(len(data)):
            raise ValueError("Executable padding contains data")
        records.append((offset, data))
    ips = bytearray(b"PATCH")
    for offset, data in records:
        ips.extend(offset.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data)
    ips.extend(b"EOF")

    original = decompress_lz11(launcher)
    files = {entry.name: original[entry.offset:entry.offset + entry.size] for entry in darc_entries(original)}
    footer = "blyt/LncBtmBtn_02.bclyt"
    original_files = dict(files)
    files[footer] = footer_pet(files[footer], files["blyt/LncBase_U_00.bclyt"])
    before = layout_sections(original_files[footer])
    after = layout_sections(files[footer])
    for pane in clyt_panes(original_files[footer]):
        if pane_section(before, pane["name"]) != pane_section(after, pane["name"]):
            raise ValueError(f"Original footer pane changed {pane['name']}")
    files["timg/" + TEXTURE] = (ROOT / "assets/native-dog/atlas.bclim").read_bytes()
    rebuilt = archive_with_extra_files(original, files)
    compressed = compress_lz11(rebuilt)
    if decompress_lz11(compressed) != rebuilt:
        raise ValueError("Launcher compression round trip failed")
    changed = [name for name in original_files if files[name] != original_files[name]]
    if changed != [footer]:
        raise ValueError(f"Unexpected stock resource changes {changed}")

    bundle = output / "sd/luma/titles/0004003000008F02"
    (bundle / "romfs").mkdir(parents=True, exist_ok=True)
    (bundle / "code.ips").write_bytes(ips)
    (bundle / "romfs/launcher_LZ.bin").write_bytes(compressed)
    credits = (ROOT / "assets/vscode-pets/CREDITS.md").read_text()
    credits += "\n" + (ROOT / "assets/native-dog/license.txt").read_text()
    (bundle / "PET-CREDITS.txt").write_text(credits)
    manifest = {"title": "0004003000008F02", "version": 30720,
                "code_sha256": CODE_HASH, "launcher_sha256": LAUNCHER_HASH,
                "changed_original_resources": changed, "added_texture": TEXTURE,
                "pet": "dog/brown", "screen": "bottom", "hardware_validation": "pending",
                "hook_address": hex(HOOK), "pet_address": hex(PET),
                "sha256": {str(path.relative_to(bundle)): hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in bundle.rglob("*") if path.is_file()}}
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text())
        if previous.get("sha256") == manifest["sha256"]:
            manifest["hardware_validation"] = previous.get("hardware_validation", "pending")
            if "hardware_validation_details" in previous:
                manifest["hardware_validation_details"] = previous["hardware_validation_details"]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Stock + dog proof generated in {bundle}")


if __name__ == "__main__":
    main()
