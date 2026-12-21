#include "fixture.h"
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    li s0, 1
setup:
    la t0, text_input
    li t1, WIDTH
    add t1, t1, t0
    li t2, 0
region_begin:
    lbu t3, 0(t0)
    xori t3, t3, 10
    seqz t3, t3
    add t2, t2, t3
    addi t0, t0, 1
    beq t0, t1, region_end
    j region_begin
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
text_input: .incbin ROW_PATH
.section .tohost,"aw",@progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
