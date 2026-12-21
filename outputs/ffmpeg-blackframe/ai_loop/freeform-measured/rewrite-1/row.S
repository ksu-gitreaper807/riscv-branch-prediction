/* RV64I schedules for the unsigned dark-pixel count, on one multiple-of-4 row.
   The wrapper selects the schedule and embeds the identical luma row each time. */
#include "fixture.h"
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    li s0, 1
setup:
    la t0, pixels
    li t1, WIDTH
    add t1, t1, t0
    li t2, 0
region_begin:
    addi a0, t1, -3
.Lgroup:
    bltu a0, t0, .Ltail
    lbu t3, 0(t0)
    lbu t4, 1(t0)
    lbu t5, 2(t0)
    sltiu t3, t3, 32
    sltiu t4, t4, 32
    sltiu t5, t5, 32
    add t2, t2, t3
    add t2, t2, t4
    add t2, t2, t5
    addi t0, t0, 3
    j .Lgroup
.Ltail:
    beq t0, t1, region_end
    lbu t3, 0(t0)
    sltiu t3, t3, 32
    add t2, t2, t3
    addi t0, t0, 1
    j .Ltail
region_end:
    li a1, EXPECTED
    bne t2, a1, fail
    beqz s0, pass
    li s0, 0
    j setup
fail:
    li a0, 3
    j finish
pass:
    li a0, 1
finish:
    la t4, tohost
    sd a0, 0(t4)
wait:
    j wait
.section .data,"aw"
pixels: .incbin ROW_PATH
.section .tohost,"aw",@progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
