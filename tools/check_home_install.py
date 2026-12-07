"""Exercise the real C installer, configuration migration and recovery on a local SD fixture."""

import hashlib
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_assets import ROOT
from native_formats import darc_entries, decompress_lz11, layout_sections, pane_section
from build_battery_support import ips_records, merge_ips
from stage_romfs import staged_romfs

HARNESS = r'''
#include "pets.h"
#include "catalogue.h"
#include "home_install.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
static int failActivation;
static int failBackupCleanup, failJournalClose;
int testRemove(const char *path) {
    if ((failBackupCleanup && strstr(path, "/obsolete.bin")) ||
        (failJournalClose && !strcmp(path, "sdmc:/3ds/Pet3DS/home-operation.bin"))) {
        errno = EACCES;
        return -1;
    }
    return remove(path);
}
int testRename(const char *source, const char *destination) {
    if (failActivation && !strcmp(source, "sdmc:/luma/titles/Pet3DS-stage")) {
        failActivation = 0;
        errno = EIO;
        return -1;
    }
    return rename(source, destination);
}
int main(int argc, char **argv) {
    assert(argc >= 2);
    failBackupCleanup = !strcmp(argv[1], "fail-backup-cleanup");
    failJournalClose = !strcmp(argv[1], "fail-journal-close");
    const char *error = NULL;
    if (!strcmp(argv[1], "roundtrip")) {
        Pet before[MAX_PETS]={0}, after[MAX_PETS]={0};
        unsigned count=0, reloaded=0;
        assert(configLoad(before,&count) && configSave(before,count) && configLoad(after,&reloaded));
        assert(count==reloaded);
        for(unsigned i=0;i<count;i++) {
            assert(before[i].variant==after[i].variant && before[i].action==after[i].action &&
                   before[i].scale==after[i].scale && before[i].automatic==after[i].automatic &&
                   before[i].screen==after[i].screen && before[i].tilt==after[i].tilt);
            animationFree(&before[i].animation);animationFree(&after[i].animation);
        }
        return 0;
    }
    if (!strcmp(argv[1], "restart-required")) { assert(homeRestartRequired()); return 0; }
    if (!strcmp(argv[1], "restart-clear")) { homeRestartCompleted(); assert(!homeRestartRequired()); return 0; }
    if (!strcmp(argv[1], "restart-not-required")) { assert(!homeRestartRequired()); return 0; }
    if (!strcmp(argv[1], "limit")) {
        Pet pets[MAX_PETS] = {0};
        unsigned count = 0;
        assert(MAX_PETS == 3);
        assert(!configSave(pets, MAX_PETS + 1));
        assert(homeApply(pets, MAX_PETS + 1, 0) != NULL);
        assert(!configLoad(pets, &count) && count == 0);
        return 0;
    }
    if (!strcmp(argv[1], "catalogue")) {
        for (unsigned v = 0; v < VARIANT_COUNT; v++) {
            for (unsigned a = 0; a < VARIANTS[v].animationCount; a++) {
                Pet pet = {.variant=v, .action=a, .scale=1, .automatic=0};
                assert(petLoad(&pet));
                assert(petUpdate(&pet, 0.1f, 320, 0));
                assert(pet.animation.width == pet.profile.width);
                assert(pet.animation.height == pet.profile.height);
                for (unsigned f = 0; f < pet.animation.frameCount; f++) {
                    unsigned cell = pet.profile.first[pet.profile.sprite[PET_IDLE]] + f;
                    assert((pet.durations[cell] & 255) * 10 == pet.animation.durations[f]);
                    assert((pet.durations[cell] >> 8) < pet.profile.atlasFrameCount);
                    PetBounds b = pet.bounds[cell];
                    unsigned left = pet.profile.width, top = pet.profile.height, right = 0, bottom = 0;
                    for (unsigned y = 0; y < pet.profile.height; y++) {
                        for (unsigned x = 0; x < pet.profile.width; x++) {
                            unsigned pixel = (f * pet.profile.height * pet.profile.width + y * pet.profile.width + x) * 4;
                            if (!pet.animation.pixels[pixel + 3]) continue;
                            if (x < left) left = x;
                            if (y < top) top = y;
                            if (x + 1 > right) right = x + 1;
                            if (y + 1 > bottom) bottom = y + 1;
                        }
                    }
                    if (right) assert(b.left == left && b.top == top && b.right == right && b.bottom == bottom);
                    for (unsigned scale = 1; scale <= 2; scale++) {
                        pet.profile.scale = scale;
                        for (unsigned screen = 0; screen < 2; screen++) {
                            float width = screen ? 400 : 320;
                            for (int direction = -1; direction <= 1; direction += 2) {
                                PetMotion m = {.direction = direction};
                                float l = direction < 0 ? pet.profile.width - b.right : b.left;
                                float r = direction < 0 ? pet.profile.width - b.left : b.right;
                                PetPosition p = motionPosition(&pet.profile, &m, &b, width);
                                assert(fabsf(p.x + l * scale) < 0.001f);
                                assert(fabsf(p.y + b.bottom * scale - 240) < 0.001f);
                                m.x = width - pet.profile.width * scale;
                                m.y = 240 - pet.profile.height * scale;
                                p = motionPosition(&pet.profile, &m, &b, width);
                                assert(fabsf(p.x + r * scale - width) < 0.001f);
                                assert(fabsf(p.y + b.top * scale) < 0.001f);
                            }
                        }
                    }
                }
                animationFree(&pet.animation);
            }
            Pet pet = {.variant=v, .action=0, .scale=2, .automatic=1};
            assert(petLoad(&pet));
            unsigned seen = 0;
            for (unsigned i = 0; i < 6000; i++) {
                motionStep(&pet.profile, pet.durations, &pet.motion, 0.1f, 320, 0);
                seen |= 1u << pet.motion.state;
                assert(pet.motion.x >= 0 && pet.motion.x <= 320 - pet.profile.width * 2);
                assert(pet.motion.y >= 0 && pet.motion.y <= 240 - pet.profile.height * 2);
                assert(pet.motion.frame < pet.profile.frames[pet.profile.sprite[pet.motion.state]]);
            }
            if (pet.profile.nextCount[PET_CLIMB]) {
                assert(seen & (1u << PET_CLIMB));
                assert(seen & (1u << PET_FALL));
                assert(seen & (1u << PET_LAND));
            } else assert(!(seen & (1u << PET_CLIMB)));
            if (pet.profile.frames[11]) {
                assert(seen & (1u << PET_GESTURE));
                assert(pet.profile.sprite[PET_GESTURE] == 11);
                assert(pet.profile.nextCount[PET_GESTURE] > 0);
            }
            if (pet.profile.speed > 0) {
                pet.profile.flags |= PET_TILT;
                for (unsigned scale = 1; scale <= 2; scale++) {
                    pet.profile.scale = scale;
                    for (unsigned screen = 0; screen < 2; screen++) {
                        float width = screen ? 400 : 320;
                        float limit = width - pet.profile.width * scale;
                        for (int side = -1; side <= 1; side += 2) {
                            for (unsigned seed = 0; seed < 16; seed++) {
                                PetMotion m = {.x = side < 0 ? 0 : limit, .random = seed, .initialized = 1,
                                    .state = side < 0 ? PET_RUN_LEFT : PET_RUN_RIGHT, .direction = side};
                                motionStep(&pet.profile, pet.durations, &m, 0.1f, width, side);
                                assert(m.blockedTilt == side && !m.tiltDriven);
                                assert(!(m.state >= PET_WALK_RIGHT && m.state <= PET_RUN_LEFT && m.direction == side));
                                int moved = 0;
                                for (unsigned frame = 0; frame < 1200; frame++) {
                                    motionStep(&pet.profile, pet.durations, &m, 0.1f, width, side);
                                    assert(m.x >= 0 && m.x <= limit);
                                    if (m.state >= PET_WALK_RIGHT && m.state <= PET_RUN_LEFT) {
                                        assert(!(m.x == 0 && m.direction < 0));
                                        assert(!(m.x == limit && m.direction > 0));
                                    }
                                    moved |= m.y > 0 || (side < 0 ? m.x > 0 : m.x < limit);
                                }
                                assert(moved && m.blockedTilt == side);
                                motionStep(&pet.profile, pet.durations, &m, 0.1f, width, 0);
                                assert(m.blockedTilt == 0);
                            }
                        }
                    }
                }
            }
            animationFree(&pet.animation);
        }
        printf("All %u variants, %u animation selections and species movement passed\n", VARIANT_COUNT,
               (unsigned)(sizeof(ANIMATIONS)/sizeof(ANIMATIONS[0])));
        return 0;
    }
    if (!strncmp(argv[1], "battery", 7) || !strncmp(argv[1], "regional", 8)) {
        HomeRegion region = strstr(argv[1], "eur") ? HOME_EUR : strstr(argv[1], "jpn") ? HOME_JPN :
                            strstr(argv[1], "kor") ? HOME_KOR : HOME_USA;
        Pet pets[MAX_PETS]={0};
        unsigned count=0;
        if (strstr(argv[1], "combined") || !strncmp(argv[1], "regional", 8)) assert(configLoad(pets,&count) && count);
        failActivation=strstr(argv[1], "fail") != NULL;
        error=homeApplyOptions(pets,count,strtoull(argv[2],NULL,10),region,strncmp(argv[1],"regional",8)!=0);
        for(unsigned i=0;i<count;i++) animationFree(&pets[i].animation);
    }
    else if (!strcmp(argv[1], "stock-eur")) error=homeRestoreRegion(strtoull(argv[2],NULL,10),HOME_EUR);
    else if (!strcmp(argv[1], "recover")) error = homeRecover();
    else if (!strcmp(argv[1], "restore")) error = homeRestore(strtoull(argv[2], NULL, 10));
    else {
        Pet pets[MAX_PETS] = {0};
        unsigned count = 0;
        assert(configLoad(pets, &count));
        if (!strcmp(argv[1], "legacy")) {
            assert(count == 1 && pets[0].automatic == 1 && pets[0].screen == 0);
            assert(configSave(pets, count));
            assert(configLoad(pets, &count));
        } else {
            failActivation = !strcmp(argv[1], "fail-activate");
            error = homeApply(pets, count, strtoull(argv[2], NULL, 10));
        }
        for (unsigned i=0; i < count; i++) animationFree(&pets[i].animation);
    }
    int expectedError = argc > 3 && !strcmp(argv[3], "error");
    if (failBackupCleanup) assert(!error && homeBackupCleanupPending());
    if (!strcmp(argv[1], "cleanup-retry")) assert(!error && !homeBackupCleanupPending());
    if (expectedError) assert(error);
    else if (error) {
        fprintf(stderr, "%s\n", error);
        return 1;
    }
    return 0;
}
'''


