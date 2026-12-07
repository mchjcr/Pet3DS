"""Swap only layout resources in a running ARM engine and verify new profiles."""
from pathlib import Path
import struct
import json
from build_assets import ROOT
from build_home_support import Profile
from check_home_native import Machine, SETTINGS
from native_formats import decompress_lz11, darc_entries, layout_sections, section_for


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path)
    args = parser.parse_args()
    selected = ROOT / "build/native-reload-check"
    machine = Machine(args.package)
    for _ in range(20):
        machine.step(0);machine.step(1)
    code = bytes(machine.uc.mem_read(machine.engine, 0x306000 - machine.engine))
    old_settings = bytes(machine.uc.mem_read(SETTINGS, 708))
    archive = decompress_lz11((selected / "romfs/launcher_LZ.bin").read_bytes())
    files = {e.name: archive[e.offset:e.offset + e.size] for e in darc_entries(archive)}
    for screen, name in enumerate(("blyt/LncBtmBtn_02.bclyt", "blyt/LncBase_U_00.bclyt")):
        usd = section_for(layout_sections(files[name]), "usd1")
        assert len(usd) == 4320
        machine.uc.mem_write(machine.runtime[screen] - 40, bytes(usd))
    machine.count = machine.get(machine.runtime[0] + 3572 + 4)
    machine.profiles = [Profile.from_buffer_copy(bytes(machine.uc.mem_read(machine.runtime[0] + 3572 + 8 + i * 232, 232))) for i in range(machine.count)]
    fresh = Machine(selected)
    machine.tick = fresh.tick
    for _ in range(300):
        for screen in range(2):
            machine.step(screen);fresh.step(screen)
        for i in range(machine.count):
            assert bytes(machine.motion(i)) == bytes(fresh.motion(i))
            for screen in [int(bool(machine.profiles[i].flags & 2))]:
                old = machine.panes[(machine.layouts[screen], f"N_Pet{i}")]
                new = fresh.panes[(fresh.layouts[screen], f"N_Pet{i}")]
                assert bytes(machine.uc.mem_read(old + 0x28, 8)) == bytes(fresh.uc.mem_read(new + 0x28, 8))
                assert bytes(machine.uc.mem_read(old + 0x400, 32)) == bytes(fresh.uc.mem_read(new + 0x400, 32))
    assert bytes(machine.uc.mem_read(machine.engine, 0x306000 - machine.engine)) == code
    assert bytes(machine.uc.mem_read(SETTINGS, 708)) == old_settings
    # A legacy resource must return before reading its absent profile extension.
    for screen in range(2):
        before = bytes(machine.uc.mem_read(machine.runtime[screen], 4280))
        machine.put(machine.runtime[screen] - 36, 3612)
        machine.step(screen)
        assert bytes(machine.uc.mem_read(machine.runtime[screen], 4280)) == before
    report = {"status":"passed", "checks":["New pet profiles and geometry applied by resource-only reload", "Loaded executable and old settings unchanged", "UV/positions match fresh launch", "Legacy resource rejected before profile extension read"]}
    (ROOT / "build/home-resource-reload-validation.json").write_text(json.dumps(report,indent=2)+'\n')
    print("ARM resource-only reload: new profiles, UV/positions, unchanged executable and legacy ABI guard passed")


if __name__ == "__main__":
    main()
