/* Count newline bytes (ASCII 10). The memory-mapped input
   supplies one unsigned sample per word. Both programs use the same bus. */
.option norvc
.globl _start
_start:
    lui  t0, 0x80000
    addi t1, t0, 128
    li   t2, 0
    li   t4, 10
byte_loop:
    lw   t3, 0(t0)
#ifdef MASKED
    xori t3, t3, 10
    seqz t3, t3
    add  t2, t2, t3
#else
    bne t3, t4, skip
    addi t2, t2, 1
skip:
#endif
    addi t0, t0, 4
    bne  t0, t1, byte_loop
    sw   t2, 128(t1)
halt:
    j halt
