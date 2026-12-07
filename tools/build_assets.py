"""Convert the pinned VS Code Pets GIFs to small RGBA animation files."""

from io import BytesIO
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

from PIL import Image, ImageSequence
from character_assets import character_variants

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/vscode-pets"
COMMIT = "c9ed4f736bda011f361e052e252b947928501d68"
ACTIONS = (
    "fall_from_grab", "wallclimb", "wallgrab", "walk_fast", "with_ball",
    "walldig", "wallnap", "jump", "idle", "land", "run", "swipe", "walk", "lie", "stand",
)


def main():
    media = SOURCE / "media"
    sources = {str(path.relative_to(media)): path.read_bytes()
               for path in media.glob("*/*.gif")}
    # The upstream ZIP directory identifies assets distributed in the extension.
    # Import those from a locally installed extension using import_extension.py.
    with ZipFile(media / "extra.zip") as archive:
        required = {name for name in archive.namelist() if name.endswith(".gif")}
    local = ROOT / "assets/local-media"
    sources.update({str(path.relative_to(local)): path.read_bytes()
                    for path in local.glob("*/*.gif")})
    missing = required - sources.keys()
    if missing:
        raise ValueError("Import the installed extension with tools/import_extension.py "
                         f"before building. Missing {len(missing)} packaged animations.")

    pattern = re.compile(r"(.+?)_(" + "|".join(ACTIONS) + r")_8fps\.gif$")
    groups = {}
    for name, data in sorted(sources.items()):
        species, filename = name.split("/")
        match = pattern.fullmatch(filename)
        if match is None:
            raise ValueError(f"Unrecognized animation filename {name}")
        color, action = match.groups()
        groups.setdefault((species, color), []).append((action, name, data))

    # Every type in ALL_PETS must have sprites, including archive-only pets.
    types = (SOURCE / "reference/types.ts").read_text()
    enum = types.split("export const enum PetType {")[1].split("}")[0]
    expected = set(re.findall(r"= '([^']+)'", enum)) - {"null"}
    actual = {species for species, _ in groups}
    if expected != actual:
        raise ValueError(f"Pet types differ, missing {expected - actual}, extra {actual - expected}")

    output = ROOT / "romfs/pets"
    output.mkdir(parents=True, exist_ok=True)
    animation_rows = []
    variant_rows = []
    manifest = {"repository": "https://github.com/tonybaloney/vscode-pets",
                "commit": COMMIT, "types": sorted(actual), "variants": []}
    for (species, color), animations in sorted(groups.items()):
        first = len(animation_rows)
        entry = {"type": species, "color": color, "animations": []}
        sizes = [Image.open(BytesIO(data)).size for _, _, data in animations]
        width = max(size[0] for size in sizes)
        height = max(size[1] for size in sizes)
        ratio = min(1.0, 32 / max(width, height))
        size = (max(1, round(width * ratio)), max(1, round(height * ratio)))
        for action, name, data in sorted(animations):
            image = Image.open(BytesIO(data))
            frames, durations = [], []
            for frame in ImageSequence.Iterator(image):
                frame_size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
                resized = frame.convert("RGBA").resize(frame_size, Image.Resampling.NEAREST)
                canvas = Image.new("RGBA", size)
                canvas.alpha_composite(resized, ((size[0] - frame_size[0]) // 2, size[1] - frame_size[1]))
                frames.append(canvas.tobytes())
                durations.append(max(10, min(65535, frame.info.get("duration", 125))))
            filename = f"{species}_{color}_{action}.p3a"
            header = struct.pack("<4s4H", b"P3DP", 1, *size, len(frames))
            packed = header + struct.pack(f"<{len(durations)}H", *durations) + b"".join(frames)
            (output / filename).write_bytes(packed)
            animation_rows.append((action, filename, None))
            entry["animations"].append({"name": action, "source": name, "file": filename,
                                        "width": size[0], "height": size[1],
                                        "frames": len(frames), "duration_ms": durations})
        variant_rows.append((species, color, first, len(animations)))
        manifest["variants"].append(entry)

    # Append extra characters so all original catalogue indices remain stable.
    extras = character_variants()
    for variant in extras:
        species, color = variant["type"], variant["color"]
        animations = variant.pop("animations")
        first = len(animation_rows)
        entry = {**variant, "animations": []}
        for animation in animations:
            action = animation["name"]
            frames = animation.pop("images")
            size = frames[0].size
            assert all(frame.size == size for frame in frames) and max(size) <= 32
            durations = animation["duration_ms"]
            assert len(frames) == len(durations) and all(d % 10 == 0 for d in durations)
            filename = f"{species}_{color}_{action}.p3a"
            packed = struct.pack("<4s4H", b"P3DP", 1, *size, len(frames))
            packed += struct.pack(f"<{len(durations)}H", *durations) + b"".join(frame.tobytes() for frame in frames)
            (output / filename).write_bytes(packed)
            animation_rows.append((action, filename, animation["label"]))
            entry["animations"].append({**animation, "file": filename, "width": size[0], "height": size[1], "frames": len(frames)})
        variant_rows.append((species, color, first, len(animations)))
        manifest["variants"].append(entry)
        actual.add(species)
    manifest["types"] = sorted(actual)
    manifest["additional_sources"] = "assets/characters/sources.json"
    expected_files = {filename for _, filename, _ in animation_rows}
    for path in output.glob("*.p3a"):
        if path.name not in expected_files:
            path.unlink()

    header = ["/* Generated by tools/build_assets.py. */", "#pragma once",
              "#include <stddef.h>",
              '#include "pets.h"', "static const AnimationInfo ANIMATIONS[] = {"]
    for action, filename, label in animation_rows:
        display = json.dumps(label) if label else "NULL"
        header.append(f'    {{"{action}", "romfs:/pets/{filename}", {display}}},')
    header.extend(["};", "static const Variant VARIANTS[] = {"])
    for species, color, first, count in variant_rows:
        header.append(f'    {{"{species}", "{color}", {first}, {count}}},')
    header.extend(["};", f"#define VARIANT_COUNT {len(variant_rows)}", ""])
    (ROOT / "include/catalogue.h").write_text("\n".join(header))
    (ROOT / "assets/catalogue.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(actual)} types, {len(variant_rows)} variants, {len(animation_rows)} animations")


if __name__ == "__main__":
    main()
