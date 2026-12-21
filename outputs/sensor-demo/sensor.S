/* One 16-byte sensor packet. Sum readings >=128; 255 invalidates the packet.
   fixture.h supplies exactly 16 bytes, the oracle result and the kernel mode.
   0: branching loop; 1: masked loop; 2: unrolled fixed-length masked kernel. */
#include "fixture.h"
.option norvc
.section .text.init, "ax"
.globl _start, region_begin, region_end
_start:
    li   s1, 1            /* run twice: first call and immediate repeat */
prepare:
    la   t0, packet
    li   t1, 0            /* sum */
    li   t3, 128          /* threshold */
    li   t5, 255          /* disconnected sensor */
    li   t6, 16

.macro add_if_high
    srli t4, t2, 7        /* top bit of the unsigned byte */
    neg  t4, t4           /* 0 or all ones */
    and  t4, t4, t2
    add  t1, t1, t4
.endm

region_begin:
#if MODE == 2
    .set offset, 0
    .rept 16
      lbu t2, offset(t0)
      beq t2, t5, bad_packet
      add_if_high
      .set offset, offset+1
    .endr
#else
loop:
    lbu  t2, 0(t0)
    beq  t2, t5, bad_packet
#if MODE == 0
    bltu t2, t3, next_reading
    add  t1, t1, t2
#else
    add_if_high
#endif
next_reading:
    addi t0, t0, 1
    addi t6, t6, -1
    bnez t6, loop
#endif
region_end:
    li   t3, EXPECTED
    bne  t1, t3, fail
    beqz s1, passed
    li   s1, 0
    j    prepare
passed:
    li   a0, 1
    j    finish
bad_packet:
    li   t1, -1
    j    region_end
fail:
    li   a0, 3
finish:
    la   t4, tohost
    sd   a0, 0(t4)
wait:
    j    wait

.section .data, "aw"
packet: .byte SAMPLES
.section .tohost, "aw", @progbits
.balign 64
.globl tohost, fromhost
tohost: .dword 0
.balign 64
fromhost: .dword 0
