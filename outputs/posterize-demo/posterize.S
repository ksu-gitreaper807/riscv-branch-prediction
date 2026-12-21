/* Four-shade preview. Output one palette index (0..3) per grayscale byte. */
#include "fixture.h"
.option norvc
.section .text.init,"ax"
.globl _start, region_begin, region_end
_start:
    li s0, 2
setup:
    la t0, pixels
    la t1, pixels_end
    la t2, output
    li a0, 64
    li a1, 128
    li a2, 192
.balign 64
region_begin:
    lbu t3, 0(t0)
#if SHIFT
    srli t4, t3, 6
#else
    bgeu t3, a1, upper_half
    sltu t4, t3, a0
    xori t4, t4, 1
    j store
upper_half:
    sltu t4, t3, a2
    xori t4, t4, 3
#endif
store:
    sb t4, 0(t2)
    addi t2, t2, 1
    addi t0, t0, 1
    bne t0, t1, region_begin
region_end:
    la t2, output
    la t5, oracle
    la t1, oracle_end
check:
    lbu t3, 0(t2)
    lbu t4, 0(t5)
    bne t3, t4, fail
    not t3, t3
    sb t3, 0(t2)       /* poison for the next pass */
    addi t2, t2, 1
    addi t5, t5, 1
    bne t5, t1, check
    addi s0, s0, -1
    bnez s0, setup
    li a0, 1
    j finish
fail:
    li a0, 3
finish:
    la t0, tohost
    sd a0, 0(t0)
wait:
    j wait
.section .data,"aw"
.balign 4096
pixels: .incbin PIXELS
pixels_end:
oracle: .incbin ORACLE
oracle_end:
output: .fill NSAMPLES,1,255
.section .tohost,"aw",@progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
