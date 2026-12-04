"""Execute the new draw hook in ARM to check forwarding and register preservation."""

from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
    UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
    UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
    UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,
    UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_D0,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
             UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
             UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12)
HOOK, PET, DRAW = 0x305600, 0x305A00, 0x266C00
SCENE, CONTROLLER, FOOTER, STACK = 0x18001000, 0x18003000, 0x18004000, 0x1800F000


def check(scenePresent, controllerPresent, footerDraw):
    machine = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    machine.mem_map(0x100000, 0x240000)
    machine.mem_map(0x18000000, 0x10000)
    machine.mem_write(HOOK, (ROOT / "build/stock-poc/home_hook.bin").read_bytes())
    machine.reg_write(UC_ARM_REG_C1_C0_2, 0xF00000)
    machine.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    for address, value in ((0x32E828, SCENE if scenePresent else 0),
                           (SCENE + 0xAB0, CONTROLLER if controllerPresent else 0),
                           (CONTROLLER + 8, FOOTER)):
        machine.mem_write(address, struct.pack("<I", value))
    values = [FOOTER if footerDraw else FOOTER + 0x100] + list(range(0xA001, 0xA00D))
    for register, value in zip(REGISTERS, values):
        machine.reg_write(register, value)
    doubles = [0x4000000000000000 + i for i in range(8)]
    for i, value in enumerate(doubles):
        machine.reg_write(UC_ARM_REG_D0 + i, value)
    machine.reg_write(UC_ARM_REG_SP, STACK)
    machine.reg_write(UC_ARM_REG_LR, 0x123456)
    calls = []

    def callback(uc, address, size, data):
        if address == PET:
            assert uc.reg_read(UC_ARM_REG_R0) == SCENE
            assert uc.reg_read(UC_ARM_REG_SP) % 8 == 0
            calls.append(address)
            returnAddress = uc.reg_read(UC_ARM_REG_LR)
            for register in REGISTERS:
                uc.reg_write(register, 0xCCCC)
            for i in range(8):
                uc.reg_write(UC_ARM_REG_D0 + i, 0)
            uc.reg_write(UC_ARM_REG_PC, returnAddress)
        if address == DRAW:
            for register, value in zip(REGISTERS, values):
                assert uc.reg_read(register) == value
            for i, value in enumerate(doubles):
                assert uc.reg_read(UC_ARM_REG_D0 + i) == value
            assert uc.reg_read(UC_ARM_REG_SP) == STACK - 16
            saved = struct.unpack("<4I", bytes(uc.mem_read(STACK - 16, 16)))
            assert saved == (values[4], values[5], values[6], 0x123456)
            uc.emu_stop()

    machine.hook_add(UC_HOOK_CODE, callback)
    machine.emu_start(HOOK, DRAW + 4, count=1000)
    assert machine.reg_read(UC_ARM_REG_PC) == DRAW
    assert len(calls) == int(scenePresent and controllerPresent and footerDraw)


if __name__ == "__main__":
    for arguments in ((True, True, True), (True, True, False), (False, True, True), (True, False, True)):
        check(*arguments)
    print("Stock hook passed ARM register, stack, forwarding and scene checks")
