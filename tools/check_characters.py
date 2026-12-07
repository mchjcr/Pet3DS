"""Validate the added roster through production saves, installer and ARM drawing."""

import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image

from build_assets import ROOT
from character_assets import pmd_frames
from check_home_install import HARNESS
from check_home_native import Machine
from stage_romfs import staged_romfs

GROUPS = (
    (("djinn", "venus"), ("pikachu", "yellow"), ("eevee", "brown")),
    (("gengar", "purple"), ("bulbasaur", "green"), ("squirtle", "blue")),
    (("djinn", "mars"), ("djinn", "jupiter"), ("djinn", "mercury")),
    (("miku", "classic"), ("pikachu", "yellow"), ("djinn", "venus")),
    (("charmander", "orange"), ("vulpix", "orange"), ("miku", "classic")),
    (("riolu", "blue"), ("lucario", "blue"), ("djinn", "jupiter")),
    (("umbreon", "black"), ("espeon", "purple"), ("mimikyu", "yellow")),
    (("psyduck", "yellow"), ("rowlet", "brown"), ("miku", "classic")),
    (("kirby", "pink"), ("waddle-dee", "orange"), ("sonic", "blue")),
    (("tails", "orange"), ("knuckles", "red"), ("yoshi", "green")),
    (("mario", "red"), ("luigi", "green"), ("link", "green")),
    (("agumon", "orange"), ("gabumon", "blue"), ("miku", "classic")),
    (("miku", "retro"), ("miku", "shimeji"), ("miku", "classic")),
    (("fishbowl", "blue"), ("coral", "pink"), ("cupcake", "pink")),
    (("bun", "cream"), ("coral", "gray"), ("miku", "classic")),
)

DJINN_CHECK = r'''
    if (!strcmp(argv[1], "djinn-idle")) {
        unsigned checked = 0;
        for (unsigned v = 0; v < VARIANT_COUNT; v++) {
            if (strcmp(VARIANTS[v].species, "djinn")) continue;
            checked++;
            for (unsigned screen = 0; screen <= 1; screen++)
            for (unsigned scale = 1; scale <= 2; scale++) {
                Pet pet = {.variant=v, .action=0, .scale=scale,
                           .automatic=0, .screen=screen, .tilt=1};
                assert(petLoad(&pet) && pet.profile.speed > 0);
                pet.motion.x = 90;
                for (unsigned frame = 0; frame < 120; frame++) {
                    int tilt = frame < 20 ? 0 : frame < 70 ? 1 : -1;
                    assert(petUpdate(&pet, 0.05f, screen ? 400 : 320, tilt));
                    assert(pet.motion.x == 90 && pet.motion.y == 0);
                    assert(pet.motion.state == PET_IDLE && !pet.motion.tiltDriven);
                    assert(pet.motion.frame == 0 && pet.animation.frameCount == 1);
                }
                animationFree(&pet.animation);
            }
        }
        assert(checked == 4);
        return 0;
    }
'''

MIKU_CHECK = r'''
    if (!strcmp(argv[1], "miku-directions")) {
        unsigned checked = 0;
        static uint8_t right[400 * 240 * 3], left[400 * 240 * 3];
        for (unsigned v = 0; v < VARIANT_COUNT; v++) {
            if (strcmp(VARIANTS[v].species, "miku") && strcmp(VARIANTS[v].species, "djinn") && v < 114) continue;
            Pet candidate = {.variant=v, .scale=1};
            assert(petLoad(&candidate));
            bool stationary = candidate.profile.speed == 0;
            animationFree(&candidate.animation);
            if (stationary) continue;
            checked++;
            for (unsigned screen = 0; screen <= 1; screen++)
            for (unsigned scale = 1; scale <= 2; scale++) {
                Pet pet = {.variant=v, .scale=scale, .automatic=1, .screen=screen, .tilt=1};
                assert(petLoad(&pet));
                pet.motion.x = 130;
                float width = screen ? 400 : 320;
                assert(petUpdate(&pet, 0.05f, width, 0));
                float start = pet.motion.x;
                assert(petUpdate(&pet, 0.05f, width, 1));
                assert(pet.motion.x > start && pet.motion.direction == 1 && pet.motion.state == PET_RUN_RIGHT);
                start = pet.motion.x;
                assert(petUpdate(&pet, 0.05f, width, -1));
                assert(pet.motion.x < start && pet.motion.direction == -1 && pet.motion.state == PET_RUN_LEFT);
                assert(pet.currentAnimation == 2);
                pet.motion.x = 0;
                pet.motion.direction = 1;
                memset(right, 0, sizeof(right)); memset(left, 0, sizeof(left));
                petDraw(&pet, right, 240, 0);
                pet.motion.direction = -1;
                petDraw(&pet, left, 240, 0);
                unsigned drawnWidth = pet.animation.width * scale;
                for (unsigned x = 0; x < drawnWidth; x++)
                for (unsigned y = 0; y < 240; y++) {
                    unsigned r = (x * 240 + y) * 3;
                    unsigned l = ((drawnWidth - 1 - x) * 240 + y) * 3;
                    assert(!memcmp(right + r, left + l, 3));
                }
                animationFree(&pet.animation);
            }
        }
        assert(checked == 18);
        return 0;
    }
'''


