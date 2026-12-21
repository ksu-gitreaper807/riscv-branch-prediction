/* Count the odd integers in [1,n] for an unsigned RV64 input in t0. */
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end, result_check
_start:
    li t0, 8
region_begin:
    srli t1, t0, 1       /* one odd number per complete pair */
    andi t2, t0, 1       /* one extra odd number if n is odd */
    add t1, t1, t2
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
