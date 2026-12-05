"""Execute each bundled battery payload in ARM with MCU IPC fixtures."""

import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
    UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
    UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
    UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_C13_C0_3,
)

from build_assets import ROOT
from build_battery_support import ips_records

REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
             UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
             UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12)
STACK, TLS, CACHE = 0x2000F000, 0x30000000, 0x3412D9


def check(region, percentage, cached=0, failure=False):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(0x100000, 0x300000)
    uc.mem_map(0x20000000, 0x10000)
    uc.mem_map(TLS, 0x1000)
    records = ips_records((ROOT / f"romfs/home/battery/{region}/code.ips").read_bytes())
    for offset, content in records:
        uc.mem_write(0x100000 + offset, content)
    uc.mem_write(0x33C14C, struct.pack("<I", 0x11))
    uc.mem_write(CACHE, struct.pack("<I", cached << 16))
    uc.reg_write(UC_ARM_REG_C13_C0_3, TLS)
    uc.reg_write(UC_ARM_REG_SP, STACK)
    uc.reg_write(UC_ARM_REG_LR, 0x400000)
    values = [0xABC000 + i for i in range(13)]
    values[5] = 1  # Forced update after HOME resumes.
    for register, value in zip(REGISTERS, values):
        uc.reg_write(register, value)
    commands = []

    def interrupt(machine, number, _):
        pc = machine.reg_read(UC_ARM_REG_PC)
        svc = struct.unpack("<I", bytes(machine.mem_read(pc - 4, 4)))[0] & 0xFFFFFF
        command = struct.unpack("<I", bytes(machine.mem_read(TLS + 0x80, 4)))[0]
        if svc == 0x32:
            commands.append(command)
            if failure and (failure is True or command == 0x50000):
                machine.reg_write(UC_ARM_REG_R0, 0xFFFFFFFF)
                return
            if command == 0x50100:
                machine.mem_write(TLS + 0x8C, struct.pack("<I", 0x22))
            else:
                assert command == 0x50000
                machine.mem_write(TLS + 0x88, struct.pack("<I", percentage))
        else:
            assert svc == 0x23
        machine.reg_write(UC_ARM_REG_R0, 0)

    uc.hook_add(UC_HOOK_INTR, interrupt)
    uc.emu_start(0x100000 + records[1][0], 0x400000, count=10000)
    assert uc.reg_read(UC_ARM_REG_SP) == STACK
    for index, (register, value) in enumerate(zip(REGISTERS, values)):
        assert uc.reg_read(register) == (values[7] if index == 3 else value)
    chars = struct.unpack("<16H", bytes(uc.mem_read(STACK + 20, 32)))
    text = "".join(chr(char) for char in chars[:chars.index(0)]).strip()
    expected = cached if failure else percentage
    assert text == (f"{expected}%" if expected else "Error"), (region, percentage, text)
    assert commands == ([0x50100] if failure is True else [0x50100, 0x50000])


def main():
    for region in ("USA", "EUR", "JPN"):
        for percentage in (1, 9, 10, 25, 50, 99, 100):
            check(region, percentage)
        check(region, 0, cached=50, failure=True)
        check(region, 0, cached=50, failure="mcu")
        check(region, 0, failure=True)
    print("USA/EUR/JPN battery IPC, percentage formatting, cached failures, registers and stack passed")


if __name__ == "__main__":
    main()
