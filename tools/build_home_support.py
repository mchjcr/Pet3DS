"""Prepare the native engine, stock layouts and per-variant atlases for the app."""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess

from PIL import Image

from build_assets import ACTIONS, ROOT
from native_formats import (
    add_material, append_texture, archive_with_extra_files, darc_entries,
    decompress_lz11, layout_sections, materials, pane_section, picture,
    rebuild_layout, section_for,
)

USA_PROFILE = json.loads((ROOT / "assets/home-profiles.json").read_text())["USA"]
CODE_HASH = USA_PROFILE["code_sha256"]
LAUNCHER_HASH = USA_PROFILE["launcher_sha256"]
CODE_BASE = 0x100000

STATES = (
    "sitIdle", "walkRight", "walkLeft", "runRight", "runLeft", "lie",
    "wallHangLeft", "wallDigLeft", "wallNap", "climbWallLeft", "jumpDownLeft",
    "land", "swipe", "idleWithBall", "chase", "standRight", "standLeft",
)
SPRITES = (
    "idle", "walk", "walk", "walk_fast", "walk_fast", "lie", "wallgrab",
    "walldig", "wallnap", "wallclimb", "fall_from_grab", "land", "swipe",
    "with_ball", "run", "stand", "stand",
)


class Profile(ctypes.LittleEndianStructure):
    _fields_ = [
        ("flags", ctypes.c_uint8), ("scale", ctypes.c_uint8),
        ("initialState", ctypes.c_uint8), ("columnShift", ctypes.c_uint8),
        ("width", ctypes.c_uint16), ("height", ctypes.c_uint16),
        ("cellWidth", ctypes.c_uint16), ("cellHeight", ctypes.c_uint16),
        ("frameCount", ctypes.c_uint16), ("atlasFrameCount", ctypes.c_uint16),
        ("inverseWidth", ctypes.c_float), ("inverseHeight", ctypes.c_float),
        ("speed", ctypes.c_float), ("climbSpeed", ctypes.c_float), ("fallSpeed", ctypes.c_float),
        ("sprite", ctypes.c_uint8 * 17), ("nextCount", ctypes.c_uint8 * 17),
        ("next", (ctypes.c_uint8 * 6) * 17),
        ("first", ctypes.c_uint16 * 15), ("frames", ctypes.c_uint16 * 15),
    ]


def power_two(value):
    return 1 << (value - 1).bit_length()


