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
    (("doki-doki-rpg", "monika"), ("doki-doki-rpg", "sayori"), ("miku", "classic")),
    (("doki-doki-rpg", "natsuki"), ("doki-doki-rpg", "yuri"), ("miku", "classic")),
    (("doki-doki-rpg", "mc"), ("hinata", "last"), ("sailor-moon", "transformed")),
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
        assert(checked == 25);
        return 0;
    }
'''

PIXEL_CHECK = r'''
    if (!strcmp(argv[1], "pixel-packs")) {
        unsigned checked = 0;
        for (unsigned v = 0; v < VARIANT_COUNT; v++) {
            bool doki = !strcmp(VARIANTS[v].species, "doki-doki-rpg");
            bool walkers = !strcmp(VARIANTS[v].species, "hinata") || !strcmp(VARIANTS[v].species, "sailor-moon");
            if (!doki && !walkers) continue;
            checked++;
            assert(VARIANTS[v].animationCount == (doki ? 12 : 5));
            for (unsigned screen = 0; screen <= 1; screen++)
            for (unsigned scale = 1; scale <= 2; scale++)
            for (unsigned action = 0; action < VARIANTS[v].animationCount; action++) {
                Pet pet = {.variant=v, .action=action, .scale=scale,
                           .automatic=0, .screen=screen, .tilt=1};
                assert(petLoad(&pet) && pet.profile.speed > 0 && !pet.profile.nextCount[PET_CLIMB]);
                pet.motion.x = 90;
                for (unsigned frame = 0; frame < 180; frame++) {
                    assert(petUpdate(&pet, 0.05f, screen ? 400 : 320, frame % 2 ? 1 : -1));
                    assert(pet.motion.x == 90 && pet.motion.y == 0);
                    assert(pet.currentAnimation == action && !pet.motion.tiltDriven);
                    assert(pet.motion.frame < pet.animation.frameCount);
                }
                animationFree(&pet.animation);
            }
        }
        assert(checked == 7);
        Pet pets[MAX_PETS] = {0};
        unsigned count = 0;
        FILE *file = fopen("sdmc:/3ds/Pet3DS/pets.cfg", "w");
        assert(file);
        fputs("PET3DS 3\nmiku 8bit walk 1 1 0 1\ndoki-doki monika idle 1 1 0 1\n"
              "doki-doki-rpg yuri lie 2 0 1 0\n", file);
        assert(!fclose(file));
        assert(configLoad(pets, &count) && count == 1);
        assert(!strcmp(VARIANTS[pets[0].variant].species, "doki-doki-rpg"));
        assert(!strcmp(VARIANTS[pets[0].variant].color, "yuri"));
        assert(pets[0].scale == 2 && !pets[0].automatic && pets[0].screen == 1 && !pets[0].tilt);
        assert(!strcmp(ANIMATIONS[VARIANTS[pets[0].variant].firstAnimation + pets[0].action].name, "lie"));
        assert(configSave(pets, count));
        animationFree(&pets[0].animation);
        file = fopen("sdmc:/3ds/Pet3DS/pets.cfg", "w");
        assert(file);
        fputs("PET3DS 3\nmiku 8bit idle 1 1 0 1\ndoki-doki sayori idle 1 1 0 1\n", file);
        assert(!fclose(file));
        count = 0;
        assert(configLoad(pets, &count) && count == 0);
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
    assert set(added) == expected and len(catalogue) == 139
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
        if variant.get("source_format") == "ddlc-rpg":
            counts = [a["frames"] for a in variant["animations"]]
            assert len(counts) == 12
            assert counts[:3] == [1, 4, 4]
            assert variant["movement_orientation"] == "right"
            assert "climbWallLeft" not in variant["behavior"]["transitions"]
            for animation in variant["animations"]:
                assert len(animation["source_rects"]) == animation["frames"]
                assert all(duration > 0 and duration % 10 == 0 for duration in animation["duration_ms"])
                if pair[0] == "doki-doki-rpg":
                    packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
                    start = 12 + animation["frames"] * 2
                    for frame in range(animation["frames"]):
                        image = Image.frombytes("RGBA", (32, 32), packed[start+frame*4096:start+(frame+1)*4096])
                        assert image.getchannel("A").getbbox()[3] == 32, (pair, animation["name"])
        elif variant.get("source_format") == "rpg-walk-sheet":
            assert [a["name"] for a in variant["animations"]] == ["idle", "walk", "walk_fast", "stand", "swipe"]
            assert [a["frames"] for a in variant["animations"]] == [1, 4, 4, 4, 4]
            assert "climbWallLeft" not in variant["behavior"]["transitions"]
            for animation in variant["animations"]:
                data = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
                start = 12 + animation["frames"] * 2
                for frame in range(animation["frames"]):
                    image = Image.frombytes("RGBA", (32, 32), data[start+frame*4096:start+(frame+1)*4096])
                    assert image.getchannel("A").getbbox()[3] == 32
                    assert image.getpixel((31, 0))[3] == 0
                    if pair[0] == "sailor-moon":
                        assert not any(pixel == (120, 195, 128, 255) for pixel in image.get_flattened_data()), "Enclosed background remains"
                        source = Image.open(ROOT / "assets/characters/source" / animation["source"]).convert("RGBA")
                        original = source.crop(tuple(animation["source_rects"][frame]))
                        whites = lambda picture: sum(pixel == (255, 255, 255, 255) for pixel in picture.get_flattened_data())
                        assert whites(image) == whites(original), "Costume whites lost"
        elif "source_format" in variant and variant["family"] != "Doki Doki":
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
                                         '    const char *error = NULL;\n' + DJINN_CHECK + MIKU_CHECK + PIXEL_CHECK, 1))
        binary = temp / "check"
        files = ["pets.c", "behavior.c", "home_options.c", "storage.c", "home_install.c"]
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-g", "-fsanitize=address,undefined",
                        "-I", str(ROOT / "include"), str(source),
                        *[str(ROOT / "source" / name) for name in files], "-o", str(binary)], check=True)
        subprocess.run([str(binary), "djinn-idle"], cwd=temp, check=True)
        subprocess.run([str(binary), "miku-directions"], cwd=temp, check=True)
        subprocess.run([str(binary), "pixel-packs"], cwd=temp, check=True)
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
                assert (package / "PET-CREDITS.txt").read_bytes() == (staged_romfs() / "home/PET-CREDITS.txt").read_bytes()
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
