/* Count 8-bit luma values strictly below 32. The memory-mapped input
   supplies one unsigned sample per word. Both programs use the same bus. */
.option norvc
.globl _start
_start:
    lui  t0, 0x80000
    addi t1, t0, 128
    li   t2, 0
    li   t4, 32
pixel:
    lw   t3, 0(t0)
#ifdef MASKED
    sltiu t3, t3, 32
    add  t2, t2, t3
#else
    bgeu t3, t4, bright
    addi t2, t2, 1
bright:
#endif
    addi t0, t0, 4
    bne  t0, t1, pixel
    sw   t2, 128(t1)
halt:
    j halt
