"""Run the installed multi-pet package in ARM with native layout and HID fixtures."""

import ctypes
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
    UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
    UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
    UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,
    UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_D0,
)

from build_assets import ROOT
from build_home_support import Profile
from native_formats import decompress_lz11, darc_entries, layout_sections, section_for

REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
             UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
             UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12)
SETTINGS, DRAW, RESUME = 0x329600, 0x266BFC, 0x266C00
BSS_START, BSS_END = 0x3410D4, 0x3827F0
HEAP, HID, STACK = 0x18000000, 0x10000000, 0x2000F000
HZ = 268123480


class Motion(ctypes.LittleEndianStructure):
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float),
                ("stateTime", ctypes.c_float), ("frameTime", ctypes.c_float),
                ("random", ctypes.c_uint32), ("state", ctypes.c_uint16), ("frame", ctypes.c_uint16),
                ("direction", ctypes.c_int8), ("initialized", ctypes.c_uint8),
                ("blockedTilt", ctypes.c_int8), ("tiltDriven", ctypes.c_uint8)]


class Machine:
    def __init__(self, package=None, region="USA"):
        package = package or ROOT / "build/native-check"
        profile = json.loads((ROOT / "assets/home-profiles.json").read_text())[region]
        self.draw = int(profile["draw"], 16)
        self.resume_address = self.draw + 4
        self.engine = int(profile["engine"], 16)
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.uc.mem_map(0x100000, 0x300000)
        original = ROOT / "assets/home-original"
        self.uc.mem_write(0x100000, ((original if region == "USA" else original / region) / "code.bin").read_bytes())
        patch = (package / "code.ips").read_bytes()
        assert patch[:5] == b"PATCH" and patch[-3:] == b"EOF"
        position = 5
        while position < len(patch) - 3:
            offset = int.from_bytes(patch[position:position + 3], "big")
            size = int.from_bytes(patch[position + 3:position + 5], "big")
            assert size > 0
            assert not (0x100000 + offset < BSS_END and 0x100000 + offset + size > BSS_START), "Patch overwrites HOME BSS"
            position += 5
            self.uc.mem_write(0x100000 + offset, patch[position:position + size])
            position += size
        assert position == len(patch) - 3
        # Execute Nintendo's startup clear routine before initializing resources.
        self.uc.reg_write(UC_ARM_REG_LR, 0x400000)
        self.uc.emu_start(0x100024, 0x400000, count=500000)
        assert bytes(self.uc.mem_read(BSS_START, BSS_END - BSS_START)) == bytes(BSS_END - BSS_START)
        self.uc.mem_write(0x341100, bytes([0x5A]) * 3356)
        self.bss = bytes(self.uc.mem_read(BSS_START, BSS_END - BSS_START))
        self.uc.mem_map(HEAP, 0x20000)
        self.uc.mem_map(HID, 0x1000)
        self.uc.mem_map(0x20000000, 0x10000)
        self.uc.reg_write(UC_ARM_REG_C1_C0_2, 0xF00000)
        self.uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.layouts = [HEAP + 0x1000, HEAP + 0x2000]
        self.scene, controller = HEAP + 0x3000, HEAP + 0x4000
        self.put(0x32E828, self.scene)
        self.put(self.scene + 0xAB0, controller)
        self.put(controller + 8, self.layouts[0])
        self.put(self.layouts[1] + 0x54, 1)
        self.put(self.layouts[1] + 0x58, 499)
        self.panes = {}
        self.runtime = []
        launcher = package / "launcher_LZ.bin"
        if not launcher.exists(): launcher = package / "romfs/launcher_LZ.bin"
        archive = decompress_lz11(launcher.read_bytes())
        resources = {entry.name: archive[entry.offset:entry.offset + entry.size] for entry in darc_entries(archive)}
        assert "timg/PetBall.bclim" not in resources
        for screen, layout in enumerate(self.layouts):
            self.uc.mem_write(layout + 0x60, b"\1")
            self.put(layout + 0x38, HEAP + 0x5000 + screen * 0x200)
            self.put(layout + 0x48, HEAP + 0x5400 + screen * 0x200)
            for index in range(3):
                root = HEAP + 0x6000 + screen * 0x8000 + index * 0x600
                picture, uv = root + 0x200, root + 0x400
                self.panes[(layout, f"N_Pet{index}")] = root
                self.put(root + 0x14, picture + 4)
                self.put(picture + 0x150, uv)
            filename = "blyt/LncBase_U_00.bclyt" if screen else "blyt/LncBtmBtn_02.bclyt"
            assert b"P_PetBall" not in resources[filename]
            usd = section_for(layout_sections(resources[filename]), "usd1")
            assert usd[:4] == b"usd1" and len(usd) == 4320
            runtimePane = HEAP + 0x12000 + screen * 0x3000
            userData = runtimePane + 0x200
            self.panes[(layout, "N_PetRuntime")] = runtimePane
            self.put(runtimePane + 0xB0, userData)
            self.uc.mem_write(userData, bytes(usd))
            self.runtime.append(userData + 40)
            root = self.get(layout + 0x38)
            self.initializePane(root, "RootPane")
            children = []
            for i in range(3):
                parent = self.panes[(layout, f"N_Pet{i}")]
                picture = parent + 0x200
                self.initializePane(parent, f"N_Pet{i}")
                self.initializePane(picture, f"P_Pet{i}")
                self.children(parent, [picture])
                children.append(parent)
            self.initializePane(runtimePane, "N_PetRuntime")
            self.children(root, children + [runtimePane])
        self.tick = 100000000
        self.count = self.get(self.runtime[0] + 3572 + 4)
        self.profiles = [Profile.from_buffer_copy(bytes(self.uc.mem_read(self.runtime[0] + 3572 + 8 + i * 232, 232))) for i in range(self.count)]
        # Former code-patched settings must never be used by the v2 engine.
        self.uc.mem_write(SETTINGS, bytes([0xA5]) * 708)
        self.code = bytes(self.uc.mem_read(self.engine, 0x306000 - self.engine))
        self.readonly = bytes(self.uc.mem_read(SETTINGS, 2560))
        self.recalculations = 0
        self.enables = []
        for function, key in ((self.enable, "enable_tilt"), (self.find, "find_pane"), (self.calculate, "calculate")):
            address = int(profile[key], 16)
            self.uc.hook_add(UC_HOOK_CODE, function, begin=address, end=address)
        self.uc.hook_add(UC_HOOK_CODE, self.resume, begin=self.resume_address, end=self.resume_address)
        self.uc.hook_add(UC_HOOK_INTR, self.interrupt)

    def put(self, address, value):
        self.uc.mem_write(address, struct.pack("<I", value))

    def initializePane(self, address, name):
        self.put(address, 0x320278)
        self.uc.mem_write(address + 0xB8, name.encode().ljust(16, b"\0"))
        self.children(address, [])

    def children(self, parent, children):
        head = parent + 0x14
        self.put(parent + 0x10, len(children))
        self.put(head, children[0] + 4 if children else head)
        self.put(head + 4, children[-1] + 4 if children else head)
        for i, child in enumerate(children):
            self.put(child + 4, children[i + 1] + 4 if i + 1 < len(children) else head)
            self.put(child + 8, children[i - 1] + 4 if i else head)
            self.put(child + 12, parent)

    def get(self, address):
        return struct.unpack("<I", bytes(self.uc.mem_read(address, 4)))[0]

    def find(self, uc, address, size, data):
        assert uc.reg_read(UC_ARM_REG_SP) % 8 == 0
        # Continue through HOME's real virtual recursive pane lookup.

    def enable(self, uc, address, size, data):
        assert uc.reg_read(UC_ARM_REG_SP) % 8 == 0
        self.enables.append((self.screen, self.tick))
        uc.reg_write(UC_ARM_REG_R0, 0)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def calculate(self, uc, address, size, data):
        assert uc.reg_read(UC_ARM_REG_SP) % 8 == 0
        layout = self.layouts[self.screen]
        assert uc.reg_read(UC_ARM_REG_R0) == self.get(layout + 0x38)
        assert uc.reg_read(UC_ARM_REG_R1) == self.get(layout + 0x48)
        self.recalculations += 1
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def resume(self, uc, address, size, data):
        for register, value in zip(REGISTERS, self.values):
            assert uc.reg_read(register) == value
        for i, value in enumerate(self.doubles):
            assert uc.reg_read(UC_ARM_REG_D0 + i) == value
        assert uc.reg_read(UC_ARM_REG_SP) == STACK - 16
        assert struct.unpack("<4I", bytes(uc.mem_read(STACK - 16, 16))) == (
            self.values[4], self.values[5], self.values[6], 0x123456)
        uc.emu_stop()

    def interrupt(self, uc, number, data):
        uc.reg_write(UC_ARM_REG_R0, self.tick & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_R1, self.tick >> 32)

    def motion(self, index):
        return Motion.from_buffer_copy(bytes(self.uc.mem_read(self.runtime[bool(self.profiles[index].flags & 2)] + 8 + index * 28, 28)))

    def set_motion(self, index, motion):
        self.uc.mem_write(self.runtime[bool(self.profiles[index].flags & 2)] + 8 + index * 28, bytes(motion))

    def step(self, screen, seconds=0.05, accel=None):
        self.screen = screen
        self.tick += round(seconds * HZ)
        if accel is not None:
            self.put(HID + 0x108, self.tick & 0xFFFFFFFF)
            self.put(HID + 0x118, 1)
            self.uc.mem_write(HID + 0x12E, struct.pack("<3h", accel, 0, 512))
        self.values = [self.layouts[screen]] + list(range(0xABC001, 0xABC00D))
        self.doubles = [0x4000000000000000 + i for i in range(8)]
        for register, value in zip(REGISTERS, self.values):
            self.uc.reg_write(register, value)
        for i, value in enumerate(self.doubles):
            self.uc.reg_write(UC_ARM_REG_D0 + i, value)
        self.uc.reg_write(UC_ARM_REG_SP, STACK)
        self.uc.reg_write(UC_ARM_REG_LR, 0x123456)
        self.uc.emu_start(self.draw, self.resume_address + 4, count=100000)
        assert self.uc.reg_read(UC_ARM_REG_PC) == self.resume_address
        assert bytes(self.uc.mem_read(self.engine, 0x306000 - self.engine)) == self.code
        assert bytes(self.uc.mem_read(SETTINGS, 2560)) == self.readonly
        assert bytes(self.uc.mem_read(BSS_START, BSS_END - BSS_START)) == self.bss
        for index, profile in enumerate(self.profiles):
            if bool(profile.flags & 2) != bool(screen):
                continue
            motion = self.motion(index)
            width = 400 if screen else 320
            assert -0.0001 <= motion.x <= width - profile.width * profile.scale + 0.0001
            assert -0.0001 <= motion.y <= 240 - profile.height * profile.scale + 0.0001
            assert motion.state < 17
            assert motion.frame < profile.frames[profile.sprite[motion.state]]
            root = self.panes[(self.layouts[screen], f"N_Pet{index}")]
            cell = profile.first[profile.sprite[motion.state]] + motion.frame
            left, top, right, bottom = bytes(self.uc.mem_read(self.runtime[screen] + 1268 + index * 768 + cell * 4, 4))
            if motion.direction < 0:
                left, right = profile.width - right, profile.width - left
            center_x, center_y = struct.unpack("<2f", bytes(self.uc.mem_read(root + 0x28, 8)))
            x = center_x + width / 2 - profile.width * profile.scale / 2
            y = 120 - center_y - profile.height * profile.scale / 2
            visible = (x + left * profile.scale, y + top * profile.scale,
                       x + right * profile.scale, y + bottom * profile.scale)
            assert visible[0] >= -0.001 and visible[1] >= -0.001 and visible[2] <= width + 0.001 and visible[3] <= 240.001, visible
            if motion.x == 0: assert abs(visible[0]) < 0.001, visible
            if motion.x == width - profile.width * profile.scale: assert abs(visible[2] - width) < 0.001, visible
            if motion.y == 0: assert abs(visible[3] - 240) < 0.001, visible
            if motion.y == 240 - profile.height * profile.scale: assert abs(visible[1]) < 0.001, visible
            uv = bytes(self.uc.mem_read(root + 0x400, 32))
            coordinates = struct.unpack("<8f", uv)
            assert all(-0.0001 <= value <= 1.0001 for value in coordinates)
            atlas_cell = self.get_duration(screen, index, cell) >> 8
            assert atlas_cell < profile.atlasFrameCount
            column = atlas_cell & ((1 << profile.columnShift) - 1)
            row = atlas_cell >> profile.columnShift
            left_uv = column * profile.cellWidth * profile.inverseWidth
            right_uv = left_uv + profile.width * profile.inverseWidth
            top_uv = 1 - row * profile.cellHeight * profile.inverseHeight
            bottom_uv = top_uv - profile.height * profile.inverseHeight
            expected = (left_uv, top_uv, right_uv, top_uv, left_uv, bottom_uv, right_uv, bottom_uv)
            assert all(abs(a - b) < 0.00001 for a, b in zip(coordinates, expected)), (index, cell, atlas_cell)

    def get_duration(self, screen, index, cell):
        return struct.unpack('<H', bytes(self.uc.mem_read(self.runtime[screen] + 92 + index * 384 + cell * 2, 2)))[0]


