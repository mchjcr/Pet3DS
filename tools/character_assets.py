"""Load pinned character artwork and adapt it to the existing pet format."""

from concurrent.futures import ThreadPoolExecutor
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters"


def ensure_sources(manifest):
    def ensure(item):
        name, record = item
        path = ASSETS / "source" / name
        if not path.is_file():
            with urllib.request.urlopen(record["url"], timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != record["sha256"]:
                raise ValueError(f"Unexpected character source: {name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Character source hash mismatch: {name}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(ensure, manifest["files"].items()))


def behavior(actions, speed):
    graph = {
        "sitIdle": ["sitIdle", "walkRight", "walkLeft"],
        "walkRight": ["sitIdle", "walkRight", "walkLeft", "runRight"],
        "walkLeft": ["sitIdle", "walkLeft", "walkRight", "runLeft"],
        "runRight": ["sitIdle", "walkRight", "runRight", "runLeft"],
        "runLeft": ["sitIdle", "walkLeft", "runLeft", "runRight"],
    }
    for action, state in (("lie", "lie"), ("swipe", "swipe"), ("stand", "standRight")):
        if action in actions:
            graph["sitIdle"].append(state)
            graph[state] = ["sitIdle"]
    return {"starting_state": "sitIdle", "speed": speed, "transitions": graph}


def pmd_frames(folder, name, xml):
    animation = next(a for a in xml.findall("Anims/Anim") if a.findtext("Name") == name)
    width, height = int(animation.findtext("FrameWidth")), int(animation.findtext("FrameHeight"))
    durations = [max(10, round(int(d.text) * 1000 / 60 / 10) * 10)
                 for d in animation.findall("Durations/Duration")]
    sheet = Image.open(folder / f"{name}-Anim.png").convert("RGBA")
    offsets = Image.open(folder / f"{name}-Offsets.png").convert("RGBA")
    assert sheet.size == offsets.size and sheet.width % width == 0 and sheet.height % height == 0
    rows = sheet.height // height
    assert rows in (1, 8) and len(durations) <= sheet.width // width
    # SpriteCollab rows run down, down-right, right, up-right, up,
    # up-left, left, down-left. Both renderers expect right-facing art.
    direction = 2 if rows == 8 else 0
    frames = []
    for index in range(len(durations)):
        box = (index * width, direction * height, (index + 1) * width, (direction + 1) * height)
        image, markers = sheet.crop(box), offsets.crop(box)
        blue = [(x, y) for y in range(height) for x in range(width)
                if markers.getpixel((x, y)) == (0, 0, 255, 255)]
        assert len(blue) <= 1, (name, index)
        anchor = blue[0] if blue else (width // 2, height // 2)
        bounds = image.getbbox()
        assert bounds, (name, index)
        frames.append((image.crop(bounds), bounds[0] - anchor[0], bounds[1] - anchor[1]))
    return frames, durations


def pokemon_variant(entry):
    folder = ASSETS / "source/pmd" / entry["species"]
    xml = ET.parse(folder / "AnimData.xml").getroot()
    mappings = (("idle", "Idle", "Idle"), ("walk", "Walk", "Walk"),
                ("walk_fast", "Walk", "Run"), ("lie", "Sleep", "Sleep"),
                ("swipe", "Pose", "Pose"), ("stand", "Nod", "Nod"))
    animations = []
    for action, source, label in mappings:
        if source not in entry["animations"]:
            continue
        resolved = entry["animations"][source]
        frames, durations = pmd_frames(folder, resolved, xml)
        if action == "walk_fast":
            durations = [max(10, round(d * 0.65 / 10) * 10) for d in durations]
        animations.append({"name": action, "label": label, "source": f"pmd/{entry['species']}/{resolved}-Anim.png",
                           "duration_ms": durations, "anchored_frames": frames})
    left = min(x for a in animations for frame, x, y in a["anchored_frames"])
    top = min(y for a in animations for frame, x, y in a["anchored_frames"])
    right = max(x + frame.width for a in animations for frame, x, y in a["anchored_frames"])
    bottom = max(y + frame.height for a in animations for frame, x, y in a["anchored_frames"])
    source_size = right - left, bottom - top
    ratio = min(1, 32 / max(source_size))
    size = tuple(max(1, round(d * ratio)) for d in source_size)
    for animation in animations:
        frames = []
        for frame, x, y in animation.pop("anchored_frames"):
            canvas = Image.new("RGBA", source_size)
            canvas.alpha_composite(frame, (x - left, y - top))
            frames.append(canvas.resize(size, Image.Resampling.NEAREST))
        animation["images"] = frames
    return {"type": entry["species"], "color": entry["color"], "label": entry["label"],
            "family": "Pokemon", "source_size": source_size, "movement_orientation": "right",
            "behavior": behavior({a["name"] for a in animations}, entry["speed"]), "animations": animations}


def djinn_variant(entry):
    source = entry["overworld"]
    sheet = Image.open(ASSETS / "source" / source["file"]).convert("RGBA")
    frames = []
    for index in source["indices"]:
        row, column = divmod(index, 10)
        top, bottom = source["rows"][row]
        left = source["column_origin"] + column * source["column_step"]
        frame = sheet.crop((left, top, left + source["cell_width"], bottom))
        # Native RGBA5551 textures have one-bit alpha. Preserve pixel colors
        # and quantize the sheet's partially transparent edges deterministically.
        frame.putalpha(frame.getchannel("A").point(lambda value: 255 if value >= 128 else 0))
        assert frame.getchannel("A").getbbox()
        assert set(frame.getchannel("A").get_flattened_data()) <= {0, 255}
        frames.append(frame)
    # Keep the source's horizontal registration and put each pose's feet on
    # the same baseline. Idle is a single quiet pose; only movement cycles it.
    height = max(frame.height for frame in frames)
    aligned = []
    for frame in frames:
        bounds = frame.getchannel("A").getbbox()
        canvas = Image.new("RGBA", (source["cell_width"], height))
        canvas.alpha_composite(frame.crop(bounds), (bounds[0], height - (bounds[3] - bounds[1])))
        aligned.append(canvas)
    animations = []
    # Retain the old idle/walk/walk_fast IDs for saved selections.
    for action, label, rate in (("idle", "Idle", 1), ("walk", "Walk", 1), ("walk_fast", "Run", 0.65)):
        selected = aligned[:1] if action == "idle" else aligned
        animations.append({"name": action, "label": label, "source": source["file"], "images": selected,
                           "duration_ms": [max(10, round(source["duration_ms"] * rate / 10) * 10)] * len(selected)})
    return {"type": "djinn", "color": entry["color"], "label": "Djinns", "family": "Golden Sun",
            "character": entry["name"], "movement_orientation": "right",
            "behavior": behavior({a["name"] for a in animations}, 2),
            "animations": animations}


def miku_variant(entry):
    folder = ASSETS / "source/miku"
    animations = []
    for action, label, sheet_name, metadata_name, rate in (
            ("idle", "Idle", "idle.png", "idle.json", 1),
            ("walk", "Walk", "walk_right.png", "walk.json", 1),
            ("walk_fast", "Run", "walk_right.png", "walk.json", 0.65)):
        sheet = Image.open(folder / sheet_name).convert("RGBA")
        records = json.loads((folder / metadata_name).read_text())["frames"]
        records = list(records.values()) if isinstance(records, dict) else records
        frames, durations = [], []
        for record in records:
            rect = record["frame"]
            assert not record["rotated"] and (rect["w"], rect["h"]) == (64, 100)
            frame = sheet.crop((rect["x"], rect["y"], rect["x"] + rect["w"], rect["y"] + rect["h"]))
            bounds = frame.getchannel("A").getbbox()
            left, top, right, bottom = entry["crop"]
            assert bounds and left <= bounds[0] and top <= bounds[1] and right >= bounds[2] and bottom >= bounds[3]
            frames.append(frame.crop(tuple(entry["crop"])).resize((32, 32), Image.Resampling.NEAREST))
            durations.append(max(10, round(record["duration"] * rate / 10) * 10))
        animations.append({"name": action, "label": label, "source": "miku/" + sheet_name,
                           "images": frames, "duration_ms": durations})
    return {"type": entry["species"], "color": entry["color"], "label": entry["label"],
            "family": "Hatsune Miku", "movement_orientation": "right", "source_size": (64, 64),
            "behavior": behavior({a["name"] for a in animations}, entry["speed"]), "animations": animations}


def directional_variant(entry, animations, source_format):
    return {"type": entry["species"], "color": entry["color"], "label": entry["label"],
            "family": entry["family"], "movement_orientation": "right", "source_format": source_format,
            "behavior": behavior({a["name"] for a in animations}, entry["speed"]), "animations": animations}


def movement_animations(entry, idle, walk, idle_sources, walk_sources, frame_time):
    animations = []
    for action, label, frames, sources, rate in (
            ("idle", "Idle", idle, idle_sources, 1), ("walk", "Walk", walk, walk_sources, 1),
            ("walk_fast", "Run", walk, walk_sources, 0.65)):
        # Quantize cumulative time so 62.5 ms Digimon frames retain their pace.
        durations = [max(10, round((i + 1) * frame_time * rate / 10) * 10 -
                              round(i * frame_time * rate / 10) * 10) for i in range(len(frames))]
        animations.append({"name": action, "label": label, "source": sources,
                           "images": frames, "duration_ms": durations})
    return animations


def strip_variant(entry):
    sheet = Image.open(ASSETS / "source" / entry["file"]).convert("RGBA")
    palette = Image.open(ASSETS / "source" / entry["palette_file"]).convert("RGB")
    assert sheet.size == (192, 32)
    colors = {palette.getpixel((column, 0)): tuple(entry.get("palette_overrides", {}).get(
        str(column), palette.getpixel((column, entry["palette_row"])))) for column in range(palette.width)}
    frames = []
    for index in range(6):
        frame = sheet.crop((index * 32, 0, (index + 1) * 32, 32))
        pixels = []
        for pixel in frame.get_flattened_data():
            color = colors.get(pixel[:3], pixel[:3])
            transparent = pixel[:3] == (255, 0, 255) or color == (255, 0, 255)
            pixels.append((0, 0, 0, 0) if transparent else (*color, 255))
        frame.putdata(pixels)
        assert frame.getchannel("A").getbbox()
        frames.append(frame)
    animations = movement_animations(entry, [frames[i] for i in entry["idle_frames"]],
                                     [frames[i] for i in entry["walk_frames"]], entry["file"],
                                     entry["file"], entry["duration_ms"])
    return directional_variant(entry, animations, "super-mario-war-skin")


def sheet_variant(entry):
    sheet = Image.open(ASSETS / "source" / entry["file"]).convert("RGBA")
    metadata = (ASSETS / "source" / entry["metadata_file"]).read_text()
    animation = (ASSETS / "source" / entry["animation_file"]).read_text()
    rects = {int(i): [int(x), int(y), int(w), int(h)] for i, x, y, w, h in re.findall(
        r'- name: enemies_(\d+)\s+rect:\s+serializedVersion: 2\s+x: (\d+)\s+y: (\d+)\s+width: (\d+)\s+height: (\d+)', metadata)}
    ids = [int(i) for i in re.findall(r'value: \{fileID: (\d+),', animation)]
    assert ids[:2] == [21300000 + i * 2 for i in entry["sprite_indices"]]
    frames = []
    width = max(rect[2] for rect in entry["rects"])
    height = max(rect[3] for rect in entry["rects"])
    # The Game Boy sheet is tinted pink; restore Waddle Dee's orange/cream.
    colors = {(252, 130, 116): (248, 136, 0), (252, 202, 196): (248, 216, 152),
              (4, 2, 4): (32, 24, 16)}
    for index, rect in zip(entry["sprite_indices"], entry["rects"]):
        assert rects[index] == rect
        x, y, w, h = rect
        frame = sheet.crop((x, sheet.height - y - h, x + w, sheet.height - y))
        frame.putdata([(*colors.get(pixel[:3], pixel[:3]), pixel[3]) for pixel in frame.get_flattened_data()])
        canvas = Image.new("RGBA", (width, height))
        canvas.alpha_composite(frame, ((width - w) // 2, height - h))
        if entry["flip"]:
            canvas = canvas.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if entry["upscale"]:
            canvas = canvas.resize((width * 2, height * 2), Image.Resampling.NEAREST)
        frames.append(canvas)
    animations = movement_animations(entry, frames[:1], frames, entry["file"], entry["file"], entry["duration_ms"])
    return directional_variant(entry, animations, "unity-sprite-sheet")


def baked_variant(entry):
    sources = entry["animations"]
    images = {}
    for action, paths in sources.items():
        images[action] = []
        for path in paths:
            image = Image.open(ASSETS / "source" / path).convert("RGBA")
            image.putalpha(image.getchannel("A").point(lambda value: 255 if value >= 128 else 0))
            assert image.getchannel("A").getbbox()
            images[action].append(image)
    frames = images["idle"] + images["walking"]
    assert len({frame.size for frame in frames}) == 1
    bounds = [frame.getchannel("A").getbbox() for frame in frames]
    crop = (min(b[0] for b in bounds), min(b[1] for b in bounds),
            max(b[2] for b in bounds), max(b[3] for b in bounds))
    size = (crop[2] - crop[0], crop[3] - crop[1])
    ratio = min(1, 32 / max(size))
    target = tuple(max(1, round(d * ratio)) for d in size)
    for action in images:
        images[action] = [frame.crop(crop).resize(target, Image.Resampling.NEAREST) for frame in images[action]]
    animations = movement_animations(entry, images["idle"], images["walking"], sources["idle"],
                                     sources["walking"], entry["frame_time_ms"])
    return directional_variant(entry, animations, "digimon-baked-frames")


def miku_style_variant(entry):
    if entry["format"] == "retro-sheet":
        idle_sheet = Image.open(ASSETS / "source" / entry["idle_file"]).convert("RGBA")
        run_sheet = Image.open(ASSETS / "source" / entry["run_file"]).convert("RGBA")
        assert idle_sheet.size == (640, 64) and run_sheet.size == (600, 74)
        idle = [idle_sheet.crop((i * 64, 0, (i + 1) * 64, 64)) for i in range(entry["idle_frames"])]
        run = [run_sheet.crop((i * 75, 0, (i + 1) * 75, 74)) for i in range(entry["run_frames"])]
        groups = [idle, run]
        registered = []
        for group in groups:
            result = []
            for frame in group:
                canvas = Image.new("RGBA", (75, 74))
                canvas.alpha_composite(frame, ((75 - frame.width) // 2, 74 - frame.height))
                result.append(canvas.resize((32, 32), Image.Resampling.NEAREST))
            registered.append(result)
        animations = movement_animations(entry, registered[0], registered[1], entry["idle_file"],
                                         entry["run_file"], entry["duration_ms"])
    else:
        root = ET.parse(ASSETS / "source" / entry["actions_file"]).getroot()
        actions = {a.attrib.get("Name"): a for a in root.iter() if a.tag.split("}")[-1] == "Action"}
        animations = []
        for action, label, source_name in (("idle", "Idle", "Stand"), ("walk", "Walk", "Walk"),
                                           ("walk_fast", "Run", "Run")):
            poses = [p for p in actions[source_name].iter() if p.tag.split("}")[-1] == "Pose"]
            images, durations, paths = [], [], []
            elapsed = 0
            for pose in poses:
                path = entry["folder"] + "/" + pose.attrib["Image"].lstrip("/")
                frame = Image.open(ASSETS / "source" / path).convert("RGBA")
                assert frame.size == (128, 128) and pose.attrib["ImageAnchor"] == "64,128"
                if action != "idle": assert float(pose.attrib["Velocity"].split(",")[0]) < 0
                frame.putalpha(frame.getchannel("A").point(lambda value: 255 if value >= 128 else 0))
                if entry["flip"]: frame = frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                images.append(frame.resize((32, 32), Image.Resampling.NEAREST))
                milliseconds = int(pose.attrib["Duration"]) * 1000 / 60
                durations.append(max(10, round((elapsed + milliseconds) / 10) * 10 - round(elapsed / 10) * 10))
                elapsed += milliseconds
                paths.append(path)
            animations.append({"name": action, "label": label, "source": paths,
                               "images": images, "duration_ms": durations})
    return directional_variant(entry, animations, "miku-" + entry["format"])


def cozy_variant(entry):
    source = Image.open(ASSETS / "source" / entry["file"])
    frames, durations = [], []
    for frame in ImageSequence.Iterator(source):
        image = frame.convert("RGBA")
        if entry["crop"]:
            image = image.crop(tuple(entry["crop"]))
        if entry.get("background"):
            # GIF previews can have an opaque matte. Remove only its connected
            # border, preserving white highlights enclosed inside the bowl.
            background = tuple(entry["background"])
            pixels = image.load()
            queue = deque([(x, y) for x in range(image.width) for y in (0, image.height - 1)] +
                          [(x, y) for y in range(image.height) for x in (0, image.width - 1)])
            seen = set()
            while queue:
                x, y = queue.popleft()
                if (x, y) in seen or not (0 <= x < image.width and 0 <= y < image.height):
                    continue
                seen.add((x, y))
                if pixels[x, y][:3] != background:
                    continue
                pixels[x, y] = (0, 0, 0, 0)
                queue.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
        image.putalpha(image.getchannel("A").point(lambda value: 255 if value >= 128 else 0))
        frames.append(image)
        durations.append(max(10, frame.info.get("duration", 250)))
    # The bowl, coral and food are decorations. Never slide front-facing
    # artwork across HOME or enable tilt without a directional walking set.
    return {"type": entry["species"], "color": entry["color"], "label": entry["label"],
            "family": entry["family"], "movement_orientation": "front",
            "behavior": {"starting_state": "sitIdle", "speed": 0,
                         "transitions": {"sitIdle": ["sitIdle"]}},
            "animations": [{"name": "idle", "label": "Swim" if source.n_frames > 1 else "Idle",
                            "source": entry["file"], "images": frames, "duration_ms": durations}]}


def ddlc_rpg_variant(entry):
    world = Image.open(ASSETS / "source" / entry["world_file"]).convert("RGBA")
    battle = Image.open(ASSETS / "source" / entry["battle_file"]).convert("RGBA")
    assert world.size == (576, 384) and battle.height == 384 and battle.width in (576, 577)
    x = entry["world_x"]
    y = entry.get("world_y", 0)
    # Goldfang follows RPG Maker's 3-frame, 4-direction walking blocks and
    # side-view actor layout. Only the named actions below are exported.
    records = (
        ("idle", "Idle", world, entry["world_file"], 48, [(x + 48, y)], 250),
        ("walk", "Walk", world, entry["world_file"], 48, [(x + i * 48, y + 96) for i in (1, 2, 1, 0)], 150),
        ("walk_fast", "Run", world, entry["world_file"], 48, [(x + i * 48, y + 96) for i in (1, 2, 1, 0)], 90),
        ("stand", "Front step", world, entry["world_file"], 48, [(x + i * 48, y) for i in (1, 2, 1, 0)], 150),
        ("lie", "Sleep", battle, entry["battle_file"], 64, [(i * 64, 320) for i in (3, 4, 5)], 220),
        ("swipe", "Celebrate", battle, entry["battle_file"], 64, [(i * 64, 256) for i in (3, 4, 5)], 160),
        ("walldig", "Guard", battle, entry["battle_file"], 64, [(i * 64, 64) for i in (0, 1, 2)], 180),
        ("jump", "Dodge", battle, entry["battle_file"], 64, [(i * 64, 64) for i in (6, 7, 8)], 140),
        ("with_ball", "Item", battle, entry["battle_file"], 64, [(i * 64, 192) for i in (6, 7, 8)], 180),
        ("land", "Hurt", battle, entry["battle_file"], 64, [(i * 64, 64) for i in (3, 4, 5)], 180),
        ("wallnap", "Spell", battle, entry["battle_file"], 64, [(i * 64, 192) for i in (3, 4, 5)], 180),
        ("run", "Attack", battle, entry["battle_file"], 64, [(i * 64, 128) for i in (3, 4, 5)], 140),
    )
    animations = []
    for action, label, sheet, source, cell, origins, duration in records:
        images, rects = [], []
        for left, top in origins:
            rect = (left, top, left + cell, top + cell)
            frame = sheet.crop(rect)
            # Side-view battle actors face left. Walking row 2 faces right.
            if sheet is battle:
                frame = frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            frame = frame.resize((32, 32), Image.Resampling.NEAREST)
            frame.putalpha(frame.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0))
            bounds = frame.getchannel("A").getbbox()
            assert bounds, (entry["color"], action)
            canvas = Image.new("RGBA", (32, 32))
            canvas.alpha_composite(frame, (0, 32 - bounds[3]))
            images.append(canvas)
            rects.append(rect)
        animations.append({"name": action, "label": label, "source": source,
                           "source_rects": rects, "source_flip": sheet is battle,
                           "images": images, "duration_ms": [duration] * len(images)})
    variant = directional_variant(entry, animations, "ddlc-rpg")
    variant["character"] = entry["character"]
    variant["behavior"]["transitions"].update({"swipe": ["sitIdle", "idleWithBall"],
                                                "idleWithBall": ["sitIdle"]})
    return variant


def rpg_walk_variant(entry):
    sheet = Image.open(ASSETS / "source" / entry["file"]).convert("RGBA")
    assert sheet.size == tuple(entry["sheet_size"])
    x, y = entry["origin"]
    animations = []
    for action, label, row, columns, duration in (
        ("idle", "Idle", 0, (1,), 250),
        ("walk", "Walk", 2, (1, 2, 1, 0), 150),
        ("walk_fast", "Run", 2, (1, 2, 1, 0), 90),
        ("stand", "Front step", 0, (1, 2, 1, 0), 150),
        ("swipe", "Back step", 3, (1, 2, 1, 0), 150),
    ):
        frames, rects = [], []
        for column in columns:
            left, top = x + column * 32, y + row * 32
            rect = (left, top, left + 32, top + 32)
            frame = sheet.crop(rect)
            if "background" in entry:
                # Remove the edge-connected page matte. Sailor Moon's green
                # matte distinguishes background from her white costume.
                background = tuple(entry["background"])
                pixels = frame.load()
                queue = deque([(i, j) for i in range(32) for j in (0, 31)] +
                              [(i, j) for j in range(32) for i in (0, 31)])
                seen = set()
                while queue:
                    i, j = queue.popleft()
                    if (i, j) in seen or not (0 <= i < 32 and 0 <= j < 32):
                        continue
                    seen.add((i, j))
                    if pixels[i, j][:3] != background:
                        continue
                    pixels[i, j] = (0, 0, 0, 0)
                    queue.extend(((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)))
                if entry.get("background_enclosed"):
                    # This sheet reserves the matte green for background,
                    # including pockets enclosed by Usagi's pigtails and arms.
                    frame.putdata([(0, 0, 0, 0) if pixel[:3] == background else pixel
                                   for pixel in frame.get_flattened_data()])
            frame.putalpha(frame.getchannel("A").point(lambda alpha: 255 if alpha >= 128 else 0))
            bounds = frame.getchannel("A").getbbox()
            assert bounds, (entry["species"], action)
            canvas = Image.new("RGBA", (32, 32))
            canvas.alpha_composite(frame, (0, 32 - bounds[3]))
            frames.append(canvas)
            rects.append(rect)
        animations.append({"name": action, "label": label, "source": entry["file"],
                           "source_rects": rects, "images": frames,
                           "duration_ms": [duration] * len(frames)})
    return directional_variant(entry, animations, "rpg-walk-sheet")


def character_variants():
    manifest = json.loads((ASSETS / "sources.json").read_text())
    ensure_sources(manifest)
    variants = [djinn_variant(entry) for entry in manifest["djinns"]] + \
               [pokemon_variant(entry) for entry in manifest["pokemon"]] + [miku_variant(manifest["miku"])]
    variants += [strip_variant(entry) for entry in manifest["strip_characters"]]
    variants += [sheet_variant(entry) for entry in manifest["sheet_characters"]]
    variants += [baked_variant(entry) for entry in manifest["baked_characters"]]
    variants += [miku_style_variant(entry) for entry in manifest["miku_styles"]]
    variants += [cozy_variant(entry) for entry in manifest.get("cozy_characters", [])]
    variants += [ddlc_rpg_variant(entry) for entry in manifest.get("ddlc_rpg_characters", [])]
    variants += [rpg_walk_variant(entry) for entry in manifest.get("rpg_walk_characters", [])]
    order = [tuple(pair) for pair in manifest["catalogue_order"]]
    keys = [(v["type"], v["color"]) for v in variants]
    if len(set(order)) != len(order) or set(keys) != set(order):
        raise ValueError("Additional character catalogue order must list each variant once")
    variants.sort(key=lambda v: order.index((v["type"], v["color"])))
    for variant in variants:
        if variant["behavior"]["speed"] > 0:
            if variant["movement_orientation"] != "right" or "walk" not in {a["name"] for a in variant["animations"]}:
                raise ValueError(f"Moving character needs right-facing walking sprites: {variant['type']}")
        elif variant["movement_orientation"] == "front":
            if variant["behavior"]["transitions"] != {"sitIdle": ["sitIdle"]}:
                raise ValueError(f"Front-facing character must stay in place: {variant['type']}")
    return variants