def main():
    # Check the source orientation separately from the renderer: row 2 is
    # right-facing in SpriteCollab; row 6 caused backwards walking.
    pokemon = json.loads((ROOT / "assets/characters/sources.json").read_text())["pokemon"]
    for species in (entry["species"] for entry in pokemon):
        folder = ROOT / "assets/characters/source/pmd" / species
        xml = ET.parse(folder / "AnimData.xml").getroot()
        anim = next(a for a in xml.findall("Anims/Anim") if a.findtext("Name") == "Walk")
        width, height = int(anim.findtext("FrameWidth")), int(anim.findtext("FrameHeight"))
        sheet = Image.open(folder / "Walk-Anim.png").convert("RGBA")
        right = sheet.crop((0, 2 * height, width, 3 * height))
        left = sheet.crop((0, 6 * height, width, 7 * height))
        frames, _ = pmd_frames(folder, "Walk", xml)
        expected = right.crop(right.getbbox())
        assert frames[0][0].size == expected.size and frames[0][0].tobytes() == expected.tobytes(), species
        assert right.tobytes() != left.tobytes(), species

    catalogue = json.loads((ROOT / "assets/catalogue.json").read_text())["variants"]
    expected = {pair for group in GROUPS for pair in group}
    added = {(v["type"], v["color"]): v for v in catalogue if "family" in v}
    assert set(added) == expected and len(catalogue) == 132
    assert not any("family" in v for v in catalogue[:95]), "Original catalogue indices changed"
    for pair, variant in added.items():
        count = 0
        for animation in variant["animations"]:
            data = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
            magic, version, width, height, frames = struct.unpack_from("<4s4H", data)
            assert magic == b"P3DP" and version == 1 and max(width, height) <= 32
            assert frames == animation["frames"]
            assert len(data) == 12 + frames * 2 + frames * width * height * 4
            count += frames
        assert count <= 192, pair
        if pair[0] == "djinn":
            assert variant["behavior"]["speed"] > 0 and variant["movement_orientation"] == "right"
            assert [a["name"] for a in variant["animations"]] == ["idle", "walk", "walk_fast"]
            assert [a["label"] for a in variant["animations"]] == ["Idle", "Walk", "Run"]
            assert variant["animations"][0]["frames"] == 1
            for animation in variant["animations"]:
                packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
                width, height, frames = animation["width"], animation["height"], animation["frames"]
                start = 12 + frames * 2
                for frame in range(frames):
                    pixels = packed[start + frame * width * height * 4:start + (frame + 1) * width * height * 4]
                    assert Image.frombytes("RGBA", (width, height), pixels).getchannel("A").getbbox()[3] == height
        elif variant["family"] in ("Aquarium", "Kawaii food"):
            assert variant["behavior"] == {"starting_state": "sitIdle", "speed": 0,
                                            "transitions": {"sitIdle": ["sitIdle"]}}
            assert variant["movement_orientation"] == "front"
            assert len(variant["animations"]) == 1
            assert variant["animations"][0]["frames"] == (9 if pair[0] == "fishbowl" else 1)
        else:
            assert variant["behavior"]["speed"] > 0
            assert variant["movement_orientation"] == "right"
        if "source_format" in variant:
            assert [a["name"] for a in variant["animations"]] == ["idle", "walk", "walk_fast"]
            counts = [a["frames"] for a in variant["animations"]]
            if variant["source_format"].startswith("miku-"):
                assert counts == ([10, 8, 8] if pair[1] == "retro" else [1, 4, 4])
            else:
                assert counts == ([13, 13, 13] if variant["family"] == "Digimon" else [1, 2, 2])
            if variant["source_format"] == "super-mario-war-skin":
                for animation in variant["animations"]:
                    packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
                    start = 12 + animation["frames"] * 2
                    pixels = packed[start:]
                    assert not any(pixels[i:i+4] == b"\xff\x00\xff\xff" for i in range(0, len(pixels), 4))
        if pair == ("miku", "classic"):
            assert [a["frames"] for a in variant["animations"]] == [20, 3, 3]
            sheet = Image.open(ROOT / "assets/characters/source/miku/walk_right.png").convert("RGBA")
            expected_right = sheet.crop((0, 0, 64, 100)).crop((0, 36, 64, 100)).resize((32, 32), Image.Resampling.NEAREST)
            walk = next(a for a in variant["animations"] if a["name"] == "walk")
            packed = (ROOT / "romfs/pets" / walk["file"]).read_bytes()
            assert packed[18:18 + 32 * 32 * 4] == expected_right.tobytes()

    output = ROOT / "build/character-check"
    output.mkdir(exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix="pet3ds-characters-") as directory:
        temp = Path(directory)
        (temp / "romfs:").symlink_to(staged_romfs())
        sd = temp / "sdmc:"
        config = sd / "3ds/Pet3DS/pets.cfg"
        config.parent.mkdir(parents=True)
        source = temp / "check.c"
        source.write_text(HARNESS.replace('    const char *error = NULL;',
                                         '    const char *error = NULL;\n' + DJINN_CHECK + MIKU_CHECK, 1))
        binary = temp / "check"
        files = ["pets.c", "behavior.c", "home_options.c", "storage.c", "home_install.c"]
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-g", "-fsanitize=address,undefined",
                        "-I", str(ROOT / "include"), str(source),
                        *[str(ROOT / "source" / name) for name in files], "-o", str(binary)], check=True)
        subprocess.run([str(binary), "djinn-idle"], cwd=temp, check=True)
        subprocess.run([str(binary), "miku-directions"], cwd=temp, check=True)
        titles = {name: profile["title"] for name, profile in json.loads((ROOT / "assets/home-profiles.json").read_text()).items()}
        for region in ("USA", "EUR", "JPN"):
            for number, group in enumerate(GROUPS):
                config.write_text("PET3DS 3\n" + "".join(
                    f"{species} {color} idle {1 + i % 2} 1 {i % 2} 1\n"
                    for i, (species, color) in enumerate(group)))
                subprocess.run([str(binary), "roundtrip"], cwd=temp, check=True)
                operation = str(700 + len(rows))
                command = "apply" if region == "USA" else "regional-" + region.lower()
                subprocess.run([str(binary), command, operation], cwd=temp, check=True)
                package = output / region / f"group-{number + 1}"
                shutil.copytree(sd / "luma/titles" / titles[region], package, dirs_exist_ok=True)
                machine = Machine(package, region)
                assert machine.count == 3
                stationary = [i for i, profile in enumerate(machine.profiles) if profile.speed == 0]
                positions = {}
                animated = {i: set() for i in stationary}
                tilt_frames = 0
                for frame in range(120):
                    accel = 0 if frame < 20 else 300 if frame < 70 else -300
                    for screen in range(2):
                        machine.step(screen, accel=accel)
                        tilt_frames += sum(bool(machine.motion(i).tiltDriven) for i in range(3))
                        for i in stationary:
                            motion = machine.motion(i)
                            if not motion.initialized:
                                continue  # The other screen initializes on its first draw.
                            positions.setdefault(i, motion.x)
                            assert motion.x == positions[i] and motion.y == 0 and motion.state == 0 and not motion.tiltDriven, (region, number, i, frame)
                            animated[i].add(motion.frame)
                for i, frames in animated.items():
                    assert len(frames) > 1 if group[i][0] == "fishbowl" else len(frames) == 1
                assert machine.recalculations == 240
                assert (tilt_frames > 0) == (len(stationary) < 3), (region, number, tilt_frames)
                rows.append({"region": region, "pets": [f"{a}/{b}" for a, b in group],
                             "checks": ["production config save/load roundtrip", "installer", "two screens", "ARM drawing",
                                        "side-facing movement including Djinns", "bounds/UVs", "registers/stack", "BSS preservation"]})
    (output / "report.json").write_text(json.dumps({"status": "passed", "roster": len(added), "groups": rows}, indent=2) + "\n")
    print(f"All {len(added)} added variants passed: movement/decorations in app and USA/EUR/JPN HOME")


if __name__ == "__main__":
    main()