def main():
    assert ctypes.sizeof(Motion) == 28
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--region", choices=("USA", "EUR", "JPN"), default="USA")
    args = parser.parse_args()
    machine = Machine(args.package, args.region)
    observed = [set() for _ in range(machine.count)]
    for frame in range(3500):
        machine.step(0)
        machine.step(1)
        for i in range(machine.count):
            observed[i].add(machine.motion(i).state)
    for i, profile in enumerate(machine.profiles):
        if profile.frames[11]:
            assert 12 in observed[i] and profile.sprite[12] == 11, (i, observed[i])
        if profile.nextCount[9]:
            assert {9, 10, 11}.issubset(observed[i]), (i, observed[i])
        else:
            assert 9 not in observed[i]
    # Touches must leave natural motion unchanged on both screens.
    baseline = Machine(args.package, args.region)
    touched = Machine(args.package, args.region)
    for frame in range(60):
        touched.put(HID + 46 * 4, frame % 8)
        touched.put(HID + (50 + (frame % 8) * 2) * 4,
                    (frame * 7 % 320) | ((frame * 11 % 240) << 16))
        touched.put(HID + (51 + (frame % 8) * 2) * 4, frame % 3 != 0)
        hid_before = bytes(touched.uc.mem_read(HID, 0x1000))
        for screen in range(2):
            baseline.step(screen)
            touched.step(screen)
            assert bytes(baseline.uc.mem_read(baseline.runtime[screen], 3572)) == bytes(
                touched.uc.mem_read(touched.runtime[screen], 3572)), "Touch changed pet behavior"
        assert bytes(touched.uc.mem_read(HID, 0x1000)) == hid_before
    # The sensor has the original project's polarity and a neutral calibration.
    tilted = Machine(args.package, args.region)
    eligible = [i for i, p in enumerate(tilted.profiles) if p.flags & 1 and p.flags & 4 and p.speed > 0]
    assert eligible
    for screen in range(2):
        tilted.step(screen, accel=125)
    for i in eligible:
        m = tilted.motion(i)
        m.x = 150
        m.y = 0
        m.state = 0
        m.stateTime = 0
        tilted.set_motion(i, m)
    for frame in range(12):
        for screen in range(2): tilted.step(screen, accel=425)
    for i in eligible:
        m = tilted.motion(i)
        assert m.state == 4 and m.direction == -1 and m.x < 150, (i, m.state, m.x)
    left = [tilted.motion(i).x for i in eligible]
    for frame in range(30):
        for screen in range(2): tilted.step(screen, accel=-175)
    for n, i in enumerate(eligible):
        m = tilted.motion(i)
        assert m.state == 3 and m.direction == 1 and m.x > left[n]
    for frame in range(30):
        for screen in range(2): tilted.step(screen, accel=125)
    assert all(not tilted.motion(i).tiltDriven for i in eligible), "Neutral did not release control"
    # Held tilt must allow the boundary transition and never pin a pet against a wall.
    for side in [-1, 1]:
        edged = Machine(args.package, args.region)
        for screen in range(2): edged.step(screen, accel=125)
        for i in eligible:
            m = edged.motion(i)
            p = edged.profiles[i]
            m.x = 0 if side < 0 else (400 if p.flags & 2 else 320) - p.width * p.scale
            m.y = 0
            m.state = 4 if side < 0 else 3
            m.direction = side
            m.stateTime = 0
            m.tiltDriven = 0
            m.blockedTilt = 0
            edged.set_motion(i, m)
        sample = 125 - side * 300
        for screen in range(2): edged.step(screen, accel=sample)
        for i in eligible:
            m = edged.motion(i)
            assert m.blockedTilt == side and not m.tiltDriven
            assert not (1 <= m.state <= 4 and m.direction == side)
        moved = set()
        for frame in range(600):
            for screen in range(2): edged.step(screen, accel=sample)
            for i in eligible:
                m = edged.motion(i)
                p = edged.profiles[i]
                limit = (400 if p.flags & 2 else 320) - p.width * p.scale
                assert not (1 <= m.state <= 4 and ((m.x == 0 and m.direction < 0) or (m.x == limit and m.direction > 0)))
                if m.y > 0 or (m.x > 0 if side < 0 else m.x < limit): moved.add(i)
        assert moved == set(eligible)
        for frame in range(30):
            for screen in range(2): edged.step(screen, accel=125)
        assert all(edged.motion(i).blockedTilt == 0 for i in eligible)
    # Tilt never overrides wall climbing, hanging, or descent.
    climber = next(i for i in eligible if tilted.profiles[i].nextCount[9])
    screen = int(bool(tilted.profiles[climber].flags & 2))
    for state in [9, 6, 10, 11]:
        m = tilted.motion(climber)
        m.x = 0
        m.y = 60 if state != 11 else 0
        m.state = state
        m.stateTime = 0
        m.tiltDriven = 0
        tilted.set_motion(climber, m)
        tilted.step(screen, accel=425)
        assert tilted.motion(climber).state == state
    # A stale sensor releases tilt. Retries stay limited across clock wrap.
    for screen in range(2): tilted.step(screen, seconds=1.2)
    assert all(not tilted.motion(i).tiltDriven for i in eligible)
    for screen in range(2):
        times = [tick for s, tick in machine.enables if s == screen]
        assert all(b - a >= 2 * HZ for a, b in zip(times, times[1:])), times
    tilted.tick = 0xFFFFFF00
    for screen in range(2): tilted.step(screen, accel=125)
    for screen in range(2): tilted.step(screen, accel=425)
    # Opted-out and fixed pets ignore the same accelerometer input.
    ignored = Machine(args.package, args.region)
    baseline_ignored = Machine(args.package, args.region)
    for fixture in [ignored, baseline_ignored]:
        for i, profile in enumerate(fixture.profiles):
            profile.flags &= ~(1 if i % 2 else 4)
            for screen in range(2): fixture.uc.mem_write(fixture.runtime[screen] + 3572 + 8 + i * 232, bytes(profile))
        for screen in range(2): fixture.put(fixture.runtime[screen] + 3572 + 8 + 3 * 232, 0)
        fixture.readonly = bytes(fixture.uc.mem_read(SETTINGS, 2560))
    for frame in range(20):
        for screen in range(2):
            baseline_ignored.step(screen)
            ignored.step(screen, accel=300 if frame % 2 else -300)
        assert all(bytes(ignored.motion(i)) == bytes(baseline_ignored.motion(i)) for i in range(ignored.count))
    assert not ignored.enables
    # Invisible layouts leave the corresponding pet state untouched.
    before = bytes(machine.uc.mem_read(machine.runtime[0], 3572))
    machine.uc.mem_write(machine.layouts[0] + 0x60, b"\0")
    machine.step(0)
    assert bytes(machine.uc.mem_read(machine.runtime[0], 3572)) == before
    report = {"status": "passed", "checks": [f"{machine.count} independent pets", "two stock screens", "Nintendo startup BSS clear", "BSS preservation", "heap-owned runtime", "native hidden-pane lookup",
              "natural species transitions", "spontaneous gesture animations", "cat/squirrel/totoro climbing and landing", "touch leaves pet behavior unchanged", "ball resources removed", "calibrated tilt in both directions",
              "neutral and stale sensor release", "turn or climb at edges under held tilt", "wall states preserved under tilt", "per-pet tilt opt-out", "sensor retry and clock wrap",
              "visible sprite touches physical screen edges", "invisible layout", "UV bounds", "registers", "VFP registers", "stack alignment",
              "original draw forwarding", "read-only code and settings preserved"],
              "observed_states": [sorted(states) for states in observed]}
    ((args.package or ROOT / "build/native-check") / "arm-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Multi-pet ARM execution, climbing, both screens, touch independence, UVs and native draw forwarding passed")


if __name__ == "__main__":
    main()
