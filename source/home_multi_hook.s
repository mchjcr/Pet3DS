/* HOME USA 30720. Update the stock lower footer and the upper UI layout. */
.syntax unified
.arch armv6k
.fpu vfp
.arm
.section .text
.global home_multi_hook
home_multi_hook:
    push {r0-r12, lr}
    vpush {d0-d7}
    mov r4, r0
    ldr r1, =0x0032e828
    ldr r1, [r1]
    cmp r1, #0
    beq original
    ldr r1, [r1, #0xab0]
    cmp r1, #0
    beq original
    ldr r1, [r1, #8]
    cmp r1, r4
    moveq r1, #0
    beq update
    ldr r1, [r4, #0x54]
    cmp r1, #1
    bne original
    ldr r1, [r4, #0x58]
    ldr r2, =499
    cmp r1, r2
    bne original
    mov r1, #1
update:
    ldr r12, =native_tick
    blx r12
original:
    vpop {d0-d7}
    pop {r0-r12, lr}
    push {r4-r6, lr}
    ldr pc, =0x00266c00
    .ltorg
