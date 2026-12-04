/* Native footer pet, USA HOME Menu 30720. State belongs to a hidden layout
 * pane in writable heap memory; no writes to executable pages are required.
 * Tick words use the unused bytes at +0xCC in each custom pane's user-data
 * name. Its first byte at +0xC9 remains NUL, so the native name stays empty. */
.syntax unified
.arch armv6k
.fpu vfp
.arm
.section .text
.global pet_tick

pet_tick:
    push {r4-r11, lr}
    sub sp, sp, #4
    ldr r8, [r0, #0xab0] /* native footer controller */
    cmp r8, #0
    beq done
    ldr r8, [r8, #8] /* controller owns its layout wrapper at +8 */
    cmp r8, #0
    beq done
    ldrb r1, [r8, #0x60]
    cmp r1, #0
    beq done
    mov r0, r8
    ldr r1, =pet_name
    ldr r12, =0x00229314
    blx r12
    movs r4, r0
    beq done
    ldr r5, [r4, #0x14]
    sub r5, r5, #4 /* P_PetDog, first child */
    ldr r6, [r5, #4]
    sub r6, r6, #4 /* N_PetState, second child */
    ldr r0, [r5, #0x150]
    cmp r0, #0
    beq done
    svc #0x28 /* system tick, 268123480 Hz */
    mov r9, r0
    ldr r0, [r6, #0x4c]
    cmp r0, #0
    bne initialized
    mov r0, #1
    str r0, [r6, #0x4c]
    str r9, [r6, #0xcc] /* last movement tick */
    str r9, [r5, #0xcc] /* last sensor enable attempt */
    mov r0, #0
    str r0, [r4, #0xcc] /* no initial pause */
    str r0, [r6, #0x34] /* current random pose; small integer, finite float bits */
    uxth r0, r9
    str r0, [r6, #0x48] /* 16-bit PRNG state, also finite float bits */
    ldr r0, =1072493920 /* four seconds until the first spontaneous pause */
    add r0, r9, r0
    str r0, [r6, #0xc4] /* unused name bytes after N_PetState's terminator */
    ldr r12, =0x00166ab0 /* native HIDUSER_EnableAccelerometer */
    blx r12
initialized:
    ldr r7, =0x10000000 /* native HID shared memory mapping */
    ldr r0, [r7, #0x118] /* accelerometer latest sample index */
    cmp r0, #7
    bhi no_sample
    ldr r1, [r7, #0x108]
    sub r1, r9, r1
    ldr r2, =268123480
    cmp r1, r2
    bhi no_sample
    add r0, r0, r0, lsl #1
    add r0, r7, r0, lsl #1
    add r0, r0, #0x100
    ldrsh r0, [r0, #0x28] /* acceleration along the horizontal axis */
    ldr r1, [r6, #0x4c]
    cmp r1, #2
    beq calibrated
    vmov s0, r0
    vcvt.f32.s32 s0, s0
    vstr s0, [r6, #0x30] /* neutral sample as a finite float */
    mov r1, #2
    str r1, [r6, #0x4c]
calibrated:
    vldr s0, [r6, #0x30]
    vcvt.s32.f32 s0, s0
    vmov r1, s0
    sub r0, r0, r1
    vmov s0, r0
    vcvt.f32.s32 s0, s0
    vldr s1, [r6, #0x2c] /* filtered tilt */
    vsub.f32 s0, s0, s1
    vldr s2, smoothing
    vmla.f32 s1, s0, s2
    vstr s1, [r6, #0x2c]
    b motion
no_sample:
    ldr r0, [r5, #0xcc]
    sub r0, r9, r0
    ldr r1, =536246960
    cmp r0, r1
    bls motion
    str r9, [r5, #0xcc]
    ldr r12, =0x00166ab0
    blx r12
motion:
    mov r10, #0 /* walk */
    vldr s0, [r6, #0x2c]
    vabs.f32 s1, s0
    vldr s2, dead_zone
    vcmp.f32 s1, s2
    vmrs apsr_nzcv, fpscr
    ble ordinary_walk
    /* Follow the tilt, as selected after the console preview. */
    vcmp.f32 s0, #0
    vmrs apsr_nzcv, fpscr
    vldr s3, one
    vnegge.f32 s3, s3
    vstr s3, [r6, #0x28]
    mov r10, #1 /* run */
    mov r0, #0
    str r0, [r4, #0xcc] /* tilt interrupts a rest */
    str r0, [r6, #0x34]
    ldr r0, =1072493920
    add r0, r9, r0
    str r0, [r6, #0xc4]
ordinary_walk:
    ldr r0, [r4, #0xcc]
    cmp r0, #0
    beq check_random_pause
    sub r0, r0, r9
    cmp r0, #0
    ble end_pause
    ldr r10, [r6, #0x34] /* sit, lie down, gesture or ball */
    b animate
end_pause:
    mov r0, #0
    str r0, [r4, #0xcc]
    str r0, [r6, #0x34]
    ldr r0, =1072493920
    add r0, r9, r0
    str r0, [r6, #0xc4]
    b moving
check_random_pause:
    cmp r10, #1
    beq moving
    ldr r0, [r6, #0xc4]
    sub r0, r0, r9
    cmp r0, #0
    bgt moving
    ldr r0, [r6, #0x48]
    ldr r1, =25173
    mul r0, r1, r0
    ldr r1, =13849
    add r0, r0, r1
    uxth r0, r0
    str r0, [r6, #0x48]
    mov r1, r0, lsr #8
    and r1, r1, #3
    add r10, r1, #2
    str r10, [r6, #0x34]
    and r0, r0, #1
    add r0, r0, #2 /* pause for two or three seconds */
    ldr r1, =268123480
    mul r0, r1, r0
    add r0, r9, r0
    str r0, [r4, #0xcc]
    b animate
moving:
    ldr r0, [r6, #0xcc]
    sub r0, r9, r0
    ldr r1, =26812348 /* clamp a delayed frame to 100ms */
    cmp r0, r1
    movhi r0, r1
    vmov s0, r0
    vcvt.f32.u32 s0, s0
    vldr s1, speed_per_tick
    cmp r10, #1
    vaddEQ.f32 s1, s1, s1
    vmul.f32 s0, s0, s1
    vldr s2, [r6, #0x28]
    vmul.f32 s0, s0, s2
    vldr s3, [r4, #0x28]
    vadd.f32 s3, s3, s0
    vldr s4, edge
    vcmp.f32 s3, s4
    vmrs apsr_nzcv, fpscr
    bge right_edge
    vneg.f32 s4, s4
    vcmp.f32 s3, s4
    vmrs apsr_nzcv, fpscr
    bgt store_position
    vldr s2, one
    b turn
right_edge:
    vldr s2, minus_one
turn:
    vmov.f32 s3, s4
    vstr s2, [r6, #0x28]
    ldr r0, =268123480
    add r0, r9, r0
    str r0, [r4, #0xcc]
    mov r10, #2
    str r10, [r6, #0x34]
store_position:
    vstr s3, [r4, #0x28]
animate:
    str r9, [r6, #0xcc]
    vldr s0, [r6, #0x28]
    vstr s0, [r4, #0x40] /* mirror the complete sprite to face its direction */
    mov r0, r9, lsr #25 /* about eight animation frames per second */
    ldr r1, =animation_cells
    ldr r1, [r1, r10, lsl #2]
    mov r11, r1, lsr #8
    and r1, r1, #0xff
    ldr r12, =0x00237134
    blx r12 /* native division: remainder in r1 */
    add r1, r1, r11
    and r0, r1, #7
    mov r1, r1, lsr #3
    vmov s0, r0
    vcvt.f32.s32 s0, s0
    vldr s1, column_width
    vmul.f32 s0, s0, s1
    vadd.f32 s1, s0, s1
    vmov s2, r1
    vcvt.f32.s32 s2, s2
    vldr s3, frame_height
    vmul.f32 s2, s2, s3
    vldr s4, one
    vsub.f32 s2, s4, s2
    vsub.f32 s3, s2, s3
    ldr r0, [r5, #0x150]
    vstr s0, [r0]
    vstr s2, [r0, #4]
    vstr s1, [r0, #8]
    vstr s2, [r0, #12]
    vstr s0, [r0, #16]
    vstr s3, [r0, #20]
    vstr s1, [r0, #24]
    vstr s3, [r0, #28]
    /* Picture caches its GPU texture coordinates at +0xD8. Clearing +0xD2
     * makes the native draw routine repack the new UVs on the next draw. */
    mov r0, #0
    strb r0, [r5, #0xd2]
    ldrb r0, [r4, #0xb7]
    bic r0, r0, #0x30
    strb r0, [r4, #0xb7]
    ldr r0, [r8, #0x38]
    ldr r1, [r8, #0x48]
    ldr r12, =0x001a1ad4
    blx r12
done:
    add sp, sp, #4
    pop {r4-r11, pc}
.align 2
smoothing: .float 0.1
dead_zone: .float 50.0
speed_per_tick: .float 0.000000119348
edge: .float 140.0
one: .float 1.0
minus_one: .float -1.0
column_width: .float 0.125
frame_height: .float 0.3125
/* low byte: frame count; next byte: starting cell in the eight-column atlas */
animation_cells: .word 3, 0x0806, 0x0304, 0x0e03, 0x1103, 0x1404
pet_name: .asciz "N_PetRoot"
.align 2
.ltorg