def files(archive):
    return {entry.name: archive[entry.offset:entry.offset + entry.size] for entry in darc_entries(archive)}


def journal(sd, number, restore=False, title="0004003000008F02"):
    destination = f"sdmc:/luma/backups/Pet3DS/{number}/{title}"
    (sd / "3ds/Pet3DS/home-operation.bin").write_bytes(
        struct.pack("<IIQ160s", 0x50334453, restore, number, destination.encode()))
    return sd / destination.removeprefix("sdmc:/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, help="Also generate a package for this saved configuration")
    args = parser.parse_args()
    output = ROOT / "build/native-check"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pet3ds-sd-") as temporary:
        temporary = Path(temporary)
        sd = temporary / "sdmc:"
        active = sd / "luma/titles/0004003000008F02"
        active.mkdir(parents=True)
        (active / "previous-mod.bin").write_bytes(b"previous HOME preserved")
        (sd / "3ds/Pet3DS").mkdir(parents=True)
        shutil.copytree(staged_romfs(), temporary / "romfs:")
        source = temporary / "check.c"
        source.write_text(HARNESS)
        compiler = shutil.which("cc")
        flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-g", "-fsanitize=address,undefined", "-I", str(ROOT / "include")]
        installer = temporary / "installer.o"
        subprocess.run([compiler, *flags, "-Drename=testRename", "-Dremove=testRemove", "-c", str(ROOT / "source/home_install.c"), "-o", str(installer)], check=True)
        binary = temporary / "check"
        subprocess.run([compiler, *flags, str(source), str(ROOT / "source/pets.c"),
                        str(ROOT / "source/behavior.c"), str(ROOT / "source/home_options.c"), str(ROOT / "source/storage.c"), str(installer), "-o", str(binary)], check=True)
        def run(*arguments):
            subprocess.run([str(binary), *map(str, arguments)], cwd=temporary, check=True)
        run("catalogue")
        config = sd / "3ds/Pet3DS/pets.cfg"
        config.write_text("PET3DS 3\n" + "cat black walk 1 1 0 1\n" * 4)
        run("limit")
        config.write_text("PET3DS 1\ncat black walk 2\n")
        run("legacy")
        assert config.read_text().startswith("PET3DS 3\n")
        choices = [("cat", "black"), ("squirrel", "gray"), ("totoro", "gray"), ("dog", "brown"),
                   ("horse", "brown"), ("panda", "brown"), ("bunny", "gray"), ("frog", "green")]
        config.write_text("PET3DS 2\n" + "".join(
            f"{species} {color} walk {1 + i % 2} 1 {i % 2}\n" for i, (species, color) in enumerate(choices[:3])))
        run("apply", 101)
        assert (sd / "luma/backups/Pet3DS/101/0004003000008F02/previous-mod.bin").read_bytes() == b"previous HOME preserved"
        assert not (sd / "3ds/Pet3DS/home-operation.bin").exists()
        patch = (active / "code.ips").read_bytes()
        launcher = (active / "romfs/launcher_LZ.bin").read_bytes()
        (output / "code.ips").write_bytes(patch)
        (output / "launcher_LZ.bin").write_bytes(launcher)
        run("restart-required");run("restart-clear")
        original_config = config.read_text()
        config.write_text(args.selection.read_text() if args.selection else
            "PET3DS 3\nfishbowl blue idle 2 1 1 1\ncoral gray idle 2 1 1 1\nbunny gray idle 2 1 0 1\n")
        run("apply", 1001)
        assert not (sd / "luma/backups/Pet3DS/101").exists(), "Old successful backup accumulated"
        assert (active / "code.ips").read_bytes() == patch, "Pet choices changed executable patch"
        assert (active / "romfs/launcher_LZ.bin").read_bytes() != launcher
        run("restart-not-required")
        shutil.copytree(active, ROOT / "build/native-reload-check", dirs_exist_ok=True)
        config.write_text(original_config);run("apply", 1002);run("restart-not-required")
        original = files(decompress_lz11((ROOT / "assets/home-original/launcher_LZ.bin").read_bytes()))
        rebuilt = files(decompress_lz11(launcher))
        changed = [name for name in original if original[name] != rebuilt[name]]
        assert sorted(changed) == ["blyt/LncBase_U_00.bclyt", "blyt/LncBtmBtn_02.bclyt"]
        for name in changed:
            before, after = layout_sections(original[name]), layout_sections(rebuilt[name])
            for kind, data in before:
                if kind in ("pan1", "pic1", "txt1", "wnd1", "bnd1"):
                    pane = data[12:28].split(b"\0")[0].decode()
                    assert pane_section(before, pane) == pane_section(after, pane), pane
        for name, screen in (("blyt/LncBase_U_00.bclyt", 1), ("blyt/LncBtmBtn_02.bclyt", 0)):
            sections = layout_sections(rebuilt[name])
            for i in range(3):
                pane = pane_section(sections, f"N_Pet{i}")
                assert bool(pane[8] & 1) == (i % 2 == screen)
            texture_list = next(data for kind, data in sections if kind == "txl1")
            textures = struct.unpack_from("<I", texture_list, 8)[0]
            for index in range(textures):
                offset = 12 + struct.unpack_from("<I", texture_list, 12 + index * 4)[0]
                texture_name = texture_list[offset:texture_list.index(0, offset)].decode()
                if texture_name.startswith("PetAtlas"):
                    slot = int(texture_name[8])
                    assert slot % 2 == screen, "A screen loads another screen's pet texture"
            runtime = next(data for kind, data in sections if kind == "usd1")
            assert len(runtime) == 4320 and struct.unpack_from("<I", runtime, 16)[0] == 28
            assert any(runtime[40 + 92:]), "Animation durations were not initialized"
            assert struct.unpack_from("<II", runtime, 40 + 3572) == (0x50334453, 3)
        for i in range(3):
            assert rebuilt[f"timg/PetAtlas{i}.bclim"][-40:-36] == b"CLIM"
            assert rebuilt[f"timg/PetAtlas{i}.bclim"][-8] == 7
        assert len(launcher) < len(decompress_lz11(launcher)) / 2
        previous_hash = hashlib.sha256(patch).hexdigest()
        run("fail-activate", 102, "error")
        assert (sd / "luma/backups/Pet3DS/1002/0004003000008F02/code.ips").exists(), "Failed Apply pruned the previous backup"
        assert hashlib.sha256((active / "code.ips").read_bytes()).hexdigest() == previous_hash
        run("recover")
        assert not (sd / "luma/titles/Pet3DS-stage").exists()
        texture = temporary / "romfs:/native/cat_black.p3t"
        preserved = texture.read_bytes()
        texture.write_bytes(b"P3TX" + struct.pack("<I", 1024) + b"bad")
        run("apply", 103, "error")
        assert (sd / "luma/backups/Pet3DS/1002/0004003000008F02/code.ips").exists()
        assert hashlib.sha256((active / "code.ips").read_bytes()).hexdigest() == previous_hash
        texture.write_bytes(preserved)
        run("apply", 104)
        assert (sd / "luma/backups/Pet3DS/104/0004003000008F02/code.ips").read_bytes() == patch
        for old in (1002, 102, 103):
            assert not (sd / f"luma/backups/Pet3DS/{old}").exists(), "Old or empty operation folder accumulated"
        run("restore", 105)
        assert not (sd / "luma/backups/Pet3DS/104").exists()
        assert (sd / "luma/backups/Pet3DS/105/0004003000008F02/code.ips").exists()
        assert not active.exists()
        backup = journal(sd, 201)
        backup.mkdir(parents=True)
        (backup / "old.bin").write_bytes(b"rollback")
        run("recover")
        assert (active / "old.bin").read_bytes() == b"rollback"
        assert (sd / "luma/backups/Pet3DS/105/0004003000008F02/code.ips").exists(), "Rollback recovery pruned old backups"
        backup = journal(sd, 202)
        backup.mkdir(parents=True)
        (active / "PET3DS.id").write_bytes(struct.pack("<Q", 202))
        run("recover")
        assert active.exists() and backup.exists()
        assert not (sd / "luma/backups/Pet3DS/105").exists()
        backup = journal(sd, 203, restore=True)
        backup.parent.mkdir(parents=True)
        run("recover")
        assert not active.exists() and backup.exists()
        assert not (sd / "luma/backups/Pet3DS/202").exists()
        run("battery-usa", 401)
        assert not (active / "romfs/launcher_LZ.bin").exists()
        upstream = ROOT / "romfs/home/battery/USA"
        assert (active / "code.ips").read_bytes() == (upstream / "code.ips").read_bytes()
        assert (active / "exheader.bin").read_bytes() == (upstream / "exheader.bin").read_bytes()
        run("battery-combined", 402)
        combined = (active / "code.ips").read_bytes()
        expected = merge_ips(patch, (upstream / "code.ips").read_bytes())
        assert sorted(ips_records(combined)) == sorted(ips_records(expected))
        assert struct.unpack_from("<I", (active / "exheader.bin").read_bytes(), 0x18)[0] == 0x206000
        assert (active / "romfs/launcher_LZ.bin").read_bytes() == launcher
        package = ROOT / "build/native-battery-check"
        shutil.copytree(active, package, dirs_exist_ok=True)
        for region, title in (("EUR", "0004003000009802"), ("JPN", "0004003000008202")):
            target = sd / "luma/titles" / title
            target.mkdir(parents=True)
            (target / "previous.bin").write_bytes(region.encode())
            number = 403 if region == "EUR" else 404
            run("battery-" + region.lower(), number)
            assert (sd / f"luma/backups/Pet3DS/{number}" / title / "previous.bin").read_bytes() == region.encode()
            source = ROOT / "romfs/home/battery" / region
            for name in ("code.ips", "exheader.bin", "romfs/hud_LZ.bin", "romfs/font/Hud_JP.bcfnt"):
                assert (target / name).read_bytes() == (source / name).read_bytes()
            assert not (target / "romfs/launcher_LZ.bin").exists()
            assert (active / "code.ips").read_bytes() == combined
        eur = sd / "luma/titles/0004003000009802"
        eur_patch = (eur / "code.ips").read_bytes()
        run("battery-fail-eur", 405, "error")
        assert (eur / "code.ips").read_bytes() == eur_patch
        run("recover")
        header = temporary / "romfs:/home/battery/EUR/exheader.bin"
        preserved = header.read_bytes()
        header.write_bytes(preserved[:0x200] + bytes(8) + preserved[0x208:])
        run("battery-eur", 406, "error")
        assert (eur / "code.ips").read_bytes() == eur_patch
        header.write_bytes(preserved)
        run("battery-kor", 407, "error")
        assert not (sd / "luma/titles/000400300000A902").exists()
        run("stock-eur", 408)
        assert not eur.exists() and (active / "code.ips").read_bytes() == combined
        backup = journal(sd, 409, title="0004003000009802")
        backup.mkdir(parents=True)
        (backup / "previous.bin").write_bytes(b"EUR recovery")
        run("recover")
        assert (eur / "previous.bin").read_bytes() == b"EUR recovery"
        assert (active / "code.ips").read_bytes() == combined
        for region, title, number in (("EUR", "0004003000009802", 411), ("JPN", "0004003000008202", 412)):
            run("regional-" + region.lower(), number)
            target = sd / "luma/titles" / title
            assert (target / "romfs/launcher_LZ.bin").read_bytes() == launcher
            assert not (target / "exheader.bin").exists()
            expected = ips_records((ROOT / f"romfs/home/{region}/native.ips").read_bytes())
            actual = ips_records((target / "code.ips").read_bytes())
            assert actual == expected
            shutil.copytree(target, ROOT / f"build/native-check-{region}", dirs_exist_ok=True)
        run("battery-combined-jpn", 413)
        jpn = sd / "luma/titles/0004003000008202"
        shutil.copytree(jpn, ROOT / "build/native-battery-check-JPN", dirs_exist_ok=True)
        before = (eur / "code.ips").read_bytes()
        run("battery-combined-eur", 414, "error")
        assert (eur / "code.ips").read_bytes() == before
        (sd / "3ds/Pet3DS/home-operation.bin").write_bytes(b"damaged journal")
        backup_root = sd / "luma/backups/Pet3DS"
        retained = sorted(str(p.relative_to(backup_root)) for p in backup_root.rglob("*"))
        run("recover", 0, "error")
        assert (sd / "3ds/Pet3DS/home-operation.bin").exists()
        assert sorted(str(p.relative_to(backup_root)) for p in backup_root.rglob("*")) == retained
        (sd / "3ds/Pet3DS/home-operation.bin").unlink()

        # Keep only one per region, including separate regions in the same operation.
        usa_title, eur_title, jpn_title = "0004003000008F02", "0004003000009802", "0004003000008202"
        def seed(parent, title=usa_title, filename="old.bin"):
            path = backup_root / str(parent) / title
            path.mkdir(parents=True, exist_ok=True)
            (path / filename).write_bytes(b"retention fixture")
            return path
        for title in (usa_title, eur_title, jpn_title):
            seed(500, title)
        seed(501, filename="obsolete.bin")
        outside = temporary / "unrelated"
        outside.mkdir()
        (outside / "keep.bin").write_bytes(b"never delete outside the backup")
        seed(502)
        (backup_root / "502" / usa_title / "link").symlink_to(outside, target_is_directory=True)
        (backup_root / "9999").symlink_to(outside, target_is_directory=True)
        for parent in ("manual", "0001", "18446744073709551616"):
            seed(parent)
        seed(499)
        (backup_root / "499" / "manual-note.txt").write_bytes(b"keep unknown files")
        run("fail-backup-cleanup", 600)
        assert (backup_root / "600" / usa_title / "code.ips").exists()
        assert (backup_root / "501" / usa_title / "obsolete.bin").exists()
        assert not (backup_root / "500" / usa_title).exists()
        for title in (eur_title, jpn_title):
            assert (backup_root / "500" / title / "old.bin").exists(), "Another region lost its newest backup"
        assert (outside / "keep.bin").read_bytes() == b"never delete outside the backup"
        assert not (backup_root / "502").exists()
        assert (backup_root / "499" / "manual-note.txt").read_bytes() == b"keep unknown files"
        for parent in ("manual", "0001", "18446744073709551616"):
            assert (backup_root / parent / usa_title / "old.bin").exists()
        run("cleanup-retry", 601)
        assert not (backup_root / "501").exists() and not (backup_root / "600").exists()
        assert (backup_root / "601" / usa_title / "code.ips").exists()
        for title, expected in ((usa_title, "601"), (eur_title, "500"), (jpn_title, "500")):
            copies = [p.name for p in backup_root.iterdir() if not p.is_symlink() and
                      p.name.isdecimal() and str(int(p.name)) == p.name and int(p.name) <= 2**64 - 1 and
                      (p / title).is_dir()]
            assert copies == [expected], (title, copies)
        # Closing the journal must precede cleanup, including completed recovery.
        run("fail-journal-close", 602, "error")
        assert (backup_root / "601" / usa_title / "code.ips").exists()
        assert (backup_root / "602" / usa_title / "code.ips").exists()
        assert (sd / "3ds/Pet3DS/home-operation.bin").exists()
        run("recover")
        assert not (backup_root / "601").exists()
        assert (backup_root / "602" / usa_title / "code.ips").exists()
        backup = journal(sd, 603)
        backup.mkdir(parents=True)
        (backup / "old.bin").write_bytes(b"pending")
        run("recover", 0, "error")
        assert backup.exists() and (backup_root / "602" / usa_title / "code.ips").exists()
        (active / "PET3DS.id").write_bytes(struct.pack("<Q", 603))
        run("recover")
        assert backup.exists() and not (backup_root / "602").exists()
        # Both active and backup during Stock recovery are ambiguous: keep both.
        backup = journal(sd, 604, restore=True)
        backup.mkdir(parents=True)
        (backup / "old.bin").write_bytes(b"review restoration")
        run("recover", 0, "error")
        assert active.exists() and backup.exists() and (backup_root / "603").exists()
        assert (sd / "3ds/Pet3DS/home-operation.bin").exists()
        (sd / "3ds/Pet3DS/home-operation.bin").unlink()
        # A completed first installation can have no newly moved backup.
        journal(sd, 605)
        (active / "PET3DS.id").write_bytes(struct.pack("<Q", 605))
        run("recover")
        assert (backup_root / "604" / usa_title / "old.bin").exists()
        assert not (backup_root / "603").exists()
        if args.selection:
            config.write_text(args.selection.read_text())
            run("apply", 301)
            selected = ROOT / "build/crash-diagnostics/fixed-selection"
            selected.mkdir(parents=True, exist_ok=True)
            for name in ("code.ips", "romfs/launcher_LZ.bin", "PET-CREDITS.txt", "PET3DS.id"):
                target = selected / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(active / name, target)
            print(f"Selection package generated in {selected}")
        catalogue = json.loads((ROOT / "assets/catalogue.json").read_text())["variants"]
        report = {"status": "passed", "checks": [f"{sum(len(v['animations']) for v in catalogue)} animation selections", f"{len(catalogue)} species profiles",
                   "natural climbing", "legacy configuration migration", "three pets on two screens",
                   "stock pane preservation", "backup", "failed activation rollback", "corrupt texture rejection",
                   "reapply", "stock restore", "interrupted operation recovery", "invalid journal rejection",
                   "one latest backup per region", "cleanup failure and retry", "pending journal blocks pruning",
                   "unknown folders and symlink targets preserved"],
                  "package_sha256": {"code.ips": hashlib.sha256(patch).hexdigest(),
                                      "launcher_LZ.bin": hashlib.sha256(launcher).hexdigest()}}
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print("C installer, generated resources, migration, backups and recovery passed with sanitizers")


if __name__ == "__main__":
    main()