def texture_bytes(image, image_format=9):
    width, height = image.size
    raw = bytearray()
    pixels = image.load()
    for tile_y in range(0, height, 8):
        for tile_x in range(0, width, 8):
            for morton in range(64):
                x = sum(((morton >> (2 * bit)) & 1) << bit for bit in range(3))
                y = sum(((morton >> (2 * bit + 1)) & 1) << bit for bit in range(3))
                r, g, b, a = pixels[tile_x + x, height - 1 - tile_y - y]
                if image_format == 7:
                    if a not in (0, 255):
                        raise ValueError("RGBA5551 needs the source GIF's binary transparency")
                    pixel = (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | (a > 0)
                    raw.extend(struct.pack("<H", pixel))
                else:
                    raw.extend((a, b, g, r))
    footer = struct.pack("<4sHHIIHH", b"CLIM", 0xFEFF, 20, 0x02020000, len(raw) + 40, 1, 0)
    footer += struct.pack("<4sIHHBBHI", b"imag", 16, width, height, image_format, 0, 0, len(raw))
    return bytes(raw + footer)


def pack_texture(raw):
    result = bytearray(struct.pack("<4sI", b"P3TX", len(raw)))
    cursor = 0
    zeros = list(re.finditer(b"\0{16,}", raw))
    for match in zeros:
        if match.start() > cursor:
            data = raw[cursor:match.start()]
            result.extend(struct.pack("<I", len(data)) + data)
        result.extend(struct.pack("<I", 0x80000000 | (match.end() - match.start())))
        cursor = match.end()
    if cursor < len(raw):
        data = raw[cursor:]
        result.extend(struct.pack("<I", len(data)) + data)
    return bytes(result)


def build_variant(variant, output, speeds):
    species, color = variant["type"], variant["color"]
    if "behavior" in variant:
        graph = {state: choices[:] for state, choices in variant["behavior"]["transitions"].items()}
        starting_state = variant["behavior"]["starting_state"]
        speed = variant["behavior"]["speed"]
    else:
        reference = (ROOT / "assets/vscode-pets/reference/pets" / f"{species.replace('-', '')}.ts")
        text = reference.read_text()
        sequence = text.split("sequence =", 1)[1].split("};", 1)[0]
        graph = {}
        for state, choices in re.findall(r"state: States\.(\w+),\s*(?://[^\n]*\n\s*)*possibleNextStates:\s*\[([^]]*)\]", sequence):
            graph[state] = re.findall(r"States\.(\w+)", choices)
        starting_state = re.search(r"startingState: States\.(\w+)", sequence)[1]
        speed = speeds[species]
    if not graph or max(map(len, graph.values())) > 6:
        raise ValueError(f"Unsupported state graph {species}")
    source_graph = {state: choices[:] for state, choices in graph.items()}
    present = {a["name"] for a in variant["animations"]}
    if "swipe" in present:
        graph.setdefault("swipe", ["sitIdle"])
        for state in ("sitIdle", "lie", "standRight", "standLeft", "walkRight", "walkLeft", "runRight", "runLeft"):
            if (state in graph and "swipe" not in graph[state] and
                    "climbWallLeft" not in graph[state] and len(graph[state]) < 6):
                graph[state].append("swipe")
        if max(map(len, graph.values())) > 6:
            raise ValueError(f"Gesture transitions exceed profile capacity for {species}")
    profile = Profile()
    profile.flags = 1
    profile.scale = 1
    profile.initialState = STATES.index(starting_state)
    profile.width = variant["animations"][0]["width"]
    profile.height = variant["animations"][0]["height"]
    profile.cellWidth = (profile.width + 7) & ~7
    profile.cellHeight = (profile.height + 7) & ~7
    profile.frameCount = sum(animation["frames"] for animation in variant["animations"])
    if profile.frameCount > 192:
        raise ValueError(f"Too many atlas frames {species}/{color}")
    unique_frames = []
    frame_lookup = {}
    logical_frames = []
    for animation in variant["animations"]:
        packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
        start = 12 + animation["frames"] * 2
        stride = profile.width * profile.height * 4
        for frame in range(animation["frames"]):
            pixels = packed[start + frame * stride:start + (frame + 1) * stride]
            if pixels not in frame_lookup:
                frame_lookup[pixels] = len(unique_frames)
                unique_frames.append(pixels)
            logical_frames.append(frame_lookup[pixels])
    profile.atlasFrameCount = len(unique_frames)
    candidates = []
    for shift in (3, 4):
        atlas_width = power_two((1 << shift) * profile.cellWidth)
        atlas_height = power_two(((profile.atlasFrameCount + (1 << shift) - 1) >> shift) * profile.cellHeight)
        if max(atlas_width, atlas_height) <= 1024:
            candidates.append((atlas_width * atlas_height, shift, atlas_width, atlas_height))
    _, profile.columnShift, width, height = min(candidates)
    profile.inverseWidth, profile.inverseHeight = 1 / width, 1 / height
    profile.speed = speed * 10 * (1.15 if species == "squirrel" else 1)
    profile.climbSpeed = 70 if species == "squirrel" else 30
    profile.fallSpeed = 150 if species == "squirrel" else 100
    atlas = Image.new("RGBA", (width, height))
    for cell, pixels in enumerate(unique_frames):
        columns = 1 << profile.columnShift
        position = ((cell % columns) * profile.cellWidth, (cell // columns) * profile.cellHeight)
        atlas.alpha_composite(Image.frombytes("RGBA", (profile.width, profile.height), pixels), position)
    durations = []
    bounds = []
    for state, sprite in enumerate(SPRITES):
        if sprite not in present:
            sprite = "run" if sprite == "walk_fast" and "run" in present else "idle"
        profile.sprite[state] = ACTIONS.index(sprite)
        choices = graph.get(STATES[state], [])
        profile.nextCount[state] = len(choices)
        for index, next_state in enumerate(choices):
            profile.next[state][index] = STATES.index(next_state)
    for animation in variant["animations"]:
        action = ACTIONS.index(animation["name"])
        profile.first[action] = len(durations)
        profile.frames[action] = animation["frames"]
        packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
        start = 12 + animation["frames"] * 2
        frame_bytes = profile.width * profile.height * 4
        for frame in range(animation["frames"]):
            pixels = packed[start + frame * frame_bytes:start + (frame + 1) * frame_bytes]
            image = Image.frombytes("RGBA", (profile.width, profile.height), pixels)
            bounds.append(image.getchannel("A").getbbox() or (0, 0, profile.width, profile.height))
            milliseconds = animation["duration_ms"][frame]
            if milliseconds % 10 or not 0 < milliseconds // 10 <= 255:
                raise ValueError(f"Unsupported frame duration {species}/{color}: {milliseconds} ms")
            durations.append((logical_frames[len(durations)] << 8) | (milliseconds // 10))
    name = f"{species}_{color}"
    duration_data = struct.pack("<192H", *(durations + [0] * (192 - len(durations))))
    bounds_data = bytes(value for box in bounds for value in box) + bytes((192 - len(bounds)) * 4)
    (output / f"{name}.p3p").write_bytes(struct.pack("<4sI", b"P3NP", 3) + bytes(profile) + duration_data + bounds_data)
    raw = texture_bytes(atlas, 7)
    (output / f"{name}.p3t").write_bytes(pack_texture(raw))
    return {"type": species, "color": color, "frames": profile.frameCount, "unique_frames": profile.atlasFrameCount,
            "texture_bytes": len(raw), "texture_format": "RGBA5551", "states": graph, "source_states": source_graph,
            "climbs": "climbWallLeft" in graph}


def stock_layout(layout, upper, screen):
    sections = layout_sections(layout)
    reference = layout_sections(upper)
    template = pane_section(reference, "P_Home_00")
    original_material = materials(section_for(reference, "mat1"))[struct.unpack_from("<H", template, 92)[0]]
    additions = []
    for index in range(3):
        texture = append_texture(sections, f"PetAtlas{index}.bclim")
        material = bytearray(original_material)
        material[20:28] = bytes(4) + bytes((255,)) * 4
        struct.pack_into("<HBB", material, 52, texture, 0, 0)
        mat_index = add_material(sections, material, f"PetMat{index}")
        root = bytearray(pane_section(sections, "RootPane"))
        root[12:28] = f"N_Pet{index}".encode().ljust(16, b"\0")
        root[8] = 0
        struct.pack_into("<3f", root, 36, 0, -100, 0)
        struct.pack_into("<2f", root, 68, 32, 32)
        _, sprite = picture(template, f"P_Pet{index}", mat_index, (0, 0), (32, 32), (255,) * 4)
        struct.pack_into("<8f", sprite, 96, 0, 1, 1, 1, 0, 0, 1, 0)
        additions.extend([("pan1", root), ("pas1", bytearray(b"pas1\x08\0\0\0")),
                          ("pic1", sprite), ("pae1", bytearray(b"pae1\x08\0\0\0"))])
    runtime = bytearray(pane_section(sections, "RootPane"))
    runtime[12:28] = b"N_PetRuntime".ljust(16, b"\0")
    runtime[8] = 0
    struct.pack_into("<2f", runtime, 60, 0, 0)
    struct.pack_into("<2f", runtime, 68, 0, 0)
    # A native USD1 integer-array entry owns the initialized runtime bytes.
    # The resource accessor keeps this data alive alongside its layout panes.
    user_data = bytearray(b"usd1" + struct.pack("<IHH", 40 + 4280, 1, 0))
    user_data.extend(struct.pack("<IIHBB", 12, 28, 4280 // 4, 1, 0))
    user_data.extend(b"Pet3DSRuntime\0".ljust(16, b"\0"))
    user_data.extend(bytes(4280))
    assert len(user_data) == 40 + 4280
    additions.extend([("pan1", runtime), ("usd1", user_data)])
    last = max(i for i, (kind, _) in enumerate(sections) if kind == "pae1")
    sections[last:last] = additions
    return rebuild_layout(layout, sections)


def build_engine(code, output, profile=None):
    profile = profile or USA_PROFILE
    draw, engine = int(profile["draw"], 16), int(profile["engine"], 16)
    devkitarm = Path(os.environ.get("DEVKITARM", "/opt/devkitpro/devkitARM"))
    compiler = devkitarm / "bin/arm-none-eabi-gcc"
    objects = []
    for source in ("home_multi_hook.s", "home_native.c", "behavior.c"):
        obj = output / (source + ".o")
        flags = ["-x", "assembler-with-cpp"] if source.endswith(".s") else []
        subprocess.run([str(compiler), "-c", "-Os", "-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", *flags,
                        f"-DHOME_DRAW_RESUME={draw + 4:#x}", f"-DHOME_FIND_PANE_ADDRESS={profile['find_pane']}",
                        f"-DHOME_ENABLE_TILT_ADDRESS={profile['enable_tilt']}", f"-DHOME_CALCULATE_ADDRESS={profile['calculate']}",
                        "-mword-relocations", "-ffreestanding", "-fno-builtin", "-ffunction-sections",
                        "-fdata-sections", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
                        "-I", str(ROOT / "include"), str(ROOT / "source" / source), "-o", str(obj)], check=True)
        objects.append(str(obj))
    script = output / "native.ld"
    script.write_text(f"SECTIONS {{ .text {engine:#x} : {{ *(.text) *(.text.native_tick) *(.text*) }} "
                      ".rodata 0x329d80 : { *(.rodata*) } /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) } }")
    elf = output / "native.elf"
    subprocess.run([str(compiler), "-nostdlib", "-T", str(script), "-Wl,-e,home_multi_hook", *objects, "-o", str(elf)], check=True)
    records = []
    for section, address, end in ((".text", engine, 0x306000), (".rodata", 0x329d80, 0x32a000)):
        binary = output / (section[1:] + ".bin")
        subprocess.run([str(compiler.with_name("arm-none-eabi-objcopy")), "-O", "binary", "-j", section,
                        str(elf), str(binary)], check=True)
        data = binary.read_bytes()
        if address + len(data) > end or code[address - CODE_BASE:address - CODE_BASE + len(data)] != bytes(len(data)):
            raise ValueError(f"Native {section} exceeds verified padding ({len(data)} bytes)")
        records.append((address - CODE_BASE, data))
    if code[draw - CODE_BASE:draw - CODE_BASE + 4] != struct.pack("<I", 0xE92D4070):
        raise ValueError("Unexpected draw entry instruction")
    branch = struct.pack("<I", 0xEA000000 | ((engine - draw - 8) >> 2 & 0xFFFFFF))
    records.insert(0, (draw - CODE_BASE, branch))
    ips = bytearray(b"PATCH")
    for offset, data in records:
        ips.extend(offset.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data)
    ips.extend(b"EOF")
    return ips, len(records[1][1])


def main():
    assert ctypes.sizeof(Profile) == 232
    output = ROOT / "romfs/home"
    output.mkdir(parents=True, exist_ok=True)
    analysis = ROOT / "build/native"
    analysis.mkdir(parents=True, exist_ok=True)
    original = ROOT / "assets/home-original"
    code = (original / "code.bin").read_bytes()
    launcher = (original / "launcher_LZ.bin").read_bytes()
    if hashlib.sha256(code).hexdigest() != CODE_HASH or hashlib.sha256(launcher).hexdigest() != LAUNCHER_HASH:
        raise ValueError("Expected original USA HOME 30720 resources")
    ips, code_size = build_engine(code, analysis)
    (output / "native.ips").write_bytes(ips)
    archive = decompress_lz11(launcher)
    files = {entry.name: archive[entry.offset:entry.offset + entry.size] for entry in darc_entries(archive)}
    upper = files["blyt/LncBase_U_00.bclyt"]
    for name, screen in (("blyt/LncBase_U_00.bclyt", 1), ("blyt/LncBtmBtn_02.bclyt", 0)):
        files[name] = stock_layout(files[name], upper, screen)
    blank = texture_bytes(Image.new("RGBA", (8, 8)))
    for index in range(3):
        files[f"timg/PetAtlas{index}.bclim"] = blank
        files[f"timg/PetBlank{index}.bclim"] = blank
    (output / "stock-template.darc").write_bytes(archive_with_extra_files(archive, files))
    profiles = json.loads((ROOT / "assets/home-profiles.json").read_text())
    for region, profile in profiles.items():
        source = original if region == "USA" else original / region
        region_code = (source / "code.bin").read_bytes()
        region_launcher = (source / "launcher_LZ.bin").read_bytes()
        if hashlib.sha256(region_code).hexdigest() != profile["code_sha256"] or \
                hashlib.sha256(region_launcher).hexdigest() != profile["launcher_sha256"]:
            raise ValueError(f"Unexpected {region} HOME originals")
        destination = output / region
        destination.mkdir(exist_ok=True)
        region_analysis = analysis / region
        region_analysis.mkdir(exist_ok=True)
        region_ips, size = build_engine(region_code, region_analysis, profile)
        (destination / "native.ips").write_bytes(region_ips)
        # All three verified launchers are identical; only the engine differs.
        if region_launcher != launcher:
            raise ValueError("Regional launcher needs its own stock template")
        print(f"{region} HOME {profile['version']}: engine {size} bytes")
    factory = (ROOT / "assets/vscode-pets/reference/pet_factory.ts").read_text()
    types = (ROOT / "assets/vscode-pets/reference/types.ts").read_text()
    names = dict(re.findall(r"(\w+) = '([^']+)'", types.split("export const enum PetType {")[1].split("}")[0]))
    speed_values = {"still": 0, "verySlow": 1, "slow": 2, "normal": 3, "fast": 4, "veryFast": 5}
    speeds = {names[pet]: speed_values[speed] for pet, speed in re.findall(
        r"case PetType\.(\w+):\s*return new \w+\(\.\.\.standardPetArguments, PetSpeed\.(\w+)\)", factory)}
    native = ROOT / "romfs/native"
    native.mkdir(parents=True, exist_ok=True)
    variants = json.loads((ROOT / "assets/catalogue.json").read_text())["variants"]
    records = [build_variant(variant, native, speeds) for variant in variants]
    expected_names = {f"{variant['type']}_{variant['color']}" for variant in variants}
    for path in native.iterdir():
        if path.suffix in (".p3p", ".p3t") and path.stem not in expected_names:
            path.unlink()
    (ROOT / "assets/native-catalogue.json").write_text(json.dumps(records, indent=2) + "\n")
    credits = (ROOT / "assets/vscode-pets/CREDITS.md").read_text()
    credits += "\n" + (ROOT / "assets/vscode-pets/LICENSE").read_text()
    credits += "\n" + (ROOT / "assets/native-dog/license.txt").read_text()
    credits += "\nBattery support: R-YaTian/3ds-battery-patches r9; nowrep, LittleFIve233, "
    credits += "Trademarked69, James-Makoto, R-YaTian. Negative syscall fallback adapted by Pet3DS.\n"
    credits += (ROOT / "assets/battery/LICENSE.md").read_text()
    credits += "\n" + (ROOT / "assets/characters/CREDITS.md").read_text()
    character_sources = json.loads((ROOT / "assets/characters/sources.json").read_text())
    for entry in character_sources["pokemon"]:
        credits += f"\nOriginal SpriteCollab credits: {entry['label']}\n"
        credits += (ROOT / "assets/characters/source/pmd" / entry["species"] / "credits.txt").read_text()
    credits += "\nMikuPet code/animation metadata license (artwork separately credited above):\n"
    credits += (ROOT / "assets/characters/source/miku/LICENSE").read_text()
    credits += "\nDigimon sprite source README:\n"
    credits += (ROOT / "assets/characters/source/digimon/README.md").read_text()
    credits += "\nWaddle Dee source project README:\n"
    credits += (ROOT / "assets/characters/source/kirby/README.md").read_text()
    credits += "\nRetro Miku source README:\n"
    credits += (ROOT / "assets/characters/source/miku-retro/README.md").read_text()
    credits_limit = int(re.search(r"#define HOME_MAX_CREDITS (\d+)u",
                                 (ROOT / "include/home_install.h").read_text())[1])
    if len(credits.encode("utf-8")) > credits_limit:
        raise ValueError("Bundled character credits exceed the HOME installer limit")
    (output / "PET-CREDITS.txt").write_text(credits)
    print(f"Native engine {code_size}/2560 bytes, {len(records)} native profiles with species state graphs")


if __name__ == "__main__":
    main()
