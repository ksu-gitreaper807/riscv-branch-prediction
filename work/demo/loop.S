/* Count odd integers from 8 down to 1. Both builds must return 4. */
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end, loop_branch, result_check
_start:
    li t0, 8
    li t1, 0
region_begin:
    andi t2, t0, 1
#ifdef BRANCHLESS
    add t1, t1, t2
#else
.globl parity_branch
parity_branch:
    beqz t2, skip_increment
    addi t1, t1, 1
skip_increment:
#endif
    addi t0, t0, -1
loop_branch:
    bnez t0, region_begin
region_end:
    li t3, 4
result_check:
    bne t1, t3, fail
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
