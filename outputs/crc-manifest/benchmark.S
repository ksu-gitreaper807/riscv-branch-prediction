#include "kernel.s"
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    la sp, stack_top
    li s0, 2
region_begin:
    call verify_manifest
region_end:
    li t0, 1
    bne a0, t0, fail
    call check_results
    beqz a0, fail
    addi s0, s0, -1
    bnez s0, region_begin
    li a0, 1
    j finish
fail:
    li a0, 3
finish:
    la t0, tohost
    sd a0, 0(t0)
wait:
    j wait
.section .bss
.balign 16
.space 4096
stack_top:
.section .tohost,"aw",@progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
