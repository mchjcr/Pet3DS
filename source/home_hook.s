/* Pet3DS stock HOME proof, USA title 0004003000008F02 version 30720.
 * Run the pet tick when its native footer layout is drawn. */
.syntax unified
.arch armv6k
.fpu vfp
.arm
.section .text
.global home_hook
home_hook:
    push {r0-r12, lr}
    vpush {d0-d7}
    mov r4, r0
    ldr r0, =0x0032e828
    ldr r0, [r0]
    cmp r0, #0
    beq original
    ldr r1, [r0, #0xab0]
    cmp r1, #0
    beq original
    ldr r1, [r1, #8]
    cmp r1, r4
    bne original
    ldr r12, =0x00305a00
    blx r12
original:
    vpop {d0-d7}
    pop {r0-r12, lr}
    /* Replay the displaced native draw prologue. */
    push {r4-r6, lr}
    ldr pc, =0x00266c00
    .ltorg
