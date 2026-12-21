/* Count from three to zero. */
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end, loop_branch, result_check
_start:
    li t0, 3
region_begin:
    addi t0, t0, -1
    addi t0, t0, -1
    addi t0, t0, -1
loop_branch:
    bnez t0, region_begin
region_end:
result_check:
    bnez t0, fail
    li a0, 1
    j finish
fail:
    li a0, 3
finish:
    la t4, tohost
    sd a0, 0(t4)
wait:
    j wait

.section .tohost, "aw", @progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
